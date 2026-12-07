"""Vérifie si faire tourner l'écrou sur son filet peut libérer la coque."""
import json
import numpy as np
from adapter import BASE, SORTIE, ICI, RAYON, pieces, cyl
from verifier import mj, geometrie, solide

m = mj.MjModel.from_xml_path(str(SORTIE/"scene.xml"))
d = mj.MjData(m)
b = m.body("dc15_a01_horn_dummy_3").id
g = next(i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and
         m.mesh(m.geom_dataid[i]).name=="body_top_3dprint")
coque = solide(*geometrie(m, g))
# Volume contenu dans l'écrou hexagonal pour TOUTES les orientations sur le filet.
noyau = cyl(RAYON, 0, 2.75, -5.5, -1.5) - cyl(RAYON, 0, 1.5, -6, -1)
ecrou = pieces()["ecrou_frein_m3"]
bilan = {}
for phase, poses in np.load(BASE/"cycle.npz").items():
    resultat = None
    for i in sorted(set(range(0,len(poses),12)) | {len(poses)-1}):
        d.qpos[:] = poses[i]
        mj.mj_kinematics(m, d)
        inv = d.xmat[b].reshape(3,3).T
        obstacle = coque.transform(np.c_[inv@d.geom_xmat[g].reshape(3,3), 1000*inv@(d.geom_xpos[g]-d.xpos[b])])
        volume = (noyau ^ obstacle).volume()
        if resultat is None or volume > resultat["intersection_noyau_mm3"]:
            resultat = dict(pose=i, intersection_noyau_mm3=volume, intersection_ecrou_mm3=(ecrou ^ obstacle).volume())
    bilan[phase] = resultat
(ICI/"temoin-ecrou.json").write_text(json.dumps(bilan,indent=2)+"\n",encoding="utf-8")
print(bilan)
