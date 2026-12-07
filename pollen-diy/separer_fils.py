"""Déplacer les branches dans le volume disponible avec contrôle des segments entiers."""
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
from controle_branches import jeu_segments, segments_proches, vecteurs, mesurer


def separer(traces, champ, origine, pas, sorties, suivi=None, surfaces=None, gaine=None):
    if gaine is not None:
        from balayage_gaine import INCERTITUDE, groupe
        from scipy.spatial import cKDTree
        arbres={k:cKDTree(v) for k,v in gaine.items()}
        for ligne in traces:
            points=np.asarray(ligne["points_mm"])
            arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
            if np.diff(arc).max()>1.9:
                s=np.linspace(0,arc[-1],1+int(np.ceil(arc[-1]/1.1)))
                ligne["points_mm"]=np.column_stack([np.interp(s,arc,col) for col in points.T]).tolist()
    initial,ids,r=vecteurs(traces)
    p=initial.copy()
    debut=np.flatnonzero(ids[:-1]==ids[1:])
    milieu=debut[np.isin(debut-1,debut)]
    extremites=np.flatnonzero(np.r_[True,ids[1:]!=ids[:-1]] | np.r_[ids[1:]!=ids[:-1],True])
    vises=np.array([sorties[nom] for t in traces for nom in (t["de"],t["vers"])])
    signe=champ-np.where(champ<=0,distance_transform_edt(champ<=0)*pas,0)
    def lire(points):
        cell=np.clip((points-origine)/pas,0,np.array(signe.shape)-1.001)
        indices=np.floor(cell).astype(int)
        f=cell-indices
        valeur=np.zeros(len(cell))
        gradient=np.zeros_like(cell)
        for dx in (0,1):
            for dy in (0,1):
                for dz in (0,1):
                    coin=np.array([dx,dy,dz])
                    poids=np.where(coin,f,1-f)
                    v=signe[tuple((indices+coin).T)]
                    valeur+=poids.prod(axis=1)*v
                    gradient+=(2*coin-1)*poids[:,[1,2,0]]*poids[:,[2,0,1]]*v[:,None]/pas
        return valeur,gradient
    def injecter(grad,indices,vec):
        for dim in range(3):
            grad[:,dim]+=np.bincount(indices,weights=vec[:,dim],minlength=len(grad))
    for tour in range(18):
        i,j=segments_proches(p,ids,r,traces,sorties,5.5)
        cible_fils = 1.05 if surfaces else .65
        poids_fils = 100 if surfaces else 40
        fractions=(0.,1/3,2/3,1.) if surfaces else (0.,.5,1.)
        boites={}
        if surfaces:
            for t in fractions:
                pts=p[debut]*(1-t)+p[debut+1]*t
                for surface in surfaces:
                    _,voisins=surface.arbre.query(pts,k=12)
                    boites[t,id(surface)]=surface.centres[voisins]
        guides={}
        if gaine is not None:
            familles=np.asarray([groupe(ligne) for ligne in traces])[ids[debut]]
            for t in fractions:
                pts=p[debut]*(1-t)+p[debut+1]*t
                guides[t]=[]
                for nom,arbre in arbres.items():
                    selection=np.flatnonzero(familles==nom)
                    ds,ix=arbre.query(pts[selection],k=8)
                    proche=ds[:,0]<13.
                    guides[t].append((selection[proche],gaine[nom][ix[proche]]))
        def cout(val):
            x=val.reshape(-1,3)
            dep=x-initial
            energie=.003*np.sum(dep*dep)
            grad=.006*dep
            fil=np.diff(x,axis=0)[debut]
            allonge=fil-(initial[debut+1]-initial[debut])
            energie+=.14*np.sum(allonge*allonge)
            grad[debut+1]+=.28*allonge
            grad[debut]-=.28*allonge
            longueur_fil=np.linalg.norm(fil,axis=1)
            etire=np.maximum(0.,longueur_fil-1.6)
            energie+=120*np.sum(etire**2)
            tension=240*(etire/np.maximum(longueur_fil,1e-10))[:,None]*fil
            grad[debut+1]+=tension
            grad[debut]-=tension
            courbe=x[milieu+1]+x[milieu-1]-2*x[milieu]
            energie+=.4*np.sum(courbe*courbe)
            for k,w in ((-1,.8),(0,-1.6),(1,.8)):
                grad[milieu+k]+=w*courbe
            # Retenir le raccord à portée du connecteur, avec les gabarits
            # et la limite de 14 mm employés lors de la recherche initiale.
            v=x[extremites]-vises
            longueur=np.linalg.norm(v,axis=1)
            err=np.maximum(0,longueur-13.6)
            energie+=100*np.sum(err**2)
            grad[extremites]+=200*(err/np.maximum(longueur,1e-10))[:,None]*v
            for t in fractions:
                pts=x[debut]+t*fil
                if gaine is not None:
                    for masque,centres in guides[t]:
                        vect=pts[masque,None]-centres
                        normes=np.linalg.norm(vect,axis=2)
                        idx=np.arange(len(masque)),normes.argmin(axis=1)
                        d=normes[idx]
                        manque=np.minimum(0.,d-r[debut[masque]]-4.5-3.-INCERTITUDE-.65)
                        energie+=110*np.sum(manque**2)
                        force=220*(manque/np.maximum(d,1e-10))[:,None]*vect[idx]
                        grad[debut[masque]]+=(1-t)*force
                        grad[debut[masque]+1]+=t*force
                if surfaces:
                    distances=[]
                    for surface,reserve in zip(surfaces,(0.,1.)):
                        delta=pts[:,None]-boites[t,id(surface)]
                        vect=np.maximum(np.abs(delta)-pas/2,0.)*np.sign(delta)
                        normes=np.linalg.norm(vect,axis=2)
                        indices=np.arange(len(pts)),normes.argmin(axis=1)
                        d=normes[indices]
                        distances.append((d-reserve,vect[indices]/np.maximum(1e-10,d[:,None]),.95))
                else:
                    d,g=lire(pts)
                    distances=[(d,g,1.87)]
                for d,g,reserve in distances:
                    manque=np.minimum(0.,d-r[debut]-reserve)
                    actifs=manque<0
                    energie+=42*np.sum(manque**2)
                    if actifs.any():
                        force=84*manque[actifs,None]*g[actifs]
                        grad[debut[actifs]]+=(1-t)*force
                        grad[debut[actifs]+1]+=t*force
            # Recalcul de la distance entre deux segments, y compris au croisement.
            centre=(x[i]+x[i+1]-x[j]-x[j+1])*.5
            proche=np.linalg.norm(centre,axis=1)<r[i]+r[j]+cible_fils+.06+.5*(np.linalg.norm(x[i+1]-x[i],axis=1)+np.linalg.norm(x[j+1]-x[j],axis=1))
            a,b=i[proche],j[proche]
            sep,s,t,n=jeu_segments(x,a,b,r)
            ecart=np.minimum(0.,sep-cible_fils)
            energie+=poids_fils*np.sum(ecart**2)
            f=2*poids_fils*ecart[:,None]*n
            for indices,facteur in ((a,1-s),(a+1,s),(b,t-1),(b+1,-t)):
                injecter(grad,indices,f*facteur[:,None])
            return energie,grad.ravel()
        borne=.45 if surfaces else 1.
        res=minimize(cout,p.ravel(),method="L-BFGS-B",jac=True,
                     bounds=list(zip((p-borne).ravel(),(p+borne).ravel())),
                     options={"maxiter":90,"ftol":1e-11,"maxls":45})
        p=res.x.reshape(-1,3)
        for k,t in enumerate(traces):t["points_mm"]=p[ids==k].round(3).tolist()
        mesurer(traces,champ,origine,pas,sorties)
        jeu=min(t["jeu_entre_branches_borne_mm"] for t in traces)
        mur=min(t["marge_champ_mobile_mm"] for t in traces)
        print(tour+1,"jeux fils et champ (mm)",jeu,mur, "itérations",res.nit,flush=True)
        if suivi is not None: suivi(traces)
        if surfaces:
            if tour>=5 and jeu>=.35:break
        elif jeu>=.28 and mur>=.02:break
    return traces
