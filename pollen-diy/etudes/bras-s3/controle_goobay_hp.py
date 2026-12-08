"""Vérifier la prise latérale et une implantation de HP sur le cycle des six bielles."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, signal
from scipy.spatial.transform import Rotation

from controler_six import balayage, geometrie, mj, solide
from six_biellettes import M
from cao import boite, tube
from platine import placer, repere


def goobay(sens):
    # Axe USB centré en Y sur la tranche courte du PIM613. Hypothèses de montage :
    # base de la partie métallique à X=-31, centre à 3,2 mm au-dessus du dessous du PCB.
    # Décalage de 7,1 mm de l'axe à l'extrémité, lu à l'échelle sur le plan Goobay.
    axe = -31 - 11.15 + 5.1
    def section(a, b, rayon):
        return tube([axe, sens*a, 3.2], [axe, sens*b, 3.2], rayon)
    corps = section(-7.1, 17, 5.1) + section(17, 24, 4.1)
    col = boite([-33.4,-5.7,.0], [-31,5.7,6.4])
    return placer("servo", corps + col), placer("servo", section(24,36,5.35/2))


class Cycle:
    def __init__(self, dossier, poses):
        self.m = m = mj.MjModel.from_xml_path(str(dossier.resolve()/"scene.xml"))
        d = mj.MjData(m)
        mj.mj_forward(m, d)
        base = d.body("body_down_3dprint")
        r0, p0 = base.xmat.reshape(3,3).copy(), base.xpos.copy()*1000
        self.geoms = [g for g in range(1,m.ngeom) if m.geom_group[g] != 3]
        self.names = {g:m.geom(g).name or m.body(m.geom_bodyid[g]).name+"/"+m.mesh(m.geom_dataid[g]).name
                      for g in self.geoms}
        self.shapes = {g:solide(*geometrie(m,g)) for g in self.geoms}
        self.phases = {}
        for phase, qs in poses.items():
            rs, ts = [], []
            for q in qs:
                d.qpos[:] = q
                mj.mj_kinematics(m,d)
                inv = r0 @ base.xmat.reshape(3,3).T
                rs.append(inv @ d.geom_xmat.reshape(-1,3,3))
                ts.append((1000*(d.geom_xpos-base.xpos)) @ inv.T + p0)
            self.phases[phase] = np.asarray(rs), np.asarray(ts)

    def measure(self, obstacle, geoms, threshold=5.):
        dest = {}
        bb = np.array(obstacle.bounding_box())
        for phase, (rot, pos) in self.phases.items():
            row = {}
            for g in geoms:
                r,t = rot[:,g],pos[:,g]
                if np.max(abs(t-t[0]))<1e-9 and np.max(abs(r-r[0]))<1e-12:
                    r,t = r[:1],t[:1]
                result = balayage(self.shapes[g],obstacle,r,t,bb,threshold)
                if result and result["pose"] is not None:
                    row[self.names[g]] = result
            dest[phase] = row
        return dest


def sites(cycle):
    # Recherche dans le corps par corrélation sur une grille de 2 mm. Inclusion
    # des intérieurs des gabarits mobiles par le contrôle solide/solide final.
    # Le maillage de la contre-plaque garde les anciens pieds intégrés au support.
    step = 2.
    lo = np.array([-84,-84,0])
    grid = np.zeros((85,85,87),dtype=bool)
    rng = np.random.default_rng(42)
    for g in cycle.geoms:
        name = cycle.names[g]
        if name.startswith(("patte-hp","hp_5w","fiche_usb_servo")):
            continue
        v,f = geometrie(cycle.m,g)
        tri = v[f]
        areas = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
        selected = tri[rng.choice(len(f),size=int(areas.sum()*1.3)+1,p=areas/areas.sum())]
        uv = rng.random((len(selected),2))
        uv[uv.sum(1)>1] = 1-uv[uv.sum(1)>1]
        pts = np.vstack((v,selected[:,0]+uv[:,0,None]*(selected[:,1]-selected[:,0])
                         +uv[:,1,None]*(selected[:,2]-selected[:,0])))
        for rot,pos in cycle.phases.values():
            frames = [0] if np.max(abs(pos[:,g]-pos[0,g]))<.001 and np.max(abs(rot[:,g]-rot[0,g]))<1e-6 else np.linspace(0,len(pos)-1,32,dtype=int)
            for i in frames:
                xyz = np.rint((pts @ rot[i,g].T + pos[i,g] -lo)/step).astype(int)
                xyz = xyz[((xyz>=0)&(xyz<grid.shape)).all(1)]
                grid[tuple(xyz.T)] = True
    field = ndimage.distance_transform_edt(~grid)*step
    # Coût croissant sous 5 mm. Le volume du HP entier contribue au coût.
    cost = np.maximum(5-field,0)**2
    axes = np.indices((31,31,31)).reshape(3,-1).T*step-30
    xyz = np.moveaxis(np.indices(grid.shape),0,-1)*step+lo
    zone = (np.linalg.norm(xyz[:,:,:,:2],axis=3)<55)&(xyz[:,:,:,2]>=40)&(xyz[:,:,:,2]<=122)
    trials = []
    for pitch in range(0,91,15):
        for yaw in range(0,360 if pitch not in (0,90) else (1 if pitch==0 else 180),30):
            rot = Rotation.from_euler("ZY",[yaw,pitch],degrees=True).as_matrix()
            local = axes @ rot
            mask = (np.linalg.norm(local[:,:2],axis=1)<=25)&(abs(local[:,2])<=11.9)
            costs = signal.fftconvolve(cost,mask.reshape(31,31,31),mode="same")/mask.sum()
            costs[~zone] = np.inf
            for _ in range(3):
                ijk = np.array(np.unravel_index(costs.argmin(),costs.shape))
                p = lo+ijk*step
                trials.append((float(costs[tuple(ijk)]),p.tolist(),[yaw,pitch]))
                costs[tuple(slice(max(0,i-5),i+6) for i in ijk)] = np.inf
    trials.sort()
    distinct = []
    for trial in trials:
        if all(np.linalg.norm(np.subtract(trial[1],t[1]))>10 for t in distinct):
            distinct.append(trial)
        if len(distinct)==6:
            break
    return distinct


def main(args):
    pose_dir = args.poses.resolve()
    with np.load(pose_dir/"poses.npz") as poses:
        c = Cycle(args.montage, poses)
    moving = [g for g in c.geoms if c.m.body(c.m.geom_bodyid[g]).name.startswith(("dc15_a01_horn_dummy","stewart_link_rod"))]
    dht = next(g for g in c.geoms if c.names[g]=="fil_option_dht22")
    if args.mode=="usb":
        results = {}
        for s in (-1,1):
            housing,cable = goobay(s)
            for n,p in [("fiche",housing),("sortie_droite_12mm",cable)]:
                results[f"{s}/{n}"]=c.measure(p,moving+[dht],8.)
        (pose_dir/"goobay.json").write_text(json.dumps(results,indent=2))
    elif args.mode=="sites":
        trials = sites(c)
        (pose_dir/"sites.json").write_text(json.dumps(trials,indent=2))
        print(trials)
    elif args.mode=="flancs":
        # Membrane orientée vers la coque, aimant vers l'intérieur.
        obstacles = [g for g in c.geoms if not c.names[g].startswith(("patte-hp","hp_5w","fiche_usb_servo"))]
        for side in (-1,1):
            r = Rotation.from_euler("x",-side*90,degrees=True).as_matrix()
            for x in (-12,12):
                p = [x,side*52,49]
                hp = M.cylinder(23.8,25,25,128,center=True).transform(np.c_[r,p])
                result = c.measure(hp,obstacles,3.04)
                (pose_dir/f"flanc-{side}-{x}.json").write_text(json.dumps(result,indent=2))
    elif args.mode=="rebord":
        p0,r0 = repere("hp")
        tests = [(f"origine{x:+g}x{z:+g}z",p0+[x,0,z],r0) for x,z in [(0,0),(-14,0),(-10,-5),(0,-10),(0,-16),(-10,-12)]]
        for i,(_,p,angles) in enumerate(json.loads((pose_dir/"sites.json").read_bytes())):
            r = Rotation.from_euler("ZY",angles,degrees=True).as_matrix()
            tests.append((f"site{i}",p,r))
            tests.append((f"site{i}-retourne",p,r@np.diag([1,-1,-1])))
        obstacles = [g for g in c.geoms if not c.names[g].startswith(("patte-hp","hp_5w","fiche_usb_servo"))]
        ring = M.cylinder(.5,25,25,128)-M.cylinder(.5,23,23,128)
        rear = M.cylinder(.5,10.5,10.5,128)
        for name,p,r in tests:
            # Témoins minces aux deux extrémités, indépendants du cône et des cosses inconnus.
            shell = ring.translate([0,0,11.4])+rear.translate([0,0,-11.9])
            hp = shell.transform(np.c_[r,p])
            result = c.measure(hp,obstacles,3.04)
            (pose_dir/f"temoins-{name}.json").write_text(json.dumps(result,indent=2))
            print(name,flush=True)
    else:
        trials = json.loads((pose_dir/"sites.json").read_bytes())
        obstacles = [g for g in c.geoms if not c.names[g].startswith(("patte-hp","hp_5w","fiche_usb_servo"))]
        for index,(_,p,angles) in enumerate(trials):
            r = Rotation.from_euler("ZY",angles,degrees=True).as_matrix()
            hp = M.cylinder(23.8,25,25,128,center=True).transform(np.c_[r,p])
            result = c.measure(hp,obstacles,3.04)
            (pose_dir/f"hp-{index}.json").write_text(json.dumps(result,indent=2))
            print(index,[(k,[n for n,v in row.items() if v["min_borne_mm"]<3]) for k,row in result.items()],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("montage",type=Path)
    cli.add_argument("poses",type=Path)
    cli.add_argument("mode",choices=("usb","sites","hp","rebord","flancs"))
    main(cli.parse_args())
