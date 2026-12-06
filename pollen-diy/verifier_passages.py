"""Relire le plan livré et contrôler l'enveloppe des fils dans les volumes occupés."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree
from controle_branches import mesurer
from passage_branches import PAS, ORIGINE, SORTIES, ROUTES, espace, balayage, ICI, mj


class CellulesOccupees:
    def __init__(self,champ):
        self.masque=champ<=0
        surface=self.masque & ~binary_erosion(self.masque)
        self.centres=ORIGINE+PAS*np.argwhere(surface)
        self.arbre=cKDTree(self.centres)
    def distances(self,points):
        # Inclure tout voxel susceptible de battre le plus proche centre. La
        # distance point-boîte tient compte de l'orientation de chaque paroi.
        distances,_=self.arbre.query(points)
        voisins=self.arbre.query_ball_point(points,distances+np.sqrt(3)*PAS/2+1e-8)
        comptes=np.fromiter(map(len,voisins),int,count=len(points))
        ids=np.repeat(np.arange(len(points)),comptes)
        delta=np.maximum(0,np.abs(self.centres[np.concatenate(voisins)]-points[ids])-PAS/2)
        minimum=np.full(len(points),np.inf)
        np.minimum.at(minimum,ids,np.linalg.norm(delta,axis=1))
        dedans=self.masque[tuple(np.rint((points-ORIGINE)/PAS).astype(int).T)]
        minimum[dedans]=0
        return minimum


def verifier_routes(traces,fixe,mobile):
    if [(t["de"],t["vers"],t["rayon_enveloppe_mm"]) for t in traces]!=list(ROUTES):
        raise ValueError("Le nom, le diamètre ou le nombre des liaisons a changé.")
    champ=np.minimum(fixe,mobile-1.)
    mesurer(traces,champ,ORIGINE,PAS,SORTIES)
    if any(max(t["approche_depart_mm"],t["approche_arrivee_mm"])>14 for t in traces):
        raise ValueError("Raccord terminal hors de portée.")
    surfaces=CellulesOccupees(fixe),CellulesOccupees(mobile)
    for t in traces:
        p=np.array(t["points_mm"])
        segments=np.diff(p,axis=0)
        longueurs=np.linalg.norm(segments,axis=1)
        n=max(1,int(np.ceil(longueurs.max()/.20)))
        points=(p[:-1,None]+np.linspace(0,1,n+1)[None,:,None]*segments[:,None]).reshape(-1,3)
        for cle,surface,reserve in zip(("jeu_cellules_fixes_mm","jeu_cellules_balayees_mm"),surfaces,(0.,1.)):
            e=np.concatenate([surface.distances(chunk) for chunk in np.array_split(points,max(1,len(points)//300+1))])
            borne=np.min(e.reshape(-1,n+1).min(axis=1)-longueurs/(2*n))-t["rayon_enveloppe_mm"]-reserve
            t[cle]=float(np.floor(borne*100)/100)
    # Les cellules de 1,5 mm débordent des arêtes obliques. Contrôler JR 13
    # et toute alerte de grille par la distance continue aux solides réimportés.
    from jeu_jr13 import mesurer_sur_maillages
    modele = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    neutre = mj.MjData(modele)
    mj.mj_forward(modele,neutre)
    for t in traces:
        t["jeu_fixe_verifie_mm"] = t["jeu_cellules_fixes_mm"]
        t.pop("controle_maillages",None)
        if t["de"] in ("JR 3", "JR 13") or t["jeu_cellules_fixes_mm"] <= 0:
            mesure = mesurer_sur_maillages(modele,neutre,t)
            t["controle_maillages"] = mesure
            t["jeu_fixe_verifie_mm"] = mesure["jeu_maillages_mm"]
    return traces


def cycle_corps_tete(traces,modele):
    """Séparation des deux ensembles de fils sur chaque pose du cycle de sommeil."""
    donnees=mj.MjData(modele);mj.mj_forward(modele,donnees)
    def repere(n):
        b=donnees.body(n)
        return b.xpos.copy()*1000,b.xmat.reshape(3,3).copy()
    origine,R=repere("xl_330")
    base,B=repere("body_down_3dprint")
    corps=[t for t in traces if t["de"]!="jonction tête"]
    tete=[t for t in traces if t["de"]=="jonction tête"]
    corps_pts=np.concatenate([t["points_mm"] for t in corps])
    tete_pts=(np.concatenate([t["points_mm"] for t in tete])-origine)@R
    arbre=cKDTree(corps_pts)
    def enveloppe(lignes):
        return max(t["rayon_enveloppe_mm"]+np.linalg.norm(np.diff(t["points_mm"],axis=0),axis=1).max()/2 for t in lignes)
    reserve=enveloppe(corps)+enveloppe(tete)
    rayon=np.linalg.norm((corps_pts-base)[:,:2],axis=1).max()
    resultats={}
    with np.load(ICI.parent/"simulation/cycle_pollen.npz") as archive:
        for nom in ("descente","levee"):
            e=np.inf
            rotation=0.
            for pose in archive[nom]:
                donnees.qpos[:]=pose
                mj.mj_kinematics(modele,donnees)
                origine2,R2=repere("xl_330");base2,B2=repere("body_down_3dprint")
                rel=((tete_pts@R2.T+origine2-base2)@B2)@B.T+base
                e=min(e,arbre.query(rel)[0].min()-reserve)
                rotation=max(rotation,abs(pose[modele.jnt_qposadr[modele.joint("yaw_body").id]]))
            # Les liaisons pied-corps peuvent suivre une fraction de la
            # rotation du torse dans la réserve de torsion.
            derive=2*rayon*np.sin(rotation/2)
            resultats[nom]={"poses":len(archive[nom]),"jeu_corps_tete_borne_mm":float(np.floor((e-derive)*100)/100),
                            "perte_max_jeu_entre_fils_lacet_mm":float(np.ceil(2*derive*1000)/1000)}
    return resultats


def minimums(traces):
    return {cle:min(t[cle] for t in traces) for cle in
            ("jeu_entre_branches_borne_mm","jeu_fixe_verifie_mm","jeu_cellules_balayees_mm")}


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--traces",type=Path,default=ICI/"passages-branches.json")
    args.add_argument("--rapport",type=Path)
    args.add_argument("--bilan",type=Path)
    options=args.parse_args()
    traces=json.loads(options.traces.read_text(encoding="utf-8"))
    m=mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d=mj.MjData(m);mj.mj_forward(m,d)
    verifier_routes(traces,espace(m,d),balayage(m,d))
    from balayage_gaine import mesurer_jeux, nuages
    mesurer_jeux(traces,nuages(m))
    jeux=minimums(traces)
    dyn=cycle_corps_tete(traces,m)
    gaine=min(t["jeu_gaine_cycle_gestes_mm"] for t in traces)
    jr = next(t for t in traces if t['de']=='JR 13')
    jr_cycle = jr['jeu_fixe_verifie_mm'] - max(v['perte_max_jeu_entre_fils_lacet_mm'] for v in dyn.values())
    print('JR 13',jr_cycle,jeux,"gaine",gaine,dyn,flush=True)
    if options.bilan:
        donnees={"branches":len(traces),"paires_validees_hors_terminaisons":len(traces)*(len(traces)-1)//2,
                 **jeux,"jr13":jr["controle_maillages"],"jr13_borne_cycle_mm":float(np.floor(jr_cycle*100)/100),
                 "grille_minimum_brut_mm":min(t["jeu_cellules_fixes_mm"] for t in traces),
                 "jeu_gaine_vers_branches_mm":gaine,"cycle_corps_tete":dyn,
                 "zone_terminaison_commune_mm":12,"pas_grille_obstacles_mm":PAS,
                 "reprise_basse_commune_mm":12,"longueur_gaine_jusqua_bride_mm":165,
                 "approche_max_connecteur_mm":max(max(t["approche_depart_mm"],t["approche_arrivee_mm"]) for t in traces)}
        options.bilan.write_text(json.dumps(donnees,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if options.rapport: options.rapport.write_text(json.dumps(traces,ensure_ascii=False)+"\n",encoding="utf-8")
    raise SystemExit(jr_cycle<3 or any(v<=0 for v in jeux.values()) or gaine<3 or any(
        x["jeu_corps_tete_borne_mm"]<=0 or x["perte_max_jeu_entre_fils_lacet_mm"]>=jeux["jeu_entre_branches_borne_mm"] for x in dyn.values()))
