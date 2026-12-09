"""Comparer la visserie S3 sur le cycle des six bras sans modifier le STL imprimé."""
import json
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from adapter import cyl
from bras_communs import SOURCE, bas, charger, corps, geometrie, inertie, rotations
from jeux_bras_communs import certifier
from poche_dht import lire_stl


REFERENCE = SOURCE.parent / 'siege-S3-retenu'
ESSAI = SOURCE.parent / 'visserie-S3-tete-etroite'


def enregistrer_cycle(tete_rehaussee):
    ESSAI.mkdir(exist_ok=True)
    robot = ET.parse(REFERENCE / 'robot.xml')
    for el in robot.findall('./asset/*[@file]'):
        el.set('file', Path(os.path.relpath(REFERENCE / el.get('file'), ESSAI)).as_posix())
    # Tête cylindrique réduite à appui plat ; diamètre et hauteur d'étude.
    # Les extrémités de la bille Pollen sont planes. Filets représentés par leur enveloppe.
    vis = cyl(40, 0, 1.5, -4.55, 10.85) + cyl(40, 0, 2.0, 10.85, 12.35)
    bague = cyl(40, 0, 2, .1, 2.6) - cyl(40, 0, 1.6, 0, 2.7)
    accessoires = {}
    if tete_rehaussee:
        # Enveloppe cylindrique de tête Ø5,8 × 1,7. Vis de 18 mm sous tête.
        vis = cyl(40,0,1.5,-5.65,12.35) + cyl(40,0,2.9,12.35,14.05)
        bague = (bas.M.cylinder(2.5,2.5,1.9,72).translate([40,0,.1])
                 - cyl(40,0,1.6,0,2.7))
        accessoires['portee_haute'] = cyl(40,0,1.9,10.85,12.35)-cyl(40,0,1.6,10.8,12.4)
        ET.SubElement(robot.find('asset'),'mesh',name='portee_haute',file='',scale='.001 .001 .001')
        ET.SubElement(robot.find(f".//body[@name='{corps(3)}']"),'geom',
                      name='S3_portee_haute',mesh='portee_haute',attrib={'class':'visual','density':'7850'})
    for ident, piece in {'vis_bague':vis,'bague_m3':bague,**accessoires}.items():
        fichier = ident + '.stl'
        bas.exporter(ESSAI / fichier, piece)
        robot.find(f"./asset/mesh[@name='{ident}']").set('file', fichier)
    chemin = ESSAI / 'robot.xml'
    robot.write(chemin, encoding='utf-8')
    shutil.copyfile(REFERENCE / 'scene.xml', ESSAI / 'scene.xml')
    scene = str((ESSAI / 'scene.xml').resolve())
    m = bas.mj.MjModel.from_xml_path(scene)
    composants = []
    for g in np.flatnonzero(m.geom_bodyid == m.body(corps(3)).id):
        v, f = geometrie(m, g)
        densite = {'S3_adaptateur': 1240, 'S3_palonnier_fourni': 1140}.get(m.geom(g).name, 7850)
        composants.append((v @ rotations(m.geom_quat[g]).T + 1000*m.geom_pos[g], f, densite))
    robot.find(f".//body[@name='{corps(3)}']/inertial").attrib.update(inertie(composants))
    robot.write(chemin, encoding='utf-8')
    poses, repos, bilan = [], [], {}
    bas.verifier(poses, True, scene, bilan, repos, pose_video=True)
    i, j = bilan['debut_descente'], bilan['debut_reveil']
    np.savez(ESSAI/'cycle-essai.npz', descente=poses[i:j], repos=repos, reveil=poses[j:])
    (ESSAI/'cycle.json').write_text(json.dumps(bilan, indent=2), encoding='utf8')


def comparer(tete_rehaussee):
    cycle = charger(ESSAI)
    m = cycle.m
    g = m.geom('S3_adaptateur').id
    h = next(i for i in cycle.geoms if cycle.names[i] == 'stewart_link_rod_3/stewart_link_rod')
    # Les géométries d'essai sont en repère du bras, mm. L'œil est mobile.
    formes = {nom: lire_stl(dossier / fichier) for nom, dossier, fichier in [
        ('bras', REFERENCE, 'bras-commun.stl'), ('vis_18', REFERENCE, 'vis_bague.stl'),
        ('bague_5', REFERENCE, 'bague.stl'), ('vis_tete_4', ESSAI, 'vis_bague.stl'),
        ('bague_4', ESSAI, 'bague_m3.stl')]}
    formes['vis_18_recoupee_1mm'] = formes['vis_18'] - bas.boite([35,-5,-6],[45,5,-4.55])
    # Petits anneaux de contrôle à l'entrée de l'alésage. Leur surface est trop faible
    # pour servir de portée réelle. Ils donnent une borne optimiste de chaque côté.
    formes['anneau_superieur_limite'] = cyl(40,0,1.52,10.85,10.86)-cyl(40,0,1.5,10.8,10.9)
    formes['anneau_inferieur_limite'] = cyl(40,0,1.62,2.59,2.6)-cyl(40,0,1.6,2.58,2.62)
    if tete_rehaussee:
        formes = {'bras':formes['bras'], 'vis_rehaussee':formes['vis_tete_4'],
                  'tete_seule':cyl(40,0,2.9,12.35,14.05),
                  'portee_haute':lire_stl(ESSAI/'portee_haute.stl'),
                  'bague_conique':formes['bague_4']}
    resultats = {}
    for phase, (rs,ts) in cycle.phases.items():
        local = rs[:,h].transpose(0,2,1)
        bras_r = rs[:,g] @ rotations(m.geom_quat[g]).T
        bras_t = ts[:,g] - bras_r @ (1000*m.geom_pos[g])
        r, t = local @ bras_r, (local @ (bras_t-ts[:,h])[:,:,None])[:,:,0]
        resultats[phase] = {}
        for nom, forme in formes.items():
            indices = np.unique(np.linspace(0,len(r)-1,17,dtype=int))
            temoin = min(forme.transform(np.c_[r[i],t[i]]).min_gap(cycle.shapes[h], 8) for i in indices)
            seuil = np.floor(temoin*20)/20
            while seuil > 0 and certifier(forme, cycle.shapes[h], r, t, seuil) is not None:
                seuil = round(seuil-.05,2)
            resultats[phase][nom] = {'borne_mm': round(seuil,3), 'temoin_mm': round(temoin,4)}
        print(phase,resultats[phase],flush=True)
    (ESSAI/'comparaison.json').write_text(json.dumps(resultats,indent=2),encoding='utf8')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tete-rehaussee',action='store_true')
    rehaussee = cli.parse_args().tete_rehaussee
    if rehaussee:
        ESSAI = SOURCE.parent / 'visserie-S3-tete-rehaussee'
    enregistrer_cycle(rehaussee)
    comparer(rehaussee)
