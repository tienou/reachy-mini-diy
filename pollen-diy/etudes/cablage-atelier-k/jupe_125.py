"""Construire la jupe courte et raccorder ses onze ancrages dans le repère du prototype K."""
import json
import sys
import xml.etree.ElementTree as ET
import manifold3d as md
import numpy as np
from essai_bague import Etude, ROOT, solide, surface
from scene_bague import DEST, GAIN, creer, ecrire_stl

SORTIE=DEST/"ancrages"
M=md.Manifold


def composants(s):
    return [p for p in s.decompose() if p.volume()>.01]


def construire():
    SORTIE.mkdir(parents=True,exist_ok=True)
    reference=creer()
    e=Etude(reference)
    scene=ET.parse(reference)
    robot=ET.parse(DEST/scene.find("include").get("file"))
    torse=robot.find(".//body[@name='body_down_3dprint']")
    paroi=solide(*e.fixe("couvercle_etage"))
    # Préserver les deux portées. Seule la ceinture entre z=78 et 80 mm
    # est comprimée ; les plateaux de fixation en dessous sont rigides.
    haut,bas=paroi.split_by_plane((0,0,1),78)
    haut,milieu=haut.split_by_plane((0,0,1),80)
    facteur=(2-GAIN)/2
    milieu=milieu.translate((0,0,-78)).scale((1,1,facteur)).translate((0,0,78))
    paroi=bas+milieu+haut.translate((0,0,-GAIN))
    # Les anciens dégagements de tête de vis sont recreusés sur les axes actuels.
    vis=solide(*e.fixe("Servo-vis"))
    for v in composants(vis):
        paroi-=v.minkowski_sum(M.sphere(3.35,32))
    # Le retour de S6 frôle la tablette en dodo. Réutiliser la découpe
    # enveloppant la course angulaire des six bras sur la paroi raccourcie.
    sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("degagement_jupe_chapes_k.py")).parent))
    from degagement_jupe_chapes_k import outil
    coupe=outil(reference,DEST).transform(np.c_[e.r0,e.t0])
    retrait=(paroi^coupe).volume()
    paroi-=coupe
    groupes={n:composants(solide(*e.fixe(n+"-support"))) for n in ("Servo","Pi","HP")}
    assert [len(g) for g in groupes.values()]==[4,4,3]
    jonctions={n:[(p^paroi).volume() for p in g] for n,g in groupes.items()}
    assert min(min(g) for g in jonctions.values())>=3,jonctions
    sleeve=M.batch_boolean([paroi,*[p for g in groupes.values() for p in g]],md.OpType.Add)
    assert len(composants(sleeve))==1 and sleeve.status()==md.Error.NoError
    # Les opérations booléennes laissent deux microcavités closes. Exporter
    # la peau extérieure simplifiée à 1 µm, puis contrôler le STL réimporté.
    exterieur=max(sleeve.decompose(),key=lambda p:p.volume())
    assert abs(exterieur.volume()-sleeve.volume())<1
    exterieur=exterieur.as_original().simplify(.001)
    v,f=surface(exterieur)
    zmin=float(v[:,2].min())
    printpath=SORTIE/"jupe-supports-K-125.stl"
    ecrire_stl(printpath,v-[0,0,v[:,2].min()],f)
    for tentative in range(3):
        donnees=np.frombuffer(printpath.read_bytes()[84:],dtype=[("n","<f4",3),("p","<f4",(3,3)),("a","<u2")])["p"]
        vv,idx=np.unique(donnees.reshape(-1,3),axis=0,return_inverse=True)
        ff=idx.reshape(-1,3)
        aretes=np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]])
        _,incidences=np.unique(np.sort(aretes,axis=1),axis=0,return_counts=True)
        lu=solide(vv,ff)
        if np.all(incidences==2) and len(lu.decompose())==1:
            break
        if tentative==2:
            raise ValueError("STL de jupe non fermé après quantification")
        propre=lu.as_original().simplify(.001)
        ecrire_stl(printpath,*surface(propre))
    # Contrôler et simuler le même contour que celui de la jupe imprimable.
    v,f=surface(paroi)
    local=(v-e.t0)@e.r0
    xmlstl=SORTIE/"paroi-125-locale.stl"
    ecrire_stl(xmlstl,local,f)
    geom=torse.find("geom[@name='couvercle_etage']")
    geom.set("pos","0 0 0")
    robot.find(f"./asset/mesh[@name='{geom.get('mesh')}']").set("file",str(xmlstl))
    # Restaurer l'assise inférieure sur le pied. Le gain se trouve dans la jupe.
    bas=torse.find("geom[@name='body_down_3dprint/body_down_3dprint']")
    pos=np.fromstring(bas.get("pos","0 0 0"),sep=" ")
    bas.set("pos"," ".join(map(str,pos+e.r0.T@np.array([0,0,GAIN])/1000)))
    robot.write(SORTIE/"robot.xml",encoding="utf-8")
    scene.find("include").set("file","robot.xml")
    scene.write(SORTIE/"scene.xml",encoding="utf-8")
    stats={"jonctions_dans_paroi_mm3":jonctions,"volume_jupe_mm3":sleeve.volume(),"retrait_course_bras_mm3":retrait,
           "composantes":len(composants(sleeve)),"hauteur_paroi_mm":float(np.ptp(v[:,2])),"stl_z_min_monde_mm":zmin,"stl_volume_mm3":lu.volume(),"stl_triangles":len(ff),"stl_aretes_a_deux_faces":len(incidences)}
    (SORTIE/"ancrages.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
    print(stats,flush=True)


if __name__=="__main__":
    construire()
    sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("controle_montage_pollen.py")).parent))
    from controle_montage_pollen import tester
    tester(SORTIE,scene_preparee=(SORTIE/"scene.xml",[]))
