"""Cordons à la Servo 2040. Repères cotés sur la scène 1,25 mm, longueurs en mm."""
import json
import sys
import numpy as np
from scipy.spatial.transform import Rotation
from essai_bague import Etude, bvh, ecart, surface, solide, passage_audio
from jupe_125 import SORTIE
from scene_bague import DEST, ecrire_stl

# Axes longs, transverses et normaux de la carte réorientée, dans le monde K.
BASE=np.array([[-.458,.8889,.0071],[.8889,.4579,.0129],[-.0083,-.0122,.9999]])
u,_,vt=np.linalg.svd(BASE)
BASE=u@vt
EX,EY,EZ=BASE
NOMS=[f"JR{2*i+1}" for i in range(9)]+["USB"]
def unitaire(v):return v/np.linalg.norm(v)


def terminaux(e):
    v,f=e.fixe("servo2040_cablee")
    t=v[f]
    normale=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    normale/=np.maximum(np.linalg.norm(normale,axis=1)[:,None],1e-12)
    centre=t.mean(1)@BASE.T
    result={}
    for i,x in enumerate([21.77,16.69,11.61,4.37,-.71,-5.79,-13.03,-18.11,-23.19]):
        select=(np.abs(centre[:,0]-x)<1.55)&(centre[:,2]>100)&(normale@unitaire(-.506*EY+.863*EZ)>.99999)
        q=t[select].reshape(-1,3)@BASE.T
        assert np.allclose(np.ptp(q,axis=0),[3,8.2,4.8],atol=.04)
        result[NOMS[i]]=(((q.max(0)+q.min(0))/2)@BASE,unitaire(normale[select].mean(0)))
    select=(centre[:,1]<-32.54)&(normale@(-EY)>.99999)
    q=t[select].reshape(-1,3)@BASE.T
    assert np.allclose(np.ptp(q,axis=0)[[0,2]],[5.35,5.35],atol=.03)
    result["USB"]=(((q.max(0)+q.min(0))/2)@BASE,unitaire(normale[select].mean(0)))
    return result


def sorties_fiches(e):
    dep=terminaux(e)
    # Repère du boîtier JR dans la CAO : z PCB +16,64, y milieu +17,10.
    # Les neuf faces de sortie du boîtier se trouvent sous la réservation
    # courbe, fusionnée au maillage. On reprend leur centre à la coupe z=91.
    v,f=e.fixe("servo2040_cablee")
    carte=solide(v,f).transform(np.c_[BASE,np.zeros(3)])
    rects=[q for q in carte.slice(91).to_polygons() if np.allclose(np.ptp(q,axis=0),[2.7,8.2],atol=.03)]
    assert len(rects)==9
    for n,q in zip(NOMS,sorted(rects,key=lambda q:-q[:,0].mean())):
        xy=(q.min(0)+q.max(0))/2
        dep[n]=(np.r_[xy,95.58]@BASE,EZ)
    p,t=dep["USB"]
    dep["USB"]=(p-12*t,t)
    return dep


def cordon(n,p,t,direction,rayon,longueur,epaisseur_jr=2.):
    # Arc tangent et prolongement rectiligne. Une section conservatrice de
    # 2 x 7,2 mm contient les trois fils JR ; USB circulaire Ø5,35 mm.
    w=unitaire(np.cross(t,EX))
    phi=np.deg2rad(direction)
    inward=unitaire(np.cos(phi)*w+np.sin(phi)*EX)
    axis=unitaire(np.cross(t,inward))
    lengths=np.linspace(0,longueur,int(np.ceil(longueur/.5))+1)
    angles=np.minimum(lengths/rayon,np.pi/2)
    rotations=Rotation.from_rotvec(angles[:,None]*axis)
    pts=p+rayon*(np.sin(angles)[:,None]*t+(1-np.cos(angles))[:,None]*inward)
    pts+=np.maximum(0,lengths-np.pi*rayon/2)[:,None]*rotations.apply(t)
    if n=="USB":
        a=np.arange(20)*2*np.pi/20
        contour=(2.675/np.cos(np.pi/20)+.025)*(np.cos(a)[:,None]*EX+np.sin(a)[:,None]*w)
    else:
        contour=np.array([x*(epaisseur_jr/2+.025)*EX+y*3.625*w for x,y in ((1,1),(-1,1),(-1,-1),(1,-1))])
    v=(np.einsum('tij,kj->tki',rotations.as_matrix(),contour)+pts[:,None,:]).reshape(-1,3)
    k=len(contour);f=[]
    for i in range(len(pts)-1):
        for j in range(k):
            a=i*k+j;b=i*k+(j+1)%k
            f.extend([[a,b,b+k],[a,b+k,a+k]])
    end=(len(pts)-1)*k
    for j in range(1,k-1):f.extend([[0,j+1,j],[end,end+j,end+j+1]])
    return (v,np.asarray(f)),pts


def obstacles(e):
    ns=["makermind","HP-support","HP-clips","HP-vis","Pi-support","Pi-vis","pi-axial","Servo-support","Servo-vis",
        "couvercle_etage","fil_option_dht22","DHT22","LD2450","coupure-servos-2815","body_down_3dprint/body_down_3dprint"]
    obs={n:bvh(*e.fixe(n)) for n in ns}
    v,f=passage_audio();obs["paire_audio"]=bvh(v-[0,0,1.25],f)
    return obs


def recherche():
    e=Etude(SORTIE/"scene.xml")
    depart=sorties_fiches(e) if "--aux-fiches" in sys.argv else terminaux(e);fixes=obstacles(e)
    with np.load(SORTIE/"poses.npz") as archive:
        poses=np.concatenate([q[np.unique(np.linspace(0,len(q)-1,6).astype(int))] for q in archive.values()])
    trace=e.trace(poses)
    result={}
    for n,(p,t) in depart.items():
        possibilites=[]
        for rayon in ([16.,20.,25.] if n=="USB" else [7.,8.,10.,12.]):
            for angle in range(0,360,30):
                forme,pts=cordon(n,p,t,angle,rayon,32 if "--aux-fiches" in sys.argv else 24)
                objet=bvh(*forme)
                stat=min((ecart(objet,o),nom) for nom,o in fixes.items())
                if stat[0]>=3:
                    dist,piece=e.minimum(trace,forme)
                    val=min(stat,(dist,str(piece)))
                else:val=stat
                possibilites.append([round(val[0],4),angle,rayon,val[1]])
        result[n]=sorted(possibilites,reverse=True)
        print(n,result[n][:2],flush=True)
    (SORTIE/("essais-fiches.json" if "--aux-fiches" in sys.argv else "essais-cordons.json")).write_text(json.dumps(result,indent=2),encoding="utf-8")

if __name__=="__main__":
    recherche()
