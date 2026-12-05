"""Vérification CAO d'un cycle du simulateur, avec les faisceaux et leurs rayons."""
import argparse
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from butees_antennes import ICI, lire, md
from fermeture import HENGE, STATIONS, ATTACHES, retour_du_bord
M=md.Manifold
ORIGINE=np.array([0.,0.,172.1316])
# Centres de la gaine Ø9 dans les repères fixe et mobile (mm).
LONGUEUR_LIBRE=147.
DEPART=[[-22,38,81],[-21,36,89],[-19.5,34,99]]
ARRIVEE=np.array([[-10,9,187],[-10,6,194],[-10.4,4.2,201],[-11,1,207],
                  [-14.6,.1,214],[-20.,-.8,221]])
ALTITUDES=[165.92,162.31,158.69,155.08,151.47,147.85,144.24,140.62,137.01,135.]
# Trois points libres pour chaque hauteur mesurée ; la boucle se loge côté +Y.
FORMES=np.array([
    [[-24.81, 32.103, 120.301], [-19.399, 29.7, 140.3], [-11.511, 13.717, 168.301]],
    [[-24.599, 32.813, 119.355], [-21.485, 32.31, 139.703], [-15.283, 14.592, 165.99]],
    [[-24.904, 33.483, 118.795], [-23.21, 34.675, 138.798], [-17.379, 13.878, 162.569]],
    [[-24.688, 34.977, 116.971], [-26.24, 37.655, 135.897], [-19.016, 14.833, 159.026]],
    [[-24.333, 37.18, 114.659], [-28.45, 39.504, 134.091], [-18.886, 17.497, 155.329]],
    [[-23.785, 35.929, 110.525], [-28.88, 42.885, 124.778], [-27.254, 30.164, 145.606]],
    [[-24.286, 36.762, 110.372], [-29.017, 44.531, 122.863], [-28.036, 32.524, 143.838]],
    [[-24.696, 37.693, 109.607], [-28.536, 47.028, 119.802], [-26.788, 38.271, 140.044]],
    [[-24.927, 38.675, 109.325], [-27.813, 47.205, 116.548], [-26.256, 40.471, 138.587]],
    [[-25.582, 38.962, 108.75], [-23.427, 48.857, 122.26], [-22.673, 26.462, 147.39]]])
ENTREE=[(-53,0,131.5),(-57,0,130),(-59,-4,126),(-58,-12,120),(-53,-21,115),
        (-46,-30,112),(-44.5,-33,102),(-30,-32,87),(-26,-32,77),(-26,-30.8,67),
        (-26,-26.4,58),(-26,-21.5,49.5),(-24.5,-16.2,41.3)]
SORTIE=[(17,0,131.5),(22,0,131),(27,-1,127),(29,-3,120),(30,-5,114),(30,-10,105)]


def courbe(points):
    p=np.asarray(points)
    abscisse=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return CubicSpline(abscisse,p,bc_type='natural')(np.linspace(0,abscisse[-1],1+int(abscisse[-1])))


def longueur(p): return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()


def boucle(poses):
    hauteur=np.clip(poses[:,2],ALTITUDES[-1],ALTITUDES[0])
    libres=PchipInterpolator(ALTITUDES[::-1],FORMES[::-1],axis=0)(hauteur)
    rot=poses[:,3:].reshape(-1,3,3)
    haut=(ARRIVEE-ORIGINE)@rot.transpose(0,2,1)+poses[:,None,:3]
    noeuds=np.concatenate([np.broadcast_to(DEPART,(len(poses),3,3)),libres,haut],axis=1)
    t=[0,8.5,19,37,57,79,99,106,113,120,127,134]
    base=CubicSpline(t,np.eye(len(t)),bc_type='natural')(np.linspace(0,t[-1],210))
    base=gaussian_filter1d(np.pad(base,((36,36),(0,0)),mode='reflect',reflect_type='odd'),
                           8.,axis=0)[36:-36]
    # Corriger seulement les trois points libres, dans la direction du gradient
    # de la longueur. Les deux extrémités suivent leurs reprises d'effort.
    for _ in range(6):
        tangentes=np.diff(base@noeuds,axis=1)
        longueurs=np.linalg.norm(tangentes,axis=-1)
        gradient=np.einsum('pi,npv->niv',np.diff(base[:,3:6],axis=0),tangentes/longueurs[:,:,None])
        ecart=LONGUEUR_LIBRE-longueurs.sum(1)
        noeuds[:,3:6]+=gradient*(ecart/(gradient**2).sum((1,2)))[:,None,None]
    cables=base@noeuds
    assert np.max(abs(np.linalg.norm(np.diff(cables,axis=1),axis=-1).sum(1)-LONGUEUR_LIBRE))<.01
    return cables


