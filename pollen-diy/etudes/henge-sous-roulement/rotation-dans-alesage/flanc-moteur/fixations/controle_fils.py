"""Jeu entre gaines et longueur sur le lacet. Unités : mm et radians."""
from certifier_boucle import courbe, nom, HERE, lire, sauver
from boucle import controles_entree, FORMES
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree

def rayon_jr(v):
    """Bornes en mm pour la fibre centrale, y compris entre deux échantillons."""
    hull, _ = controles_entree('JR', v)
    pas = 1 / 2048
    u = (np.arange(2048)[:, None] + .5) * pas
    rayons = []
    for a, b, c, d in hull:
        vitesses = 3 * np.diff([a, b, c, d], axis=0)
        accelerations = 2 * np.diff(vitesses, axis=0)
        vitesse = (1-u)**2*vitesses[0] + 2*u*(1-u)*vitesses[1] + u*u*vitesses[2]
        acceleration = (1-u)*accelerations[0] + u*accelerations[1]
        vitesse_min = np.linalg.norm(vitesse, axis=1) - pas/2 * np.linalg.norm(accelerations, axis=1).max()
        # La dérivée de v × a est v × jerk. Les dérivées de Bézier restent dans leur enveloppe convexe.
        variation = np.linalg.norm(vitesses, axis=1).max() * np.linalg.norm(accelerations[1]-accelerations[0])
        croisement_max = np.linalg.norm(np.cross(vitesse, acceleration), axis=1) + pas/2 * variation
        if vitesse_min.min() <= 0:
            raise ValueError('Tangente du guide indéterminée')
        rayons.append(float((vitesse_min**3 / np.maximum(croisement_max, 1e-18)).min()))

    ri, largeur, z1, z2, depart, fin, exces, sens = v
    ro = ri + largeur
    w = ro / (ro + ri)
    # Les arcs doivent conserver leur sens jusqu'aux deux butées de lacet.
    demi_tour = max(w*90, fin+(1-w)*90) + exces
    if demi_tour - FORMES['JR'][0] <= w*90 or demi_tour - fin <= (1-w)*90:
        raise ValueError('La boucle JR se retourne à une extrémité de course')
    # Demi-cercle horizontal, hauteur interpolée par 3u²−2u³.
    # R >= |v|min² / |a|max. Les rotations rigides conservent la courbure.
    rayon_boucle = (largeur*np.pi/2)**2 / np.hypot(largeur*np.pi**2/2, 6*(z2-z1))
    return dict(guide=min(rayons), boucle=float(min(ri, ro, rayon_boucle)))

def mesurer():
    params = lire(HERE/'boucle-parametres.json')
    angles = np.linspace(-np.pi/2, np.pi/2, 1081)
    u = np.linspace(0, 1, 521)
    resultats = {a+'-'+b: float('inf') for a,b in combinations(params, 2)}
    longueur = {n: [] for n in params}
    rayons = {n: float('inf') for n in params}
    for t in angles:
        traces, erreurs = {}, {}
        for n,v in params.items():
            segments = [courbe(n,v,s,u,np.full(len(u),t),False) for s in range(4)]
            ligne = np.vstack([segments[0][0]] + [s[0][1:] for s in segments[1:]])
            delta = np.diff(ligne,axis=0)
            pas = np.linalg.norm(delta,axis=1)
            longueur[n].append(float(pas.sum()))
            numerateur = pas[:-1]*pas[1:]*np.linalg.norm(delta[:-1]+delta[1:],axis=1)
            aire = np.linalg.norm(np.cross(delta[:-1],delta[1:]),axis=1)
            courbure = numerateur / np.maximum(2*aire,1e-20)
            rayons[n] = min(rayons[n], float(courbure.min()))
            traces[n] = ligne
            erreurs[n] = max(p[1] for p in segments)/(2*(len(u)-1)) + max(p[2] for p in segments)*(angles[1]-angles[0])/2
        for a,b in combinations(params,2):
            distance = cKDTree(traces[a]).query(traces[b])[0].min()
            borne = distance-nom[a][1]-nom[b][1]-erreurs[a]-erreurs[b]
            resultats[a+'-'+b] = min(resultats[a+'-'+b], float(borne))
    sauver(HERE/'controle-fils.json',dict(rayon_min_borne_jr_mm=rayon_jr(params["JR"]),jeu_min_borne_mm=resultats,rayon_min_echantillonne_mm=rayons,
        longueur_echantillonnee_mm={n:[min(x),max(x)] for n,x in longueur.items()}))

if __name__=='__main__':
    mesurer()
