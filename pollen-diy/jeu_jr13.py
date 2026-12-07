"""Borne continue du jeu de JR 13 sur les maillages assemblés au neutre."""
import numpy as np
from pf5 import NOMS, RACCORDS
from cao import M
from verifier import geometrie, monde, solide


def mesurer_sur_maillages(modele, donnees, trace):
    p = np.asarray(trace["points_mm"], dtype=float)
    rayon = trace["rayon_enveloppe_mm"]
    # Inscrire la vraie section circulaire dans chaque capsule polyédrique.
    sphere = M.sphere(1., 24)
    mesh = sphere.to_mesh64()
    triangles = mesh.vert_properties[mesh.tri_verts, :3]
    normales = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    apotheme = np.min(abs(np.einsum("ij,ij->i", normales, triangles[:, 0])) /
                      np.linalg.norm(normales, axis=1))
    cap = sphere.scale((rayon + .001) / apotheme)
    extremites = [cap.translate(sommet) for sommet in p]
    capsules = [M.batch_hull([a,b]) for a,b in zip(extremites,extremites[1:])]
    # Inclure géométries natives, équipements, nervures et volumes réservés.
    # Les objets éloignés ont une borne de boîte de distance au-delà du seuil de recherche.
    seuil = 6.
    extension = seuil + (rayon + .001) / apotheme
    bas,haut = np.minimum(p[1:],p[:-1]),np.maximum(p[1:],p[:-1])
    jeux = {}
    terminaison = next((nom for nom in RACCORDS if nom in (trace["de"],trace["vers"])),None)
    contacts = {}

    for i in range(1, modele.ngeom):
        if modele.geom_group[i] == 3:
            continue
        v, f = geometrie(modele,i)
        v = monde(donnees,i,v)
        indices = np.flatnonzero(np.all(bas <= v.max(0)+extension,axis=1) &
                                 np.all(haut >= v.min(0)-extension,axis=1))
        if not len(indices):
            continue
        obstacle = solide(v,f)
        nom = modele.geom(i).name or modele.mesh(modele.geom_dataid[i]).name
        if terminaison and nom == NOMS[terminaison[:2]]:
            # La broche et le manchon soudés sont inclus dans le STL du porte-fusible.
            # Isoler seulement le tronçon contigu à son propre raccord ; tester le
            # reste du câble contre le boîtier, et tous les autres obstacles partout.
            origine = np.array(RACCORDS[terminaison][0])
            ordre = range(len(capsules)) if trace["de"]==terminaison else reversed(range(len(capsules)))
            joint = set()
            for k in ordre:
                if max(np.linalg.norm(p[k]-origine),np.linalg.norm(p[k+1]-origine))>6.0:
                    break
                joint.add(k)
            contacts[nom] = {"longueur_zone_radiale_mm":6.0, "segments":len(joint)}
            indices = [k for k in indices if k not in joint]
            if not len(indices):
                continue
        jeu = min(capsules[k].min_gap(obstacle,seuil) for k in indices)
        if jeu < seuil:
            jeux[nom] = min(jeux.get(nom,seuil),float(np.floor(jeu*100)/100))
    if not jeux:
        raise ValueError("Aucun obstacle mesuré sur JR 13")
    return {**({"terminaisons_pf5":contacts} if contacts else {}),"jeu_maillages_mm":min(jeux.values()),"par_piece_mm":dict(sorted(jeux.items())),
            "rayon_fil_mm":rayon,"approche_depart_mm":trace["approche_depart_mm"],
            "approche_arrivee_mm":trace["approche_arrivee_mm"]}
