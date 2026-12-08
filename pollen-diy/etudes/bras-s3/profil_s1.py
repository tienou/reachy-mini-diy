"""Reprofilage d'étude du bras S1 et poche borgne dans la coque Pollen."""
import argparse
import json
import os
from pathlib import Path
from itertools import product
import shutil
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

import carte_abaissee as base
from cao import M, boite, cyl, exporter, union
from controle import balayage
from poche_dht import lire_stl
from six_biellettes import compact, inertie
from verifier import geometrie, mj, verifier

SOURCE = base.OUT
OUT = SOURCE.parent / "profil-s1"
COQUE = "body_down_3dprint/body_top_3dprint"
CARTE = ("servo2040_cablee","fiches_jr","sortie_fils_jr","sortie_bornier_servo",
         "fiche_usb_servo","depart_usb","vis_carte_S4","cadre_carte_essai")


def ecrire(nom, obj):
    (OUT/nom).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n","utf8")


def charger(dossier):
    with np.load(dossier/"cycle-essai.npz") as poses:
        return base.mono.Cycle(dossier,poses)


def rotations(q):
    return Rotation.from_quat(np.roll(q,-1)).as_matrix()


def geom(c, nom):
    return next(g for g in c.geoms if c.names[g]==nom)


def fixe(c, nom):
    return base.mono.fixe(c,nom)


def reperes_bras(c, phase):
    g=geom(c,"S1_adaptateur")
    rs,ts=c.phases[phase]
    r=rs[:,g]@rotations(c.m.geom_quat[g]).T
    return r,ts[:,g]-(r@(1000*c.m.geom_pos[g]))


def coque(c):
    source=ET.parse(SOURCE/"robot.xml").find(".//mesh[@name='body_top_3dprint']")
    paroi=lire_stl(SOURCE/source.get("file"))
    g=geom(c,COQUE)
    m=c.m.geom_dataid[g]
    rs,ts=c.phases["repos"]
    r=rs[0,g]@rotations(c.m.mesh_quat[m]).T
    p=ts[0,g]-r@(1000*c.m.mesh_pos[m])
    vers_stl=np.c_[r.T,-r.T@p]
    objets={k:fixe(c,k).transform(vers_stl) for k in CARTE}
    outillage=union(o.hull().minkowski_sum(M.sphere(3.35,28))
                    for f in objets.values() for o in f.decompose() if o.volume()>.001)
    # Protéger les triangles orientés vers l'extérieur de la paroi et ceux
    # du bord supérieur. Une dilatation cubique contient la boule de 1,65 mm.
    rotation=Rotation.from_euler("z",45,degrees=True).as_matrix()
    local=np.c_[rotation.T,np.zeros(3)]
    peau=paroi.transform(local)
    outil=outillage.transform(local)
    intersection=peau^outil
    lim=np.asarray(intersection.bounding_box())
    mesh=peau.to_mesh()
    tri=mesh.vert_properties[mesh.tri_verts,:3].astype(float)
    normales=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    retrait=1.65
    proche=((tri.max(1)>=lim[:3]-retrait)&(tri.min(1)<=lim[3:]+retrait)).all(1)
    orientee=(normales[:,0]>0)|(normales[:,2]>.5*np.linalg.norm(normales,axis=1))
    triangles=tri[proche&orientee&(tri[:,:,0].max(1)>25)]
    cube=np.array(list(product((-retrait,retrait),repeat=3)))
    protection=union(M.hull_points((s[:,None]+cube).reshape(-1,3)) for s in triangles)
    zone=boite(np.maximum(lim[:3]-1,[25,-100,0]),lim[3:]+1)
    poche=((outil^zone)-protection).transform(np.c_[rotation,np.zeros(3)])
    final=paroi-poche
    exporter(OUT/"coque-poche-interieure.stl",final)
    relu=lire_stl(OUT/"coque-poche-interieure.stl")
    matiere=paroi^poche
    exporter(OUT/"volume-poche.stl",matiere)
    normale=ConvexHull(paroi.to_mesh().vert_properties[:,:3]).equations
    # Toute la coque est dans ces demi-espaces d'appui, même aux ajours.
    normale=normale[np.abs(normale[:,2])<.8]
    t,_=base.montage(c,base.lire("choix.json"))
    pcb=boite([-31,-21,0],[31,21,1.6])
    for x,y in base.precedent.TROUS: pcb-=cyl(x,y,1.35,-1,3)
    objets["circuit_nu"]=pcb.transform(t).transform(vers_stl)
    bilan={}
    for k,obj in objets.items():
        points=obj.to_mesh().vert_properties[:,:3]
        # Le plus grand dépassement signé d'un plan d'appui latéral.
        score=max(float(np.max(points@n[:3]+n[3])) for n in normale)
        bilan[k]=dict(jeu_avant_mm=obj.min_gap(paroi,15),jeu_apres_mm=obj.min_gap(relu,15),
            intersection_avant_mm3=abs((obj^paroi).volume()),intersection_apres_mm3=abs((obj^relu).volume()),
            depassement_plan_exterieur_mm=score)
    if len(relu.decompose())!=len(paroi.decompose()): raise ValueError("Topologie de la coque modifiée")
    ecrire("coque.json",dict(retrait_garde_mm=retrait,volume_retire_mm3=matiere.volume(),
          limites_matiere_retiree_mm=matiere.bounding_box(),composants=bilan))


