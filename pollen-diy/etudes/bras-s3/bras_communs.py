"""Tester un bras MG90S de 40 mm à raccord de 3,2 mm aux six emplacements Pollen."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import numpy as np

from bras_s1_pollen import DEST as SOURCE, bras_effile
from adapter import cyl
from profil_s1 import charger, rotations
from simplifier_s1 import bas, inertie, geometrie
from poche_dht import lire_stl


ANGLE = 37
PREFIXE = 'bras32-v2-'


def raccord(angle=ANGLE):
    # La face d'appui du palonnier et la portée des vis M2 restent à leur cote.
    # Épaissir côté libre, avec une rampe qui rejoint la lame existante.
    renfort = bas.M.batch_hull([cyl(4, 0, 5.3, 4.65, 5.7),
                                cyl(9, 0, 4.5, 4.65, 5.7),
                                cyl(16, 0, 3.8, 3.7, 4.3)])
    forme = bras_effile(angle)+renfort
    forme -= cyl(0, 0, 2.75, 4.6, 6)
    for x in (-5.5, 5.5):
        tete = bas.M.cylinder(1, 1, 2, 72).translate((x, 0, 3.8))
        acces = cyl(x, 0, 2.1, 4.8, 6)
        forme -= (tete + acces).rotate((0, 0, angle))
    # Chanfrein sur la face tournée vers la tige. Préserver la portée de la bille.
    contour=[(26,3.65),(36.8,-.25),(39,-.25),(39,7),(26,7)]
    fraise=bas.M.hull_points(np.array([[x,y,z] for x,z in contour for y in (-7,7)]))
    portee=cyl(40,0,2.5,-4,8)
    forme-=fraise-portee
    return forme


def corps(n):
    return 'dc15_a01_horn_dummy' + (f'_{n}' if n>1 else '')


def assembler(dest, numeros, origine=SOURCE, *, hauteur_bague=0., avance=0., longueur_vis=14.,
              bague_s3_seule=False):
    dest.mkdir(parents=True, exist_ok=True)
    xml = ET.parse(origine/'robot.xml')
    for a in xml.findall('./asset/*[@file]'):
        a.set('file',Path(os.path.relpath(origine/a.get('file'),dest)).as_posix())
    etalon = xml.find(f".//body[@name='{corps(1)}']")
    modele = [copy.deepcopy(g) for g in etalon.findall('geom') if g.get('name','').startswith('S1_')]
    partie = raccord()
    if hauteur_bague:
        from siege_degage import siege, bague
        partie=siege(partie,hauteur_bague,avance)
        dz=avance-hauteur_bague
        for nom in ('S1_ecrou_m3','S1_vis_m3x14_5'):
            mesh=xml.find(f"./asset/mesh[@name='{nom}']")
            solide=lire_stl(dest/mesh.get('file'))
            if nom=='S1_ecrou_m3':
                solide=solide.translate((0,0,dz))
            else:
                zmin=solide.bounding_box()[2]
                longue=(solide+cyl(40,0,1.5,zmin-(longueur_vis-14),zmin+.1)).translate((0,0,avance))
                if bague_s3_seule:
                    bas.exporter(dest/'vis_bague.stl',longue)
                    ET.SubElement(xml.find('asset'),'mesh',name='vis_bague',file='vis_bague.stl',scale='.001 .001 .001')
                    solide=solide.translate((0,0,dz))
                else:
                    solide=longue
            bas.exporter(dest/(nom+'.stl'),solide)
            mesh.set('file',nom+'.stl')
        bas.exporter(dest/'bague.stl',bague(hauteur_bague,avance))
        ET.SubElement(xml.find('asset'),'mesh',name='bague_m3',file='bague.stl',scale='.001 .001 .001')
    bas.exporter(dest/'bras-commun.stl', partie)
    assert len(lire_stl(dest/'bras-commun.stl').decompose()) == 1
    xml.find("./asset/mesh[@name='S1_adaptateur']").set('file','bras-commun.stl')
    for nom in ('S1_palonnier_fourni','S1_fixations_m2'):
        maillage=xml.find(f"./asset/mesh[@name='{nom}']")
        materiel=lire_stl(dest/maillage.get('file')).rotate((0,0,ANGLE-15))
        bas.exporter(dest/(nom+'.stl'),materiel)
        maillage.set('file',nom+'.stl')
    for n in numeros:
        b = xml.find(f".//body[@name='{corps(n)}']")
        if n>1:
            for g in list(b.findall('geom')):
                if g.get('name','').startswith(f'S{n}_'):
                    b.remove(g)
            for g in modele:
                el=copy.deepcopy(g)
                el.set('name',g.get('name').replace('S1_',f'S{n}_',1))
                b.append(el)
        tige=b.find('body')
        avec_bague=hauteur_bague and (not bague_s3_seule or n==3)
        position_bille=5.4+avance-(hauteur_bague if not avec_bague else 0)
        delta=position_bille/1000-float(tige.get('pos').split()[2])
        for el in (tige,b.find("geom[@mesh='stewart_link_ball']")):
            pos=np.fromstring(el.get('pos'),sep=' ')
            pos[2]+=delta
            el.set('pos',' '.join(map(str,pos)))
        if avec_bague:
            ET.SubElement(b,'geom',name=f'S{n}_bague',mesh='bague_m3',
                          attrib={'class':'visual','density':'7850'})
            if bague_s3_seule:
                b.find(f"geom[@name='S{n}_vis_m3x14_5']").set('mesh','vis_bague')
    scene=dest/'scene.xml'
    shutil.copyfile(origine/'scene.xml',scene)
    xml.write(dest/'robot.xml',encoding='utf-8')
    m=bas.mj.MjModel.from_xml_path(str(scene.resolve()))
    for n in numeros:
        composants=[]
        for g in np.flatnonzero(m.geom_bodyid==m.body(corps(n)).id):
            v,f=geometrie(m,g)
            densite=1240 if m.geom(g).name.endswith('_adaptateur') else 1140 if m.geom(g).name.endswith('_fourni') else 7850
            composants.append((v@rotations(m.geom_quat[g]).T+1000*m.geom_pos[g],f,densite))
        xml.find(f".//body[@name='{corps(n)}']/inertial").attrib.update(inertie(composants))
    xml.write(dest/'robot.xml',encoding='utf-8')
    poses, repos, bilan=[],[],{}
    bas.verifier(poses,True,str(scene.resolve()),bilan,repos,pose_video=True)
    i,j=bilan['debut_descente'],bilan['debut_reveil']
    np.savez(dest/'cycle-essai.npz',descente=poses[i:j],repos=repos,reveil=poses[j:])
    (dest/'cycle.json').write_text(json.dumps(bilan,indent=2),'utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('branches',type=int,nargs='+',choices=range(1,7))
    args=parser.parse_args()
    if 1 not in args.branches:
        parser.error('Inclure S1 dans le montage')
    assembler(SOURCE.parent/(PREFIXE+''.join(map(str,args.branches))),args.branches)
