"""Déporter la cassette DHT22 côté intérieur, en conservant la grille et la peau Pollen."""
import json
import numpy as np
from adapter import CAO, ICI
from cao import M, boite, exporter, union
from capteurs import axe, Emplacement, pieces as options
from verifier import mj, geometrie, monde, solide

# Repère de la cassette : x vers la peau, y tangentiel, z vertical.
DELTA = np.array([-1., 7., 0.])
TRANSITION = (8., 15.)

def lire_stl(path):
    dtype = np.dtype([("n", "<f4", 3), ("p", "<f4", (3,3)), ("a", "<u2")])
    triangles = np.fromfile(path, dtype=dtype, offset=84)["p"].reshape(-1,3)
    return solide(triangles, np.arange(len(triangles)).reshape(-1,3))

def reculer_couvercle(robot, sortie):
    assets = robot.find("asset")
    def asset_de(nom):
        return assets.find(f"mesh[@name='{nom}']")
    def lire(nom):
        return lire_stl(sortie / asset_de(nom).get("file"))
    coque = lire("body_top_3dprint")
    capteur = lire("DHT22-options")
    couvercle = lire("couvercle_DHT-options")
    m = mj.MjModel.from_xml_path(str(CAO/"scene-reference.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    g = next(i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and m.mesh(m.geom_dataid[i]).name=="body_top_3dprint")
    v,f = geometrie(m,g)
    peau = solide(monde(d,g,v),f)
    # Reconstruire les deux autres options par le générateur du projet.
    autres = options(peau, {"ld2450","ltr303"})[2]
    rep = Emplacement(peau,150,105,17,26,23)
    def troncons(forme):
        a,b = TRANSITION
        # Découper avant de cisailler : les sections de rupture doivent exister
        # dans le maillage. Chaque transformation est ensuite exactement affine.
        def tranche(lo,hi):
            return forme ^ boite([lo,-35,-25],[hi,35,25])
        pente = -DELTA/(b-a)
        r = np.eye(3)
        r[:,0] += pente
        return union([tranche(-3,a).translate(DELTA),
                      tranche(a,b).transform(np.c_[r,-b*pente]),
                      tranche(b,35)])
    cadre = boite([0,-10,-18],[34,10,16])-boite([-1,-8.3,-16.3],[35,8.3,14.3])
    for y in (-12,12):
        cadre += axe(0,28,y,0,3)
        cadre -= axe(-1,5.4,y,0,1.04)
    cadre_revise = rep.placer(troncons(cadre) ^ rep.peau(1.0))
    fentes = union([rep.placer(M.batch_hull([axe(0,40,y,z,.6) for y in (-4.4,4.4)]))
                    for z in (-6,0,6)])
    nouvelle = (autres+cadre_revise)-fentes
    delta = rep.rotation@DELTA
    capteur = capteur.translate(delta)
    couvercle = couvercle.translate(delta)
    # Le support neuf doit se trouver à l'intérieur de la peau initiale.
    # Les retraits et ajouts doivent être confinés à la poche du DHT22.
    diff = (nouvelle-coque)+(coque-nouvelle)
    distant = diff - rep.placer(boite([-3,-17,-20],[32,24,19]))
    mesures = dict(translation_locale_mm=DELTA.tolist(), distance_capteur_paroi_native_mm=capteur.min_gap(peau,20),
        volume_capteur_dans_coque_mm3=abs((capteur ^ nouvelle).volume()),
        volume_couvercle_dans_coque_mm3=abs((couvercle ^ nouvelle).volume()),
        volume_modifie_hors_poche_mm3=abs(distant.volume()),
        volume_modifie_dans_peau_existante_hors_fentes_mm3=abs((diff ^ (peau-fentes)).volume()),
        pieces_coque=len(nouvelle.decompose()))
    if (mesures["volume_capteur_dans_coque_mm3"]>.01 or mesures["volume_couvercle_dans_coque_mm3"]>.01
            or mesures["volume_modifie_hors_poche_mm3"]>.05 or mesures["volume_modifie_dans_peau_existante_hors_fentes_mm3"]>.05
            or mesures["pieces_coque"]!=len(coque.decompose())):
        raise ValueError(mesures)
    for nom, piece in [("body_top_3dprint",nouvelle),("DHT22-options",capteur),("couvercle_DHT-options",couvercle)]:
        path = sortie/(nom+".stl")
        exporter(path, piece)
        asset_de(nom).set("file",path.name)
    (ICI/"coque-S3-poche-DHT22.stl").write_bytes((sortie/"body_top_3dprint.stl").read_bytes())
    (sortie/"retouche-coque.json").write_text(json.dumps(mesures,indent=2)+"\n", encoding="utf-8")


def monter_cassette_avant(robot, sortie):
    """Exporter les trois maillages depuis la peau de référence, au neutre."""
    m = mj.MjModel.from_xml_path(str(CAO / "scene-reference.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    g = next(i for i in range(m.ngeom) if m.geom_dataid[i] >= 0
             and m.mesh(m.geom_dataid[i]).name == "body_top_3dprint")
    v, f = geometrie(m, g)
    peau = solide(v, f).transform(np.c_[d.geom_xmat[g].reshape(3, 3), 1000*d.geom_xpos[g]])
    _, _, coque, _, composants, _, _ = options(peau, {"dht22", "ld2450", "ltr303"})
    for nom, piece in [("body_top_3dprint", coque), ("DHT22-options", composants["DHT22"]),
                       ("couvercle_DHT-options", composants["couvercle DHT"])]:
        fichier = sortie / (nom + ".stl")
        exporter(fichier, piece)
        robot.find(f"asset/mesh[@name='{nom}']").set("file", fichier.name)