def grille_bras(c):
    # Distances aux pièces dans le repère du palonnier pendant sa rotation.
    origine=np.array([-12.,-25.,-23.])
    dim=(63,51,46)
    groupes={k:np.zeros(dim,bool) for k in ("carte","reste")}
    for g in c.geoms:
        nom=c.names[g]
        if c.m.geom_bodyid[g]==c.m.body("dc15_a01_horn_dummy").id: continue
        forme=c.shapes[g]
        pts=base.precedent.nuage(forme,1)
        if nom in CARTE or nom.startswith("mg90s"):
            pts=np.vstack([pts,base.precedent.interieur(forme)])
        grille=groupes["carte" if nom in CARTE else "reste"]
        for ph,(rs,ts) in c.phases.items():
            rb,tb=reperes_bras(c,ph)
            for i in np.linspace(0,len(ts)-1,37,dtype=int):
                rot=rb[i].T@rs[i,g]
                offset=rb[i].T@(ts[i,g]-tb[i])
                lo,hi=np.asarray(forme.bounding_box()).reshape(2,3)
                centre=rot@((lo+hi)/2)+offset
                demi=np.abs(rot)@((hi-lo)/2)
                if np.any(centre+demi<origine-1) or np.any(centre-demi>origine+dim): continue
                ij=np.rint(pts@rot.T+offset-origine).astype(int)
                ij=ij[((ij>=0)&(ij<dim)).all(1)]
                grille[tuple(ij.T)]=True
    champs={}
    for k,g in groupes.items():
        g|=ndimage.binary_closing(g)
        champs[k]=ndimage.distance_transform_edt(~g)-ndimage.distance_transform_edt(g)
    np.savez(OUT/"champs-bras.npz",origine=origine,**champs)


def stations(params):
    y1,z1,y2,z2=params
    return np.array([[7.,1.,3.65],[15.,y1,z1],[27.,y2,z2],[35.5,0.,1.4]])


def bras(params):
    original=compact(15,1,1,ecrou_standard=True)["adaptateur"]
    moyeu=original^boite([-12,-14,-8],[9,14,14])
    siege=original^boite([34,-14,-8],[45,14,14])
    sections=[cyl(x,y,rayon,z-ep/2,z+ep/2)
              for (x,y,z),rayon,ep in zip(stations(params),(2.,2.85,2.85,2.),(2.2,3.2,3.2,2.4))]
    pont=union(M.batch_hull([a,b]) for a,b in zip(sections,sections[1:]))
    # Préserver à l'identique les trous, la fraisure et la poche aux extrémités.
    pont-=boite([-12,-15,-9],[8.25,15,12])-original
    pont-=boite([35,-15,-9],[47,15,12])-original
    return union([moyeu,pont,siege]),moyeu,siege,pont


