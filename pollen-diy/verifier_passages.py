"""Relire le plan livré et contrôler l'enveloppe des fils dans les volumes occupés."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree
from pf5 import renseigner_raccords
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
    for t in traces:
        t["sorties_prises_mm"] = np.asarray([SORTIES[t["de"]], SORTIES[t["vers"]]]).tolist()
        renseigner_raccords(t)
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
        if t["de"] in ("Q2", "F1 sortie", "Henge", "LED", "JR 3", "JR 5", "JR 7", "JR 9", "JR 11", "JR 13") or t["vers"] == "USB Servo" or t["jeu_cellules_fixes_mm"] <= 0:
            mesure = mesurer_sur_maillages(modele,neutre,t)
            t["controle_maillages"] = mesure
            t["jeu_fixe_verifie_mm"] = mesure["jeu_maillages_mm"]
            cible = {("JR 5", "S3"): "body_down_3dprint", ("LED", "Henge"): "body_turning_3dprint"}.get((t["de"], t["vers"]))
            if cible:
                # Inclure les deux approches rectilignes vers les repères des prises.
                # Le contrôle général des branches porte sur la gaine libre entre les fiches.
                points = [SORTIES[t["de"]], *t["points_mm"], SORTIES[t["vers"]]]
                complet = mesurer_sur_maillages(modele, neutre, dict(t, points_mm=points))
                # L'absence d'une pièce à moins de 6 mm borne aussi son jeu,
                # à condition que sa géométrie soit présente dans la scène.
                if not any((modele.geom(g).name or modele.mesh(modele.geom_dataid[g]).name) == cible
                           for g in range(1, modele.ngeom) if modele.geom_dataid[g] >= 0 and modele.geom_group[g] != 3):
                    raise ValueError(f"Maillage introuvable pour le contrôle de {t['de']} : {cible}")
                mesure["jeu_cible_avec_approches_mm"] = complet["par_piece_mm"].get(cible, 6.)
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
    corps_pts=np.concatenate([t["points_mm"] + t.get("raccord_ext_mm", []) for t in corps])
    tete_pts=(np.concatenate([t["points_mm"] for t in tete])-origine)@R
    arbre=cKDTree(corps_pts)
    def enveloppe(lignes):
        return max(t["rayon_enveloppe_mm"]+np.linalg.norm(np.diff(t["points_mm"] + t.get("raccord_ext_mm", []),axis=0),axis=1).max()/2 for t in lignes)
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
    nuages_gaine = nuages(m)
    mesurer_jeux(traces,nuages_gaine)
    from raccord_ext import verifier_raccord, verifier_sortie_usb
    raccord_ext = verifier_raccord(traces, m, nuages_gaine)
    raccord_usb = verifier_sortie_usb(traces, m, nuages_gaine)
    jeux=minimums(traces)
    dyn=cycle_corps_tete(traces,m)
    par_servo = {t["vers"]: t["controle_maillages"]["par_piece_mm"]
                 for t in traces if t["vers"] in ("S5", "S6")}
    voyant = next(t for t in traces if (t["de"], t["vers"]) == ("LED", "Henge"))
    s3 = next(t for t in traces if (t["de"], t["vers"]) == ("JR 5", "S3"))
    q2 = next(t for t in traces if t["de"] == "Q2" and t["vers"] == "bornier")
    for phase in dyn.values():
        # Le plateau appartient au pied, le Henge et son connecteur au torse comme S6.
        derive = phase["perte_max_jeu_entre_fils_lacet_mm"]
        # Appliquer aussi au câble souple la réserve de rotation entre le corps et le pied.
        coque = s3["controle_maillages"]["jeu_cible_avec_approches_mm"]
        phase["s3_coque_inferieure_mm"] = float(np.floor((coque-derive)*100)/100)
        plateau = voyant["controle_maillages"]["jeu_cible_avec_approches_mm"]
        phase["voyant_plateau_mm"] = float(np.floor((plateau-derive)*100)/100)
        phase["s5_plateau_mm"] = float(np.floor((par_servo["S5"]["body_turning_3dprint"]-derive)*100)/100)
        q2_coque = q2["controle_maillages"]["par_piece_mm"]["body_down_3dprint"]
        phase["q2_coque_inferieure_mm"] = float(np.floor((q2_coque-derive)*100)/100)
        phase["q2_sortie_ext_trajet_libre_mm"] = q2["controle_maillages"]["par_piece_mm"]["sortie_bornier_servo"]
        phase["s6_haut_parleur_mm"] = float(np.floor((par_servo["S6"]["hp_5w_gabarit"]-derive)*100)/100)
        phase["s6_contreplaque_mm"] = par_servo["S6"]["contreplaque_henge_servo"]
        phase["s6_henge_mm"] = par_servo["S6"]["henge"]
        phase["s6_connectique_mm"] = par_servo["S6"]["henge_connectique"]
    gaine=min(t["jeu_gaine_cycle_gestes_mm"] for t in traces)
    jr = next(t for t in traces if t['de']=='JR 13')
    jr_cycle = jr['jeu_fixe_verifie_mm'] - max(v['perte_max_jeu_entre_fils_lacet_mm'] for v in dyn.values())
    print('JR 13',jr_cycle,jeux,"gaine",gaine,dyn,flush=True)
    if options.bilan:
        donnees={"branches":len(traces),"paires_validees_hors_terminaisons":len(traces)*(len(traces)-1)//2,
                 **jeux,"jr13":jr["controle_maillages"],"jr13_borne_cycle_mm":float(np.floor(jr_cycle*100)/100),
                 "grille_minimum_brut_mm":min(t["jeu_cellules_fixes_mm"] for t in traces),
                 "jeu_gaine_vers_branches_mm":gaine,"cycle_corps_tete":dyn,"raccord_ext":raccord_ext, "raccord_usb":raccord_usb,
                 "zone_terminaison_commune_mm":12,"pas_grille_obstacles_mm":PAS,
                 "reprise_basse_commune_mm":12,"longueur_gaine_jusqua_bride_mm":165,
                 "approche_max_connecteur_mm":max(max(t["approche_depart_mm"],t["approche_arrivee_mm"]) for t in traces)}
        options.bilan.write_text(json.dumps(donnees,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if options.rapport: options.rapport.write_text(json.dumps(traces,ensure_ascii=False)+"\n",encoding="utf-8")
    if (raccord_usb["raccord_vers_fixes_mm"] < 3 or min(raccord_usb["raccord_vers_mobiles_mm"].values()) < 3
        or raccord_usb["toutes_branches_avec_raccords_mm"] < .87 or raccord_usb["raccord_vers_gaine_mm"] < 5.13):
        raise ValueError(f"Jeu insuffisant sur la sortie USB : {raccord_usb}")
    seuils_cycle = {
        "s3_coque_inferieure_mm": 3., "voyant_plateau_mm": 3.,
        "q2_coque_inferieure_mm": 3.35, "s6_contreplaque_mm": 3.47,
        "q2_sortie_ext_trajet_libre_mm": 3., "s6_haut_parleur_mm": 3.45,
        "s5_plateau_mm": 3.92, "s6_henge_mm": 3.16, "s6_connectique_mm": 4.04,
    }
    for nom, phase in dyn.items():
        for cle, seuil in seuils_cycle.items():
            if phase[cle] < seuil:
                raise SystemExit(f"{nom}, {cle} : {phase[cle]} mm pour {seuil} mm requis")
    if (raccord_ext["jeu_jusqu_au_repere_mm"] < 3. or min(raccord_ext["jeu_mobiles_par_mouvement_mm"].values()) < 3.
        or min(raccord_ext["q2_vers_biellette_2_mm"].values()) < 3.
        or min(raccord_ext["boitier_vers_biellette_2_mm"].values()) < 3.
        or raccord_ext["jeu_autres_maillages_au_neutre_borne_mm"] < 3 or raccord_ext["jeu_autres_fils_au_neutre_borne_mm"] < 1.04
        or raccord_ext["jeu_gaine_cycle_gestes_mm"] < 5.13):
        raise SystemExit(f"Jeu insuffisant sur le raccord EXT : {raccord_ext}")
    raise SystemExit(jr_cycle < 3.11 or any(v <= 0 for v in jeux.values()) or gaine < 5.13
                     or jeux["jeu_entre_branches_borne_mm"] < .87 or any(
                         x["jeu_corps_tete_borne_mm"] <= 0 or
                         x["perte_max_jeu_entre_fils_lacet_mm"] >= jeux["jeu_entre_branches_borne_mm"]
                         for x in dyn.values()))