def troncon_balaye(points,sphere,sommets):
    # La marge de 0,12 mm couvre l'arrondi sur la grille de 0,1 mm.
    xyz=np.unique(np.rint(points.reshape(-1,3)*10),axis=0)*.1
    hull=M.hull_points(xyz)
    if hull.volume()>1e-8:
        return hull.minkowski_sum(sphere)
    return M.hull_points((xyz[:,None,:]+sommets).reshape(-1,3))


def tube_balaye(lignes,rayon):
    sphere=M.sphere((rayon+.12)*1.025,24)
    sommets=sphere.to_mesh().vert_properties[:,:3]
    for i in range(0,lignes.shape[1]-1,4):
        yield troncon_balaye(lignes[:,i:i+5,:],sphere,sommets)


def min_jeu(volumes,obstacle,plafond=20):
    return min(v.min_gap(obstacle,plafond) for v in volumes)


def jeu_sur_cycle(lignes, obstacle, seuil=3.25):
    """Affiner les enveloppes convexes trop larges près d'un obstacle.

    Garder chaque pose calculée et la pose commune entre deux intervalles.
    Une enveloppe contient le tronçon de gaine entier et son interpolation
    entre poses. La subdiviser évite de remplir l'intérieur d'une boucle.
    """
    sphere=M.sphere((4.5+.12)*1.025,24)
    sommets=sphere.to_mesh().vert_properties[:,:3]
    def intervalle(courbes):
        jeu=troncon_balaye(courbes,sphere,sommets).min_gap(obstacle,20)
        if jeu>=seuil or len(courbes)<=16 or np.ptp(courbes,axis=0).max()<.1:
            return jeu
        milieu=len(courbes)//2
        return min(intervalle(courbes[:milieu+1]),intervalle(courbes[milieu:]))
    return min(intervalle(lignes[:,i:i+5,:]) for i in range(0,lignes.shape[1]-1,4))


def boite_centree(dims,c):
    return M.cube(dims,center=True).translate(c)


def balayage_biellettes(t):
    parcours=[]
    pas=np.linalg.norm(np.diff(t,axis=0),axis=-1).max()
    for j in range(6):
        a,b=t[:,j],t[:,j+6]
        dix=(b-a)*(10/105)
        for start,end,r in [(a,b,1.5),(a,a+dix,4.),(b-dix,b,4.)]:
            sphere=M.sphere((r+pas)*1.025,24)
            for k in range(0,len(a)-1,250):
                pts=np.vstack((start[k:k+251],end[k:k+251]))
                parcours.append(M.hull_points(pts).minkowski_sum(sphere))
    return parcours


