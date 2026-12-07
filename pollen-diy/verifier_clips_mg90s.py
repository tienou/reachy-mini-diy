"""Bornes de jeu entre les six biellettes (avec rotules), les cordons et les clips."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from clips_mg90s import guides_montes
from jeu_fil_fin import affiner
from verifier import ICI, geometrie, mj, monde, solide


def tranches(v, faces, pas):
    """Enfermer chaque tranche de maillage dans une boule, arêtes coupées comprises."""
    axe = np.linalg.svd(v-v.mean(0),full_matrices=False)[2][0]
    h = v@axe
    a,b = np.unique(np.sort(faces[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0).T
    limites = np.linspace(h.min(),h.max(),1+max(1,int(np.ceil(np.ptp(h)/pas))))
    coupes = []
    for z in limites:
        ids = np.where((h[a]-z)*(h[b]-z)<0)[0]
        u,w = a[ids],b[ids]
        coupes.append(v[u]+((z-h[u])/(h[w]-h[u]))[:,None]*(v[w]-v[u]))
    centres,rayons = [],[]
    for k,(lo,hi) in enumerate(zip(limites,limites[1:])):
        p = np.vstack([v[(h>=lo)&(h<=hi)],coupes[k],coupes[k+1]])
        if len(p):
            c = (p.max(0)+p.min(0))/2
            centres.append(c)
            rayons.append(np.linalg.norm(p-c,axis=1).max()+.002)
    return np.array(centres),np.array(rayons)


def surface(v,faces,pas=.60):
    triangles = v[faces]
    points = []
    while len(triangles):
        aretes = np.linalg.norm(np.roll(triangles,-1,axis=1)-triangles,axis=2)
        longs = aretes.max(axis=1)>pas
        if (~longs).any():
            points.append(triangles[~longs].mean(axis=1))
        t = triangles[longs]
        k = aretes[longs].argmax(axis=1)
        idx = np.arange(len(t))
        a,b,c = (t[idx,(k+i)%3] for i in range(3))
        milieu = (a+b)/2
        triangles = np.concatenate([np.stack([a,milieu,c],axis=1),np.stack([milieu,b,c],axis=1)])
    return np.concatenate(points), 2*pas/3+.001


def mesurer():
    traces = json.loads((ICI/"passages-branches.json").read_text(encoding="utf-8"))
    m = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    corps = d.body("body_down_3dprint")
    origine,base = 1000*corps.xpos.copy(),corps.xmat.reshape(3,3).copy()
    ids = [i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and
           m.mesh(m.geom_dataid[i]).name in ("stewart_link_rod","stewart_link_ball","stewart_link_ball__2")]
    assert len(ids)==18 and sum(m.mesh(m.geom_dataid[i]).name=="stewart_link_rod" for i in ids)==6
    formes = {}
    mobiles = []
    for i in ids:
        mesh = m.geom_dataid[i]
        if mesh not in formes:
            v,f = geometrie(m,i)
            centres,rayons = tranches(v,f,3.)
            pts,marge = surface(v,f)
            formes[mesh] = centres,rayons,cKDTree(pts),marge,np.linalg.norm(v,axis=1).max()
        mobiles.append(formes[mesh])
    fixes,fils,clips = {},{},{}
    for r in traces:
        nom = r["vers"]
        if nom not in ("S1","S2","S3","S4","S5","S6"):continue
        p = np.array(r["points_mm"])
        echantillons = np.concatenate([np.linspace(a,b,1+max(1,int(np.ceil(np.linalg.norm(a-b)/.4))))
                                       for a,b in zip(p,p[1:])])
        fixes[nom] = echantillons,r["rayon_enveloppe_mm"]+.20
        fils[nom] = cKDTree(echantillons),fixes[nom][1]
    supports = {}
    for nom,hote,form in guides_montes(traces):
        if hote not in supports:
            g = next(i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and
                     m.mesh(m.geom_dataid[i]).name==hote and m.geom_group[i]!=3)
            assert m.geom_bodyid[g]==corps.id
            v,f = geometrie(m,g)
            supports[hote] = solide(monde(d,g,v),f)
        if (form-supports[hote]).volume()>.001:
            raise ValueError(f"Clip {nom} incomplet dans le STL de {hote}")
        mesh = form.to_mesh64()
        v,f = np.asarray(mesh.vert_properties)[:,:3],np.asarray(mesh.tri_verts)
        clips["clip "+nom] = tranches(v,f,2.)
        fixes["clip "+nom] = surface(v,f)
    bilan = {}
    with np.load(ICI.parent/"simulation/cycle_pollen.npz") as cycle:
        for phase in ("descente","levee"):
            poses = cycle[phase]
            rr,tt = [],[]
            for q in poses:
                d.qpos[:] = q
                mj.mj_kinematics(m,d)
                rotation = base@corps.xmat.reshape(3,3).T
                rr.append(rotation@d.geom_xmat[ids].reshape(-1,3,3))
                tt.append(1000*(d.geom_xpos[ids]-corps.xpos)@rotation.T+origine)
            rr,tt = np.array(rr),np.array(tt)
            volumes = dict.fromkeys(fixes,np.inf)
            precis = dict.fromkeys(fixes,8.)
            for j,(centres,radii,arbre,marge,rayon) in enumerate(mobiles):
                rotations,translations = rr[:,j],tt[:,j]
                centres_mobiles = centres@rotations.transpose(0,2,1)+translations[:,None,:]
                for nom,(tree,rf) in fils.items():
                    volumes[nom] = min(volumes[nom],(tree.query(centres_mobiles)[0]-rf-radii).min())
                for nom,(centres_clip,rc) in clips.items():
                    for c,r in zip(centres_clip,rc):
                        volumes[nom] = min(volumes[nom],(np.linalg.norm(centres_mobiles-c,axis=2)-r-radii).min())
                debut = 0
                while debut<len(poses):
                    fin = min(debut+64,len(poses))
                    drift = np.linalg.norm(translations[debut:fin]-translations[debut],axis=1)
                    drift += rayon*np.linalg.norm(rotations[debut:fin]-rotations[debut],axis=(1,2))
                    depasse = np.flatnonzero(drift>.20)
                    n = int(depasse[0]) if len(depasse) else len(drift)
                    reserve = drift[:n].max()+marge
                    for nom,(p,rf) in fixes.items():
                        points = (p-translations[debut])@rotations[debut]
                        seuil = precis[nom]+reserve+rf
                        proche = np.all((points>=arbre.mins-seuil)&(points<=arbre.maxes+seuil),axis=1)
                        if proche.any():
                            e = arbre.query(points[proche],distance_upper_bound=seuil)[0].min()
                            precis[nom] = min(precis[nom],e-reserve-rf)
                    debut += n
            if any(volumes[nom]<=0 for nom in clips):
                raise ValueError(f"Confirmer la séparation des volumes en {phase}")
            jeux = {k:max(volumes[k],precis[k]) for k in fixes}
            for r in traces:
                nom = r["vers"]
                if nom in fils and volumes[nom]<=0:
                    # Quand les sphères englobantes se recoupent, seule la mesure
                    # volumique des capsules et maillages confirme la séparation.
                    jeux[nom] = affiner(m,poses,ids,r)
                elif nom in fils and jeux[nom]<3.:
                    jeux[nom] = max(jeux[nom],affiner(m,poses,ids,r))
            jeux = {k:float(np.floor(x*100)/100) for k,x in jeux.items()}
            bilan[phase] = {"poses":len(poses),"bornes_fil_mm":{k:jeux[k] for k in fils},
                            "bornes_clip_mm":{k[5:]:jeux[k] for k in clips}}
            print(phase,bilan[phase],flush=True)
    return bilan


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rapport",type=Path,required=True)
    sortie = parser.parse_args().rapport
    bilan = mesurer()
    sortie.write_text(json.dumps(bilan,indent=2)+"\n",encoding="utf-8")
    if any(min(*r["bornes_clip_mm"].values(), *r["bornes_fil_mm"].values())<3 for r in bilan.values()):
        raise SystemExit("Vérifier la position des guides des MG90S")
