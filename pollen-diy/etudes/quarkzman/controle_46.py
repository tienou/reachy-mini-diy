"""Contrôle du cylindre plein et du diamètre des gaines sur le cycle rejoué."""
import itertools
import json
import numpy as np
from platines_46 import DOSSIER, ICI, SORTIE, mj, geometrie, monde, solide, gaine, sphere_unitaire

def traces_livrees():
    traces=json.loads((ICI/"passages-branches.json").read_text("utf8"))
    modifications=json.loads((DOSSIER/"passages-46.json").read_text("utf8"))
    par_nom={(t["de"],t["vers"]):t for t in traces}
    portions={}
    for nom,m in modifications.items():
        t=par_nom[(m["de"],m["vers"])]
        if nom=="Q2":
            from retenues_cablage import EMPLACEMENTS
            indice=next(i for de,vers,_,i,_,_ in EMPLACEMENTS if (de,vers)==(m["de"],m["vers"]))
            t["centre_retenue_mm"]=t["points_mm"][indice]
        ancien=[t["sorties_prises_mm"][0],*t["points_mm"],t["sorties_prises_mm"][1]]
        inverse=m.get("inverser",False)
        if inverse: ancien=ancien[::-1]
        arret=ancien.index(m["reprise_aval_mm"])
        avant=ancien[:ancien.index(m["reprise_amont_mm"])] if "reprise_amont_mm" in m else []
        p=m["trajet_mm"]
        complet=[*avant,*p,*ancien[arret+1:]]
        r=t["rayon_enveloppe_mm"]
        portions[nom]=[(p,m["rayon_mm"])]
        if avant: portions[nom].append(([*avant,p[0]],r))
        if arret+1<len(ancien):portions[nom].append(([p[-1],*ancien[arret+1:]],r))
        rayons=[r]*len(avant)+[m["rayon_mm"]]*(len(p)-1)+[r]*(len(ancien)-arret-1)
        if inverse:complet=complet[::-1];rayons=rayons[::-1]
        t["sorties_prises_mm"]=[complet[0],complet[-1]]
        t["points_mm"]=complet[1:-1]
        t["rayons_segments_mm"]=rayons
        assert len(rayons)==len(complet)-1
        for k in list(t):
            if k.startswith(("jeu_", "approche_","marge_champ_")):del t[k]
    return traces,portions

def verifier():
    modele=mj.MjModel.from_xml_path(str(SORTIE/"scene.xml"))
    d=mj.MjData(modele);mj.mj_forward(modele,d)
    pied=modele.body("body_foot_3dprint").id;torse=modele.body("body_down_3dprint").id
    names={"plateau":"body_turning_3dprint","pied":"body_foot_3dprint","roulement":"bearing_6012zz","bride_usb":"bride-cartouche-pd",
           "F1":"porte-fusible-lame-reserve","F2":"porte-fusible-servos-reserve","platine F1":"platine-amovible-fusible-F1","platine F2":"platine-amovible-fusible-F2"}
    formes={}
    for i in range(1,modele.ngeom):
        n=modele.geom(i).name or modele.mesh(modele.geom_dataid[i]).name
        if n not in names.values():continue
        v,f=geometrie(modele,i)
        assert modele.geom_bodyid[i]==pied
        formes[next(k for k,vv in names.items() if n==vv)]=solide(monde(d,i,v),f)
    traces,portions=traces_livrees()
    (SORTIE/"passages-branches.json").write_text(json.dumps(traces,ensure_ascii=False)+"\n","utf8")
    bille=sphere_unitaire()
    fils={k:sum((gaine(p,r,bille) for p,r in morceaux),start=type(bille)()) for k,morceaux in portions.items()}
    limite=20
    distances={k:{n:g.min_gap(formes[n],limite) for n in ("pied","roulement","bride_usb")} for k,g in fils.items()}
    # Surfaces et roulement solidaires du pied. Une gaine entre les deux
    # repères est bornée par le déplacement maximal des sommets de sa boîte.
    def repere():
        r=d.xmat[pied].reshape(3,3).T
        return r@d.xmat[torse].reshape(3,3),r@(d.xpos[torse]-d.xpos[pied])*1000
    rot,org=repere()
    local={}
    for k,g in fils.items():
        bb=np.array(g.bounding_box());pts=np.array(list(itertools.product(*zip(bb[:3],bb[3:]))))
        local[k]=((pts-org)@rot,pts)
    rapport={"unite":"mm","rayon_precable_mm":1.55,"gabarits":{},"phases":{}}
    for k in ("F1","F2","platine F1","platine F2"):
        obstacles=("roulement",) if k.startswith("platine") else ("roulement","pied")
        if k=="F2":
            obstacles=(*obstacles,"plateau")
        rapport["gabarits"][k]={n:float(np.floor(formes[k].min_gap(formes[n],limite)*1000)/1000) for n in obstacles}
    with np.load(SORTIE/"cycle.npz") as cycle:
        for phase in ("descente","levee"):
            ecart=dict.fromkeys(fils,0.)
            for pose in cycle[phase]:
                d.qpos[:]=pose;mj.mj_kinematics(modele,d);r,o=repere()
                for k,(p,pref) in local.items():
                    if k!="PD":ecart[k]=max(ecart[k],float(np.max(np.linalg.norm(p@r.T+o-pref,axis=1))))
            bornes={k:{n:float(np.floor(1000*(dist-ecart[k]))/1000) for n,dist in dd.items()} for k,dd in distances.items()}
            rapport["phases"][phase]={"poses":len(cycle[phase]),"fils":bornes}
            for k in ("PD","Henge","Q1","Q2","bascule"):
                assert min(bornes[k][n] for n in ("pied","roulement"))>=3,(phase,k,bornes[k])
            assert bornes["PD"]["bride_usb"]>=3
    assert min(v for dd in rapport["gabarits"].values() for v in dd.values())>=3
    (SORTIE/"controle-46.json").write_text(json.dumps(rapport,ensure_ascii=False,indent=2)+"\n","utf8")
    print(json.dumps(rapport,ensure_ascii=False))
if __name__=="__main__":
    verifier()
