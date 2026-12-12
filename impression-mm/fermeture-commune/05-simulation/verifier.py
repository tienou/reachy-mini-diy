"""Contrôler la géométrie native et les gabarits en rejouant le cycle de référence."""
from pathlib import Path
import argparse

import manifold3d as md
import mujoco as mj
import numpy as np


ICI = Path(__file__).resolve().parent
NEUTRE = [0,.52515185,-.66871035,.60670864,-.60671150,.66871480,-.52515865,-.1745,.1745]
REPOS = [0,-.98481567,1.26246619,-.24390295,.20555343,-1.23638852,1.00322344,-3.05,3.05]


def geometrie(m, g):
    if m.geom_type[g] == mj.mjtGeom.mjGEOM_MESH:
        mesh = m.mesh(m.geom_dataid[g])
        a, n = mesh.vertadr.item(), mesh.vertnum.item()
        b, k = mesh.faceadr.item(), mesh.facenum.item()
        return 1000*m.mesh_vert[a:a+n].astype(float), m.mesh_face[b:b+k]
    if m.geom_type[g] == mj.mjtGeom.mjGEOM_BOX:
        s = md.Manifold.cube(2000*m.geom_size[g], center=True)
    elif m.geom_type[g] == mj.mjtGeom.mjGEOM_CYLINDER:
        r, h = 1000*m.geom_size[g,:2]
        s = md.Manifold.cylinder(2*h,r,r,64,center=True)
    else:
        raise ValueError(f"Géométrie inconnue {g}")
    mesh = s.to_mesh()
    return mesh.vert_properties[:,:3], mesh.tri_verts


def monde(d, g, xyz):
    return xyz@d.geom_xmat[g].reshape(3,3).T+1000*d.geom_xpos[g]


def solide(v, f):
    xyz, indices = np.unique(v.astype('float32'), axis=0, return_inverse=True)
    mesh = md.Mesh(xyz, indices.reshape(-1)[f].astype('uint32'))
    mesh.merge()
    s = md.Manifold(mesh)
    if s.status() != md.Error.NoError:
        raise ValueError(str(s.status()))
    return s


