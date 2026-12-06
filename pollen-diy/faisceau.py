"""Longueur géométrique et jeux d'une boucle USB entre corps et tête."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from scipy.spatial import cKDTree

from verifier import geometrie, mj, monde, solide

# Centres des deux extrémités et des guides droits (gabarit de faisceau Ø9).
CORPS = np.array([[-22.,38.,81.],[-21.,36.,89.],[-19.5,34.,99.]])
# Points de reprise côté corps, après déplacement de la Servo 2040.
CORPS_PLATINE = np.array([[37.74,55.27,98.34],[34.11,54.53,108.09],[30.38,53.94,120.06]])
TETE = np.array([[-10.,9.,187.],[-10.,6.,194.],[-10.4,4.2,201.],[-11.,1.,207.],
                 [-14.6,.1,214.],[-20.,-.8,221.]]) - [0.,0.,172.1316]


def longueur(courbe):
    return np.linalg.norm(np.diff(courbe,axis=0),axis=1).sum()


def volumes_cartes(m, d):
    """Boîtes de connecteurs et cylindre du HP dans le repère du calcul du câble."""
    from platine import repere
    origine, axes = repere('servo')
    volumes = []
    for i in range(m.ngeom):
        nom = m.geom(i).name
        if nom.startswith('pi4_') or nom in ('henge','henge_connectique','hp_5w_gabarit'):
            volumes.append((nom, d.geom_xpos[i].copy()*1000, d.geom_xmat[i].reshape(3,3).copy(),
                            1000*m.geom_size[i], nom=='hp_5w_gabarit'))
        elif nom in ('servo2040_cablee','fiche_usb_servo','sortie_bornier_servo','fiches_jr','sortie_fils_jr'):
            v,f = geometrie(m,i)
            for piece in solide((monde(d,i,v)-origine)@axes,f).decompose():
                b = np.array(piece.bounding_box())
                volumes.append((nom,origine+axes@((b[:3]+b[3:])/2),axes,(b[3:]-b[:3])/2,False))
    return volumes


def surfaces_passage(m):
    noms={'head_front_3dprint','head_back_3dprint','neck_reference_3dprint',
          'body_top_3dprint','body_down_3dprint','platine_henge_servo','contreplaque_henge_servo'}
    surfaces=[]
    for i in range(m.ngeom):
        if m.geom_dataid[i]<0:
            continue
        nom=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
        if nom in noms:
            mesh=solide(*geometrie(m,i)).refine_to_length(1.3).to_mesh()
            surfaces.append((nom,i,cKDTree(mesh.vert_properties[:,:3])))
    return surfaces


def mesurer(m, poses, libre=None, cartes=False):
    """La flèche d'un arc latéral règle la longueur entre deux reprises fixes."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    corps=d.body('body_down_3dprint')
    R0=corps.xmat.reshape(3,3).copy()
    P0=1000*corps.xpos.copy()
    guides=CORPS_PLATINE if cartes else CORPS
    if libre is None:
        libre=160.73 if cartes else 180.
    direction=np.array([np.cos(np.deg2rad(135.72)),np.sin(np.deg2rad(135.72)),0.]) if cartes else np.array([-.57,.82,0.])
    borne=0.
    rayon_min=np.inf
    jeu_biellettes=np.inf
    impossibles=0
    volumes=volumes_cartes(m,d) if cartes else []
    jeux={nom:np.inf for nom,*_ in volumes}
    surfaces=surfaces_passage(m) if cartes else []
    jeux_parois={nom:np.inf for nom,_,_ in surfaces}
    nb_parois=0
    # Une base de splines fixe fait varier la course sans déplacer les guides.
    noeuds=np.array([0,8.5,19,51,83,104,111,118,125,132,139])
    base=CubicSpline(noeuds,np.eye(len(noeuds)),bc_type='natural')(np.linspace(0,139,220))
    for index,q in enumerate(poses):
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        R=R0@corps.xmat.reshape(3,3).T
        def vers_corps(points):
            return 1000*(points-corps.xpos)@R.T+P0
        tete=d.site('head')
        haut=TETE@(R@tete.xmat.reshape(3,3)).T+vers_corps(tete.xpos)
        delta=haut[0]-guides[-1]
        borne=max(borne,longueur(guides)+np.linalg.norm(delta)+longueur(haut))
        def courbe(fleche):
            milieu=guides[-1]+np.array([.32,.68])[:,None]*delta
            milieu+=direction*fleche
            return base@np.vstack([guides,milieu,haut])
        if longueur(courbe(0.))>libre or longueur(courbe(95.))<libre:
            impossibles+=1
            continue
        fleche=brentq(lambda f:longueur(courbe(f))-libre,0,95)
        cable=courbe(fleche)
        if surfaces and (index%16==0 or index==len(poses)-1):
            nb_parois+=1
            monde_cable=(cable-P0)@R/1000+corps.xpos
            for nom,i,arbre in surfaces:
                local=(monde_cable-d.geom_xpos[i])@d.geom_xmat[i].reshape(3,3)*1000
                # Un sommet du maillage dans l'enveloppe Ø9 prouve le contact.
                # Une distance positive aux sommets est une borne supérieure.
                jeux_parois[nom]=min(jeux_parois[nom],float(arbre.query(local)[0].min())-4.5)
        for nom,centre,rotation,taille,cylindrique in volumes:
            local=(cable-centre)@rotation
            if cylindrique:
                # MuJoCo indique rayon et demi-hauteur.
                ecarts=np.c_[np.linalg.norm(local[:,:2],axis=1)-taille[0],abs(local[:,2])-taille[1]]
            else:
                ecarts=abs(local)-taille
            surface=np.linalg.norm(np.maximum(ecarts,0),axis=1)+np.minimum(ecarts.max(axis=1),0)
            jeux[nom]=min(jeux[nom],float(surface.min()-4.5))
        a,b=np.diff(cable,axis=0)[:-1],np.diff(cable,axis=0)[1:]
        aire=np.linalg.norm(np.cross(a,b),axis=1)
        rayons=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1)/(2*np.maximum(aire,1e-12))
        rayon_min=min(rayon_min,rayons.min())
        for j in range(1,7):
            debut=vers_corps(d.joint(f'passive_{j}').xanchor)
            fin=vers_corps(d.site(f'closing_{j}_1').xpos if j<6 else d.joint('passive_7').xanchor)
            axe=fin-debut
            t=np.clip((cable-debut)@axe/(axe@axe),0,1)
            dist=np.linalg.norm(cable-debut-t[:,None]*axe,axis=1)
            jeu_biellettes=min(jeu_biellettes,(dist-4.5-1.5).min())
    bilan=dict(longueur_testee_mm=libre, minimum_geometrique_mm=round(borne,2),
                poses_impossibles=impossibles, poses=len(poses),
                rayon_mini_mm=round(rayon_min,2),jeu_tiges_mm=round(jeu_biellettes,2))
    if cartes:
        bilan['jeux_cartes_mm']={k:round(v,2) for k,v in jeux.items()} if impossibles<len(poses) else {}
        bilan['poses_parois']=nb_parois
        bilan['jeux_parois_borne_superieure_mm']={k:round(v,2) for k,v in jeux_parois.items()} if nb_parois else {}
    return bilan
