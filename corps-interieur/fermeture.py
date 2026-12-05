"""Coques à portées internes, cou raccourci et selle à plat. Cotes en mm."""
import sys
import numpy as np
from butees_antennes import ICI, lire, exporter, md, butee
from optique import monture_et_verres

sys.path.insert(0,str(ICI.parent/'simulation'))
from fermeture_interieure import ATTACHES, HENGE, ROT, REPOS, ORIGINE
M=md.Manifold
VIS_COU=[(x,y) for x in (-8.,2.) for y in (-41.,41.)]
PLAN_OREILLE=180.
STATIONS=(-30.,-5.)


def pastille(p,r,h):
    return M.cylinder(h,r,r,48).translate(p)


def boite(a,b):
    return M.cube(np.subtract(b,a)).translate(a)


def barre(p,q,r,z,h):
    return M.batch_hull([pastille([*v,z],r,h) for v in (p,q)])


def ancrer(bras,peau,point):
    # Enlever la portion du bras qui sort à travers la peau. Les volumes libres
    # intérieur et extérieur sont disjoints au droit d'une paroi continue.
    morceaux=(bras-peau).decompose()
    interne=max(morceaux,key=lambda s:(s^point).volume())
    assert (interne^point).volume()>0
    return interne+(bras^peau)


def passages_biellettes():
    # Dans le repère de la tête, les rotules sont fixes et les tiges
    # décrivent un éventail. Les deux vecteurs encadrent la descente.
    familles=[((8.65,21.76),(-.447,.086,.891),(-.783,.147,.604)),
              ((-3.48,28.76),(.111,-.232,.967),(-.145,-.265,.954)),
              ((-41.17,7),(-.084,-.319,.944),(-.349,-.4,.849))]
    volumes=[]
    for (x,y),debut,fin in familles:
        for cote in (-1,1):
            origine=np.array([x,cote*y,206.13])
            axes=np.array([debut,fin])*[1,cote,1]
            for longueur,rayon in [(10,7.5),(48,5.2)]:
                bille=M.sphere(rayon,32)
                volumes.append(M.batch_hull([bille.translate(p) for p in
                    [origine,*(origine-longueur*axes)]]))
    return M.batch_boolean(volumes,md.OpType.Add)


def retour_du_bord(corps, tete):
    """Deux surfaces porteuses dans les flancs, sous le chant natif du corps."""
    tete_posee=tete.hull().transform(np.c_[ROT,REPOS-ROT@ORIGINE])
    lunettes=monture_et_verres().hull().transform(np.c_[ROT,REPOS-ROT@ORIGINE])
    portee=[]
    cretes=[]
    for angle in range(-180,180,2):
        direction=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))])
        def intersections(piece,z):
            return piece.ray_cast([*(90*direction),z],[*(25*direction),z])
        # Retrouver la crête et prendre racine dans les deux peaux existantes.
        bas,haut=120.,188.
        for _ in range(10):
            milieu=(bas+haut)/2
            if intersections(corps,milieu): bas=milieu
            else: haut=milieu
        z=bas
        cretes.append(z)
        paroi=intersections(corps,z-2.5)
        racine=np.mean([np.linalg.norm(hit.position[:2]) for hit in paroi[:2]])
        # Épaissir le bord vers l'intérieur sous les joues. La cavité
        # est ensuite moulée sur la silhouette de la tête en position dodo.
        extension=np.clip((abs(direction[1])-.35)/.42,0.,1.)*11.+10.*direction[1]**8
        sommet=z-1.6+3.*direction[1]**8
        portee.append([[*(r*direction),h] for r,h in
                       [(racine-1.,z-12.),(racine+1.,z-12.),(racine+.8,sommet),
                        (racine-2.-extension,sommet),(racine-2.-extension,sommet-2.4)]])
    def anneau(sections):
        faces=[]
        largeur=len(sections[0])
        total=largeur*len(sections)
        for i in range(len(sections)):
            for j in range(largeur):
                a,b=largeur*i+j,largeur*i+(j+1)%largeur
                faces.extend([[a,(a+largeur)%total,(b+largeur)%total],
                              [a,(b+largeur)%total,b]])
        piece=M(md.Mesh(np.float32(sections).reshape(-1,3),np.uint32(faces)))
        assert piece.status()==md.Error.NoError and piece.volume()>0
        return piece
    passage=M.batch_hull([tete_posee,tete_posee.translate([0.,0.,48.])])
    retrait=M.batch_hull([lunettes,lunettes.translate([0.,0.,48.])]).minkowski_sum(M.sphere(1.5,24))
    flancs=boite([-90,32,115],[90,90,189])+boite([-90,-90,115],[90,-32,189])
    # Le dos de la coque masque les deux passages des chapes en position basse.
    # Prolonger la peau native en déplaçant ses sommets. Une coupe de la paroi
    # conserve ses faces intérieure et extérieure et un seul chant supérieur.
    def transition(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)

    def galber(sommets):
        sommets=sommets.copy()
        azimut=np.degrees(np.arctan2(sommets[:,1],sommets[:,0]))
        crete=np.interp(azimut,np.arange(-180,180,2),cretes,period=360)
        zone=transition(1.+(sommets[:,2]-crete)/24.)
        dos=transition((abs(azimut)-125.)/39.)
        joues=np.exp(-((abs(azimut)-86.)/6.)**2)
        raccord_dos=np.exp(-((abs(azimut)-135.)/7.)**2)
        sommets[:,2]+=zone*(18.*dos+3.*joues+4.2*raccord_dos)
        return sommets

    paroi=corps.warp_batch(galber)-retrait
    # Chanfreiner l’entrée des portées côté dos. À la descente, les
    # biellettes amènent le menton légèrement en arrière avant son centrage.
    arriere=boite([-50,-37,145],[-34,37,170])
    entree=tete_posee.translate([-.65,0,.12])^arriere
    return paroi,(anneau(portee)^flancs)-passage-retrait-entree



