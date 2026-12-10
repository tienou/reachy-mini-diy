"""Faisceau Ø9 sur les poses du prototype avec les douze chapes et les vis."""
from argparse import ArgumentParser
import numpy as np
from base_etude import ROOT, sauver
from champ import CACHE
from faisceau import mesurer
from jeu_faisceau import ControlePassage, Surface
from verifier import mj


class SurfacesChapes(ControlePassage):
    def __init__(self, modele):
        noms=[f"bielle_{i}_{bout}" for i in range(1,7) for bout in ("haut","bas","tige")]
        noms.extend(f"S{i}_adaptateur" for i in range(1,7))
        noms.extend(modele.geom(i).name for i in range(modele.ngeom) if modele.geom(i).name.startswith("K_"))
        noms.extend(["cou_chapes","couvercle_etage","head_front_3dprint","head_back_3dprint",
                     "makermind","servo2040_cablee","pi-axial","HP-support","Pi-support","Servo-support"])
        self.bornes={n:np.inf for n in noms}
        self.pieces=[(n,modele.geom(n).id,Surface(modele,modele.geom(n).id)) for n in noms]


def analyser(controle, longueur, azimut, elevation, decalage, echantillon, forme=None):
    m=mj.MjModel.from_xml_path(str(CACHE/(controle+".xml")))
    dossier=ROOT/"build/analyse-chapes-K"/controle
    surfaces=SurfacesChapes(m)
    with np.load(dossier/"poses.npz") as archive:
        poses=np.concatenate([archive[p] for p in archive])
    guides=np.array([[46.15,35.94,106.65],[45.15,42.14,113.35],[44.40,49.37,121.89]])
    d=mj.MjData(m);mj.mj_forward(m,d)
    # Le plan de 165 mm a été coté avec l'origine du corps à Z=34,8 mm.
    origine=1000*d.body("body_down_3dprint").xpos
    guides+=origine-np.array([-.000245997,0,34.8])+np.asarray(decalage)
    az,el=np.deg2rad([azimut,elevation])
    direction=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
    resultats=mesurer(m,poses[::echantillon],libre=longueur,cartes=True,surfaces=surfaces,
                      reprise_corps=guides,direction_boucle=direction,points_boucle=forme)
    resultats["guides_monde_initial_mm"]=guides.tolist()
    resultats["azimut_elevation_deg"]=[azimut,elevation]
    cle=f"faisceau-{longueur:g}-{azimut:g}-{elevation:g}-"+"-".join(f"{n:g}" for n in decalage)+f"-pas{echantillon}"
    if forme:
        resultats["forme_boucle"]=forme
        cle+="-"+"-".join(f"{n:g}" for n in forme)
    sauver(dossier/(cle+".json"),resultats)
    print(resultats["poses_impossibles"],min(surfaces.bornes.items(), key=lambda p:p[1]),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("controle")
    cli.add_argument("--longueur",type=float,default=165)
    cli.add_argument("--azimut",type=float,default=157.92)
    cli.add_argument("--elevation",type=float,default=-17.2)
    cli.add_argument("--decalage",type=float,nargs=3,default=(0.,0.,0.))
    cli.add_argument("--pas",type=int,default=1)
    cli.add_argument("--forme",type=float,nargs=3)
    args=cli.parse_args()
    analyser(args.controle,args.longueur,args.azimut,args.elevation,args.decalage,args.pas,args.forme)
