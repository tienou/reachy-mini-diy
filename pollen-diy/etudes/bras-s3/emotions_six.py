"""Audit des trajectoires de l'Atelier sur les six biellettes à bras communs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from visserie_s3 import REFERENCE
from verifier import geometrie, solide, verifier
from mouvements import gestes
from essai_repli import CONSIGNES
from controle import coins

ROOT=Path(__file__).resolve().parents[3]
OUT=REFERENCE.parent/'emotions-bras-commun'
sys.path.append(str(ROOT/'simulation'))
from apercu_pollen import ApercuPollen, GESTE_OUI
from emotions import CATALOGUE


def preparer():
    OUT.mkdir(exist_ok=True)
    modele,eveil,_=verifier([],True,str(REFERENCE/'scene.xml'),{},pose_video=True)
    with np.load(REFERENCE/'cycle-essai.npz') as cycle:
        np.savez(OUT/'origine.npz',eveil=eveil,levee=cycle['reveil'][-1])
    traces,bilan=gestes(modele,eveil,CONSIGNES)
    for direction,trace in traces.items():
        np.savez(OUT/(direction+'.npz'),poses=np.asarray(trace))
    return bilan


def poses_atelier(m, dossier=OUT):
    # Le lecteur officiel fournit l'index, l'interpolation de départ et le retour.
    lecteur=ApercuPollen.__new__(ApercuPollen)
    lecteur.modele=m
    lecteur.trace=None
    lecteur.donnees=mj.MjData(m)
    lecteur.levee=[np.load(dossier/'origine.npz')['levee']]
    lecteur.gestes={}
    for direction in CONSIGNES:
        trace=np.load(dossier/(direction+'.npz'))['poses'][:105:2]
        lecteur.gestes[direction]=trace
        lecteur.gestes['cable_'+direction]=np.zeros((len(trace),1,3))
    lecteur.faisceaux={'levee':[np.zeros((1,3))]}
    profils=[*CATALOGUE, GESTE_OUI]
    lecteur.expressions={p['command']:p for p in profils}
    positions=[]
    lookup={}
    commandes={}
    for p in profils:
        cmd=p['command']
        lecteur.etat='éveillé'
        lecteur.expression=None
        lecteur.avancer(cmd,0.)
        fin=p['duration']
        # Inclure chaque cran accessible, même quand un rafraîchissement le saute.
        n=len(lecteur.gestes[p['direction']])-1
        a=p['amplitude']
        maxima=round(n*a)
        excursions=np.r_[0.,1.,np.arange(maxima+1)/(n*a),np.linspace(0,3/n,97)]
        seuils=(np.arange(4)+.5)/(n*a)
        excursions=np.unique(np.clip(np.r_[excursions,seuils-1e-8,seuils+1e-8],0,1))
        ts=np.arccos(1-2*excursions)*fin/(2*np.pi*p['cycles'])
        # Parcourir aussi la durée complète, pics et retours au neutre inclus.
        temps=np.unique(np.r_[ts,np.linspace(0,fin,round(120*fin)+1),
                              np.arange(2*p['cycles']+1)*fin/(2*p['cycles'])])
        etapes={}
        for t in temps:
            lecteur.avancer(None,float(t))
            q=lecteur.donnees.qpos.copy()
            key=tuple(q.round(10))
            if key not in lookup:
                lookup[key]=len(positions)
                positions.append(q)
            etapes.setdefault(lookup[key],float(t))
        commandes[cmd]={'label':p['label'],'direction':p['direction'],'amplitude':a,
                        'duration':fin,'cycles':p['cycles'],'poses':etapes}
    np.save(dossier/'poses-ateliers.npy',positions)
    (dossier/'commandes.json').write_text(json.dumps(commandes,indent=2,ensure_ascii=False),encoding='utf8')
    print(len(positions),'poses distinctes',flush=True)


def reperes(m,poses):
    d=mj.MjData(m)
    rs,ts=[],[]
    fermeture=0.
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        rs.append(d.geom_xmat.reshape(-1,3,3).copy())
        ts.append(1000*d.geom_xpos.copy())
        fermeture=max(fermeture,max(1000*np.linalg.norm(d.site(f'closing_{i}_2').xpos-d.site(f'closing_{i}_1').xpos) for i in range(1,6)))
    return np.asarray(rs),np.asarray(ts),fermeture


def rel(rs,ts,g,h):
    inv=rs[:,h].transpose(0,2,1)
    return inv@rs[:,g],(inv@(ts[:,g]-ts[:,h])[:,:,None])[:,:,0]


def s3(m,rs,ts):
    h=m.body('stewart_link_rod_3').geomadr.item()
    eye=solide(*geometrie(m,h))
    save={}
    for name in ('S3_adaptateur','S3_vis_m3x14_5','S3_bague'):
        g=m.geom(name).id
        piece=solide(*geometrie(m,g))
        r,t=rel(rs,ts,g,h)
        vals=[]
        for rr,tt in zip(r,t):
            mobile=piece.transform(np.c_[rr,tt])
            for plafond in (.7,1.3,1.9,2.7,3.8,5.2,12.):
                dist=mobile.min_gap(eye,plafond)
                if dist<plafond: break
            vals.append(float(dist))
        save[name]=vals
        print(name,min(vals),flush=True)
    np.savez(OUT/'jeux-s3.npz',**save)


def contacts(m,rs,ts):
    from jeux_bras_communs import certifier
    geoms=[i for i in range(1,m.ngeom) if m.geom_group[i]!=3]
    shapes={i:solide(*geometrie(m,i)) for i in geoms}
    def label(i):
        return m.geom(i).name or m.body(m.geom_bodyid[i]).name+'/'+m.mesh(m.geom_dataid[i]).name
    names={i:label(i) for i in geoms}
    boxes={}
    for i in geoms:
        pts=coins(shapes[i].bounding_box()) @ rs[:,i].transpose(0,2,1) + ts[:,i,None,:]
        boxes[i]=(pts.min(1),pts.max(1))
    # Les billes inférieures et supérieures pivotent dans leurs yeux, les palonniers
    # sont emmanchés sur les servos : ces couples sont des contacts de conception.
    rods=[i for i in geoms if names[i].endswith('/stewart_link_rod')]
    bas=[i for i in geoms if names[i].endswith('/stewart_link_ball')]
    haut=[i for i in geoms if names[i].endswith('/stewart_link_ball__2')]
    ignores=set()
    d=mj.MjData(m)
    d.qpos[:]=np.load(OUT/'poses-ateliers.npy',mmap_mode='r')[0]
    mj.mj_kinematics(m,d)
    for n,(rod,ball) in enumerate(zip(rods,bas,strict=True),1):
        extremite=(d.site(f'closing_{n}_1').xpos if n<6 else d.joint('passive_7').xanchor)*1000
        for others in ([ball],[min(haut,key=lambda j:np.linalg.norm(ts[0,j]-extremite))]):
            ignores.add(tuple(sorted((rod,others[0]))))
        ignores.add(tuple(sorted((m.geom(f'S{n}_palonnier_fourni').id,m.geom(f'mg90s_stewart_{n}').id))))
    collisions=[]
    tested=0
    for index,g in enumerate(geoms):
        for h in geoms[:index]:
            if (h,g) in ignores or m.geom_bodyid[g]==m.geom_bodyid[h]: continue
            if (m.body_weldid[m.geom_bodyid[g]]==m.body_weldid[m.geom_bodyid[h]]):continue
            if not np.any(np.all((boxes[g][0]<=boxes[h][1]+.001)&(boxes[h][0]<=boxes[g][1]+.001),axis=1)):continue
            r,t=rel(rs,ts,g,h)
            # Une seconde boîte dans le repère de h élimine la plupart des faux voisins.
            error=certifier(shapes[g],shapes[h],r,t,.001)
            tested+=1
            if error is not None:
                i=error['pose']
                volume=abs((shapes[g].transform(np.c_[r[i],t[i]])^shapes[h]).volume())
                ini=abs((shapes[g].transform(np.c_[r[0],t[0]])^shapes[h]).volume())
                collisions.append({'pieces':[names[g],names[h]],'pose':i,'jeu_mm':error['jeu_observe_mm'],
                                   'volume_mm3':round(volume,6),'volume_neutre_mm3':round(ini,6)})
        if index%15==0:print('contrôle',index,'/',len(geoms),'contacts',len(collisions),flush=True)
    (OUT/'contacts.json').write_text(json.dumps({'paires_apres_filtre':tested,'contacts':collisions,
           'interfaces_exclues':[[names[i],names[j]] for i,j in sorted(ignores)]},indent=2),encoding='utf8')


def modele():
    return mj.MjModel.from_xml_path(str(REFERENCE/'scene.xml'))


def rapport():
    xml = ET.parse(REFERENCE/'robot.xml')
    stl = ROOT/'impression-mm/biellettes-pollen/compartiment-28mm/bras-commun-S1-S6-40mm.stl'
    for n in range(1, 7):
        mesh = xml.find(f".//geom[@name='S{n}_adaptateur']").attrib['mesh']
        fichier = xml.find(f"./asset/mesh[@name='{mesh}']").attrib['file']
        if (REFERENCE/fichier).read_bytes() != stl.read_bytes():
            raise ValueError(f'Le bras S{n} diffère du STL imprimable')
    commandes = json.loads((OUT/'commandes.json').read_text(encoding='utf8'))
    contacts = json.loads((OUT/'contacts.json').read_text(encoding='utf8'))
    poses = np.load(OUT/'poses-ateliers.npy')
    mouvements = {}
    with np.load(OUT/'jeux-s3.npz') as mesures:
        for code, profil in commandes.items():
            indices = np.array(list(map(int, profil['poses'])))
            trace = np.load(OUT/(profil['direction']+'.npz'))['poses'][:105:2]
            apex = trace[round((len(trace)-1)*profil['amplitude'])]
            pic = np.linalg.norm(poses[indices]-apex, axis=1).argmin()
            mouvements[code] = {
                'nom': profil['label'], 'direction': profil['direction'],
                'amplitude': profil['amplitude'], 'poses_distinctes': len(indices),
                'S3': {cle: {
                    'min_mm': round(float(val[indices].min()), 4),
                    'premiere_occurrence_s': profil['poses'][str(indices[val[indices].argmin()])],
                    'au_pic_mm': round(float(val[indices[pic]]), 4),
                } for cle, val in mesures.items()},
            }
    for contact in contacts['contacts']:
        contact['commandes_avec_la_pose_temoin'] = [
            code for code, p in commandes.items() if str(contact['pose']) in p['poses']
        ]
    document = {
        'montage': 'Six biellettes Pollen 85 mm, six bras MG90S de 40 mm identiques. S3 avec vis fraisée M3 × 18 et entretoise Ø5 × 2,5 mm.',
        'stl_commun_sha256': hashlib.sha256(stl.read_bytes()).hexdigest(),
        'poses_distinctes': len(poses), 'mouvements': mouvements,
        'portee': 'Distances entre maillages nominaux aux poses échantillonnées. Les contacts entre corps soudés et les interfaces fonctionnelles listées sont exclus. Les longueurs libres des cordons et les tolérances physiques ne sont pas simulées.',
        'contacts_entre_solides': contacts,
    }
    cible = Path(__file__).with_name('mesures-emotions-pollen.json')
    cible.write_text(json.dumps(document, indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    cles = ('S3_adaptateur', 'S3_vis_m3x14_5', 'S3_bague')
    def mm(mesure):
        return f'{mesure:.2f}'.replace('.', ',')
    lignes = [
        '# Jeux mécaniques pendant les émotions de Reachy',
        '', document['montage'], '',
        f"Échantillonnage de {len(poses)} poses distinctes sur les 20 émotions de l’Atelier et le geste « oui ». "
        'Chaque commande utilise sa durée, son nombre de cycles et son amplitude programmés. '
        'L’essai couvre les crans de lecture, les pics et les transitions au neutre.',
        '', '## Œil inférieur de la biellette nº 3', '',
        '| Mouvement | Bras · min / pic (mm) | Vis · min / pic (mm) | Entretoise · min / pic (mm) |',
        '|---|---:|---:|---:|',
    ]
    for mouvement in mouvements.values():
        valeurs = [mouvement['S3'][k] for k in cles]
        valeurs = [mm(v['min_mm'])+' / '+mm(v['au_pic_mm']) for v in valeurs]
        lignes.append('| '+' | '.join([mouvement['nom'], *valeurs])+' |')
    lignes += ['', 'Le pic correspond à l’excursion maximale de la commande. '
               'Les jeux minimaux incluent le départ et le retour au neutre.',
               '', '## Contacts sur les autres pièces', '']
    if contacts['contacts']:
        if any('mg90s_antenna_' in nom for contact in contacts['contacts'] for nom in contact['pieces']):
            lignes += ['Les deux intersections ci-dessous correspondent aux anciens palonniers Pollen de la simulation. La [correction MG90S et les mesures sur toute la course](../../../impression-mm/communes/montage-moyeux-MG90S.md) concernent la tête diffusée depuis la bêta 33.', '']
        lignes += ['Chaque ligne donne une pose témoin. Une intersection déjà présente au neutre est indiquée séparément.',
                   '', '| Pièces | Commande(s) à la pose témoin | Intersection (mm³) | Au neutre (mm³) |',
                   '|---|---|---:|---:|']
        for contact in contacts['contacts']:
            noms = ' / '.join(contact['pieces'])
            commandes_temoin = ', '.join(mouvements[k]['nom'] for k in contact['commandes_avec_la_pose_temoin'])
            lignes.append(f"| {noms} | {commandes_temoin} | {contact['volume_mm3']} | {contact['volume_neutre_mm3']} |")
    else:
        lignes.append('Aucun contact détecté entre les solides contrôlés au seuil de 0,001 mm.')
    lignes += ['', document['portee'], '', '[Mesures détaillées et interfaces exclues](mesures-emotions-pollen.json)']
    cible.with_suffix('.md').write_text('\n'.join(lignes)+'\n', encoding='utf8')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['preparer','poses','s3','contacts','rapport'])
    a=cli.parse_args().action
    if a=='preparer':
        preparer()
    elif a=='poses':
        poses_atelier(modele())
    elif a=='rapport':
        rapport()
    else:
        m=modele()
        r,t,e=reperes(m,np.load(OUT/'poses-ateliers.npy'))
        print('Résidu maximal de fermeture',e,'mm',flush=True)
        (s3 if a=='s3' else contacts)(m,r,t)