def coques():
    corps=lire(ICI/'corps-haut-reserves.stl')
    peau=lire(ICI.parent/'toit-flex/pollen_head_back.stl')
    facade=lire(ICI.parent/'toit-flex/pollen_head_front.stl')
    paroi=corps
    from logements_antennes import logements
    tete=logements(peau,facade)
    # Élargir la bouche existante sous la tête jusqu'au passage du Henge.
    # La découpe finit sous le nez, en amont du bord avant et des fixations de l'œil.
    bouche=M.batch_hull([pastille([x,y,168],4,21) for x in (4,30) for y in (-20,20)])
    tete-=bouche
    facade-=bouche
    paroi,portee=retour_du_bord(paroi,tete+facade)
    corps=paroi+portee
    # Quatre vis M2,5 traversent le cou par le dessous, puis mordent dans
    # ces deux tablettes solidaires de la paroi. Le toit et la caméra sont libres.
    z=PLAN_OREILLE+ATTACHES[2]
    for signe in (-1,1):
        ps=[np.array([x+ATTACHES[0],y]) for x,y in VIS_COU if np.sign(y)==signe]
        appui=barre(*ps,3.8,z,3.8)
        racine=barre([ps[0][0],signe*79],[ps[1][0],signe*79],3.8,z,3.8)
        tablette=ancrer(M.batch_hull([appui,racine]),peau,appui)
        for x,y in ps:
            tablette-=pastille([x,y,z-.1],1.05,4.2)
        tete+=tablette
    # Reprise d'effort du double USB sur la paroi arrière, à côté du repère
    # (-20, -0.8, 221), sous la reSpeaker. Lumière de 3.2 × 1.8 mm.
    bout=boite([-24,-12.5,217.5],[-17,-10.7,224.5])
    console=M.batch_hull([bout,boite([-61,-13.1,216],[-55,-10.2,225])])
    console=ancrer(console,peau,bout)-boite([-22,-14,219.8],[-18.8,-9,221.6])
    tete+=console
    entailles=passages_biellettes()
    return corps,tete-entailles,facade-entailles