def verifier(trajet=None, mg90s=False, scene='scene.xml', bilan=None, repos_mesures=None, pose_video=False):
    m = mj.MjModel.from_xml_path(str(ICI/scene))
    repli_corrige=mg90s and m.joint('right_antenna').limited.item()
    neutre=np.array(NEUTRE)
    repos=REPOS
    if pose_video and not repli_corrige:
        raise ValueError('Le dodo vidéo utilise la scène à platine MG90S.')
    if repli_corrige:
        from mouvements import ANTENNES_EVEIL, APPUI, APPUI_VIDEO, SOMMEIL, antennes_successives, reveiller
        assise_centree=pose_video and mj.mj_name2id(m,mj.mjtObj.mjOBJ_MESH,'head_one_3dprint_collider_0_fine')>=0
        neutre[-2:]=ANTENNES_EVEIL
        repos=SOMMEIL.copy()
        appui=APPUI
        if pose_video:
            repos[1:7]=REPOS[1:7]
            appui=APPUI_VIDEO.copy()
            if assise_centree:
                # Les six axes sont disposés par paires en miroir (1/6, 2/5, 3/4).
                for consigne in (repos,appui):
                    angles=consigne[1:7]
                    consigne[1:7]=(angles-angles[::-1])/2
    if mg90s:
        # Hypothèses d'effort du modèle DIY existant. Les masses de la tête
        # et le frottement des articulations restent ceux du modèle Pollen.
        joints=m.actuator_trnid[:,0]
        dofs=m.jnt_dofadr[joints]
        m.dof_damping[dofs]=.005
        m.dof_frictionloss[dofs]=.01
        m.dof_armature[dofs]=.0006
        m.actuator_forcerange[:]=[-.184,.184]
        m.actuator_gainprm[:,0]=1.32
        m.actuator_biasprm[:,1:3]=[-1.32,-.0175]
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    assert sum(m.geom(i).name.startswith('mg90s_') for i in range(m.ngeom)) == 9
    assert m.nu == 9
    def attaches():
        bas = [d.joint(f'passive_{i}').xanchor for i in range(1,7)]
        haut = [d.site(f'closing_{i}_1').xpos for i in range(1,6)]+[d.joint('passive_7').xanchor]
        return np.array(bas),np.array(haut)
    bas,haut=attaches()
    assert np.allclose(1000*np.linalg.norm(haut-bas,axis=1),85.,atol=.001,rtol=0)
    z = ((haut-d.site('head').xpos)@d.site('head').xmat.reshape(3,3))[:,2]*1000
    assert np.max(abs(z)) < .001

    visibles = [i for i in range(m.ngeom) if m.geom_bodyid[i] and m.geom_group[i]!=3]
    donnees = {g:geometrie(m,g) for g in visibles}
    def geom_maillage(nom):
        return next(g for g in visibles if m.geom_type[g]==mj.mjtGeom.mjGEOM_MESH and
                    m.mesh(m.geom_dataid[g]).name==nom)
    def forme(g):
        v,f=donnees[g]
        return solide(monde(d,g,v),f)
    def emprise():
        xyz=np.vstack([monde(d,g,v) for g,(v,_) in donnees.items()])
        return np.ptp(xyz,axis=0)
    def transition(cible, suivi=None, replier=False):
        depart=d.ctrl.copy()
        for u in np.linspace(1/120,1,120):
            d.ctrl[:]=depart+u*(np.asarray(cible)-depart)
            if replier:
                d.ctrl[-2:]=antennes_successives(depart[-2:],cible[-2:],u)
            mj.mj_step(m,d,nstep=8)
            if suivi is not None:
                mj.mj_forward(m,d)
                suivi.append(1000*d.site('head').xpos.copy())
            if trajet is not None:
                trajet.append(d.qpos.copy())
        for _ in range(12):
            mj.mj_step(m,d,nstep=100)
            if trajet is not None:
                trajet.append(d.qpos.copy())
        mj.mj_forward(m,d)
    transition(np.zeros(9))
    transition(neutre)
    eveil=d.qpos.copy()
    pos_initiale=d.site('head').xpos.copy()
    for pitch in (0.08,-0.08,0.):
        # Exciter les trois paires autour du neutre pour contrôler la garde
        # dans la tête en mouvement. Les valeurs sont des angles de moteur.
        cible=neutre.copy()
        cible[1:7]+=pitch*np.array([1,-1,-1,1,1,-1])
        transition(cible)
    if bilan is not None and trajet is not None:
        bilan['debut_descente']=len(trajet)
    assise = mj.mj_name2id(m, mj.mjtObj.mjOBJ_NUMERIC, "assise_coque_commune")
    porte_sur_coque = repli_corrige and pose_video and assise >= 0
    if porte_sur_coque:
        from mouvements import poser_sur_coque
        poser_sur_coque(m, d, trajet, m.numeric(assise).data.copy())
    else:
        transition(repos,replier=repli_corrige)
    if repli_corrige and not porte_sur_coque:
        transition(appui)
        if assise_centree:
            fin=appui.copy()
            fin[1:7]=np.deg2rad([-37.21,62.10,-19.95,19.57,-62.41,38.22])
            transition(fin)
    m.opt.disableactuator |= 1
    if repos_mesures is not None:
        repos_mesures.append(d.qpos.copy())
    faibles=np.full(4,np.inf)
    zones_min = 4
    nombre_zones_chargées=[]
    iterations_initiales = m.opt.noslip_iterations
    for seconde in range(120):
        if seconde == 1 and porte_sur_coque:
            # Après le transitoire de coupure, limiter la dérive de friction
            # du solveur au repos. Les articulations restent libres.
            m.opt.noslip_iterations = max(3, iterations_initiales)
        mj.mj_step(m,d,nstep=round(1/m.opt.timestep))
        mj.mj_forward(m,d)
        effort=np.zeros(6)
        charges={}
        for i,c in enumerate(d.contact):
            noms=[m.mesh(m.geom_dataid[g]).name for g in c.geom if m.geom_type[g]==mj.mjtGeom.mjGEOM_MESH]
            if not any(n.startswith('head_one_3dprint_collider_0') for n in noms):continue
            zone=next((x for x in noms if x.startswith('body_top_3dprint_collider_')),None)
            if zone:
                mj.mj_contactForce(m,d,i,effort)
                if '_secteur_' in zone:
                    torse=d.body('body_down_3dprint')
                    # Les quadrants sont exprimés dans les axes de la coque,
                    # indépendamment du lacet du socle.
                    xy=torse.xmat.reshape(3,3).T@(c.pos-torse.xpos)
                    zone=('avant' if xy[0]>=0 else 'arriere')+('_g' if xy[1]>=0 else '_d')
                if effort[0]>.02: charges[zone]=charges.get(zone,0.)+effort[0]
        if np.any(d.actuator_force):
            raise AssertionError('Couple non nul après la coupure')
        zones_min=min(zones_min,len(charges))
        nombre_zones_chargées.append(len(charges))
        if repos_mesures is not None:
            repos_mesures.append(d.qpos.copy())
        if len(charges)==4:
            faibles=np.minimum(faibles,[charges[k] for k in sorted(charges)])
        if trajet is not None:
            trajet.append(d.qpos.copy())
    m.opt.noslip_iterations = iterations_initiales
    dodo=d.qpos.copy()
    if bilan is not None and trajet is not None:
        bilan['debut_reveil']=len(trajet)
    if trajet is not None:
        trajet.append(dodo.copy())
    taille=emprise()
    print('Entraxe 85 mm. Nombre minimal de zones chargées sur 120 s, couple nul :',zones_min)
    print('Encombrement au repos XYZ (mm)',taille.round(2))
    if zones_min==4:
        print('Charges minimales des quatre zones (N)',faibles.round(2))
    cou=forme(geom_maillage('neck_reference_3dprint'))
    henge=forme(m.geom('henge').id)+forme(m.geom('henge_connectique').id)
    print('Intersection cou / Henge et connectique au repos (mm³)',round((henge^cou).volume(),1))
    print('Jeu cou / gabarit Servo 2040 au repos (mm, plafonné à 50)',round(cou.min_gap(forme(m.geom('servo2040_cablee').id),50),2))
    m.opt.disableactuator &= ~1
    levee=[1000*d.site('head').xpos.copy()]
    if repli_corrige:
        mesures,retour=reveiller(m,d,eveil,trajet)
        levee.extend(mesures)
        if bilan is not None:
            bilan['reveil_corrige']=retour
    else:
        transition(neutre,levee)
    delta=np.array(levee)-levee[0]
    indices=np.flatnonzero(delta[:,2]>=5.)
    derive=None
    if len(indices):
        i=indices[0]
        u=(5.-delta[i-1,2])/(delta[i,2]-delta[i-1,2])
        bord=delta[i-1,:2]+u*(delta[i,:2]-delta[i-1,:2])
        derive=round(float(np.linalg.norm(np.vstack([delta[:i,:2],bord]),axis=1).max()),2)
    ecart=1000*np.linalg.norm(d.site('head').xpos-pos_initiale)
    print('Retour au neutre de la référence (mm)',round(ecart,2))
    if bilan is not None:
        bilan.update(derive_premiers_5mm=derive, emprise_mm=taille.round(2).tolist(), zones_min=zones_min, retour_mm=round(ecart,2), avertissements=int(d.warning.number.sum()))
        bilan['repos_sans_couple']={
            'releves_a_1_hz':len(nombre_zones_chargées),
            'releves_avec_contact':sum(n>0 for n in nombre_zones_chargées),
            'releves_avec_quatre_zones':nombre_zones_chargées.count(4),
            'zones_au_dernier_releve':nombre_zones_chargées[-1],
        }
        if porte_sur_coque and zones_min == 4:
            bilan['repos_sans_couple']['charges_minimales_N'] = faibles.round(4).tolist()
    elif zones_min!=4 or ecart>=1 or np.any(d.warning.number):
        raise AssertionError((zones_min,ecart,d.warning.number))
    return m, eveil, dodo


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mg90s',action='store_true')
    parser.add_argument('--options',action='store_true')
    parser.add_argument('--emboitement',action='store_true',help='Rejouer le dodo centré sur les neuf MG90S.')
    args=parser.parse_args()
    prefixe='scene-emboitement' if args.emboitement else 'scene'
    suffixe='-options.xml' if args.options else '.xml'
    verifier(mg90s=args.mg90s or args.emboitement,scene=prefixe+suffixe,pose_video=args.emboitement)
