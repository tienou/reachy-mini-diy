"""Platine expérimentale du corps Pollen, coordonnées d'assemblage en mm."""
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from cao import M, boite, cyl, tube, union, exporter
from construire import ICI, quaternion, texte
from passage_cou import degager_cou
from repli import ajuster_flancs, incliner_pastilles
from cablage_nfc import installer as installer_nfc
from verifier import mj, geometrie, monde, solide

# Repère de fabrication commun, Z mesuré depuis le dessous du pied.
POSES = {
    'pi': ((-9.17,7.69,49.70),(-17.14,-5.21,-179.22)),
    'henge': ((.76,.12,64.60),(90.27,1.74,-7.58)),
    'servo': ((-33.0952538, -2.7700958, 73.5124624),(91.9137260, 3.9596432, 105.6003814)),
    'hp': ((3.90,.01,101.95),(-.1517,17.1994,-.5129)),
}
TROUS = [(x,y) for x in (-28.3,28.3) for y in (-18.3,18.3)]
# Extrémités des six nervures qui relient les supports à la platine Pollen.
ANCRAGES_SERVO = [
    ((-41.4054321, 8.3207420, 54.2849989),(-46.20,13.55,56.40)),
    ((-40.6730365, -13.0621994, 55.8623431),(-46.20,-8.10,56.41)),
    ((-39.7937391, -28.0774397, 58.3156458),(-47.18,-21.95,58.53)),
]
ANCRAGES_HENGE = [
    ((22.71,-18.94,58.58),(27.99,-23.66,59.12)),
    ((22.63,14.54,56.70),(30.47,20.46,57.30)),
    ((-18.96,-18.89,52.99),(-23.64,-27.81,52.41)),
]
PONTS_SUPERIEURS = [
    [(-32.5,-18.5,86.8),(-32.5,-18.5,92.5),(-26.5,-21.5,98.5),
     (-22,-23,98.5),(-14.5,-27.5,94),(-11.5,-28,92),(-11.5,-29,86.8)],
    [(-32.5,19,86.8),(-32.5,19,92.5),(-26.5,20.5,98.5),
     (-23.5,22,98.5),(-16,25,95.5),(-8.5,28,89.5),(-8.5,28,86.8)],
]
DOSSIER = ICI/'pieces'/'platine'


def repere(nom):
    p,angles=POSES[nom]
    return np.array(p),Rotation.from_euler('ZYX',angles,degrees=True).as_matrix()


def placer(nom,obj):
    p,r=repere(nom)
    return obj.transform(np.c_[r,p])


def equipement_servo():
    # 62 x 42 x 12 tout compris. Dégager l'enveloppe des composants autour
    # des quatre vis. La peau du circuit conserve son épaisseur aux appuis.
    pcb=boite([-31,-21,0],[31,21,1.6])
    enveloppe=boite([-31,-21,-2],[31,21,10])
    for x,y in TROUS:
        pcb-=cyl(x,y,1.35,-3,12)
        enveloppe-=cyl(x,y,3.0,-3,12)
    elements={'servo2040_cablee':pcb+enveloppe}
    fiches=[]
    fils=[]
    # Centres des trois groupes du plan Pimoroni. Canaux 1,3,5 de
    # chaque groupe pour espacer les boîtiers JR de 2,7 mm d'épaisseur.
    for groupe in (-17.4,0,17.4):
        for canal in (0,2,4):
            x=groupe+(canal-2.5)*2.54
            fiches.append(boite([x-1.35,13.0,2.54],[x+1.35,21.2,16.64]))
            fils.append(boite([x-1.5,12.5,16.64],[x+1.5,22.,25.]))
    elements['fiches_jr']=union(fiches)
    elements['sortie_fils_jr']=union(fils)
    elements['fiche_usb_servo']=boite([-46,-7,0],[-30,7,10])
    elements['sortie_bornier_servo']=boite([25,2,0],[40,14,10])
    return {n:placer('servo',s) for n,s in elements.items()}


