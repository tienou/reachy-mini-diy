"""Vérifier les jeux du montage complet sur les poses de son propre cycle."""
import json
import sys

import numpy as np

from bras_communs import SOURCE, bas, charger, corps, rotations
from controle import coins, balayage


def certifier(piece, obstacle, r, t, seuil):
    """Un intervalle passe si toute la boîte mobile reste à distance du seuil."""
    limites=np.array(obstacle.bounding_box())
    box=coins(piece.bounding_box()) @ r.transpose(0,2,1) + t[:,None,:]
    ecart=np.maximum(limites[:3]-box.max(1),box.min(1)-limites[3:])
    borne=np.linalg.norm(np.maximum(ecart,0),axis=1)
    if borne.min()>=seuil:
        return None
    pile=[(0,len(r)-1)]
    while pile:
        a,b=pile.pop()
        if borne[a:b+1].min()>=seuil:
            continue
        i=(a+b)//2
        deplacement=np.linalg.norm(box[a:b+1]-box[i],axis=2).max()
        mobile=piece.transform(np.c_[r[i],t[i]])
        jeu=mobile.min_gap(obstacle,min(seuil+deplacement+.05,10))
        if jeu<seuil:
            return dict(pose=i,jeu_observe_mm=round(jeu,4),
                        intersection_mm3=round(abs((mobile^obstacle).volume()),5) if jeu==0 else 0)
        if jeu-deplacement>=seuil:
            continue
        if a<i: pile.append((a,i-1))
        if i<b: pile.append((i+1,b))
    return None


def mesurer(dest,numeros):
    c=charger(dest)
    resultat={}
    for n in numeros:
        b=c.m.body(corps(n)).id
        groupes=[g for g in c.geoms if c.m.geom_bodyid[g]==b and c.names[g].startswith(f'S{n}_')]
        pieces={c.names[g].split('_',1)[1]:c.shapes[g].transform(np.c_[rotations(c.m.geom_quat[g]),1000*c.m.geom_pos[g]]) for g in groupes}
        ensemble=bas.union(pieces.values())
        sans_douille=bas.union(o for k,o in pieces.items() if k!='palonnier_fourni')
        gref=c.m.geom(f'S{n}_adaptateur').id
        for ph,(rs,ts) in c.phases.items():
            rot=rs[:,gref]@rotations(c.m.geom_quat[gref]).T
            pos=ts[:,gref]-rot@(1000*c.m.geom_pos[gref])
            anomalies={}
            s2={}
            for h in c.geoms:
                if c.m.geom_bodyid[h]==b:continue
                nom=c.names[h]
                propre_tige=nom==('stewart_link_rod'+('' if n==1 else f'_{n}')+'/stewart_link_rod')
                propre_servo=nom==f'mg90s_stewart_{n}'
                seuil=.05 if propre_tige or propre_servo else 3.
                if propre_tige and 'bague' in pieces:
                    seuil=3.
                piece=pieces['adaptateur'] if propre_tige else sans_douille if propre_servo else ensemble
                inv=rs[:,h].transpose(0,2,1)
                r,t=inv@rot,(inv@(pos-ts[:,h])[:,:,None])[:,:,0]
                obs=c.shapes[h]
                e=certifier(piece,obs,r,t,seuil)
                if e: anomalies[nom]=e
                if n==1 and nom.startswith('S2_'):
                    val=balayage(piece,obs,r,t,np.array(obs.bounding_box()),5.)
                    if val and val['pose'] is not None:s2[nom]=val
            resultat[f'S{n}-{ph}']=dict(anomalies=anomalies,branche_S2=s2)
            print(n,ph,anomalies,'S2',min((v['min_borne_mm'] for v in s2.values()),default=None),flush=True)
        (dest/f'jeux-S{n}.json').write_text(json.dumps({k:v for k,v in resultat.items() if k.startswith(f'S{n}-')},indent=2),'utf8')


def tiges(dest):
    """Contrôler aussi les déplacements résultants des tiges face aux équipements."""
    from seuil_compartiment import fil, lire
    c=charger(dest)
    controles={}
    rods=[next(g for g in c.geoms if c.names[g]==
               ('stewart_link_rod'+('' if n==1 else f'_{n}')+'/stewart_link_rod'))
          for n in range(1,7)]
    for nom in ('pi-axial','henge','henge_connectique','makermind','servo2040_cablee','couvercle_etage'):
        controles[nom]=c.measure(bas.fixe(c,nom),rods,5)
        print(nom,[min((v['min_borne_mm'] for v in obs.values()),default=5) for obs in controles[nom].values()],flush=True)
    controles['DHT22']=fil.controler(dest,lire(dest.parent/'fil-propose.json'),True,True,fil.bornes(dest.parent,28))
    for ph,(rs,ts) in c.phases.items():
        proches={}
        for i,g in enumerate(rods):
            for h in rods[:i]:
                inv=rs[:,h].transpose(0,2,1)
                r,t=inv@rs[:,g],(inv@(ts[:,g]-ts[:,h])[:,:,None])[:,:,0]
                obs=c.shapes[h]
                jeu=certifier(c.shapes[g],obs,r,t,3.)
                if jeu:proches[c.names[g]+' / '+c.names[h]]=jeu
        controles['tiges_'+ph]=proches
    (dest/'tiges.json').write_text(json.dumps(controles,indent=2),'utf8')


if __name__=='__main__':
    dest=SOURCE.parent/sys.argv[1]
    if sys.argv[2:] == ['tiges']:
        tiges(dest)
    else:
        mesurer(dest,[int(i) for i in sys.argv[2:]])
