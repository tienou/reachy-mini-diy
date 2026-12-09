"""Jeu entre gaines et longueur sur le lacet. Unités : mm et radians."""
from certifier_boucle import courbe, nom, HERE, lire, sauver
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree

def mesurer():
    params = lire(HERE/'boucle-parametres.json')
    angles = np.linspace(-np.pi/2, np.pi/2, 541)
    u = np.linspace(0, 1, 260)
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
    sauver(HERE/'controle-fils.json',dict(jeu_min_borne_mm=resultats,rayon_min_echantillonne_mm=rayons,
        longueur_echantillonnee_mm={n:[min(x),max(x)] for n,x in longueur.items()}))

if __name__=='__main__':
    mesurer()
