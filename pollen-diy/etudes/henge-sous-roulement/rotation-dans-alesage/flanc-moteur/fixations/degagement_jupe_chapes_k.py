"""Découper le passage des six bras sur les angles réellement parcourus."""
from argparse import ArgumentParser

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from base_etude import M, ROOT, sauver
from champ import CACHE
from cao import exporter, union
from poche_dht import lire_stl
from verifier import mj, geometrie, solide


def outil(scene, dossier):
    m = mj.MjModel.from_xml_path(str(scene))
    d = mj.MjData(m)
    mj.mj_kinematics(m, d)
    corps = d.body("body_down_3dprint")
    axes = Rotation.from_matrix(corps.xmat.reshape(3, 3)).inv()
    traces = np.load(dossier / "poses.npz")
    outils = []
    # Polyèdre circonscrit à une sphère de rayon 3,35 mm (marge de facettisation).
    points = np.asarray(M.sphere(1, 16).to_mesh().vert_properties)[:, :3]
    dilatation = points * (3.85 / min(-ConvexHull(points).equations[:, 3]))
    for i in range(1, 7):
        g = m.geom(f"S{i}_adaptateur").id
        b = m.geom_bodyid[g]
        v, faces = geometrie(m, g)
        bras = Rotation.from_matrix(d.xmat[b].reshape(3, 3))
        v = (v @ d.geom_xmat[g].reshape(3, 3).T + 1000*(d.geom_xpos[g]-d.xpos[b])) @ bras.as_matrix()
        forme = solide(v, faces)
        rotation = axes * bras
        position = axes.apply(d.xpos[b]-corps.xpos)*1000
        adr = m.jnt_qposadr[m.body_jntadr[b]]
        angles = np.concatenate([traces[p][:, adr] for p in traces])
        # Une enveloppe convexe par tranche de 12 mm. Chacune couvre toute
        # la course du servo, y compris les poses intermédiaires entre relevés.
        for start in range(-12, 48, 12):
            section, _ = forme.split_by_plane((1,0,0), start)
            _, section = section.split_by_plane((1,0,0), start+12)
            if section.is_empty():
                continue
            region = np.asarray(section.to_mesh().vert_properties)[:, :3]
            region = region[ConvexHull(region).vertices]
            nuage = []
            for a in np.linspace(angles.min(),angles.max(), max(2, int(np.ptp(angles)/.045)+2)):
                nuage.extend(position + rotation.apply(Rotation.from_euler("z",a).apply(region)))
            nuage = np.asarray(nuage)
            contour = nuage[ConvexHull(nuage).vertices]
            outils.append(M.hull_points((contour[:,None,:]+dilatation).reshape(-1,3)))
    return union(outils)


def decouper(tag):
    import xml.etree.ElementTree as ET
    from base_etude import d, setpose, poses
    dossier = ROOT / "build/analyse-chapes-K" / tag
    scene = CACHE / (tag+".xml")
    coupe = outil(scene,dossier)
    paroi = lire_stl(CACHE/"paroi-languette-pollen.stl")
    chute = paroi ^ coupe
    fini = paroi - coupe
    setpose(poses["repos"][0])
    corps = d.body("body_down_3dprint")
    repere = np.c_[corps.xmat.reshape(3,3),1000*corps.xpos]
    jupe = lire_stl(CACHE/"jupe.stl")
    from languettes import outil_corps
    jupe = jupe - outil_corps().transform(repere)
    nouvelle = jupe - coupe.transform(repere)
    print("Retrait paroi et jupe",chute.volume(),jupe.volume()-nouvelle.volume(),flush=True)
    stats = dict(volume_retire_mm3=chute.volume(), composantes=len(fini.decompose()),
                 composantes_jupe=len(nouvelle.decompose()), volume_jupe_retire_mm3=jupe.volume()-nouvelle.volume())
    for nom in ("HP","Pi","Servo"):
        stats["retrait_support_"+nom+"_mm"] = chute.min_gap(lire_stl(CACHE/(nom+"-support-corps.stl")),20)
    sauver(dossier/"jupe.json",stats)
    assert abs(chute.volume()-stats["volume_jupe_retire_mm3"]) < 1 and len(nouvelle.decompose()) == 1
    exporter(dossier/"jupe-prototype.stl",nouvelle.translate([0.,0.,-nouvelle.bounding_box()[2]]))
    exporter(dossier/"paroi-corps.stl",fini)
    exporter(dossier/"volume-retrait.stl",chute)
    sc=ET.parse(scene); inc=sc.find("include");ro=ET.parse(CACHE/inc.get("file"))
    ro.find("./asset/mesh[@name='paroi_poche']").set("file",str(dossier/"paroi-corps.stl"))
    nom = "jupe-"+tag
    ro.write(CACHE/(nom+"-robot.xml"),encoding="utf-8")
    inc.set("file",nom+"-robot.xml")
    sc.write(CACHE/(nom+".xml"),encoding="utf-8")
    print(stats,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("tag")
    decouper(cli.parse_args().tag)