def controler(archive):
    w=np.load(archive)
    # Inclure les extrémités, la stabilisation passive et le réveil.
    index=np.unique(np.r_[np.arange(0,len(w['pose']),6),len(w['pose'])-1])
    poses=w['pose'][index]
    cables=boucle(poses)
    rot=poses[:,3:].reshape(-1,3,3)
    tete=(cables-poses[:,None,:3])@rot+ORIGINE
    entre_poses=max(np.linalg.norm(np.diff(arr,axis=0),axis=-1).max() for arr in (cables,tete))
    rad=4.5+entre_poses
    mobiles=list(tube_balaye(cables,rad))
    dans_tete=list(tube_balaye(tete,rad))
    h=boite_centree([64,38,19],HENGE)+boite_centree([70,16,20],HENGE)
    colliers=M.batch_boolean([boite_centree([2.8,42,23], [x,0,HENGE[2]])
              +boite_centree([5,4,5],[x,-20.3,HENGE[2]+10]) for x in STATIONS],md.OpType.Add)
    cou=lire(ICI/'cou-fermeture.stl').translate(ATTACHES)
    selle=lire(ICI/'selle-fermeture.stl')
    berceau=lire(ICI/'berceau-fermeture.stl')
    corps=lire(ICI/'corps-fermeture.stl')
    coque=lire(ICI/'tete-fermeture.stl')+lire(ICI/'facade-fermeture.stl')
    camera=lire(ICI/'camera-fermeture.stl')
    carte_servo=boite_centree([74,46,26],[-10,0,106])
    mesures={}
    for n,obj in [('Henge',h),('colliers',colliers),('selle',selle),('corps',corps),
                  ('berceau HP avec guide',berceau),('platine servo',lire(ICI/'platine-servo-fermeture.stl')),
                  ('carte Servo 2040',carte_servo)]:
        mesures['faisceau / '+n]=min_jeu(mobiles,obj)
    dossier_toit=ICI.parent/'toit-flex'
    with np.load(dossier_toit/'gabarits-nappe.npz') as data:
        nappe=M(md.Mesh(data['nappe_xyz'],data['nappe_tri']))
        guide=M(md.Mesh(data['guide_xyz'],data['guide_tri']))
    # Boîte englobante du circuit, des composants et de la réserve XIAO.
    # Les fixations natives touchent la carte. Tester seulement la matière
    # ajoutée à la coque arrière contre ce gabarit volontairement majoré.
    bas=np.array([-38.347,-23.101,230.3])
    haut=np.array([32.154,31.094,253.405])
    respeaker=boite_centree(haut-bas,(haut+bas)/2)
    arriere=lire(ICI/'tete-fermeture.stl')
    ajout=arriere-lire(dossier_toit/'pollen_head_back.stl')
    # Deux tessellations de la même peau peuvent laisser une lamelle de
    # quelques 10^-7 mm³ dans leur différence. Mesurer aussi la matière
    # présente dans la réserve de 3,2 mm, sur les STL effectivement exportés.
    reserve=boite_centree(haut-bas+6.4,(haut+bas)/2)
    residue=abs((ajout^reserve).volume())
    assert residue<1e-6, ('Matière ajoutée dans la réserve reSpeaker',residue)
    mesures['ajouts arrière / reSpeaker']=3.2  # borne inférieure vérifiée
    assert abs((guide-arriere).volume())<.05, 'Guide de nappe amputé'
    assert abs((coque^nappe).volume())<.002, 'Nappe pincée dans la tête'
    for n,obj in [('cou',cou),('coque tête',coque),('support caméra',camera),
                  ('reSpeaker',respeaker),('nappe',nappe),('guide de nappe',guide)]:
        mesures['faisceau / '+n]=min_jeu(dans_tete,obj)
    cycle=w['pose']
    cables_cycle=boucle(cycle)
    dans_tete_cycle=(cables_cycle-cycle[:,None,:3])@cycle[:,3:].reshape(-1,3,3)+ORIGINE
    cale=lire(ICI/'cale-usb-fermeture.stl')
    assert abs((cale^arriere).volume())<.01 and cale.min_gap(arriere,1)<.01
    mesures['cale USB / reSpeaker']=cale.min_gap(respeaker,20)
    mesures['cale USB / nappe']=cale.min_gap(nappe,20)
    mesures['cale USB / guide de nappe']=cale.min_gap(guide,20)
    mesures['cale USB / cou']=cale.min_gap(cou,20)
    # Vérifier le passage du collier de 2,5 mm et la gorge Ø9 de la cale.
    passage=boite_centree([2.5,15,1.2],[-20.4,-9,220.7])
    assert abs((passage^(cale+arriere)).volume())<.002
    z_bas=cale.bounding_box()[2]
    for i in range(dans_tete_cycle.shape[1]-1):
        axes=dans_tete_cycle[:,i:i+2]
        if axes[:,:,2].max()+4.5<z_bas:
            continue
        derive=np.linalg.norm(axes-axes[0],axis=-1).max()
        enveloppe=M.sphere((4.5+derive)*1.004,64)
        gaine=M.batch_hull([enveloppe.translate(q) for q in axes[0]])
        assert abs((cale^gaine).volume())<.001, 'Gaine comprimée dans la cale'
    for nom,obstacle,trajet in [('corps',corps,cables_cycle),('coque tête',coque,dans_tete_cycle),
            ('cou',cou,dans_tete_cycle),('Henge',h,cables_cycle),('colliers',colliers,cables_cycle),
            ('nappe',nappe,dans_tete_cycle),('guide de nappe',guide,dans_tete_cycle),
            ('reSpeaker',respeaker,dans_tete_cycle)]:
        cle='faisceau / '+nom
        if mesures[cle]<3.25:
            mesures[cle]=jeu_sur_cycle(trajet,obstacle)
    t=w['tiges']
    parcours=balayage_biellettes(t)
    toutes=w['pose']
    parcours_tete=balayage_biellettes((t-toutes[:,None,:3])@toutes[:,3:].reshape(-1,3,3)+ORIGINE)
    for n,obj in [('coque tête',coque),('support caméra',camera)]:
        mesures['biellettes et chapes / '+n]=min_jeu(parcours_tete,obj)
    for n,obj in [('Henge',h),('colliers',colliers),('selle',selle),
                  ('guide bas',berceau-lire(ICI/'berceau-hp-5w-porteur.stl')),
                  ('coque corps',corps),('Servo 2040',carte_servo)]:
        mesures['biellettes et chapes / '+n]=min_jeu(parcours,obj)
    for n,p,r in [('entrée',ENTREE,2.6),('sortie',SORTIE,2.8)]:
        segments=list(tube_balaye(courbe(p)[None,:,:],r))
        mesures['fils '+n+' / biellettes']=min(min_jeu(parcours,o) for o in segments)
        mesures['fils '+n+' / faisceau mobile']=min(min_jeu(mobiles,o) for o in segments)
        mesures['fils '+n+' / coque corps']=min_jeu(segments,corps)
    # Distance synchrone entre le faisceau et chacune des six tiges (chapes Ø8).
    valeurs=[]
    for f,stations in zip(cables_cycle,t):
        a,b=stations[:6],stations[6:]
        v=b-a
        delta=f[:,None,:]-a
        u=np.clip((delta*v).sum(-1)/(v*v).sum(-1),0.,1.)
        distance=np.linalg.norm(delta-u[:,:,None]*v,axis=-1)
        valeurs.append(np.min(distance-np.where((u<.1)|(u>.9),4.,1.5)))
    deplacement=np.linalg.norm(np.diff(cables_cycle,axis=0),axis=-1).max()+np.linalg.norm(np.diff(t,axis=0),axis=-1).max()
    mesures['faisceau / biellettes']=min(valeurs)-4.5-deplacement-np.linalg.norm(np.diff(cables_cycle,axis=1),axis=-1).max()/2
    mesures['support caméra / cou']=camera.min_gap(cou,10)
    assert abs((h^selle).volume())<.01, 'La selle empiète sur le boîtier du Henge'
    assert h.min_gap(selle,10)<.01, 'Le boîtier doit porter sur ses deux traverses'
    coques=[]; volumes=[]
    brut=lire(ICI/'corps-haut-reserves.stl')
    tete_brute=lire(ICI.parent/'toit-flex/pollen_head_front.stl')+lire(ICI.parent/'toit-flex/pollen_head_back.stl')
    parois,_=retour_du_bord(brut,tete_brute)
    controle=np.unique(np.r_[np.arange(0,len(poses),12),len(poses)-1])
    reactions=w['charges']
    altitude_repos=toutes[int(w['depart_reveil']),2]
    for echantillon in controle:
        p=poses[echantillon]
        r=p[3:].reshape(3,3)
        vers_corps=np.c_[r,p[:3]-r@ORIGINE]
        tete_mobile=coque.transform(vers_corps)
        cou_mobile=cou.transform(vers_corps)
        coques.append([tete_mobile.min_gap(h,36),tete_mobile.min_gap(colliers,36),
                       cou_mobile.min_gap(h,36),cou_mobile.min_gap(colliers,36)])
        # La peau déformable du solveur pénètre légèrement le siège en charge.
        # Vérifier les parois à la pose exacte et limiter l'enfoncement sur
        # le seul chant porteur à 0,10 mm vertical. Hors contact, test strict.
        volumes.append(abs((tete_mobile^parois).volume()))
        # La réaction du solveur tombe à zéro dès que la charge est reprise.
        # Pendant les premiers centièmes de la levée, l'empreinte numérique
        # peut encore se détendre sur le chant, à parois déjà libres.
        au_siege=max(reactions[index[echantillon]])>.001 or p[2]<=altitude_repos+.10
        piece=tete_mobile.translate([0,0,.10]) if au_siege else tete_mobile
        volumes.append(abs((piece^corps).volume()))
    for n,j in zip(('coque tête / Henge','coque tête / colliers','cou / Henge','cou / colliers'),np.min(coques,axis=0)):
        mesures[n]=j
    print('Interférence maximale hors contact autorisé, mm³',round(max(volumes),6))
    ab=np.diff(cables,axis=1)
    a,b=ab[:,:-1],ab[:,1:]
    norme=np.linalg.norm
    rayon=norme(a,axis=-1)*norme(b,axis=-1)*norme(a+b,axis=-1)/np.maximum(2*norme(np.cross(a,b),axis=-1),1e-12)
    print('Longueur libre entre repères (mm)',round(longueur(cables[0]),2),'rayon minimal axe (mm)',round(rayon.min(),2))
    for nom,j in mesures.items(): print(nom,round(j,3),flush=True)
    assert max(volumes)<.01, 'Interférence des coques'
    assert min(mesures.values())>0, 'Un volume de contrôle rencontre une pièce'
    for n in ('faisceau / platine servo','faisceau / carte Servo 2040',
              'faisceau / corps','faisceau / coque tête','faisceau / reSpeaker','ajouts arrière / reSpeaker',
              'faisceau / nappe','faisceau / guide de nappe','cale USB / reSpeaker','cale USB / nappe',
              'faisceau / Henge','faisceau / colliers','faisceau / cou','faisceau / biellettes',
              'biellettes et chapes / Henge','biellettes et chapes / colliers','support caméra / cou'):
        assert mesures[n]>=3,(n,mesures[n])
    return mesures


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    controler(parser.parse_args().trace)
