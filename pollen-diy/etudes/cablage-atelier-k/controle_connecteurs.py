"""Distances FCL sur les prolongements, hors contacts intentionnels aux prises."""
import json
import numpy as np
from routage_connecteurs import ROOT, HERE, BUILD, DEST, POSES, Etude, TORSO
from essai_bague import mj, bvh, ecart, geometrie


def enveloppe(points,rayon,prise=None,normales=None):
    # Polygone circonscrit au câble ; le diamètre JR inclut son orientation libre.
    p=np.asarray(points)
    tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    plat=prise is not None and prise.startswith("JR")
    x=np.array([-.458,.8889,.0071]) if plat else np.eye(3)[np.argmin(abs(tangent[0]))]
    if normales is not None:
        normales = np.asarray(normales, dtype=float)
        if not plat or normales.shape != p.shape or not np.isfinite(normales).all():
            raise ValueError(f"Orientations du cordon {prise} incompatibles avec son trajet")
        normales = normales - tangent * np.sum(normales * tangent, axis=1)[:, None]
        norme = np.linalg.norm(normales, axis=1)
        if norme.min() < .99:
            raise ValueError(f"Orientation de section incohérente pour {prise}")
        normales /= norme[:, None]
    anneaux=[]
    angles=np.arange(20)*np.pi/10
    for i,(centre,t) in enumerate(zip(p,tangent)):
        x=x-t*(t@x)
        x/=np.linalg.norm(x)
        y=np.cross(t,x)
        if plat:
            # La largeur est verticale à la sortie des broches. Transport parallèle
            # du plat, puis mise à plat progressive à l'entrée du plateau.
            normal=x
            if prise=="JR13" and i>len(p)*.65:
                vertical=np.array([0.,0.,1.])-t*t[2]
                vertical/=max(np.linalg.norm(vertical),1.e-9)
                if vertical@x<0:
                    vertical=-vertical
                poids=min(1.,(i/len(p)-.65)/.25)
                normal=(1-poids)*x+poids*vertical
                normal/=np.linalg.norm(normal)
            if prise in ("JR15","JR17") and p[-1,2]<170 and i>len(p)-19:
                voie=np.array([.15,.72,-.67])
                voie-=t*(voie@t)
                voie/=max(np.linalg.norm(voie),1.e-9)
                if voie@x<0: voie=-voie
                poids=min(1.,(i-len(p)+19)/14)
                normal=(1-poids)*x+poids*voie
                normal/=np.linalg.norm(normal)
            if normales is not None:
                normal = normales[i]
            largeur=np.cross(t,normal)
            anneaux.append([centre+a*1.025*normal+b*3.625*largeur for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))])
        else:
            anneaux.append(centre+rayon/np.cos(np.pi/20)*(np.cos(angles)[:,None]*x+np.sin(angles)[:,None]*y))
    taille=len(anneaux[0])
    faces=[]
    for i in range(len(p)-1):
        for j in range(taille):
            a=taille*i+j;b=taille*i+(j+1)%taille
            faces.extend([[a,b,b+taille],[a,b+taille,a+taille]])
    end=taille*(len(p)-1)
    for j in range(1,taille-1):
        faces.extend([[0,j+1,j],[end,end+j,end+j+1]])
    return np.vstack(anneaux),np.asarray(faces)


def enveloppe_tete(points, prise):
    # La coupe terminale est oblique et affleure la face courte du MG90S.
    with np.load(HERE/"supports-antennes-ouverts"/(prise+".npz")) as trace:
        if not np.allclose(points, trace["q"], atol=1e-5):
            raise ValueError(f"{prise} : trajet différent du support ouvert")
        return trace["verts"].reshape(-1, 3), enveloppe(points, 0, prise)[1]


def enveloppe_torse(points, rayon, prise):
    # Le ruban JR1 pivote dans le virage qui contourne la carte équipée.
    normales = json.loads(DEST.with_name("orientation-JR1.json").read_bytes()) if prise == "JR1" else None
    return enveloppe(points, rayon, prise, normales)