def choisir():
    with np.load(OUT/"champs-bras.npz") as f:
        carte,reste,origine=f["carte"],f["reste"],f["origine"]
    parametres=[]
    profils=[]
    for y1 in range(-16,17,4):
        for z1 in range(-12,16,4):
            for y2 in range(-16,17,4):
                for z2 in range(-12,16,4):
                    params=[y1,z1,y2,z2]
                    pos=stations(params)
                    ligne=np.vstack([np.linspace(a,b,9,endpoint=False) for a,b in zip(pos,pos[1:])])
                    point=ligne[4:-3]
                    # Les offsets incluent la largeur et l'épaisseur des sections.
                    contour=np.array([[r*np.cos(a),r*np.sin(a),z] for a in np.arange(8)*np.pi/4
                                       for r,z in ((2.85,-1.6),(2.85,1.6))]+[[0,0,0]])
                    pts=(point[:,None]+contour).reshape(-1,3).T-origine[:,None]
                    dc=ndimage.map_coordinates(carte,pts,order=1,prefilter=False,mode="constant",cval=-10)
                    dr=ndimage.map_coordinates(reste,pts,order=1,prefilter=False,mode="constant",cval=-10)
                    dc=np.maximum(0,4-dc)
                    dr=np.maximum(0,4-dr)
                    score=max(dc.max(),dr.max())+.7*(dc.mean()+dr.mean())+.018*np.linalg.norm(np.diff(pos,axis=0),axis=1).sum()
                    parametres.append(params)
                    profils.append(score)
    essais=[]
    for i in np.argsort(profils):
        params=parametres[i]
        if any(np.linalg.norm(np.subtract(params,p))<7 for p in essais): continue
        essais.append(params)
        if len(essais)==7: break
    ecrire("candidats.json",essais)


def evaluer(c):
    choix=json.loads((OUT/"candidats.json").read_bytes())
    objets={nom:fixe(c,nom) for nom in CARTE}
    # Scorer aussi les voisins du bras. Les pièces S1 montées à dessein dans
    # ses perçages sont traitées par la conservation de leurs portées.
    voisins=[g for g in c.geoms if (c.names[g].startswith(("mg90s_stewart","contreplaque","hp_5w","bague_hp","fil_option","henge","platine_"))
                                     or c.names[g].startswith("S2_") or c.names[g]==COQUE)]
    cible=[]
    for ph,(rs,ts) in c.phases.items():
        r,t=reperes_bras(c,ph)
        frames=list(np.linspace(0,len(ts)-1,7,dtype=int))
        if ph=="descente": frames += [63,125,258,397,483]
        for i in frames:
            vers_bras=np.c_[r[i].T,-r[i].T@t[i]]
            for nom,obj in objets.items(): cible.append((nom,obj.transform(vers_bras)))
            for g in voisins:
                mat=np.c_[r[i].T@rs[i,g],r[i].T@(ts[i,g]-t[i])]
                cible.append((c.names[g],c.shapes[g].transform(mat)))
    # Découper les obstacles à la seule zone accessible au profil mobile.
    boite_web=boite([4,-23,-18],[39,23,20])
    bouts=np.array(boite_web.bounding_box())
    locaux=[]
    for nom,obj in cible:
        bb=np.array(obj.bounding_box())
        if np.any(np.maximum(bb[:3]-bouts[3:],bouts[:3]-bb[3:])>0): continue
        rogne=obj^boite_web
        if rogne.volume()>.0001: locaux.append((nom,rogne))
    resultats=[]
    for p in choix:
        piece,moyeu,siege,pont=bras(p)
        fixes=moyeu+siege
        libre=pont-boite([-15,-30,-24],[9,30,24])-boite([34,-30,-24],[48,30,24])
        deficit={}
        for nom,o in locaux:
            gap=libre.min_gap(o,3.3)
            if gap>=3.3: continue
            recoup=abs((libre^o).volume()) if gap<.0001 else 0
            deficit[nom]=max(deficit.get(nom,0),3.3-gap+recoup**(1/3))
        resultats.append(dict(stations=p,cout=max(deficit.values(),default=0)+sum(deficit.values())*.08,
                               deficits=deficit,liaisons_mm3=[(pont^s).volume() for s in (moyeu,siege)],
                               volume_mm3=piece.volume(),solides=len(piece.decompose())))
    retenu=min((r for r in resultats if r["solides"]==1 and min(r["liaisons_mm3"])>2),key=lambda r:r["cout"])
    piece,moyeu,siege,pont=bras(retenu["stations"])
    exporter(OUT/"adaptateur-S1-40mm.stl",piece)
    if len(lire_stl(OUT/"adaptateur-S1-40mm.stl").decompose())!=1: raise ValueError("STL du bras discontinu")
    ecrire("profils.json",dict(retenu=retenu,candidats=resultats,entraxes_mm=40.0))


