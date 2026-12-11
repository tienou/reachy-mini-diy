"""Contrôle du collage et essais de raccourcissement axial du montage K (mm)."""
import argparse
import json
from pathlib import Path
import numpy as np
from essai_bague import ROOT, Etude, bvh, ecart


def controler(poses):
    etude = Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    pieces = {n: etude.fixe(n) for n in ("makermind", "bague_HP_K", "HP-vis", "paire_hp_colle", "pi-axial")}
    phases = {}
    essais = (0, .1, .125, .2, .5, 1, 2)
    with np.load(poses) as archive:
        for phase, qs in archive.items():
            trace = etude.trace(qs)
            # Une descente du mécanisme par rapport au Pi fixe équivaut
            # à tester le Pi plus haut dans le repère du mécanisme.
            v, f = pieces["pi-axial"]
            phases[phase] = {
                "poses": len(qs),
                "hp": {n: etude.minimum(trace, g) for n, g in pieces.items() if n != "pi-axial"},
                "pi_selon_reduction": {gain: etude.minimum(trace, (v+[0,0,gain], f)) for gain in essais},
            }
    pied = bvh(*etude.fixe("pied_etude"))
    henge = {}
    for nom in ("henge", "henge_connectique", "depart_henge_0", "depart_henge_1", "depart_henge_2"):
        v, f = etude.fixe(nom)
        henge[nom] = {"jeu_pied": ecart(pied,bvh(v,f)), "z_min": v[:,2].min()}
    return {"phases": phases, "henge": henge}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("poses", type=Path)
    p.add_argument("rapport", type=Path)
    args = p.parse_args()
    args.rapport.write_text(json.dumps(controler(args.poses), indent=2, ensure_ascii=False), encoding="utf-8")
