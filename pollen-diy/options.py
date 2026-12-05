"""Produire les pièces et gabarits pour un jeu d'options indépendant."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

import manifold3d as md
import mujoco as mj
import numpy as np

from cao import M, boite, cyl, exporter
from capteurs import pieces
from construire import ICI, quaternion, texte
from toit import PANNEAUX, generer, reprises
from verifier import geometrie, monde, solide

OPTIONS = {"ld2450","dht22","ltr303","gy521","nfc"}
ORIGINE = np.array([0.,0.,172.1316])


def produire(options, suffixe):
    m=mj.MjModel.from_xml_path(str(ICI/'scene-reference.xml'))
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    xml=ET.parse(ICI/'reachy_pollen_reference.xml')
    assets=xml.find('asset')
    head=d.site('head')
    H=head.xmat.reshape(3,3)
    P=head.xpos.copy()

    def materiau(n, dans_tete=True):
        g=next(i for i in range(m.ngeom) if m.geom_type[i]==mj.mjtGeom.mjGEOM_MESH
               and m.mesh(m.geom_dataid[i]).name==n)
        v,f=geometrie(m,g)
        points=monde(d,g,v)
        if dans_tete: points=(points-1000*P)@H+ORIGINE
        return solide(points,f)

    def geometry_xml(n, obj, parent='xl_330', couleur=None, remplace=False):
        repere=parent=='xl_330'
        nom=n+'-'+suffixe
        dir=ICI/'pieces'/suffixe
        fichier=dir/(n+'.stl')
        exporter(fichier,obj)
        p=xml.find(f".//worldbody//body[@name='{parent}']")
        a=assets.find(f"mesh[@name='{n}']") if remplace else ET.SubElement(assets,'mesh',name=nom)
        a.set('file',fichier.relative_to(ICI).as_posix());a.set('scale','.001 .001 .001')
        g=p.find(f"geom[@mesh='{n}']") if remplace else ET.SubElement(p,'geom',name=n,mesh=nom,type='mesh',group='1',mass='0',contype='0',conaffinity='0',rgba=couleur or '.18 .54 .50 1')
        b=d.body(parent);inv=b.xmat.reshape(3,3).T
        r=H if repere else np.eye(3)
        t=P-H@ORIGINE/1000 if repere else np.zeros(3)
        g.set('pos',texte(inv@(t-b.xpos)));g.set('quat',quaternion(inv@r))
    def tete(n,obj,**kwargs):
        geometry_xml(n,obj.translate(ORIGINE),**kwargs)

    originaux={n:materiau(n) for n in PANNEAUX}
    parois,conduits=generer(originaux)
    with np.load(ICI.parent/'toit-flex/gabarits-nappe.npz') as data:
        rail=M(md.Mesh(data['guide_xyz'],data['guide_tri']))
    reprises(parois,rail)
    # Dégagement des composants réels dans les nervures intérieures de la coque native.
    for nom in ('flex_xiao','flex_circular4'):
        carte=materiau(nom)
        parois[PANNEAUX[0]]-=carte.minkowski_sum(M.sphere(.4,12))

    if 'nfc' in options:
        # Deux vis M2 x 8 depuis le dessous. L'antenne 28 x 30 est collée sur
        # la tablette ajourée, connecteur et sortie de coaxial vers +X.
        antenne=boite([-16,-20,91.4],[12,10,93.4])
        cadre=boite([-17.2,-21.2,90.2],[13.2,11.2,91.4])-boite([-13,-17,89],[9,7,93])
        for y in (-25.,15.):
            bord=cyl(-4,y,3.3,88.4,91.4)
            cadre+=M.batch_hull([bord,cyl(-4,-5.+np.sign(y+5)*14.5,2.,90.2,91.4)])
            cadre-=cyl(-4,y,1.15,87,93)
            # S'arrêter dans la peau, son altitude varie avec Y.
            x=-4;hit=originaux[PANNEAUX[2]].ray_cast([x,y,280],[x,y,250])[0]
            limite=hit.position[2]-1.1
            base_z=ORIGINE[2]+91.4
            boss=cyl(x,y,3.1,base_z,limite)-cyl(x,y,.83,base_z-.1,min(base_z+5.4,limite-.25))
            parois[PANNEAUX[2]]+=boss
        tete('antenne_nfc',antenne)
        tete('cassette_nfc',cadre-parois[PANNEAUX[2]].translate(-ORIGINE),couleur='.78 .65 .38 1')
        # Gabarit câblé du PCB séparé, dans la tête pour garder le coaxial immobile.
        module=boite([3.5,-52.5,28],[27.5,-10.5,38])
        tete('lecteur_pn532',module)
        # Berceau fixé sous la façade, ouvert côté connecteur Grove.
        pieds=boite([4,-52.5,26.4],[27.5,-10.5,28])
        for yy in (-49.,-15.):
            pieds+=boite([26.5,yy-2,26.4],[29.,yy+2,29.3])
            brut=boite([26.5,yy-2,26.4],[50.,yy+2,28])
            peau=originaux[PANNEAUX[1]].translate(-ORIGINE)
            appui=max((brut-peau).decompose(),key=lambda z:(z^pieds).volume())
            pieds+=appui+(brut^peau)
        parois[PANNEAUX[1]]+=(pieds-boite([3.25,-52.75,28],[27.75,-10.25,38.25])).translate(ORIGINE)
        chemin=[(11,-18,92.4),(12.5,-25.5,90),(17,-31,90),(17,-33,90),(15.5,-49.5,67.5),(15.5,-49.5,41),(15.5,-47,38)]
        from cao import tube, union
        coax=union([tube(a,b,1.) for a,b in zip(chemin,chemin[1:])]+[M.sphere(1.,16).translate(a) for a in chemin[1:-1]])
        tete('coaxial_nfc',coax,couleur='.14 .16 .17 1')
    if 'gy521' in options:
        # Montage rigide sur le dos de la tête, axes PCB identifiables. Gabarit
        # du module et de son connecteur ; un logement à glissières évite de
        # supposer l'entraxe des trous des différents circuits GY-521.
        imu=boite([-34,-30,29],[-12,-13,34])
        tete('gy521',imu)
        tete('prise_gy521',boite([-15,-31,30],[-6,-12,35]))
        semelle=boite([-35,-31.2,27.2],[-12,-11.8,29])
        for y in (-31.2,-13):
            semelle+=boite([-35,y,27.2],[-14,y+1.2,31.0])
        anchor=boite([-35,-31,27.2],[-32,-12,29])
        brut=boite([-57,-31,27.2],[-32,-12,29])
        peau=originaux[PANNEAUX[0]].translate(-ORIGINE)
        dedans=max((brut-peau).decompose(),key=lambda s:(s^anchor).volume())
        parois[PANNEAUX[0]]+=((semelle+dedans+(peau^brut))-boite([-15.2,-31.2,29.8],[-5.8,-11.8,35.2])).translate(ORIGINE)
    for n in PANNEAUX: geometry_xml(n,parois[n],remplace=True)
    optcorps=options & {'ld2450','ltr303','dht22'}
    if optcorps:
        original=materiau('body_top_3dprint',False)
        _,_,active,_,reserves,_,_=pieces(original,optcorps)
        geometry_xml('body_top_3dprint',active,'body_down_3dprint',remplace=True)
        for option,noms in {'ld2450':['LD2450','prise radar'],'ltr303':['LTR-303','prise LTR'],'dht22':['DHT22','couvercle DHT']}.items():
            if option in options:
                for n in noms:geometry_xml(n.replace(' ','_'),reserves[n],'body_down_3dprint')
    ET.indent(xml)
    modele='reachy_pollen_'+suffixe+'.xml';xml.write(ICI/modele,encoding='utf-8',xml_declaration=True)
    scene=ET.parse(ICI/'scene-reference.xml');scene.find('include').set('file',modele)
    path=ICI/('scene.xml' if suffixe=='diy' else 'scene-'+suffixe+'.xml')
    scene.write(path,encoding='utf-8',xml_declaration=True)
    mj.MjModel.from_xml_path(str(path))
    print(path, 'conduits acoustiques (mm)',[round(np.linalg.norm(e-c)+np.linalg.norm(c-p),3) for p,c,e,v in conduits])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capteurs',nargs='*')
    args=parser.parse_args()
    inconnus=set(args.capteurs)-OPTIONS
    if inconnus: parser.error('Options inconnues : '+', '.join(sorted(inconnus)))
    opts=set(args.capteurs)
    produire(opts,'diy' if not opts else ('options' if opts==OPTIONS else '-'.join(sorted(opts))))