def controle(rep="torse", essai_tete=None):
    if essai_tete is not None and rep != "tete":
        raise ValueError("Le repère de cet essai doit être celui de la tête")
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    # Les carters des six moteurs sont fixes dans ce repère. Inclure les pièces
    # du pied (mobiles relativement au torse), la tête équipée et ses antennes.
    if rep=="tete":
        e.torse=e.d.body("xl_330")
        e.r0=e.torse.xmat.reshape(3,3).copy()
        e.t0=e.torse.xpos.copy()*1000
    e.ids=[];e.mobiles=[];e.objets=[]
    fixes={}
    for i in range(1,e.m.ngeom):
        if e.m.geom_type[i] not in (mj.mjtGeom.mjGEOM_BOX,mj.mjtGeom.mjGEOM_MESH,mj.mjtGeom.mjGEOM_CYLINDER) or e.m.geom_group[i]==3:
            continue
        n=e.m.geom(i).name or e.m.mesh(e.m.geom_dataid[i]).name
        if n.startswith(("suite_","terminaison_")):
            continue
        v,f=geometrie(e.m,i)
        if e.m.geom_bodyid[i]==e.torse.id:
            fixes[n]=bvh(v@e.d.geom_xmat[i].reshape(3,3).T+e.d.geom_xpos[i]*1000,f)
        else:
            e.ids.append(i);e.mobiles.append(n)
            e.objets.append((bvh(v,f),np.linalg.norm(v,axis=1).max(),v.min(0),v.max(0)))
    plans={k:enveloppe_torse(p,2.675 if k=="USB" else np.hypot(1.025,3.625),k) for k,p in json.loads(DEST.read_bytes()).items()}
    if rep=="tete":
        plans={k:enveloppe_tete(p,k) for k,p in json.loads(DEST.with_name("terminaisons-mobiles.json").read_bytes()).items() if k!="JR13"}
    if essai_tete is not None:
        plans = {n: enveloppe(route["points"], 0, n, route["normales"])
                 for n, route in essai_tete.items()}
    noms=list(plans)
    rapport={"fixes":{}, "phases":{}}
    rapport["entre_cordons"]={a+"/"+b:round(ecart(bvh(*plans[a]),bvh(*plans[b])),3) for i,a in enumerate(noms) for b in noms[i+1:]}
    for k,g in plans.items():
        raccord={"USB":"pi-axial"}.get(k)
        if k.startswith("JR") and int(k[2:])<=11:
            raccord="mg90s_stewart_"+str((int(k[2:])+1)//2)
        if rep=="tete":
            raccord="mg90s_antenna_"+("left" if k=="JR15" else "right")
        gg=bvh(*g)
        rapport["fixes"][k]=sorted([(round(ecart(gg,b),3),n) for n,b in fixes.items() if n not in ("cordon_"+k,raccord) and not (k=="USB" and n=="servo2040_cablee")])[:3]
    if rep == "torse":
        rapport["jeu_JR1_carte_mm"] = round(ecart(bvh(*plans["JR1"]), fixes["servo2040_cablee"]), 4)
    if essai_tete is not None:
        rapport["essai_non_adopte"] = True
        rapport["details_tete_mm"] = {}
        for n, maillage in plans.items():
            cote = "l" if n == "JR15" else "r"
            obstacles = ["antenna_holder_" + cote + "_3dprint", "head_back_3dprint",
                         "nappe_flex", "flex_xiao", "flex_circular4"]
            cable = bvh(*maillage)
            rapport["details_tete_mm"][n] = {k: round(ecart(cable, fixes[k]), 4) for k in obstacles}
    sortie = "controle-essai-sorties-mg90s" if essai_tete is not None else "controle-prolongements" + ("-tete" if rep=="tete" else "")
    print("fixes",rapport["fixes"],flush=True)
    with np.load(POSES) as seq:
        for phase,q in seq.items():
            tr=e.trace(q)
            mesures={k:e.minimum(tr,g) for k,g in plans.items()}
            rapport["phases"][phase]={"poses":len(q),"jeux":mesures}
            print(phase,mesures,flush=True)
            (HERE/(sortie+".json")).write_text(json.dumps(rapport,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    controle()
    controle("tete")
    controle("tete", json.loads((HERE / "essai-sorties-mg90s.json").read_bytes()))