def support():
    # Deux traverses ouvertes, serrées par des colliers de 2,5 mm.
    traverses=[]
    for x in (-17,17):
        barre=boite([x-3,-22,-13.7],[x+3,22,-9.5])
        for y in (-21,19.5):
            barre+=boite([x-3,y,-13.7],[x+3,y+1.5,-7.2])
        # Gorge sous la traverse et lèvres qui guident le collier.
        barre-=boite([x-1.5,-23,-14],[x+1.5,23,-12.1])
        traverses.append(barre)
    henge=placer('henge',union(traverses)+boite([-18,-2,-13.7],[18,2,-10.8]))
    cadre=boite([-30.5,-20.4,-4.2],[30.5,20.4,-2.4])-boite([-26,-15.8,-5],[26,15.8,-2])
    for x,y in TROUS:
        cadre+=cyl(x,y,2.8,-4.2,0)
        cadre-=cyl(x,y,1.03,-6.8,.5)
    servo=placer('servo',cadre)
    p1,r1=repere('henge'); p2,r2=repere('servo')
    bras=[]
    for cote in (-1,1):
        a=p1+r1@np.array([17*cote,20.,-11.8])
        b=p2+r2@np.array([20*cote,-18.5,-3.3])
        bras.append(tube(a,b,1.9))
    return union([henge,servo,*bras])


