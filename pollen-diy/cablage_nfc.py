"""Câblage de l'option NFC, dans le repère du site MuJoCo head, en millimètres."""
import xml.etree.ElementTree as ET

import numpy as np
from scipy.interpolate import CubicSpline

from cao import M, boite, cyl, exporter
from construire import ICI
from passage_cou import REPRISE_TETE
from verifier import geometrie, mj, monde, solide

# Connecteur U.FL tourné vers le bas. Le coaxial contourne le côté caméra.
COAX=np.array([(9,-17,88.8),(10,-21,89.4),(12.5,-25.5,90),(17,-32,90),(17,-40,81),
               (15.5,-51,65),(15.5,-57,46),(15.5,-56,39),(15.5,-52.5,35.8),(15.5,-47,34.2)])
# Le lecteur rejoint le toron au quatrième point de sa partie fixe, dans le
# sens descendant. La tangente locale vient de la spline des points du cou.
INDEX_JONCTION=3
DIRECTION_JONCTION=-CubicSpline(range(len(REPRISE_TETE)),REPRISE_TETE,bc_type='natural')(INDEX_JONCTION,1)
DIRECTION_JONCTION/=np.linalg.norm(DIRECTION_JONCTION)
GROVE=np.array([(15.5,-10.5,34.5),(15.5,-7.3,34.5),(11.9,0,37.75),
                (-2.85,-.05,41.),REPRISE_TETE[INDEX_JONCTION]])
RAYONS={'coaxial_nfc':1.,'liaison_grove_nfc':2.}
CHEMINS={'coaxial_nfc':COAX,'liaison_grove_nfc':GROVE}
DOSSIER=ICI/'pieces'/'platine-options'

# Seules ces courtes zones de branchement sont exemptes de jeu vis-à-vis du
# composant auquel elles aboutissent. Les coques et la nappe sont toujours
# contrôlées sur la longueur complète du câble, fiches comprises.
PRISE_ANTENNE=boite([4,-25.5,86],[15,-12.,92.5])
PRISE_COAX_LECTEUR=boite([10.8,-59,30],[20.1,-43,41])
PRISE_GROVE_LECTEUR=boite([9,-13,29],[22,-6.8,39])


def courbe(points,direction_fin=None):
    """Spline paramétrée par longueur de corde ; rayon donné à la fibre neutre."""
    t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    limites=((1,[0.,1.,0.]),(1,direction_fin)) if direction_fin is not None else 'natural'
    spline=CubicSpline(t,points,bc_type=limites,axis=0)
    ts=np.linspace(0,t[-1],1+int(np.ceil(t[-1]/.45)))
    c,u,v=spline(ts),spline(ts,1),spline(ts,2)
    courbure=np.linalg.norm(np.cross(u,v),axis=1)/np.linalg.norm(u,axis=1)**3
    return c,u,np.sum(np.linalg.norm(np.diff(c,axis=0),axis=1)),1./max(courbure)


def gaine(points,rayon,direction_fin=None):
    centres,tangentes,_,_=courbe(points,direction_fin)
    tangentes=tangentes/np.linalg.norm(tangentes,axis=1)[:,None]
    normales=np.empty_like(tangentes)
    precedente=np.eye(3)[np.argmin(np.abs(tangentes[0]))]
    for i,axe in enumerate(tangentes):
        normale=precedente-(precedente@axe)*axe
        normales[i]=precedente=normale/np.linalg.norm(normale)
    binormales=np.cross(tangentes,normales)
    # Polygone circonscrit au câble pour inclure la pleine section aux facettes.
    segments=32
    angles=np.arange(segments)*2*np.pi/segments
    radial=normales[:,None]*np.cos(angles)[None,:,None]+binormales[:,None]*np.sin(angles)[None,:,None]
    sommets=(centres[:,None]+radial*rayon/np.cos(np.pi/segments)).reshape(-1,3)
    ids=np.arange(len(sommets)).reshape(len(centres),-1)
    suivants=np.roll(ids,-1,axis=1)
    cotes=[np.stack([ids[:-1],suivants[:-1],ids[1:]],axis=-1).reshape(-1,3),
           np.stack([suivants[:-1],suivants[1:],ids[1:]],axis=-1).reshape(-1,3)]
    def chapeau(r):
        return np.c_[np.full(segments-2,r[0]),r[1:-1],r[2:]]
    return solide(sommets,np.vstack([*cotes,chapeau(ids[0])[:,::-1],chapeau(ids[-1])]))


def obstacles_tete(m,d):
    head=d.site('head')
    elements={}
    for i in np.flatnonzero(m.geom_bodyid==m.body('xl_330').id):
        if m.geom_group[i]==3:
            continue
        nom=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
        v,f=geometrie(m,i)
        s=solide((monde(d,i,v)-1000*head.xpos)@head.xmat.reshape(3,3),f)
        elements[nom]=elements[nom]+s if nom in elements else s
    return elements


