"""Gabarit de la monture et des deux verres dans le repère des STL (mm)."""
import sys
import numpy as np
from butees_antennes import ICI, md

sys.path.insert(0,str(ICI.parent/'simulation'))
from gestes import HERE, mj


def monture_et_verres():
    modele=mj.MjModel.from_xml_path(str(HERE/'reachy_105.xml'))
    data=mj.MjData(modele)
    mj.mj_forward(modele,data)
    pieces=[]
    for g in range(modele.ngeom):
        nom=modele.geom(g).name or ''
        if not nom.startswith(('eye_window','pollen_lens_cap','pollen_glasses','pollen_m12')):
            continue
        mesh=modele.mesh(modele.geom_dataid[g])
        i=mesh.vertadr.item()
        verts=modele.mesh_vert[i:i+mesh.vertnum.item()]
        monde=1000*(verts@data.geom_xmat[g].reshape(3,3).T+data.geom_xpos[g])
        xyz=monde
        if 'glasses' in nom:
            for y in np.arange(-65,65,4.):
                bande=xyz[(xyz[:,1]>=y-2)&(xyz[:,1]<=y+6)]
                if len(bande)>3:
                    pieces.append(md.Manifold.hull_points(bande))
        else:
            pieces.append(md.Manifold.hull_points(xyz))
    return md.Manifold.batch_boolean(pieces,md.OpType.Add)