def contact_chant():
    """Échantillonner le contact des deux STL pour les collisions MuJoCo."""
    b=lire(ICI/'corps-fermeture.stl')
    h=lire(ICI/'tete-fermeture.stl')+lire(ICI/'facade-fermeture.stl')
    T=np.c_[ROT,REPOS-ROT@ORIGINE]
    sol=h.transform(T)
    cv=sol.hull()
    patches=[]
    for angle in range(0,360,5):
        d=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))])
        candidats=[]
        for rad in np.arange(48,75,.25):
            x,y=d*rad
            hs=sol.ray_cast([x,y,115],[x,y,210]); ch=cv.ray_cast([x,y,115],[x,y,210])
            if not hs or not ch:continue
            z=hs[0].position[2]
            if abs(z-ch[0].position[2])>.06:continue
            pt=np.array(ch[0].position);n=np.array(ch[0].normal)
            if n[2]>-.26:continue
            # Le bord inférieur remplit le volume juste sous le point de contact.
            hits=b.ray_cast(pt-.25*n,pt+1.6*n)
            if hits and np.linalg.norm(np.array(hits[0].position)-pt)<.06:
                candidats.append((pt,n))
        if len(candidats)>=3:
            patches.append((angle,*candidats[len(candidats)//2]))
    return h.hull(),patches


def cou_et_camera():
    origine=lire(ICI/'cou-passage-deporte.stl')
    piece=origine^boite([-80,-80,160],[80,80,PLAN_OREILLE])
    for x,y in VIS_COU:
        piece+=pastille([x,y,PLAN_OREILLE-3.5],3.6,3.5)
        piece-=pastille([x,y,175],1.4,6)
    camera=lire(ICI.parent/'toit-flex/camera_holder.stl')
    cou=piece.translate(ATTACHES)
    contours=[p for p in origine.slice(169).to_polygons() if max(np.ptp(p,axis=0))<9]
    assert len(contours)==6
    gardes=M.batch_boolean([md.CrossSection.hull_points(p).offset(2.2).extrude(10)
                            .translate(ATTACHES+[0,0,167]) for p in contours],md.OpType.Add)
    jeu=M.sphere(3.2,32)
    bas=camera^boite([-30,-50,199],[31,50,222])
    cou=max((cou-(bas.minkowski_sum(jeu)-gardes)).decompose(),key=lambda s:s.volume())
    # Évasement tangent au faisceau réel dans le repère de la tête. Une
    # section arrondie évite une arête de frottement à l'entrée de la gorge.
    axe=[(-10.2,6.4,194),(-10.4,4.2,200),(-11.2,2,206),
         (-13.6,.5,212),(-17.7,-.3,218),(-21,-.8,224)]
    gabarit=M.sphere(8.7,40)
    for a,b in zip(axe,axe[1:]):
        cou-=M.batch_hull([gabarit.translate(a),gabarit.translate(b)])-gardes
    # La découpe garde les six logements de rotule intacts. Le renfort
    # reconnecte la colonnette basse sans déplacer ses trous ni l'objectif.
    assert (((piece.translate(ATTACHES)-cou)^gardes).volume())<.01
    camera-=gardes.minkowski_sum(jeu)
    camera+=M.batch_hull([boite([18,-14,207.3],[21,-10,209]),
                          boite([8.2,-14,221],[9.3,-10,225])])
    camera-=passages_biellettes()
    assert len([p for p in camera.decompose() if p.volume()>.01])==1
    assert cou.min_gap(camera,4)>3
    return cou.translate(-ATTACHES),camera


def selle():
    # Deux traverses et quatre épaulements calent le boîtier. Les colliers
    # de 2,5 mm contournent les traverses dans deux gorges inférieures.
    bas=119.7
    z=HENGE[2]-9.5
    rails=[]
    for x in STATIONS:
        b=boite([x-3.1,-21,bas],[x+3.1,21,z])
        b-=boite([x-1.6,-22,bas-.1],[x+1.6,22,bas+.9])
        for signe in (-1,1):
            y=signe*20.3
            b+=boite([x-3.1,y-1.1,bas],[x+3.1,y+1.1,z+2.5])
        rails.append(b)
    selle=rails[0]+rails[1]+barre([STATIONS[0],0],[STATIONS[1],0],2.3,bas,z-bas)
    for sens,station in zip((-1,1),STATIONS):
        x=HENGE[0]+sens*33.3
        selle+=barre([station,11.5],[x,11.5],2.3,bas,z-bas)
        selle+=boite([x-1,9.3,bas],[x+1,13.7,z+2.5])
    for y in [-28,28]:
        p=np.array([0,y]);q=[STATIONS[1],np.sign(y)*17]
        selle+=barre(p,q,3.6,bas,2.4)
        selle-=pastille([0,y,bas-.1],1.45,3)
        selle-=M.cylinder(1.3,1.4,2.7,48).translate([0,y,bas+1.1])
    # La nervure centrale du boîtier descend de 0,5 sous ses deux ailes.
    selle-=boite([-50,-19,z],[14,19,z+4])
    return selle-boite([-54,-8.2,z-.65],[18,8.2,z+4])


def berceau_avec_guide():
    ancien=lire(ICI/'berceau-hp-5w-porteur.stl')
    # Prise sur la colonne Ø7,2 existante, sous la Servo 2040. Laisser
    # libre le taraudage qui commence à Z85.
    bout=boite([-25.5,28.5,77.7],[-18.5,30.1,83.8])
    bras=M.batch_hull([bout,pastille([-30,22,78.5],3,4)])
    passage=boite([-23.6,28,79.7],[-20.4,33,81.5])
    return ancien+(bras-passage)


def platine_servo():
    # La boucle est maintenant tenue sur le berceau HP. Araser son ancien
    # œillet central jusqu'au bord du longeron (Y=18,3 + 3,3 mm).
    origine=lire(ICI/'platine-servo-2040.stl')
    return origine-boite([-23.2,21.6,91.8],[-16.8,29,102])


def cale_usb(arriere):
    """Cale captive dans le collier, pour la gaine Ø9 au repère haut."""
    appui=boite([-23.7,-10.7,218],[-17.3,-2.8,224.1])
    centre=np.array([-20.,-.8,221.])
    tangente=np.array([-.596,-.102,.796])
    arrondi=M.sphere(4.65,64)
    gorge=M.batch_hull([arrondi.translate(centre+i*tangente) for i in (-10,10)])
    passage=boite([-22,-12,219.8],[-18.8,0,221.6])
    # La cale porte uniquement sur la patte neuve. Dégager l'extrémité
    # voisine du guide de nappe moulé dans la coque d'origine.
    voisin=lire(ICI.parent/'toit-flex/pollen_head_back.stl')^boite([-26,-13,215],[-15,0,227])
    return appui-gorge-passage-arriere-voisin.minkowski_sum(M.sphere(1.2,32))


if __name__=='__main__':
    corps,arriere,facade=coques()
    for piece,nom in zip((corps,arriere,facade,*cou_et_camera(),selle(),berceau_avec_guide(),platine_servo(),cale_usb(arriere)),
                         ('corps','tete','facade','cou','camera','selle','berceau','platine-servo','cale-usb')):
        exporter(piece,ICI/(nom+'-fermeture.stl'))
