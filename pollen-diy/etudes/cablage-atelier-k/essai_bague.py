"""Jeux nominaux sur les poses AliExpress K, unités mm. Dossier de travail hors des STL de production."""
import argparse
import json
import sys
from pathlib import Path

import fcl
import manifold3d as md
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "pollen-diy"))
from verifier import geometrie, solide

CENTRE = np.array([-8.88156, 1.073433, 134.3571])  # centre de la face supérieure
SCENE = ROOT / "pollen-diy/scene-chapes-k.xml"
BUILD = ROOT / "build/cycle-bague-k"


def bvh(v, f):
    b = fcl.BVHModel()
    b.beginModel(len(f), len(v))
    b.addSubModel(np.ascontiguousarray(v, dtype=float), np.ascontiguousarray(f, dtype=np.int32))
    b.endModel()
    return fcl.CollisionObject(b)


def surface(s):
    t = s.to_mesh()
    return np.array(t.vert_properties[:, :3]), np.array(t.tri_verts)


def ecart(a, b):
    return float(fcl.distance(a, b, fcl.DistanceRequest(), fcl.DistanceResult()))


def passage_audio():
    lignes = json.loads((HERE / "paire-hp.json").read_text(encoding="utf-8"))["lignes_mm"]
    # Tube de rayon 1,3 mm, section circonscrite comme dans l'étude audio.
    tubes = []
    for ligne in lignes:
        ligne = np.array(ligne)
        vs, fs = [], []
        for i, (p, t) in enumerate(zip(ligne, np.gradient(ligne, axis=0))):
            t /= np.linalg.norm(t)
            x = np.cross(t, [0, 0, 1])
            x /= np.linalg.norm(x)
            y = np.cross(t, x)
            angle = np.arange(12) * np.pi / 6
            vs.extend(p + 1.3 / np.cos(np.pi / 12) * (np.cos(angle)[:, None]*x + np.sin(angle)[:, None]*y))
            if i:
                for j in range(12):
                    a, b = 12*(i-1)+j, 12*(i-1)+(j+1)%12
                    fs.extend([[a,b,b+12],[a,b+12,a+12]])
        n = len(vs)-12
        for j in range(1,11):
            fs.extend([[0,j+1,j],[n,n+j,n+j+1]])
        tubes.append((np.array(vs),np.array(fs)))
    return np.vstack([v for v,f in tubes]), np.vstack([tubes[0][1],tubes[1][1]+len(tubes[0][0])])


def bague_seule():
    # Calage sur les trois oreilles du maillage K en position horizontale.
    sys.path.insert(0,str(ROOT / "pollen-diy/etudes/bras-s3"))
    from implantation_six import logement
    return logement().rotate((180,0,0)).rotate((0,0,29.28009)).translate(CENTRE-[0,0,11.9])


def degager(original):
    cyl=md.Manifold.cylinder(23.8,25,25,128).translate(CENTRE-[0,0,23.8])
    outils=[]
    # Les fonds de poche sont arrondis ; la hauteur résiduelle du bord
    # atteint 2,6 mm côté carte et 2,2 mm côté fil DHT22 sur 3,8 mm.
    rayon=.6
    for angle,largeur,profondeur in [(29,20,1.2),(-90,16,1.6)]:
        noyau=md.Manifold.cube((22-2*rayon,largeur-2*rayon,profondeur+1-2*rayon))
        outil=noyau.minkowski_sum(md.Manifold.sphere(rayon,24))
        outil=outil.translate((16+rayon,-largeur/2+rayon,-1+rayon))
        outils.append(outil.rotate((0,0,angle)).translate(CENTRE-[0,0,25.2]))
    return (original-(outils[0]+outils[1]))+(original^cyl)