def produire(options):
    origine='reachy_pollen_options.xml' if options else 'reachy_pollen_diy.xml'
    scene=ET.parse(ICI/('scene-options.xml' if options else 'scene.xml'))
    modele=mj.MjModel.from_xml_path(str(ICI/origine));d=mj.MjData(modele);mj.mj_forward(modele,d)
    xml=ET.parse(ICI/origine)
    degager_cou(xml,modele,d)
    incliner_pastilles(xml,modele,d)
    ajuster_flancs(xml,modele,d)
    if options:
        installer_nfc(xml,modele,d)
    corps=xml.find(".//body[@name='body_down_3dprint']")
    b=d.body('body_down_3dprint');inv=b.xmat.reshape(3,3).T
    def pose(el,p,r):
        el.set('pos',texte(inv@(p/1000-b.xpos)))
        el.set('quat',quaternion(inv@r))
    def mesh(n,objet,couleur,remplace=None):
        if n in ('platine_henge_servo','contreplaque_henge_servo'):
            # Supprimer les triangles sous le micron issus des découpes
            # avant la quantification float32 du STL.
            arrondi=objet.to_mesh()
            objet=solide(arrondi.vert_properties[:,:3],arrondi.tri_verts).simplify(.0001)
        path=DOSSIER/(n+'.stl');exporter(path,objet)
        ET.SubElement(xml.find('asset'),'mesh',name=n,file=path.relative_to(ICI).as_posix(),scale='.001 .001 .001')
        if remplace is not None:corps.remove(remplace)
        e=ET.SubElement(corps,'geom',name=n,mesh=n,type='mesh',group='1',mass='0',
                        contype='0',conaffinity='0',rgba=couleur)
        pose(e,np.zeros(3),np.eye(3))
    def native(n):
        i=next(i for i in range(modele.ngeom) if modele.geom_dataid[i]>=0 and modele.mesh(modele.geom_dataid[i]).name==n)
        v,f=geometrie(modele,i)
        return solide(monde(d,i,v),f)
    pi=[]
    pi0=np.array([-1.5,10.7,46.])
    ancien=Rotation.from_euler('z',120,degrees=True).as_matrix()
    for e in corps.findall('geom'):
        n=e.get('name','')
        if n.startswith('pi4_'):
            p,r=repere('pi')
            centre=p+r@ancien.T@(d.geom(n).xpos*1000-pi0)
            pose(e,centre,r)
            pi.append(M.cube(modele.geom(n).size*2000,center=True).transform(np.c_[r,centre]))
        elif n in ('henge','henge_connectique','hp_5w_gabarit'):
            p,r=repere('hp' if n.startswith('hp') else 'henge')
            pose(e,p,r)
            if n.startswith('hp'):e.set('size','.025 .0119')
    equipement=equipement_servo()
    for n,obj in equipement.items():
        mesh(n,obj,'.12 .47 .44 1' if n=='servo2040_cablee' else '.21 .24 .27 1',corps.find(f"geom[@name='{n}']"))
    h=placer('henge',M.cube((64,38,19),center=True)+M.cube((70,16,20),center=True))
    hp=placer('hp',M.cylinder(23.8,25,25,72,center=True))
    obstacle=union([*equipement.values(),*pi,h,hp]).minkowski_sum(M.sphere(.65,12))
    moteurs=[]
    for i in range(1,7):
        g=modele.geom(f'mg90s_stewart_{i}').id
        v,f=geometrie(modele,g)
        moteurs.append(solide(monde(d,g,v),f))
    moteurs=union(moteurs).minkowski_sum(M.sphere(.4,12))
    platine=native('stewart_main_plate_3dprint')-obstacle-moteurs
    support_cartes=support()-union([*pi,*equipement.values(),h,hp])-moteurs
    nervures=union(tube(a,b,2.1) for a,b in ANCRAGES_SERVO+ANCRAGES_HENGE)
    ensemble=max((platine+support_cartes+nervures).decompose(),key=lambda s:s.volume())
    for morceau in support_cartes.decompose():
        if morceau.volume()>100 and (ensemble^morceau).volume()<.99*morceau.volume():
            raise ValueError('Un support de carte est déconnecté de la platine')
    # Vérifier la matière sur chaque siège après les découpes et la suppression
    # des fragments isolés. Le trou pilote mesure 2,06 mm de diamètre.
    for x,y in TROUS:
        temoin=placer('servo',cyl(x,y,2.5,-1.8,-.25)-cyl(x,y,1.15,-2.,0.))
        if (ensemble^temoin).volume()<.9*temoin.volume():
            raise ValueError(f'Siège de fixation détaché ou évidé en {x}, {y}')
        pilote=placer('servo',cyl(x,y,.95,-4.2,0))
        if (ensemble^pilote).volume()>.001:
            raise ValueError(f'Avant-trou de fixation obstrué en {x}, {y}')
    mesh('platine_henge_servo',ensemble,'.45 .51 .54 1',corps.find("geom[@mesh='stewart_main_plate_3dprint']"))
    originale=native('stewart_tricap_3dprint')
    degagement=ensemble.minkowski_sum(M.sphere(.35,8))
    # Les deux ponts contournent les prises par le haut et réunissent les
    # trois groupes de fixations d'origine après la découpe du passage.
    ponts=union(M.batch_hull([M.sphere(2.35,20).translate(a),M.sphere(2.35,20).translate(b)])
                for chemin in PONTS_SUPERIEURS for a,b in zip(chemin,chemin[1:]))
    # La même contre-plaque fonctionne avec le couvercle DHT22 facultatif.
    mo=mj.MjModel.from_xml_path(str(ICI/'reachy_pollen_options.xml'))
    do=mj.MjData(mo);mj.mj_forward(mo,do);g=mo.geom('couvercle_DHT').id
    v,f=geometrie(mo,g)
    couvercle=solide(monde(do,g,v),f).minkowski_sum(M.sphere(.8,12))
    branches=originale-obstacle-degagement-couvercle
    dessus=max(((branches+ponts)-obstacle-degagement-couvercle).decompose(),key=lambda s:s.volume())
    for morceau in branches.decompose():
        if morceau.volume()>100 and (dessus^morceau).volume()<.99*morceau.volume():
            raise ValueError('Une branche de fixation manque à la contre-plaque')
    mesh('contreplaque_henge_servo',dessus,'.45 .51 .54 1',corps.find("geom[@mesh='stewart_tricap_3dprint']"))
    suffixe='platine-options' if options else 'platine'
    fichier='reachy_pollen_'+suffixe+'.xml';ET.indent(xml);xml.write(ICI/fichier,encoding='utf-8',xml_declaration=True)
    scene.find('include').set('file',fichier)
    scene.write(ICI/('scene-'+suffixe+'.xml'),encoding='utf-8',xml_declaration=True)
    from contact_coque import generer
    generer(ICI/('scene-'+suffixe+'.xml'))
    print(suffixe,'platine et contre-plaque (mm³)',round(ensemble.volume()),round(dessus.volume()),
          'matière native conservée (%)',round(100*(dessus^originale).volume()/originale.volume(),1))

if __name__=='__main__':
    produire(False)
    produire(True)
