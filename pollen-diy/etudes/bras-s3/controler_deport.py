"""Vérifier la biellette déplacée, sa bille et la fermeture de la chaîne cinématique."""
import argparse
import json
from pathlib import Path

import numpy as np

from controler_six import balayage, geometrie, mj, solide


def controler(dossier, phase, numero):
    modele = mj.MjModel.from_xml_path(str(dossier/"scene.xml"))
    d = mj.MjData(modele)
    actifs = [g for g in range(1, modele.ngeom) if modele.geom_group[g] != 3]
    indice = "" if numero == 1 else f"_{numero}"
    rod = modele.body("stewart_link_rod"+indice).id
    horn = modele.body("dc15_a01_horn_dummy"+indice).id
    def nom(g):
        return modele.geom(g).name or modele.body(modele.geom_bodyid[g]).name+"/"+modele.mesh(modele.geom_dataid[g]).name
    mobiles = [g for g in actifs if modele.geom_bodyid[g] in (rod, horn) and not modele.geom(g).name
               and modele.mesh(modele.geom_dataid[g]).name in ("stewart_link_ball", "stewart_link_rod")]
    assert len(mobiles) == 2
    rs, ts, fermeture = [], [], []
    with np.load(dossier/"poses.npz") as archive:
        for q in archive[phase]:
            d.qpos[:] = q
            mj.mj_kinematics(modele, d)
            rs.append(d.geom_xmat.reshape(-1, 3, 3).copy())
            ts.append(1000*d.geom_xpos)
            fermeture.append([1000*np.linalg.norm(d.site(f"closing_{j}_1").xpos-d.site(f"closing_{j}_2").xpos)
                              for j in range(1, 6)])
    rs, ts = np.array(rs), np.array(ts)
    resultats = {}
    for g in mobiles:
        v, f = geometrie(modele, g)
        piece = solide(v, f)
        for o in actifs:
            etiquette = nom(o)
            if modele.geom_bodyid[o] in (rod, horn) or "stewart_link_ball" in etiquette:
                continue
            # La portée supérieure appartient à la tête. Les collisions de la
            # biellette avec la plateforme restent hors de ce contrôle des pièces du corps.
            if modele.body(modele.geom_bodyid[o]).name.startswith(("head", "xl", "neck")):
                continue
            seuil = 8. if etiquette == "fil_option_dht22" else 1.5
            inv = rs[:, o].transpose(0, 2, 1)
            rot = inv @ rs[:, g]
            t = (inv @ (ts[:, g]-ts[:, o])[:, :, None])[:, :, 0]
            if np.linalg.norm(t, axis=1).min() > 1000*(modele.geom_rbound[o]+modele.geom_rbound[g])+seuil:
                continue
            xyz, faces = geometrie(modele, o)
            mesure = balayage(piece, solide(xyz, faces), rot, t, np.r_[xyz.min(0), xyz.max(0)], seuil)
            if mesure and mesure["pose"] is not None:
                resultats[nom(g)+" | "+etiquette] = mesure
    resultat = dict(fermeture_max_mm=np.max(fermeture, axis=0).round(4).tolist(), proximites=resultats)
    (dossier/f"biellette-{phase}-{numero}.json").write_text(json.dumps(resultat, indent=2)+"\n", "utf8")
    print(phase, resultat, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("phase", choices=("repos", "descente", "reveil"))
    cli.add_argument("numero", type=int, choices=range(1,7))
    args = cli.parse_args()
    controler(args.dossier.resolve(), args.phase, args.numero)
