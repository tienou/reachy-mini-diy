"""Hypothèse de pied moins haut : remonter le fond plat en conservant son épaisseur."""
import json
import shutil
import manifold3d as md
from pied_galbe import CAD, lire, SORTIE, exporter
from essai_bague import Etude, bvh, ecart, surface


def pied_court(pied, gain):
    bas = pied.bounding_box()[2] + gain
    haut = pied.trim_by_plane((0,0,1), bas)
    bande = haut.trim_by_plane((0,0,-1), -(bas+2))
    # Les sections extérieures du pied sont convexes à cette hauteur.
    # Combler la tranche du fond en gardant son galbe et ses 2 mm d'épaisseur.
    return (haut + bande.hull()).simplify(.001)


def etudier():
    e = Etude(CAD/"scene-compact-k.xml")
    pied = lire(SORTIE)
    dossier = CAD.parent/"build/etude-pied-court"
    dossier.mkdir(parents=True,exist_ok=True)
    obj = {}
    i_pied = e.m.body("body_foot_3dprint").id
    for i in range(e.m.ngeom):
        n = e.m.geom(i).name
        if n and n != "pied_etude" and e.m.geom_bodyid[i] == i_pied:
            obj[n] = bvh(*e.fixe(n))
    resultats = {}
    for gain in (0,1,1.5,2,2.5):
        court = pied_court(pied, gain) if gain else pied
        if gain:
            path = dossier/f"etude-pied-moins-{gain:g}mm.stl"
            exporter(path,court)
            court = lire(path)
        if court.status() != md.Error.NoError or len(court.decompose()) != 1:
            raise ValueError(f"Pied de gain {gain} mm invalide après relecture du STL")
        g = bvh(*surface(court))
        jeux = {n:round(ecart(o,g),3) for n,o in obj.items()}
        resultats[gain] = jeux
    (dossier/"jeux.json").write_text(json.dumps(resultats,indent=2),encoding="utf-8")
    kit = CAD.parent / "impression-mm/biellettes-aliexpress/prototype-chapes-K/coque-prototype"
    for sortie in (kit/"Pied-rehausse-19mm.stl", CAD/"pieces/atelier-k/pied-galbe-19mm.stl"):
        shutil.copyfile(dossier/"etude-pied-moins-2mm.stl", sortie)
    for gain, j in resultats.items():
        print(gain, {n:j[n] for n in ("henge","henge_connectique","depart_henge_2","depart_fusible_1","bearing_6012zz","plateau_rotation_modifie")})
    return resultats


if __name__ == "__main__":
    etudier()
