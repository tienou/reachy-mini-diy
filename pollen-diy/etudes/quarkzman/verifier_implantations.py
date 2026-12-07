"""Étude des implantations, avec enveloppe cylindrique pour le boîtier coté de 46 mm."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER.parents[1]))
from cao import M, tube, union
from verifier import ICI, geometrie, mj, monde, solide

SEUIL = 8.0
BRANCHES = {"PD": ("PD", "F1"), "Q1": ("F1 sortie", "Q1"),
            "Henge": ("Henge", "F2"), "Q2": ("F2 sortie", "Q2")}


def boitiers(h):
    angle = np.deg2rad(h["inclinaison_deg"])
    lacet = np.deg2rad(h.get("lacet_deg",0.))
    diam = h["diametre_max_mm"]
    for sens, repere in [(1, "F1"), (-1, "F2")]:
        demi_axe = h["longueur_mm"] / 2 * np.array([np.cos(angle)*np.cos(lacet), sens*np.cos(angle)*np.sin(lacet), np.sin(angle)])
        c = np.array([h["centre_x_mm"], sens*h["decalage_y_mm"], h["centre_z_mm"]])
        # Hypothèse de trois tronçons coaxiaux. Surdimensionner les polygones
        # pour contenir la section circulaire également entre leurs sommets.
        if h.get("profil_image"):
            axe = demi_axe / np.linalg.norm(demi_axe)
            yield repere, union(tube(c-axe*demi, c+axe*demi, rayon/np.cos(np.pi/64))
                                for longueur,diametre in h["troncons_longueur_diametre_mm"]
                                for demi,rayon in [(longueur/2, diametre/2)])
            continue
        if h.get("enveloppe_cylindrique"):
            yield repere, tube(c-demi_axe, c+demi_axe, diam/(2*np.cos(np.pi/64)))
            continue
        yield repere, union(tube(c-f*demi_axe, c+f*demi_axe, r/np.cos(np.pi/64))
                            for f,r in [(1.,4.), (.62,.43*diam), (.23,diam/2)])


def sphere_unitaire():
    sphere = M.sphere(1,24)
    mesh = sphere.to_mesh64()
    a,b,c = np.moveaxis(mesh.vert_properties[mesh.tri_verts,:3], 1, 0)
    normales = np.cross(b-a,c-a)
    return sphere.scale(1 / min(abs((normales*a).sum(axis=1)) / np.linalg.norm(normales,axis=1)))


def gaine(points, rayon, bille):
    sph = bille.scale(rayon)
    sections = [sph.translate(point) for point in points]
    return union(M.batch_hull([a,b]) for a,b in zip(sections,sections[1:]))


def mesurer():
    traces = {(t["de"],t["vers"]):t for t in json.loads((ICI/"passages-branches.json").read_text("utf8"))}
    modele = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d = mj.MjData(modele)
    mj.mj_forward(modele,d)
    maillages = {}
    pied = modele.body("body_foot_3dprint").id
    corps = modele.body("body_down_3dprint").id
    for i in range(1,modele.ngeom):
        if modele.geom_group[i]==3:
            continue
        nom = modele.geom(i).name or modele.mesh(modele.geom_dataid[i]).name
        if nom.startswith(("porte-fusible","platine-amovible-fusible")):
            continue
        v,faces = geometrie(modele,i)
        v = monde(d,i,v)
        if v[:,2].min()<54:
            maillages[nom]=(solide(v,faces),modele.geom_bodyid[i])
    assert maillages["bearing_6012zz"][1]==pied
    def repere():
        rotation = d.xmat[pied].reshape(3,3).T
        return rotation @ d.xmat[corps].reshape(3,3), rotation @ (d.xpos[corps]-d.xpos[pied])*1000
    rot,org=repere()
    bille=sphere_unitaire()
    hypotheses=json.loads((DOSSIER/"hypotheses.json").read_text("utf8"))
    bilan={}
    for longueur,h in hypotheses.items():
        boites=dict(boitiers(h))
        fils={}
        nouveaux={}
        for nom,pts in h["raccords"].items():
            t=traces[BRANCHES[nom]]
            tout=np.array([t["sorties_prises_mm"][0],*t["points_mm"],t["sorties_prises_mm"][1]])
            if t["de"]==nom:
                tout=tout[::-1]
            joint=np.flatnonzero(np.max(abs(tout-pts[-1]),axis=1)<.0001)
            if not len(joint):
                raise ValueError(f"La branche {nom} a changé")
            queue=tout[joint[-1]:]
            nouveaux[nom]=gaine(pts,1.55,bille)
            fils[nom]=nouveaux[nom] + (gaine(queue,t["rayon_enveloppe_mm"],bille) if len(queue)>1 else M())
        modules={**boites,**fils}
        roulement=maillages["bearing_6012zz"][0]
        gardes={n:mesh.min_gap(roulement,SEUIL) for n,mesh in modules.items()}
        pleins = dict(boitiers(dict(h,profil_image=False,enveloppe_cylindrique=True))) if longueur == "46" else {}
        gardes_pleins = {n:round(mesh.min_gap(roulement,SEUIL),3) for n,mesh in pleins.items()}
        gardes_pied={n:round(mesh.min_gap(maillages["body_foot_3dprint"][0],SEUIL),3) for n,mesh in modules.items()}
        voisins={}
        # Mesurer les nouvelles parties des quatre fils. Le contact d'un fil
        # avec sa propre terminaison électrique est attendu.
        for n,mesh in {**boites,**nouveaux}.items():
            controle={piece:round(mesh.min_gap(obj,SEUIL),3) for piece,(obj,_) in maillages.items()
                      if np.all(np.array(obj.bounding_box()[:3])<=np.array(mesh.bounding_box()[3:])+4)
                      and np.all(np.array(obj.bounding_box()[3:])>=np.array(mesh.bounding_box()[:3])-4)}
            voisins[n]={p:v for p,v in controle.items() if v<3}
        # Vérifier les nouvelles portions contre les autres câbles aux passages voisins.
        autres_cables = {}
        for cle,t in traces.items():
            if cle in BRANCHES.values(): continue
            points = np.array([t["sorties_prises_mm"][0],*t["points_mm"],t["sorties_prises_mm"][1]])
            rayon = t["rayon_enveloppe_mm"]
            bas=np.minimum(points[:-1],points[1:])
            haut=np.maximum(points[:-1],points[1:])
            for n,volume in {**boites,**nouveaux}.items():
                limites=np.array(volume.bounding_box())
                ids=np.flatnonzero(((bas < limites[3:]+rayon+2).all(axis=1)) &
                                   ((haut > limites[:3]-rayon-2).all(axis=1)))
                if not len(ids): continue
                groupes=np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)
                distance=min(volume.min_gap(gaine(points[g[0]:g[-1]+2],rayon,bille),SEUIL) for g in groupes)
                if distance<2: autres_cables[n+" / "+" → ".join(cle)]=round(distance,3)
        entre_fils={a+"/"+b:round(fils[a].min_gap(fils[b],SEUIL),3) for a,b in itertools.combinations(fils,2)}
        # Borne du déplacement de tout point de câble entre le repère du pied
        # et le torse. Le maximum d'une norme sur la boîte est atteint à un sommet.
        bounds=np.array([obj.bounding_box() for obj in fils.values()])
        coins=np.array(list(itertools.product(*zip(bounds[:,:3].min(axis=0),bounds[:,3:].max(axis=0)))))
        locaux=(coins-org)@rot
        phases={}
        cycle = DOSSIER/"cycle-46.npz" if longueur == "46" else ICI.parent/"simulation/cycle_pollen.npz"
        with np.load(cycle) as archive:
            for phase in ("descente","levee"):
                derive=0.
                for pose in archive[phase]:
                    d.qpos[:]=pose
                    mj.mj_kinematics(modele,d)
                    r,p=repere()
                    derive=max(derive,np.linalg.norm(locaux@r.T+p-coins,axis=1).max())
                phases[phase]={"poses":len(archive[phase]),
                               "deplacement_relatif_max_mm":float(np.ceil(derive*1000)/1000),
                               "jeu_roulement_borne_mm":{k:float(np.floor((v-(derive if k in fils else 0))*1000)/1000) for k,v in gardes.items()}}
        bilan[longueur]={"phases":phases,"cylindre_plein_jeu_roulement_mm":gardes_pleins,"jeu_pied_neutre_mm":gardes_pied,
                         "obstacles_a_moins_de_3_mm_au_neutre":voisins,"autres_cables_a_moins_de_2_mm_au_neutre":autres_cables, "entre_quatre_fils_au_neutre_mm":entre_fils}
    return bilan


if __name__=="__main__":
    (DOSSIER/"mesures.json").write_text(json.dumps(mesurer(),ensure_ascii=False,indent=2)+"\n","utf8")