class Etude:
    def __init__(self, scene=SCENE):
        self.m = mj.MjModel.from_xml_path(str(scene))
        self.d = mj.MjData(self.m)
        mj.mj_kinematics(self.m,self.d)
        self.torse = self.d.body("body_down_3dprint")
        self.r0 = self.torse.xmat.reshape(3,3).copy()
        self.t0 = self.torse.xpos.copy()*1000
        self.noms = [self.m.geom(i).name for i in range(self.m.ngeom)]
        self.mobiles = [n for n in self.noms if n and (n.startswith(("K_","bielle_","mg90s_stewart_")) or
                        (n[:1]=="S" and n[1:2].isdigit()) or n in ("cou_chapes","selle_bride","head_front_3dprint","head_back_3dprint"))]
        self.ids = [self.m.geom(n).id for n in self.mobiles]
        self.objets = []
        for i in self.ids:
            v,f = geometrie(self.m,i)
            self.objets.append((bvh(v,f),np.linalg.norm(v,axis=1).max(),v.min(0),v.max(0)))

    def fixe(self,n):
        i=self.m.geom(n).id
        v,f=geometrie(self.m,i)
        return v@self.d.geom_xmat[i].reshape(3,3).T+self.d.geom_xpos[i]*1000,f

    def trace(self,qs):
        rs,ts=[],[]
        for q in qs:
            self.d.qpos[:]=q
            mj.mj_kinematics(self.m,self.d)
            r=self.r0@self.torse.xmat.reshape(3,3).T
            rs.append(r@self.d.geom_xmat[self.ids].reshape(-1,3,3))
            ts.append((self.d.geom_xpos[self.ids]-self.torse.xpos)@r.T*1000+self.t0)
        return np.array(rs),np.array(ts)

    def minimum(self,trace,cible):
        # Exclusion par boîte englobante et borne sur le déplacement de toute
        # la surface entre deux poses. Erreur maximale du minimum : 0,001 mm.
        v,f=cible
        cible=bvh(v,f)
        lo,hi=v.min(0),v.max(0)
        meilleur=8.
        temoin=None
        for j,(objet,rayon,vmin,vmax) in enumerate(self.objets):
            rs,ts=trace[0][:,j],trace[1][:,j]
            mid=(vmax+vmin)/2
            centre=ts+rs@mid
            demi=abs(rs)@((vmax-vmin)/2)
            dist_box=np.maximum(0,np.maximum(lo-centre-demi,centre-demi-hi))
            indices=np.flatnonzero(np.linalg.norm(dist_box,axis=1)<meilleur)
            while len(indices):
                k=indices[len(indices)//2]
                objet.setTransform(fcl.Transform(rs[k],ts[k]))
                g=ecart(objet,cible)
                if g<meilleur:
                    meilleur=g
                    temoin=[self.mobiles[j],int(k)]
                mouvement=(np.linalg.norm(ts[indices]-ts[k],axis=1)
                           +rayon*np.linalg.norm(rs[indices]-rs[k],axis=(1,2)))
                indices=indices[g-mouvement<meilleur-.001]
        return [round(meilleur,4),temoin]


def verifier_compaction(gain,carte,angles,poses_dir):
    e=Etude()
    hp=solide(*e.fixe("makermind"))
    bague=bague_seule()
    hp_revu=degager(hp+bague)
    descente=np.array([0,0,-gain])
    # Repère du mécanisme : pied et Pi montent de gain. HP, colonnes et
    # première reprise audio gardent leur position relative aux six axes.
    dz=-descente
    cibles={"carte":("servo2040_cablee",dz+carte),"vis_carte":("Servo-vis",dz+carte),
            "support_carte":("Servo-support",dz+carte),"Pi":("pi-axial",dz),
            "support_Pi":("Pi-support",dz),"DHT22":("fil_option_dht22",dz)}
    vcarte,_=e.fixe('servo2040_cablee')
    pivot=(vcarte.max(0)+vcarte.min(0))/2
    r=Rotation.from_euler('xyz',angles,degrees=True).as_matrix()
    pieces={}
    for cle,(n,offset) in cibles.items():
        v,f=e.fixe(n)
        if cle in ('carte','vis_carte','support_carte'):
            v=(v-pivot)@r.T+pivot
        pieces[cle]=v+offset,f
    pieces.update(HP=surface(hp_revu),audio=passage_audio())
    bv={k:bvh(*g) for k,g in pieces.items()}
    rigides={}
    for a,b in [('HP','carte'),('HP','DHT22'),('audio','DHT22'),('audio','carte'),
                ('carte','Pi'),('carte','support_Pi'),('carte','DHT22'),('support_carte','DHT22')]:
        rigides[a+' / '+b]=round(ecart(bv[a],bv[b]),4)
    for n in ["HP-vis","HP-clips","HP-support","couvercle_etage"]:
        v,f=e.fixe(n)
        # Paroi de référence immobile par rapport aux cartes du pied dans cet essai de repositionnement.
        s=bvh(v+(dz if n=="couvercle_etage" else 0),f)
        for nom in ("carte","audio","DHT22"):
            rigides[nom+" / "+n]=round(ecart(bv[nom],s),4)
    bilan={"gain_mm":gain,"translation_carte_mm":list(carte),"angles_xyz_deg":list(angles),"retrait_bague_mm3":round(bague.volume()-degager(bague).volume(),3),
           "jeux_fixes_mm":rigides,"phases":{}}
    with np.load(poses_dir/"poses.npz") as poses:
        for phase,qs in poses.items():
            trace=e.trace(qs)
            resultats={k:e.minimum(trace,g) for k,g in pieces.items()}
            bilan["phases"][phase]={"nombre":len(qs),"jeux_mm":resultats}
            print(phase,resultats,flush=True)
    return bilan


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--gain",type=float,required=True)
    p.add_argument("--carte",type=float,nargs=3,required=True)
    p.add_argument("--angles",type=float,nargs=3,default=[0.,0.,0.])
    p.add_argument("--poses",type=Path,default=BUILD)
    p.add_argument("--cycle",action="store_true")
    args=p.parse_args()
    if args.cycle:
        sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("controle_montage_pollen.py")).parent))
        from controle_montage_pollen import tester
        tester(BUILD,scene_preparee=(SCENE,[]))
    bilan=verifier_compaction(args.gain,np.array(args.carte),args.angles,args.poses)
    (BUILD/f"bague-{args.gain:g}.json").write_text(json.dumps(bilan,indent=2,ensure_ascii=False),encoding="utf-8")
