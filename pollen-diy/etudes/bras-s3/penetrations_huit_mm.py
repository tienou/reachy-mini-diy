"""Encadrer en mm la translation axiale de séparation à une pose de collision."""
import json
import sys

import numpy as np

from implantation_huit_mm import OUT, bas, fils


def intervalles(forme, axe, xy, extremites):
    a,b=np.zeros(3),np.zeros(3)
    autres=[i for i in range(3) if i!=axe]
    a[autres]=b[autres]=xy
    a[axe],b[axe]=extremites
    impacts=forme.ray_cast(a,b)
    if len(impacts)%2:
        return []
    segments=[]
    for debut,fin in zip(impacts[::2],impacts[1::2]):
        if debut.normal[axe]>=-1e-8 or fin.normal[axe]<=1e-8:
            return []
        segments.append((debut.position[axe],fin.position[axe]))
    return segments


def corridor(a,b,axe,supplement):
    # Sur chaque droite, les intervalles de matière des deux solides donnent exactement
    # les translations interdites sur cette droite. Leur union est une borne inférieure.
    ba,bb=(np.array(s.bounding_box()).reshape(2,3) for s in (a,b))
    autres=[i for i in range(3) if i!=axe]
    lo=np.maximum(ba[0],bb[0])[autres]
    hi=np.minimum(ba[1],bb[1])[autres]
    if np.any(hi<=lo): return 0.,0.
    grilles=[np.linspace(x,y,max(2,int(np.ceil((y-x)/2.0))+1),endpoint=False) for x,y in zip(lo,hi)]
    sondes=np.array(np.meshgrid(*grilles,indexing="ij")).reshape(2,-1).T
    sondes+=np.minimum([.172693,.249437],.23*(hi-lo))
    sondes=np.vstack((sondes,supplement[:,autres]+[.000071,.000093]))
    ext=[min(ba[0,axe],bb[0,axe])-1,max(ba[1,axe],bb[1,axe])+1]
    plages=[]
    for xy in sondes:
        ir=intervalles(a,axe,xy,ext)
        if ir:
            for l,r in intervalles(b,axe,xy,ext):
                plages.extend((l-v,r-u) for u,v in ir)
    debut,fin=np.inf,-np.inf
    for l,r in sorted(plages):
        if l>=fin:
            if debut<0<fin:break
            debut,fin=l,r
        else:
            fin=max(fin,r)
    return (-debut,fin) if debut<0<fin else (0.,0.)


def mesurer(a,b):
    commun=a^b
    volume=abs(commun.volume())
    if volume<1e-8:return {"volume_mm3":volume,"contact_sans_volume_mesurable":True}
    mesh=commun.to_mesh()
    faces=np.asarray(mesh.tri_verts)
    vertices=np.asarray(mesh.vert_properties[:,:3])
    pts=vertices[faces[::max(1,len(faces)//130)]].mean(axis=1)
    directions=[]
    for axe in range(3):
        neg,pos=corridor(a,b,axe,pts)
        directions.extend([(neg,axe,-1),(pos,axe,1)])
    best=np.inf
    for borne,axe,sens in sorted(directions):
        if borne>=best: continue
        vecteur=np.eye(3)[axe]*sens
        def distance(delta,plafond):
            return a.translate(vecteur*delta).min_gap(b,plafond)
        pas=.015
        haut=borne+pas
        while haut<best and distance(haut,.1)<=1e-6:
            pas*=1.6
            haut=borne+pas
        if haut>=best:continue
        bas_d=borne
        while haut-bas_d>.015:
            mid=(bas_d+haut)/2
            if distance(mid,.1)>1e-6:haut=mid
            else:bas_d=mid
        best=haut
        direction=(axe,sens)
    axe,sens=direction
    vecteur=np.eye(3)[axe]*sens
    # En cas de retour d'une autre portion du même solide, vérifier le jeu sur le mesh
    # déplacé. Cette valeur est un déplacement suffisant sur cet axe pour cette paire.
    bas_d=best
    haut=best+3.01
    while a.translate(vecteur*haut).min_gap(b,3.1)<3.001:
        haut+=max(1.,(haut-best)/2)
    while haut-bas_d>.025:
        mid=(bas_d+haut)/2
        if a.translate(vecteur*mid).min_gap(b,3.1)>=3.001:haut=mid
        else:bas_d=mid
    separation=float(np.ceil(best*100)/100)
    if a.translate(vecteur*separation).min_gap(b,.1)<=1e-6:
        separation=best
    cible=float(np.ceil(haut*100)/100)
    if a.translate(vecteur*cible).min_gap(b,3.1)<3.:
        cible=haut
    return dict(volume_mm3=round(volume,4),borne_inferieure_mm=float(np.floor(min(x[0] for x in directions)*100)/100),
                separation_verifiee_mm=separation,direction=("+" if sens>0 else "-")+"XYZ"[axe],
                translation_testee_pour_3mm=cible)


def traiter(dossier,nom,echantillonner):
    r=json.loads((dossier/"resultat.json").read_bytes())
    n=next(n for n in r["position"] if n.startswith(nom))
    c=bas.charger(dossier)
    a=bas.fixe(c,n) if nom!="henge" else bas.union(bas.fixe(c,k) for k in ("henge","henge_connectique"))
    ids={k:g for g,k in c.names.items() if k!="xl_330/stewart_link_ball__2"}
    ids.update({f"{k}_geom_{g}":g for g,k in c.names.items() if k=="xl_330/stewart_link_ball__2"})
    sortie={}
    cache={}
    for phase,lignes in r["position"][n]["cycle"].items():
        rs,ts=c.phases[phase]
        sortie[phase]={}
        for k,s in lignes.items():
            if s["min_borne_mm"]>=3:continue
            i=s["pose"]
            rec=dict(pose=i,jeu_observe_mm=s["min_observe_mm"])
            if s["min_observe_mm"]>0:
                rec["jeu_manquant_mm"]=round(max(0.,3-s["min_observe_mm"]),4)
            else:
                g=ids[k]
                indices=[i]
                mobile=np.ptp(ts[:,g],axis=0).max()>1e-7 or np.ptp(rs[:,g],axis=0).max()>1e-9
                if echantillonner and mobile:
                    indices=sorted(set([i,*np.linspace(0,len(ts)-1,min(17,len(ts)),dtype=int)]))
                sondes=[]
                for j in indices:
                    m=np.c_[rs[j,g],ts[j,g]]
                    cle=(g,m.tobytes())
                    if cle not in cache:
                        b=c.shapes[g].transform(m)
                        cache[cle]=mesurer(a,b) if a.min_gap(b,.1)<=1e-6 else {}
                    val=cache[cle]
                    if j==i:
                        rec.update(val)
                    if "separation_verifiee_mm" in val:
                        sondes.append(dict(pose=int(j),**val))
                if sondes:
                    pire=max(sondes,key=lambda v:v["separation_verifiee_mm"])
                    rec["echantillonnage"]=dict(poses_verifiees=len(indices),fixe_dans_phase=not mobile,
                        max_borne_inferieure_mm=max(v["borne_inferieure_mm"] for v in sondes),
                        max_borne_superieure_mm=pire["separation_verifiee_mm"],pose_borne_superieure=pire["pose"],
                        direction=pire["direction"],translation_testee_pour_3mm=pire["translation_testee_pour_3mm"])
            sortie[phase][k]=rec
    fils.enregistrer(dossier/("penetrations-"+nom+".json"),sortie)


if __name__=="__main__":
    dossier=OUT/"maillages" if "--maillages" in sys.argv else OUT
    traiter(dossier,sys.argv[1],"--echantillonner" in sys.argv)
