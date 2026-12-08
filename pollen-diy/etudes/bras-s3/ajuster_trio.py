"""Ajustement simultané des trois équipements sur leurs distances signées."""
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial.transform import Rotation

import inclinaison_centrale as essai
from inclinaison_centrale import bas, recherche, fils


class Champ:
    def __init__(self, distances, origine, dehors):
        self.donnees=[distances,*np.gradient(distances,recherche.PAS)]
        self.origine=origine
        self.dehors=dehors

    def lire(self, xyz):
        q=((xyz-self.origine)/recherche.PAS).T
        return [ndimage.map_coordinates(a,q,order=1,cval=self.dehors if k==0 else 0,prefilter=False)
                for k,a in enumerate(self.donnees)]


def gabarit(obj,centre):
    pts=recherche.nuage(obj)-centre
    origine=pts.min(0)-7
    ix=np.rint((pts-origine)/recherche.PAS).astype(int)
    vol=np.zeros(ix.max(0)+5,bool)
    vol[tuple(ix.T)]=1
    distances=(ndimage.distance_transform_edt(~vol)-ndimage.distance_transform_edt(vol))*recherche.PAS
    return bas.etude.compacter(pts,3.8),Champ(distances.astype("float32"),origine,12.)


def systeme(modeles, poses, libre):
    jac=[]; erreurs=[]
    for i,((points,_),(r,p)) in enumerate(zip(modeles,poses)):
        xyz=points@r.T+p
        for j in [-1,*range(len(poses))]:
            if j==i: continue
            if j==-1:
                valeurs=libre.lire(xyz)
                grad=np.column_stack(valeurs[1:])
            else:
                rj,pj=poses[j]
                valeurs=modeles[j][1].lire((xyz-pj)@rj)
                grad=np.column_stack(valeurs[1:])@rj.T
            masque=valeurs[0]<4.6
            if not masque.any():continue
            g=grad[masque]; x=xyz[masque]
            e=4.6-valeurs[0][masque]
            # Priorité aux jeux les plus faibles ; les angles sont exprimés
            # par des déplacements à 30 mm de l'axe du pivot.
            poids=np.sqrt(1+e)
            a=np.zeros((len(e),18))
            a[:,6*i:6*i+6]=np.c_[g,np.cross(x-p,g)/30]
            if j!=-1:
                a[:,6*j:6*j+6]=-np.c_[g,np.cross(x-pj,g)/30]
            erreurs.append(e*poids);jac.append(a*poids[:,None])
    return np.concatenate(erreurs) if erreurs else np.zeros(1), np.vstack(jac) if jac else np.zeros((1,18))


def resoudre(modeles,poses,libre,pivot):
    amortissement=2.
    for _ in range(34):
        e,j=systeme(modeles,poses,libre)
        if e.max()<.05:break
        pas=np.linalg.solve(j.T@j+amortissement*np.eye(18),j.T@e).reshape(3,6)
        pas*=min(1.,4/max(.001,np.max(abs(pas))))
        suivant=[]
        for (r,p),d in zip(poses,pas):
            suivant.append((Rotation.from_rotvec(d[3:]/30).as_matrix()@r,p+d[:3]))
        rp,pp=suivant[0]
        delta=pp-pivot
        delta[:2]*=min(1.,6/max(.001,np.linalg.norm(delta[:2])))
        delta[2]=np.clip(delta[2],-4,4)
        suivant[0]=(rp,pivot+delta)
        suivant[2][1][2]=min(suivant[2][1][2],95.)
        suivant_e,_=systeme(modeles,suivant,libre)
        if suivant_e@suivant_e<e@e:
            poses=suivant
            amortissement=max(1.,amortissement*.65)
        else:
            amortissement*=4
            if amortissement>4000:break
    e,_=systeme(modeles,poses,libre)
    return float(np.mean(e**2)+e.max()),poses


def chercher(pi,henge):
    c=bas.charger(bas.SOURCE)
    haut,pied,obs,coques=recherche.modele(c,essai.CARTES)
    champ=Champ(recherche.terrain(haut,pied,coques,5),recherche.ORIG,-16.)
    noms=("servo",pi,henge)
    objets=[essai.equipement(c,n) for n in noms]
    pivot=np.array(bas.etude.lire("classement-baie.json")[0]["centre"])+[0,0,5]
    centres=[pivot,(np.array(objets[1].bounding_box()).reshape(2,3)).mean(0),np.zeros(3)]
    modeles=[gabarit(o,p) for o,p in zip(objets,centres)]
    rng=np.random.default_rng(692)
    depart_servo=[]
    for angle in (5,15,30,45,60,75):
        for direction in np.arange(0,360,45):
            axe=np.r_[np.cos(np.radians(direction)),np.sin(np.radians(direction)),0.]
            r=Rotation.from_rotvec(axe*np.radians(angle))
            depart_servo.append(dict(q=r.as_quat().tolist(),t=(pivot-r.apply(pivot)).tolist()))
    sources=[depart_servo,essai.lire(pi+".json"),essai.lire(henge+".json")]
    sorties=[]
    for k in range(24):
        poses=[]
        for n,cc,source in zip(noms,centres,sources):
            p=source[rng.integers(0,min(len(source),45 if n=="servo" else 10))]
            r=Rotation.from_quat(p["q"]).as_matrix()
            poses.append((r,r@cc+p["t"]))
        score,poses=resoudre(modeles,poses,champ,pivot)
        essais=[]
        for n,cc,(r,p),o in zip(noms,centres,poses,objets):
            pose=dict(q=Rotation.from_matrix(r).as_quat().tolist(),t=(p-r@cc).tolist(),score_grille=score)
            if n=="servo":
                pose["angle"]=float(np.degrees(Rotation.from_matrix(r).magnitude()))
                pose["delta"]=(p-pivot).tolist()
            essais.append(pose)
        sorties.append((score,essais))
    resultats=[]
    for score,poses in sorted(sorties,key=lambda x:x[0])[:5]:
        geoms=[]; details=[]
        for o,p in zip(objets,poses):
            [(pose,forme)]=recherche.classer(o,[p],5,obs)
            details.append(pose);geoms.append(forme)
        jeux=[geoms[a].min_gap(geoms[b],4) for a,b in ((0,1),(0,2),(1,2))]
        resultats.append(dict(noms=noms,poses=details,jeux=jeux,score_grille=score))
    fils.enregistrer(essai.OUT/f"trio-{pi}-{henge}.json",resultats)


if __name__=="__main__":
    chercher(*sys.argv[1:])
