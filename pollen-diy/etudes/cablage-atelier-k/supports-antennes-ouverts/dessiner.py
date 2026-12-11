"""Ouvrir les supports MG90S d'origine en conservant les ancrages de la tête."""
import json
from pathlib import Path

import manifold3d as md
import numpy as np

from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage

from verifier_passages import DOSSIER, Etude, ROOT, enveloppe, geometrie, surface, troncons
from essai_bague import solide
from scene_bague import ecrire_stl

M = md.Manifold


def lire_stl(path):
    data = path.read_bytes()
    dtype = np.dtype([("n", "<f4", 3), ("p", "<f4", (3,3)), ("a", "<u2")])
    triangles = np.frombuffer(data, dtype=dtype, offset=84)["p"].astype(float)
    if len(triangles) != int.from_bytes(data[80:84], "little"):
        raise ValueError(path)
    return triangles.reshape(-1, 3), np.arange(len(triangles)*3).reshape(-1, 3)


def base(vertices):
    a = vertices[1] - vertices[0]
    a /= np.linalg.norm(a)
    b = vertices[2] - vertices[1]
    b -= a * (a @ b)
    b /= np.linalg.norm(b)
    return np.column_stack((a, b, np.cross(a, b)))


def grille(piece, origine, taille, pas):
    result = np.zeros(tuple(taille[::-1]), dtype=bool)
    for i in range(len(result)):
        masque = Image.new("1", tuple(int(v) for v in taille[:2]))
        for contour in piece.slice(origine[2] + pas*i).to_polygons():
            points = np.rint((contour-origine[:2])/pas).astype(int).tolist()
            if len(points) < 3:
                continue
            polygone = Image.new("1", masque.size)
            ImageDraw.Draw(polygone).polygon([tuple(p) for p in points], fill=1)
            masque = ImageChops.logical_xor(masque, polygone)
        result[i] = np.asarray(masque)
    return result


def chemins_matiere(piece, origine, taille, plots, interface):
    # Test de continuité géométrique entre les vis et la coque après érosion.
    # Les mêmes voxels et les mêmes sections sont utilisés pour les deux versions.
    pas = .2
    distance = ndimage.distance_transform_edt(grille(piece, origine, taille, pas))*pas
    resultat = {}
    for rayon in (.4, .6, .8, 1.):
        labels, _ = ndimage.label(distance > rayon)
        attaches = set(np.unique(labels[interface])) - {0}
        resultat[str(rayon)] = [bool(attaches.intersection(np.unique(labels[p]))) for p in plots]
    return resultat


def dessiner(nom, cote, directions):
    e = Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    tete = e.d.body("xl_330")
    ht, hr = 1000*tete.xpos, tete.xmat.reshape(3,3)
    ref = e.fixe("mg90s_stewart_3")[0]
    v = e.fixe("mg90s_antenna_" + cote)[0]
    r = base(v) @ base(ref).T
    def local(q):
        return (q-v[0]) @ r + ref[0]
    def monde(q):
        return (q-ref[0]) @ r.T + v[0]
    def zone_coque(k):
        i = e.m.geom(k).id
        vv, ff = geometrie(e.m, i)
        return solide(local(vv@e.d.geom_xmat[i].reshape(3,3).T+1000*e.d.geom_xpos[i]),ff)
    source = ROOT / "pollen-diy/pieces/fixations" / ("antenna_holder_"+cote[0]+"_3dprint-equipe.stl")
    sv, sf = lire_stl(source)
    stock = solide(local(sv @ hr.T + ht), sf)
    part = stock
    contours = [local(p) for p in troncons(nom)]
    pts = surface(stock)[0]
    rayon = M.sphere(.77,24)
    for j, dr in directions.items():
        p = contours[int(j)]
        d = np.array(dr, dtype=float)
        d /= np.linalg.norm(d)
        course = (pts @ d).max() - (p @ d).min() + 2
        ouverture = M.hull_points(np.vstack([p, p + course*d])).minkowski_sum(rayon)
        part = max((part-ouverture).decompose(), key=lambda s:s.volume())
    # Conserver également trois millimètres entre la nappe fixe et le plastique.
    fpc = zone_coque("nappe_flex")
    retrait_fpc = fpc.minkowski_sum(M.sphere(3.13,32))
    part = max((part-retrait_fpc).decompose(), key=lambda s:s.volume())
    vs, fs = surface(part)
    out = DOSSIER / ("support-antenne-" + ("gauche" if cote=="left" else "droit") + ".stl")
    ecrire_stl(out, (monde(vs)-ht)@hr, fs)
    cv, cf = lire_stl(out)
    # L'arrondi float32 du STL peut isoler un tétraèdre sous-micrométrique.
    imprimes = sorted(solide(cv,cf).decompose(), key=lambda p:p.volume(), reverse=True)
    if sum(p.volume() for p in imprimes[1:]) > .0001:
        raise ValueError(f"{nom} : le STL contient un fragment détaché")
    if len(imprimes) > 1:
        ecrire_stl(out, *surface(imprimes[0]))
        cv, cf = lire_stl(out)
    imprime = solide(cv,cf)
    piece = solide(local(cv@hr.T+ht),cf)
    plots = [M.cylinder(6,2.38,2.38,64).rotate((0,90,0)).translate((-62.25,10,z)) for z in (85.2,113.)]
    bbox = np.reshape(stock.bounding_box(), (2,3))
    zone = M.cube(bbox[1]-bbox[0]+8).translate(bbox[0]-4)
    interface = ((zone_coque("head_front_3dprint")+zone_coque("head_back_3dprint"))^zone).minkowski_sum(M.sphere(1,12))^stock
    perte = stock-piece
    origine = bbox[0]-1
    taille = np.ceil((bbox[1]+1-origine)/.2).astype(int)
    masques = [grille(g,origine,taille,.2) for g in plots]
    vers_coque = grille(interface,origine,taille,.2)
    cable = M.batch_boolean([M.hull_points(p) for p in contours],md.OpType.Add)
    return {"volume_initial_mm3":stock.volume(),"volume_final_mm3":piece.volume(),
            "jeu_fil_passage_mm":cable.min_gap(piece,8), "jeu_support_nappe_mm":piece.min_gap(fpc,5),
            "solides":len(imprime.decompose()),"etanche":piece.status() == md.Error.NoError,
            "volume_initial_plots_mm3":[(stock^g).volume() for g in plots],
            "perte_plots_mm3":[(perte^g).volume() for g in plots],
            "interface_coque_initiale_mm3":interface.volume(),"perte_interface_mm3":(perte^interface).volume(),
            "continuite_avant":chemins_matiere(stock,origine,taille,masques,vers_coque),
            "continuite_apres":chemins_matiere(piece,origine,taille,masques,vers_coque)}


if __name__ == "__main__":
    dirs = json.loads((DOSSIER/"ouvertures.json").read_bytes())
    bilan = {n:dessiner(n,c,dirs[n]) for n,c in (("JR15","left"),("JR17","right"))}
    (DOSSIER/"controle-supports.json").write_text(json.dumps(bilan,indent=2)+"\n", encoding="utf-8")
    print(bilan)
