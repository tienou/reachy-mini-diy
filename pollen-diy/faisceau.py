"""Longueur géométrique et jeux d'une boucle USB entre corps et tête."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from jeu_faisceau import ControlePassage, PAROIS, EQUIPEMENTS_TETE

from verifier import geometrie, mj, monde, solide
from passage_cou import REPRISE_CORPS, REPRISE_TETE, LONGUEUR_A_LA_BRIDE, DIRECTION_BOUCLE
from passage_cou import POSITIONS_BOUCLE, FLECHES_BOUCLE
from bride import INDEX_BRIDE, pente_bride
from cablage_nfc import INDEX_JONCTION, angle_jonction

# Centres des deux extrémités et des guides droits (gabarit de faisceau Ø9).
CORPS = np.array([[-22.,38.,81.],[-21.,36.,89.],[-19.5,34.,99.]])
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
        if nom == 'pi4_pcb' and m.geom_type[i] == mj.mjtGeom.mjGEOM_MESH:
            centre, orientation = repere('pi')
            volumes.append((nom, centre, orientation, np.array([42.5,28.,.8]), False))
        elif nom.startswith('pi4_') or nom in ('henge','henge_connectique','hp_5w_gabarit'):
            volumes.append((nom, d.geom_xpos[i].copy()*1000, d.geom_xmat[i].reshape(3,3).copy(),
                            1000*m.geom_size[i], nom=='hp_5w_gabarit'))
        elif nom in ('servo2040_cablee','fiche_usb_servo','sortie_bornier_servo','fiches_jr','sortie_fils_jr'):
            v,f = geometrie(m,i)
            for piece in solide((monde(d,i,v)-origine)@axes,f).decompose():
                b = np.array(piece.bounding_box())
                volumes.append((nom,origine+axes@((b[:3]+b[3:])/2),axes,(b[3:]-b[:3])/2,False))
    return volumes


def mesurer(m, poses, libre=None, cartes=False, enregistrer_courbe=None, *, surfaces=None,
            reprise_corps=None, direction_boucle=None, points_boucle=None):
    """La flèche d'un arc latéral règle la longueur entre deux reprises fixes."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    corps=d.body('body_down_3dprint')
    R0=corps.xmat.reshape(3,3).copy()
    P0=1000*corps.xpos.copy()
    guides=REPRISE_CORPS if cartes else CORPS
    guides_tete=REPRISE_TETE if cartes else TETE
    longueur_par_defaut=LONGUEUR_A_LA_BRIDE if cartes else 180.
    direction=DIRECTION_BOUCLE if cartes else np.array([-.57,.82,0.])
    fractions=POSITIONS_BOUCLE if cartes else np.array([.32,.68])
    amplitudes=FLECHES_BOUCLE[:,None] if cartes else 1.
    if cartes and mj.mj_name2id(m,mj.mjtObj.mjOBJ_MESH,'head_one_3dprint_collider_0_fine')>=0:
        guides=np.array([[46.15,35.94,106.65],[45.15,42.14,113.35],[44.40,49.37,121.89]])
        azimut,elevation=np.deg2rad([157.92,-17.20])
        direction=np.array([np.cos(elevation)*np.cos(azimut),np.cos(elevation)*np.sin(azimut),np.sin(elevation)])
        fractions=np.array([.36892,.77248])
        amplitudes=np.array([[1.],[.52710]])
        # Cote le long de la gaine Ø9, du repère bas au centre de la bride.
        longueur_par_defaut=165.
    if reprise_corps is not None:
        guides=np.asarray(reprise_corps)
    if direction_boucle is not None:
        direction=np.asarray(direction_boucle)
    if points_boucle is not None:
        premier, second, amplitude = points_boucle
        fractions=np.array([premier,second])
        amplitudes=np.array([[1.],[amplitude]])
    if libre is None:
        libre=longueur_par_defaut
    borne=0.
    rayon_min=np.inf
    jeu_biellettes=np.inf
    impossibles=0
    volumes=volumes_cartes(m,d) if cartes and surfaces is None else []
    jeux={nom:np.inf for nom,*_ in volumes}
    passage=surfaces if surfaces is not None else (ControlePassage(m) if cartes else None)
    nb_parois=0
    # Une base de splines fixe fait varier la course sans déplacer les guides.
    noeuds=np.array([0,8.5,19,51,83,104,111,118,125,132,139])
    spline=CubicSpline(noeuds,np.eye(len(noeuds)),bc_type='natural')
    temps=np.linspace(0,139,220)
    base=spline(temps)
    derivee_seconde=spline(noeuds,2)
    avec_grove=cartes and mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,'liaison_grove_nfc')>=0
    pente_jonction=spline(noeuds[5+INDEX_JONCTION],1)
    if cartes:
        # La bride immobilise à la fois un point matériel et sa tangente.
        # Toute la longueur au-dessus reste solidaire de la tête.
        k=5+INDEX_BRIDE
        identite=np.eye(len(noeuds)+1)
        pente=identite[-1]
        inf=CubicSpline(noeuds[:k+1],identite[:k+1],bc_type=((2,0*pente),(1,pente)))
        sup=CubicSpline(noeuds[k:],identite[k:-1],bc_type=((1,pente),(2,0*pente)))
        t_bas=np.linspace(0,noeuds[k],190)
        t_haut=np.linspace(noeuds[k],noeuds[-1],35)
        temps=np.r_[t_bas,t_haut[1:]]
        base=np.vstack([inf(t_bas),sup(t_haut[1:])])
        derivee_seconde=np.vstack([inf(noeuds[:k+1],2),sup(noeuds[k:],2)])
        pente_jonction=sup(noeuds[5+INDEX_JONCTION],1)
        tangente=pente_bride(guides_tete)
        branche_fixe=longueur(sup(t_haut)@np.vstack([np.zeros((5,3)),guides_tete,tangente]))
    fin_reglage=len(t_bas) if cartes else len(temps)
    pas_max=np.diff(temps).max()
    reserve_min=np.inf
    angle_grove=0.
    for index,q in enumerate(poses):
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        R=R0@corps.xmat.reshape(3,3).T
        def vers_corps(points):
            return 1000*(points-corps.xpos)@R.T+P0
        tete=d.site('head')
        haut=guides_tete@(R@tete.xmat.reshape(3,3)).T+vers_corps(tete.xpos)
        delta=haut[0]-guides[-1]
        borne=max(borne,longueur(guides)+np.linalg.norm(delta)+longueur(haut))
        def points_controle(fleche):
            milieu=guides[-1]+fractions[:,None]*delta
            milieu+=amplitudes*direction*fleche
            points=np.vstack([guides,milieu,haut])
            return np.vstack([points,R@tete.xmat.reshape(3,3)@tangente]) if cartes else points
        def courbe(fleche):
            return base@points_controle(fleche)
        def distance_reglage(f):
            return longueur(courbe(f)[:fin_reglage])
        reserve_min=min(reserve_min,libre-distance_reglage(0.))
        if distance_reglage(0.)>libre or distance_reglage(95.)<libre:
            impossibles+=1
            continue
        fleche=brentq(lambda f:distance_reglage(f)-libre,0,95)
        cable=courbe(fleche)
        if avec_grove:
            vers_cou=-(pente_jonction@points_controle(fleche))@(R@tete.xmat.reshape(3,3))
            angle_grove=max(angle_grove,angle_jonction(vers_cou))
        if passage is not None:
            nb_parois+=1
            monde_cable=(cable-P0)@R+1000*corps.xpos
            if enregistrer_courbe is not None:
                # Coordonnées monde en mètres, y compris les deux extrémités.
                enregistrer_courbe(monde_cable[np.r_[0:len(cable)-1:5, len(cable)-1]] / 1000)
            # La dérivée seconde est linéaire par intervalle entre les nœuds.
            acceleration=np.linalg.norm(derivee_seconde@points_controle(fleche),axis=1).max()
            passage.relever(d,monde_cable,acceleration*pas_max**2/8)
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
                rayon_mini_mm=round(rayon_min,2) if np.isfinite(rayon_min) else None,
                jeu_tiges_mm=round(jeu_biellettes,2) if np.isfinite(jeu_biellettes) else None)
    if cartes:
        bilan.update(longueur_testee_mm=round(libre+branche_fixe,2),longueur_a_la_bride_mm=libre,
                     branche_fixe_mm=round(branche_fixe,2),reserve_boucle_mini_mm=round(reserve_min,2))
        bilan['jeux_cartes_mm']={k:round(v,2) for k,v in jeux.items()} if impossibles<len(poses) else {}
        bilan['poses_parois']=nb_parois
        bornes=passage.resultat() if nb_parois else {}
        bilan['jeux_parois_borne_inferieure_mm']={k:v for k,v in bornes.items() if k in PAROIS}
        bilan['jeux_liaisons_borne_inferieure_mm']={k:v for k,v in bornes.items() if k not in PAROIS|EQUIPEMENTS_TETE}
        bilan['jeux_tete_borne_inferieure_mm']={k:v for k,v in bornes.items() if k in EQUIPEMENTS_TETE}
        if avec_grove:
            bilan['angle_jonction_grove_max_deg']=float(np.ceil(angle_grove*1000)/1000)
    return bilan
