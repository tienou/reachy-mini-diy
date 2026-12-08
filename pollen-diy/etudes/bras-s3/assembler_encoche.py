"""Exporter les deux plaques dans leur repère STL et rejouer le cycle S3 sur la scène révisée."""
import json
import os
import shutil
import xml.etree.ElementTree as ET

import numpy as np

from encoche import CAO, SCENE, TRAVAIL, cordon, cycle_reference, encoche, repere_et_cycle
from cao import exporter
from poche_dht import lire_stl
from verifier import verifier


def construire():
    m, d, tr = repere_et_cycle()
    _, _, _, reserve = encoche(m, d, tr)
    torse = d.body("body_down_3dprint")
    rot = torse.xmat.reshape(3,3).T
    dans_corps = np.c_[rot, -1000*rot @ torse.xpos]
    outil = reserve.transform(dans_corps)
    sortie = TRAVAIL / "assemblage"
    sortie.mkdir(exist_ok=True)
    robot = ET.parse(SCENE.with_name("robot.xml"))
    support = robot.find("asset/mesh[@name='contreplaque_henge_servo']")
    # Partir des deux originaux de fabrication, dans le repère du corps.
    origine = CAO / "pieces/fixations"
    principale = "contreplaque_henge_servo-equipe.stl"
    volumes = {}
    for nom in [principale, "contreplaque-sans-retenue-radar.stl"]:
        avant = lire_stl(origine / nom)
        apres = avant - outil
        exporter(sortie/nom, apres)
        relue = lire_stl(sortie/nom)
        assert len(relue.decompose()) == 1
        perte = avant.volume()-relue.volume()
        assert 210 < perte < 218 and abs(relue.volume()-apres.volume()) < .02
        volumes[nom] = {"initial_mm3":avant.volume(), "retire_mm3":perte}
    for asset in robot.findall("./asset/*[@file]"):
        source = (SCENE.parent / asset.get("file")).resolve()
        asset.set("file", os.path.relpath(source,sortie).replace(os.sep,"/"))
    support.set("file",principale)
    route = json.loads((CAO.parent/"impression-mm/passage-dht22/fil-dht22.json").read_text("utf8"))
    fil = cordon(np.array(route["points_avec_extremites_mm"]), route["rayon_enveloppe_mm"])
    exporter(sortie/"fil-dht22-visualisation.stl",fil.transform(dans_corps))
    ET.SubElement(robot.find("asset"),"mesh",name="fil_option_dht22",file="fil-dht22-visualisation.stl",scale=".001 .001 .001")
    corps = robot.find(".//body[@name='body_down_3dprint']")
    ET.SubElement(corps,"geom",name="fil_option_dht22",mesh="fil_option_dht22",type="mesh",mass="0",group="1",
                  contype="0",conaffinity="0",rgba=".64 .16 .22 1")
    robot.write(sortie/"robot.xml",encoding="utf-8",xml_declaration=True)
    shutil.copyfile(SCENE,sortie/"scene.xml")
    cycle, bilan = [], {}
    verifier(cycle,True,str(sortie/"scene.xml"),bilan,[],pose_video=True)
    i,j = bilan["debut_descente"],bilan["debut_reveil"]
    with np.load(cycle_reference()) as reference:
        for phase,poses in {"descente":cycle[i:j],"levee":cycle[j:]}.items():
            np.testing.assert_allclose(poses,reference[phase],atol=1e-8,rtol=0)
    bilan["poses_par_phase"] = [j-i,len(cycle)-j]
    bilan["volumes"] = volumes
    bilan["trajectoires_identiques_a_1e-8"] = True
    (TRAVAIL/"cycle-encoche.json").write_text(json.dumps(bilan,indent=2)+"\n","utf8")


if __name__=="__main__":
    construire()