def composants(elements):
    # La tablette descend de 1,2 mm. Les deux portées de vis gardent leur
    # position sur les bossages du toit. L'encoche ouvre la sortie de câble.
    cadre=boite([-15.7,-21,89],[13,11,90.2])-boite([-13.8,-18,88],[10,8,92])
    cadre-=boite([3.8,-25,87],[16,-11,92])
    for y,attache in ((-25,-19.8),(15,9.8)):
        patte=M.batch_hull([cyl(-4,y,3.3,88.4,91.4),cyl(-4,attache,2.,89,90.2)])
        cadre+=patte-cyl(-4,y,1.15,87,94)
    cadre-=elements['head_mic_3dprint']
    # Le PCB de 28 x 30 est collé. Les prises incluent des enveloppes
    # provisoires de fiche et soudure, à relever sur l'exemplaire reçu.
    antenne=elements['antenne_nfc'].translate([0,0,-1.2])
    coax=gaine(COAX,1.)+boite([7.4,-18.6,88.2],[10.6,-15.4,90.205])
    coax+=boite([13.8,-48.7,31.5],[17.2,-45.3,34.35])
    grove=gaine(GROVE,2.,DIRECTION_JONCTION)+boite([11.3,-10.65,32.1],[19.7,-4.4,36.9])
    return {'cassette_nfc':cadre,'antenne_nfc':antenne,'coaxial_nfc':coax,'liaison_grove_nfc':grove}


def installer(xml,modele,d):
    """Insérer dans le modèle dérivé de la scène options avant son export."""
    assets=xml.find('asset')
    corps=xml.find(".//body[@name='xl_330']")
    site=corps.find("site[@name='head']")
    for nom,s in composants(obstacles_tete(modele,d)).items():
        if len(s.decompose())!=1:
            raise ValueError(f'Plusieurs solides dans {nom}')
        mesh=nom+'-platine-options'
        chemin=DOSSIER/(nom+'.stl')
        exporter(chemin,s)
        ET.SubElement(assets,'mesh',name=mesh,file=chemin.relative_to(ICI).as_posix(),scale='.001 .001 .001')
        g=corps.find(f"geom[@name='{nom}']")
        if g is None:
            g=ET.SubElement(corps,'geom',name=nom,type='mesh',group='1',mass='0',
                            contype='0',conaffinity='0',rgba='.35 .22 .17 1')
        g.set('mesh',mesh)
        g.set('pos',site.get('pos'))
        g.set('quat',site.get('quat'))


def mesurer(m):
    """Mesurer les STL rechargés sur toute leur longueur, avec les gabarits de prises."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    elem=obstacles_tete(m,d)
    cables={n:elem.pop(n) for n in CHEMINS}
    # Les jeux au-delà de 25 mm sont rapportés comme des bornes inférieures.
    limite=25.
    rapport={'seuil_recherche_mm':limite}
    for nom,c in cables.items():
        jeux={}
        for obstacle,s in elem.items():
            portion=c
            if obstacle=='lecteur_pn532':
                portion=c-(PRISE_COAX_LECTEUR if nom=='coaxial_nfc' else PRISE_GROVE_LECTEUR)
            elif obstacle=='antenne_nfc' and nom=='coaxial_nfc':
                portion=c-PRISE_ANTENNE
            jeux[obstacle]=round(portion.min_gap(s,limite),3)
        _,_,longueur,rayon=courbe(CHEMINS[nom],DIRECTION_JONCTION if nom=='liaison_grove_nfc' else None)
        rapport[nom]=dict(diametre_mm=2*RAYONS[nom],longueur_axe_mm=round(longueur,2),
                          rayon_courbure_mini_mm=round(rayon,2),jeux_mm=jeux)
    _,tangentes,_,_=courbe(GROVE,DIRECTION_JONCTION)
    rapport['jonction_site_head_mm']=GROVE[-1].tolist()
    rapport['angle_jonction_branche_fixe_deg']=angle_jonction(tangentes[-1])
    rapport['entre_cables_mm']=round(cables['coaxial_nfc'].min_gap(cables['liaison_grove_nfc'],limite),3)
    # Une rotation autour de l'axe préserve la projection axiale. La distance
    # entre ces intervalles borne le jeu pour TOUT angle des antennes.
    head=d.site('head')
    bornes={}
    for nom in ('right_antenna','left_antenna'):
        j=m.joint(nom).id
        axe=d.xaxis[j]@head.xmat.reshape(3,3)
        points=[]
        for i in np.flatnonzero(m.geom_bodyid==m.jnt_bodyid[j]):
            v,_=geometrie(m,i)
            points.extend(((monde(d,i,v)-1000*head.xpos)@head.xmat.reshape(3,3))@axe)
        a,b=min(points),max(points)
        for n,cable in cables.items():
            xyz=cable.to_mesh().vert_properties[:,:3]@axe
            bornes[n+'/'+nom]=round(max(0.,a-max(xyz),min(xyz)-b),3)
    rapport['bornes_jeux_antennes_mobile_mm']=bornes
    # Les portées du support sont en contact intentionnel avec le toit. Donner
    # le jeu propre du PCB évite de le confondre avec celui des conducteurs.
    rapport['plaque_antenne_vers_toit_mm']=round(elem['antenne_nfc'].min_gap(elem['head_mic_3dprint'],limite),3)
    rapport['cassette_vers_flex_mm']=round(elem['cassette_nfc'].min_gap(elem['flex_circular4'],limite),3)
    return rapport


def angle_jonction(direction_descendante_tete):
    """Écart en degrés avec la direction réelle descendante du faisceau au raccord."""
    direction=np.asarray(direction_descendante_tete)
    cosinus=(direction@DIRECTION_JONCTION)/np.linalg.norm(direction)
    return float(np.degrees(np.arccos(np.clip(cosinus,-1.,1.))))
