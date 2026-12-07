"""Passage oblique du faisceau dans le cou Pollen. Repère du site 'head', en mm."""
import numpy as np
from cao import M, exporter
from construire import ICI, quaternion, texte
from verifier import geometrie, monde, solide
from bride import installer as installer_bride

# Les six points suivent la branche solidaire de la tête, du cou vers le XIAO.
REPRISE_TETE = np.array([
    [-13.57, 33.90, -4.75], [-11.18, 20.49, 6.17], [-9.20, 8.28, 17.10],
    [-9.74, 1.57, 28.00], [-13.69, -1.25, 39.51], [-20., -.8, 48.8684],
])
REPRISE_CORPS = np.array([[55.27, 31.52, 97.34], [51.16, 37.94, 110.86], [46.90, 45.42, 127.08]])
LONGUEUR_A_LA_BRIDE = 185.3
azimut, elevation = np.deg2rad([152.97, -21.54])
POSITIONS_BOUCLE=np.array([.2915,.8048])
FLECHES_BOUCLE=np.array([1.,.6552])
DIRECTION_BOUCLE = np.array([np.cos(elevation)*np.cos(azimut), np.cos(elevation)*np.sin(azimut), np.sin(elevation)])


def degager_cou(xml, modele, donnees):
    nom = "neck_reference_3dprint"
    g = next(i for i in range(modele.ngeom) if modele.geom_dataid[i] >= 0
             and modele.mesh(modele.geom_dataid[i]).name == nom)
    tete = donnees.site("head")
    rotation = tete.xmat.reshape(3, 3)
    v, f = geometrie(modele, g)
    natif = solide((monde(donnees, g, v) - 1000*tete.xpos) @ rotation, f)
    sphere = M.sphere(9., 64)
    passage = M.batch_hull([sphere.translate(p) for p in REPRISE_TETE[:3]])
    attaches = [donnees.site(f"closing_{j}_2").xpos for j in range(1, 6)]
    attaches.append(donnees.joint("passive_7").xanchor)
    for attache in attaches:
        centre = (attache - tete.xpos) @ rotation * 1000
        if not (passage ^ M.sphere(10., 64).translate(centre)).is_empty():
            raise ValueError("Le passage mord sur les 10 mm réservés autour d'une rotule")
    cou = natif - passage
    if len(cou.decompose()) != 1 or cou.volume() < .90*natif.volume():
        raise ValueError("Le passage sépare ou amincit excessivement le cou")
    fichier = ICI / "pieces/platine/cou_passage_faisceau.stl"
    exporter(fichier, cou)
    mesh = xml.find(f".//asset/mesh[@name='{nom}']")
    mesh.set("file", fichier.relative_to(ICI).as_posix())
    mesh.set("scale", ".001 .001 .001")
    geom = xml.find(f".//worldbody//geom[@mesh='{nom}']")
    parent = donnees.body(modele.geom_bodyid[g])
    inv = parent.xmat.reshape(3, 3).T
    geom.set("pos", texte(inv @ (tete.xpos - parent.xpos)))
    geom.set("quat", quaternion(inv @ rotation))
    installer_bride(xml, cou, REPRISE_TETE)
    print("Matière conservée dans le cou (%)", round(100*cou.volume()/natif.volume(), 2))
