"""Bornes de jeu entre une ligne de câble échantillonnée et des surfaces STL, en mm."""
import numpy as np
from scipy.spatial import cKDTree
from verifier import geometrie, solide

PAROIS = {"head_front_3dprint", "head_back_3dprint", "head_mic_3dprint", "neck_reference_3dprint",
          "body_top_3dprint", "body_down_3dprint", "platine_henge_servo", "contreplaque_henge_servo"}
LIAISONS = {"stewart_link_rod", "stewart_link_ball", "stewart_link_ball__2",
            "dc15_a01_horn_dummy", "mp01062_stewart_arm_3"}
EQUIPEMENTS_TETE = {"ov4689_camera", "flex_xiao", "flex_circular4", "nappe_flex",
                    "mg90s_antenna_left", "mg90s_antenna_right", "antenne_nfc",
                    "cassette_nfc", "lecteur_pn532", "coaxial_nfc", "prise_gy521", "gy521"}


# Compléments présents dans la variante équipée.
FIXATIONS = {"platine-amovible-fusible-F1","platine-amovible-fusible-F2", "patte-hp-1", "patte-hp-2", "patte-hp-3", "cartouche-usbc-pd",
             "bride-cartouche-pd", "insert-jack-35-m6", "jack-audio-volume-reserve",
             "voyant-3mm-reserve","bascule-volume-reserve","coupure-generale-2814",
             "coupure-servos-2815","porte-fusible-lame-reserve","porte-fusible-servos-reserve",
             "lens_cap_d40_3dprint", "antenna_holder_l_3dprint", "antenna_holder_r_3dprint"}


class Surface:
    def __init__(self, modele, geom):
        self.solide = solide(*geometrie(modele, geom))
        mesh = self.solide.refine_to_length(1.2).to_mesh()
        sommets = mesh.vert_properties[:, :3]
        triangles = sommets[mesh.tri_verts]
        cotes = np.roll(triangles, 1, axis=1) - triangles
        longueurs = np.linalg.norm(cotes, axis=2).max(axis=1)
        grands = longueurs > 1.6
        milieux = (triangles[grands] + cotes[grands]/2).reshape(-1, 3)
        self.arbre = cKDTree(np.concatenate([sommets, milieux]))
        self.cote = max(1.6, longueurs.max()/2)
        self.bas, self.haut = sommets.min(0), sommets.max(0)

    def distance(self, points, limite):
        if np.all((points >= self.bas) & (points <= self.haut)):
            # Une ligne entièrement incluse dans un solide pourrait aussi être
            # loin de sa frontière. Vérifier son départ si la boîte l'englobe.
            dehors = self.haut + np.array([3.17, 7.59, 11.31])
            if len(self.solide.ray_cast(points[0], dehors)) % 2:
                return 0.
        # Hors de cette boîte, la distance à la matière dépasse déjà la limite.
        proches = points[((points >= self.bas-limite) & (points <= self.haut+limite)).all(axis=1)]
        if len(proches):
            ds = self.arbre.query(proches, distance_upper_bound=limite)[0]
            return min(limite, ds.min())
        return limite


class ControlePassage:
    def __init__(self, modele):
        self.pieces = []
        self.bornes = {}
        cache = {}
        for i in range(modele.ngeom):
            ident = modele.geom_dataid[i]
            if ident < 0 or modele.geom_group[i] == 3:
                continue
            nom = modele.geom(i).name or modele.mesh(ident).name
            if nom not in PAROIS | LIAISONS | EQUIPEMENTS_TETE | FIXATIONS:
                continue
            if ident not in cache:
                cache[ident] = Surface(modele, i)
            groupe = nom if nom not in LIAISONS else nom + "/" + modele.body(modele.geom_bodyid[i]).name
            self.pieces.append((groupe, i, cache[ident]))
            self.bornes[groupe] = np.inf
        if not PAROIS.issubset(self.bornes) or sum(n.startswith("stewart_link_rod/") for n in self.bornes) != 6:
            raise ValueError("Le contrôle requiert les huit parois et les six biellettes")

    def relever(self, d, points_monde, erreur_corde):
        demi_pas = np.linalg.norm(np.diff(points_monde, axis=0), axis=1).max()/2
        for nom, i, surface in self.pieces:
            # Contrôle plafonné à 10 mm de jeu. Aucun arrondi ne décide du seuil.
            seuil = min(self.bornes[nom], 10.) + 4.5 + erreur_corde
            limite = np.sqrt(max(seuil, 0.)**2 + surface.cote**2 + demi_pas**2) + 1.e-6
            local = (points_monde - d.geom_xpos[i]*1000) @ d.geom_xmat[i].reshape(3,3)
            distance = surface.distance(local, limite)
            # Projection sur une facette : Pythagore borne l'écart au sommet
            # échantillonné dans cette facette. Même argument sur le segment
            # entre deux échantillons du câble. Aux bords, utiliser les sommets
            # de l'arête ou l'extrémité du segment sur lequel tombe le minimum.
            carre = distance**2 - surface.cote**2 - demi_pas**2
            jeu = np.sqrt(max(0., carre)) - erreur_corde - 4.5
            self.bornes[nom] = min(self.bornes[nom], jeu, 10.)

    def resultat(self):
        # Arrondir par défaut maintient la garantie inférieure sur les poses vérifiées.
        return {nom: float(np.floor(100*jeu)/100) for nom, jeu in self.bornes.items()}
