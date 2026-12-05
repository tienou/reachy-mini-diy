"""Mesurer les pivots et le croisement des STL rigides du dépôt Pollen en mm."""
import argparse
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'corps-interieur'))
from butees_antennes import FACETTE, ICI, lire


def mesurer(depot):
    dossier=depot/'src/reachy_mini/descriptions/reachy_mini/mjcf'
    # Le fichier à imprimer est la même triangulation, convertie de m en mm.
    source = dossier / 'assets/antenna_body_3dprint.stl'
    copie = ICI / 'moyeu-antenne-pollen-mm.stl'
    triangles = np.frombuffer(source.read_bytes(), FACETTE, offset=84)
    adaptes = np.frombuffer(copie.read_bytes(), FACETTE, offset=84)
    assert np.array_equal(triangles['sommets'] * 1000, adaptes['sommets'])
    assert np.array_equal(triangles['normale'], adaptes['normale'])
    print('Moyeu :', len(triangles), 'triangles identiques à l’échelle millimétrique')
    modele=mj.MjModel.from_xml_path(str(dossier/'scene.xml'))
    data=mj.MjData(modele)
    mj.mj_forward(modele,data)
    tete=data.site('head')
    axes=tete.xmat.reshape(3,3).copy()
    origine=tete.xpos.copy()
    tige=lire(dossier/'assets/antenna.stl').scale([1000]*3)
    bounds=tige.bounding_box()
    print('Longueur de la tige (mm)',round(bounds[4]-bounds[1],3))
    geoms=[]
    for cote in ('right','left'):
        joint=modele.joint(cote+'_antenna')
        pivot=1000*axes.T@(data.xanchor[joint.id]-origine)
        print(cote,'pivot XYZ (mm)',pivot.round(3),'axe',np.round(axes.T@data.xaxis[joint.id],4))
        geoms.append(next(g for g in range(modele.ngeom)
                          if modele.geom_bodyid[g]==joint.bodyid.item()
                          and modele.geom_type[g]==mj.mjtGeom.mjGEOM_MESH
                          and modele.mesh(modele.geom_dataid[g]).name=='antenna'))

    for droite,gauche in [(-30.,30.),(-31.,35.)]:
        data.joint('right_antenna').qpos[0]=np.radians(droite)
        data.joint('left_antenna').qpos[0]=np.radians(gauche)
        mj.mj_forward(modele,data)
        solides=[];segments=[]
        for g in geoms:
            j=modele.geom_dataid[g]
            correction=np.empty(9)
            mj.mju_quat2Mat(correction,modele.mesh_quat[j])
            rotation=data.geom_xmat[g].reshape(3,3)@correction.reshape(3,3).T
            centre=1000*axes.T@(data.geom_xpos[g]-rotation@modele.mesh_pos[j]-origine)
            rotation=axes.T@rotation
            solides.append(tige.transform(np.c_[rotation,centre]))
            segments.append([centre+rotation@[0,y,0] for y in (bounds[4],bounds[1])])
        (a,b),(c,d)=segments
        v,w=b-a,d-c
        u,t=np.linalg.solve(np.stack([v[1:],-w[1:]],axis=1),(c-a)[1:])
        assert 0<u<1 and 0<t<1
        print(droite,gauche,'degrés, profondeur des axes au X (mm)',
              round(abs((a+u*v-c-t*w)[0]),3),'jeu des STL (mm)',
              round(solides[0].min_gap(solides[1],20),3),'volume commun (mm³)',
              round((solides[0]^solides[1]).volume(),3))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('depot',type=Path)
    mesurer(parser.parse_args().depot)