def rejouer():
    robot=ET.parse(SOURCE/"robot.xml")
    remplace={"S1_adaptateur":"adaptateur-S1-40mm.stl","body_top_3dprint":"coque-poche-interieure.stl"}
    for asset in robot.findall("./asset/*[@file]"):
        ancien=asset.get("file")
        asset.set("file",remplace.get(asset.get("name"),Path(os.path.relpath(SOURCE/ancien,OUT)).as_posix()))
    path=OUT/"robot.xml"
    robot.write(path,encoding="utf-8")
    shutil.copyfile(SOURCE/"scene.xml",OUT/"scene.xml")
    scene=str((OUT/"scene.xml").resolve())
    m=mj.MjModel.from_xml_path(scene)
    bid=m.body("dc15_a01_horn_dummy").id
    composants=[]
    for g in np.flatnonzero(m.geom_bodyid==bid):
        v,f=geometrie(m,g)
        local=v@rotations(m.geom_quat[g]).T+1000*m.geom_pos[g]
        densite={"S1_adaptateur":1240,"S1_palonnier_fourni":1140}.get(m.geom(g).name,7850)
        composants.append((local,f,densite))
    elem=robot.find(".//body[@name='dc15_a01_horn_dummy']/inertial")
    ancienne_masse=float(elem.get("mass"))
    elem.attrib.update(inertie(composants))
    robot.write(path,encoding="utf-8")
    poses,repos,bilan=[],[],{}
    modele,_,_=verifier(poses,True,scene,bilan,repos,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(OUT/"cycle-essai.npz",descente=poses[i:j],repos=repos,reveil=poses[j:])
    bilan["masse_mobile_S1_avant_apres_g"]=[1000*ancienne_masse,1000*float(elem.get("mass"))]
    # Vérifier que la poche est effectivement éloignée des points où les
    # enveloppes de collision portent la tête. Ces enveloppes sont conservées.
    retire=lire_stl(OUT/"volume-poche.stl")
    d=mj.MjData(modele)
    mesh=modele.mesh("body_top_3dprint").id
    g=next(g for g in range(modele.ngeom) if modele.geom_dataid[g]==mesh and modele.geom_type[g]==mj.mjtGeom.mjGEOM_MESH)
    points=[]
    for q in repos:
        d.qpos[:]=q
        mj.mj_forward(modele,d)
        rot=d.geom_xmat[g].reshape(3,3)@rotations(modele.mesh_quat[mesh]).T
        orig=d.geom_xpos[g]*1000-rot@(modele.mesh_pos[mesh]*1000)
        for contact in d.contact:
            noms=[modele.mesh(modele.geom_dataid[h]).name for h in contact.geom if modele.geom_type[h]==mj.mjtGeom.mjGEOM_MESH]
            if any(n.startswith("head_one_3dprint_collider") for n in noms) and any(n.startswith("body_top_3dprint_collider") for n in noms):
                points.append(rot.T@(contact.pos*1000-orig))
    if not points: raise ValueError("Contact tête-corps absent")
    # Une sphère de 1 mm inclut chaque point arrondi sur la grille de 1 mm.
    temoins=union(M.sphere(1,12).translate(p) for p in np.unique(np.rint(points),axis=0))
    bilan["zone_appui_vers_poche_mm"]=temoins.min_gap(retire,80)
    ecrire("cycle.json",bilan)


def mesurer(c):
    bras_id=geom(c,"S1_adaptateur")
    r={}
    for nom in CARTE+(COQUE,"mg90s_stewart_1","platine_henge_servo","contreplaque_henge_servo",
                      "fil_option_dht22","hp_5w_gabarit","bague_hp_essai"):
        r[nom]=c.measure(fixe(c,nom),[bras_id],4.)
    t,_=base.montage(c,base.lire("choix.json"))
    pcb=boite([-31,-21,0],[31,21,1.6])
    for x,y in base.precedent.TROUS: pcb-=cyl(x,y,1.35,-1,3)
    pcb=pcb.transform(t)
    r["circuit_nu"]=c.measure(pcb,[bras_id],5.)
    params=json.loads((OUT/"profils.json").read_bytes())["retenu"]["stations"]
    _,moyeu,siege,pont=bras(params)
    for nom,piece in (("embase",moyeu),("siege_rotule",siege),("corps_intermediaire",pont-boite([-15,-30,-24],[9,30,24])-boite([34,-30,-24],[48,30,24]))):
        mesures={}
        for ph in c.phases:
            rot,pos=reperes_bras(c,ph)
            mesures[ph]=balayage(piece,pcb,rot,pos,np.array(pcb.bounding_box()),6.)
        r[nom+"_vers_circuit"]=mesures
    r["circuit_nu_vers_carter_S1_mm"]=pcb.min_gap(fixe(c,"mg90s_stewart_1"),10.)
    r["intersection_circuit_nu_carter_S1_mm3"]=abs((pcb^fixe(c,"mg90s_stewart_1")).volume())
    ecrire("jeux-S1.json",r)


def evider(c):
    """Essayer un évidement qui respecte la carte sur les poses du cycle."""
    t,_=base.montage(c,base.lire("choix.json"))
    carte=boite([-31,-21,0],[31,21,1.6])
    circuit=carte
    for x,y in base.precedent.TROUS:
        circuit-=cyl(x,y,1.35,-1,3)
    circuit=circuit.transform(t)
    quincaillerie=["S1_ecrou_m3","S1_vis_m3x14_5","S1_fixations_m2","S1_palonnier_fourni"]
    mesures=c.measure(circuit,[geom(c,k) for k in quincaillerie],4.)
    # La boîte inclut les perçages pour que le profil ne passe pas dans un trou.
    # Sa dilatation cubique contient une sphère de même rayon. On groupe les
    # poses seulement si tous les coins de la boîte dilatée bougent de < 0,5 mm.
    garde=3.55
    outil=boite(np.array([-31,-21,0])-garde,np.array([31,21,1.6])+garde)
    coins=np.array(list(product(*zip(*np.array(outil.bounding_box()).reshape(2,3)))))
    volume_bras=boite([-13,-25,-22],[49,25,22])
    empreintes=[]
    for ph in c.phases:
        rot,pos=reperes_bras(c,ph)
        precedent=None
        for r,p in zip(rot,pos):
            m=np.c_[r.T@t[:,:3],r.T@(t[:,3]-p)]
            v=coins@m[:,:3].T+m[:,3]
            if precedent is not None and np.max(np.linalg.norm(v-precedent,axis=1))<.5:
                continue
            precedent=v
            empreintes.append(outil.transform(m)^volume_bras)
    zone=union(empreintes)
    essais=[]
    profils=json.loads((OUT/"profils.json").read_bytes())["candidats"]
    for profil in profils:
        piece,moyeu,siege,pont=bras(profil["stations"])
        evidee=piece-zone
        avec_extremites=evidee+moyeu+siege
        essais.append(dict(stations=profil["stations"],solides_apres_evidement=len(evidee.decompose()),
            solides_extremites_retablies=len(avec_extremites.decompose()),
            retrait_moyeu_mm3=(moyeu^zone).volume(),retrait_siege_mm3=(siege^zone).volume(),
            volume_initial_mm3=piece.volume(),volume_apres_evidement_mm3=evidee.volume()))
    ecrire("evidement.json",dict(poses_retenues=len(empreintes),essais=essais,quincaillerie_vers_circuit=mesures))


def jeux_conserves(c):
    # Les pièces fixes gardent des distances identiques. Pour les mobiles,
    # mesurer le déplacement maximal entre les deux cycles dans le repère du
    # corps. Cela transfère les bornes précédentes sans assimiler les cycles.
    with np.load(SOURCE/"cycle-essai.npz") as reference:
        ref=base.mono.Cycle(OUT,reference)
    def derive(g,ph):
        rs,ts=c.phases[ph]
        rr,tr=ref.phases[ph]
        ix=np.minimum(np.arange(len(rs)),len(rr)-1)
        bb=np.asarray(c.shapes[g].bounding_box()).reshape(2,3)
        coins=np.array(list(product(*zip(*bb))))
        return float(np.linalg.norm(coins@(rs[:,g]-rr[ix,g]).transpose(0,2,1)+(ts[:,g]-tr[ix,g])[:,None],axis=2).max())
    dk={ph:{c.names[g]:derive(g,ph) for g in c.geoms} for ph in c.phases}
    old=json.loads((SOURCE/"equipement.json").read_bytes())
    rec=json.loads((SOURCE/"reception.json").read_bytes())
    rapport={}
    for nom,avant,seuil,pred in [
        *[(f"carte_S{i}",old[f"branche_S{i}"],30.,lambda g,i=i:
           c.names[g]==f"mg90s_stewart_{i}" or c.m.body(c.m.geom_bodyid[g]).name in (f"dc15_a01_horn_dummy_{i}",f"stewart_link_rod_{i}")) for i in (2,3,4)],
        ("carte_tete",old["tete"],16.,lambda g:c.names[g].endswith(("head_front_3dprint","head_back_3dprint"))),
        ("fil_DHT22",rec["fil_dht22_vers_mecanisme"],6.1,lambda g:c.m.body(c.m.geom_bodyid[g]).name.startswith(("dc15","stewart_link_rod")) and c.names[g]!="S1_adaptateur"),
        ("MakerMind_biellettes_1_6",rec["makermind_et_bague"],12.,lambda g:c.m.body(c.m.geom_bodyid[g]).name in ("stewart_link_rod","stewart_link_rod_6"))]:
        r={}
        for ph in c.phases:
            vals=[avant[ph].get(c.names[g],{}).get("min_borne_mm",seuil-.03)-dk[ph][c.names[g]]
                  for g in c.geoms if pred(g)]
            r[ph]=min(vals)
        rapport[nom]=r
    # Le nouveau S1 est contrôlé à part avec le DHT22. Les anciennes bornes
    # d'une autre forme de bras ne doivent pas lui être transférées.
    ecrire("jeux-conserves.json",rapport)


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode=="choisir": return choisir()
    if mode=="cycle": return rejouer()
    if mode=="mesurer": return mesurer(charger(OUT))
    if mode=="jeux": return jeux_conserves(charger(OUT))
    if mode=="evider": return evider(charger(OUT))
    c=charger(SOURCE)
    if mode=="coque": coque(c)
    if mode=="grille": grille_bras(c)
    if mode=="evaluer": evaluer(c)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode")
    main(cli.parse_args().mode)
