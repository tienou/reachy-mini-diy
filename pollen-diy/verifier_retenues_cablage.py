"""Contrôle du passage du collier, de son fermoir et de chaque selle sur le cycle livré."""
import json
import numpy as np
from cao import M, union
from retenues_cablage import retenues_montees
from verifier import ICI, geometrie, mj, monde, solide


def verifier():
    modele = mj.MjModel.from_xml_path(str(ICI / "scene-fixations-options.xml"))
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    traces = json.loads((ICI / "passages-branches.json").read_text(encoding="utf-8"))
    objets = {}
    for g in range(1, modele.ngeom):
        if modele.geom_group[g] == 3:
            continue
        v, f = geometrie(modele, g)
        nom = modele.geom(g).name or modele.mesh(modele.geom_dataid[g]).name
        objets[g] = (nom, solide(v, f))
    from balayage_gaine import INCERTITUDE, nuages
    from verifier_clips_mg90s import surface
    from scipy.spatial import cKDTree
    toron = cKDTree(nuages(modele)["corps"])
    rayons = {}
    controle_fils = {}
    guides = []
    for de, vers, hote, p, (guide, fente, bande) in retenues_montees(traces):
        g = next(i for i, (n, _) in objets.items() if n == hote)
        v, f = geometrie(modele, g)
        support = solide(monde(d, g, v), f)
        if (guide-support).volume() > .003 or (support ^ fente).volume() > .003:
            raise ValueError(f"Selle non intégrée ou passage de sangle obstrué pour {vers}")
        ensemble = union([guide, bande])
        bas, haut = np.asarray(ensemble.bounding_box()).reshape(2,3)
        maillage = ensemble.to_mesh64()
        echantillons, reserve = surface(maillage.vert_properties[:,:3], maillage.tri_verts, .5)
        jeu_toron = toron.query(echantillons)[0].min()-reserve-INCERTITUDE-4.5
        proche_fil = 6.
        for r in traces:
            rayon = r["rayon_enveloppe_mm"]
            points = np.asarray(r["points_mm"] + r.get("raccord_ext_mm", []))
            # Circonscrire chaque tronçon, jusqu'au seuil de recherche de 6 mm.
            if rayon not in rayons:
                sphere = M.sphere(1.,24)
                mesh = sphere.to_mesh64()
                t = mesh.vert_properties[mesh.tri_verts,:3]
                n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
                apotheme = np.min(abs(np.sum(n*t[:,0],axis=1))/np.linalg.norm(n,axis=1))
                rayons[rayon] = sphere.scale((rayon+.001)/apotheme)
            if (r["de"], r["vers"]) == (de, vers):
                continue
            marge = rayon*1.1 + proche_fil
            indices = np.flatnonzero(np.all(np.maximum(points[:-1],points[1:])>=bas-marge,axis=1)
                                     & np.all(np.minimum(points[:-1],points[1:])<=haut+marge,axis=1))
            boule = rayons[rayon]
            for i in indices:
                troncon = M.batch_hull([boule.translate(q) for q in points[i:i+2]])
                proche_fil = min(proche_fil, ensemble.min_gap(troncon,proche_fil+.001))
        controle_fils[de+" → "+vers] = {
            "jeu_autres_branches_neutre_mm":float(np.floor(proche_fil*100)/100),
            "jeu_gaine_cycle_et_gestes_mm":float(np.floor(jeu_toron*100)/100)}
        body = modele.geom_bodyid[g]
        rotation = d.xmat[body].reshape(3,3).T
        enveloppe = union([guide, bande]).transform(np.c_[rotation, -1000*rotation@d.xpos[body]])
        guides.append((de+" → "+vers, g, body, enveloppe))
    for j, (nom, _, body, forme) in enumerate(guides):
        for autre, _, body2, forme2 in guides[:j]:
            if body == body2 and forme.min_gap(forme2, 1.) < .9:
                raise ValueError(f"Retenues jointives {nom} / {autre}")
    bilan = {}
    # Les boîtes écartent les objets éloignés. Sur chaque bloc, inclure la
    # translation et la rotation maximales de chaque obstacle entre les poses.
    plafond = 4.
    ids = list(objets)
    centres = []
    demi = []
    for _, piece in objets.values():
        bas, haut = np.asarray(piece.bounding_box()).reshape(2, 3)
        centres.append((bas+haut)/2)
        demi.append((haut-bas)/2)
    centres, demi = np.array(centres), np.array(demi)
    with np.load(ICI.parent / "simulation/cycle_pollen.npz") as cycle:
        for phase in ("descente", "levee"):
            poses = cycle[phase]
            resultats = {}
            for body in sorted({i[2] for i in guides}):
                rr, tt = [], []
                for q in poses:
                    d.qpos[:] = q
                    mj.mj_kinematics(modele, d)
                    r = d.xmat[body].reshape(3,3)
                    rr.append(r.T @ d.geom_xmat[ids].reshape(-1,3,3))
                    tt.append(1000*(d.geom_xpos[ids]-d.xpos[body]) @ r)
                rr, tt = np.array(rr), np.array(tt)
                centres_mobiles = tt + np.einsum("pgij,gj->pgi", rr, centres)
                ext = np.abs(rr) @ demi[:,:,None]
                low, high = centres_mobiles-ext[...,0], centres_mobiles+ext[...,0]
                for nom, hote, parent, guide in guides:
                    if parent != body:
                        continue
                    a, b = np.asarray(guide.bounding_box()).reshape(2,3)
                    jeu = plafond
                    proche = None
                    for j, (g, (obstacle, piece)) in enumerate(objets.items()):
                        if g == hote:
                            continue
                        vis = np.all((high[:,j]>=a-plafond)&(low[:,j]<=b+plafond),axis=1)
                        indices = np.flatnonzero(vis)
                        if modele.geom_bodyid[g] == body:
                            indices = indices[:1]
                        debut = 0
                        while debut < len(indices):
                            bloc = indices[debut:debut+64]
                            k = bloc[0]
                            delta = np.linalg.norm(centres_mobiles[bloc,j]-centres_mobiles[k,j],axis=1)
                            delta += np.linalg.norm(demi[j])*np.linalg.norm(rr[bloc,j]-rr[k,j],axis=(1,2))
                            stop = np.flatnonzero(delta>.12)
                            n = int(stop[0]) if len(stop) else len(bloc)
                            reserve = delta[:n].max()
                            transforme = piece.transform(np.c_[rr[k,j],tt[k,j]])
                            distance = guide.min_gap(transforme,plafond+reserve+.001)-reserve
                            if distance < jeu:
                                jeu, proche = distance, obstacle
                            debut += n
                    resultats[nom] = {"jeu_aux_autres_pieces_mm":float(np.floor(jeu*100)/100),
                                      "piece_proche":proche, **controle_fils[nom]}
            bilan[phase] = {"poses":len(poses),"retenues":resultats}
            print(phase, json.dumps(resultats), flush=True)
    (ICI / "mesures-retenues-cablage.json").write_text(json.dumps(bilan,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if any(min(x["jeu_aux_autres_pieces_mm"], x["jeu_autres_branches_neutre_mm"])<=0 or x["jeu_gaine_cycle_et_gestes_mm"]<3
           for p in bilan.values() for x in p["retenues"].values()):
        raise ValueError("Interférence avec une retenue équipée du collier")


if __name__ == "__main__":
    verifier()
