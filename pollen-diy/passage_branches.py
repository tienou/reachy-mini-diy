"""Chercher des passages individuels dans l'assemblage au neutre, coordonnées en mm."""
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import itertools
import json
from xml.sax.saxutils import escape
import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy.ndimage import distance_transform_edt, label
from verifier import ICI, geometrie, mj, monde, solide

PAS = 1.5
ORIGINE = np.array([-80.,-80.,0.])
DIM = (108,108,167)
# Départs et arrivées en sortie de prise. Le raccord final dépend des fiches montées.
SORTIES = {
    "PD":(-27,15,7), "F1":(-18,17,9), "Q1":(-28,-45,42), "Henge":(0,37,73), "Henge entrée":(0,-37,73),
    "F2":(-18,-17,9), "Q2":(45,14,38), "Pi 5 V":(-29,55,44),
    "Pi USB":(51,-19,47), "GPIO":(-50,-18,45),
    "reprise cou":(46.15,35.94,106.65), "HP":(5,-26,100), "DHT22":(33.929191366,-58.792776861,110),
    "LTR303":(-38,-51,137), "radar":(52,30,140), "JR":(1,0,82), "lacet":(20,0,9),
    "bascule":(-32,-21,6), "LED":(-32,-31,10), "jack":(-29,-8,7),
    "Pi audio":(11,37,48), "jonction tête":(-20,-1,218), "Flex":(-35,3,216),
    "caméra":(32,-33,205),"GY521":(-9,-17,182),"NFC":(10,-36,182),
    "antenne G":(-21,45,200),"antenne D":(-21,-45,200),
    "S1":(40,45,56),"S2":(20,55,56),"S3":(-58,10,56),"S4":(-58,-10,56),
    "S5":(20,-55,56),"S6":(40,-45,56)
}
# Sorties de fils au-dessus des neuf boîtiers JR espacés de la platine.
from platine import repere
centre_servo, axes_servo = repere("servo")
# Point d’entrée EXT et sortie latérale du câble USB coudé dans le repère du PCB (mm).
SORTIES["bornier"] = centre_servo + axes_servo @ np.array((40.0787180, 5.1117021, 9.7886395))
SORTIES["USB Servo"] = centre_servo + axes_servo @ np.array([-36.0, 7.0, 5.0])
for groupe, origine in enumerate((-17.4,0.,17.4)):
    for canal in (0,2,4):
        physique = 1+groupe*6+canal
        SORTIES[f"JR {physique}"] = centre_servo + axes_servo@np.array([origine+(canal-2.5)*2.54,17.3,25.8])
from pf5 import RACCORDS
SORTIES.update({nom: points[0] for nom, points in RACCORDS.items()})
SORTIES["Pi USB caméra"] = (51,-24,47)
SORTIES["Flex SPK"] = (-32,9,214)


ROUTES = [
    ("PD","F1",2.5),("F1 sortie","Q1",2.5),("Q1","Henge entrée",2.5),("Henge","F2",2.8),
    ("F2 sortie","Q2",2.8),("Q2","bornier",2.8),("Henge","Pi 5 V",2.4),
    ("bascule","Q1",1.3),("LED","Henge",1.2),("jack","Pi audio",1.7),
    ("GPIO","Q2",.8),("Pi USB","USB Servo",1.7),("Pi USB","reprise cou",2.),
    ("GPIO","reprise cou",1.4),("HP","reprise cou",1.4),("JR 15","reprise cou",1.4),
    ("GPIO","DHT22",1.2),("GPIO","LTR303",1.3),("GPIO","radar",1.5),
    *((f"JR {2*i-1}",f"S{i}",1.4) for i in range(1,7)),("JR 13","lacet",1.4),
    ("JR 17","reprise cou",1.4),("Pi USB caméra","reprise cou",1.7),
    *(("jonction tête",fin,rayon) for fin,rayon in (("Flex",1.7),("caméra",1.5),("GY521",1.),("NFC",1.3),
        ("antenne G",1.4),("antenne D",1.4),("Flex SPK",1.2)))
]


def espace(m,d):
    occ=np.zeros(DIM,dtype=bool)
    for i in range(1,m.ngeom):
        if m.geom_group[i]==3:continue
        v,f=geometrie(m,i)
        s=solide(monde(d,i,v),f)
        if s.is_empty():continue
        bounds=s.bounding_box()
        for k in range(max(0,int(np.ceil(bounds[2]/PAS))),min(DIM[2],int(bounds[5]/PAS)+1)):
            layer=Image.new("1",DIM[:2])
            for poly in s.slice(k*PAS+.01).to_polygons():
                if len(poly)<3:continue
                face=Image.new("1",DIM[:2])
                coords=np.rint((poly-ORIGINE[:2])/PAS).astype(int)
                ImageDraw.Draw(face).polygon([tuple(p) for p in coords],fill=1)
                layer=ImageChops.logical_xor(layer,face)
            occ[:,:,k]|=np.asarray(layer).T
    x,y,z=np.indices(DIM)*PAS+ORIGINE[:,None,None,None]
    dehors=(x*x+y*y>np.where(z<17,49,71)**2)|(z<2)
    # Deux volumes distincts. Seule la boucle à bride traverse le cou mobile.
    dehors|=(z>152)&(z<173)
    dehors|=(z>=173)&((x/51)**2+(y/61)**2>1)
    return distance_transform_edt(~(occ|dehors))*PAS


def balayage(m,d):
    """Enveloppe balayée des biellettes et des palonniers dans le corps mobile."""
    torse=d.body("body_down_3dprint")
    mat=torse.xmat.reshape(3,3).copy()
    origine=torse.xpos.copy()*1000
    pieces={}
    for i in range(1,m.ngeom):
        ident=m.geom_dataid[i]
        if ident<0 or m.geom_group[i]==3:continue
        n=m.geom(i).name or m.mesh(ident).name
        if n not in ("stewart_link_rod","stewart_link_ball","stewart_link_ball__2",
                     "mp01062_stewart_arm_3","dc15_a01_horn_dummy","neck_reference_3dprint"):continue
        maille=solide(*geometrie(m,i)).simplify(.25).refine_to_length(1.5).to_mesh()
        pieces[i]=maille.vert_properties[:,:3]
    occ=np.zeros(DIM,dtype=bool)
    for fichier in ("cycle_pollen.npz","atelier/emotions/mouvements-pollen.npz"):
        with np.load(ICI.parent/"simulation"/fichier) as archive:
            for nom in archive:
                if nom.startswith("cable_"):continue
                for q in archive[nom][::4]:
                    d.qpos[:]=q
                    mj.mj_kinematics(m,d)
                    for i,v in pieces.items():
                        w=monde(d,i,v)
                        pts=(w-torse.xpos*1000)@torse.xmat.reshape(3,3)@mat.T+origine
                        ids=np.rint((pts-ORIGINE)/PAS).astype(int)
                        ids=ids[((ids>=0)&(ids<DIM)).all(axis=1)&(pts[:,2]<154)]
                        occ[tuple(ids.T)]=True
    return distance_transform_edt(~occ)*PAS


def chemin(champs,debut,fin,rayon,occupation=None,strict=True):
    libre=champs>=rayon+np.sqrt(3)*PAS/2
    if occupation is not None and strict:
        libre &= occupation >= rayon + PAS/2
    composantes,_=label(libre)
    def approches(pos):
        p=(np.array(pos)-ORIGINE)/PAS
        bas=np.maximum(np.floor(p-10).astype(int),0)
        haut=np.minimum(np.ceil(p+11).astype(int),DIM)
        fenetre=composantes[tuple(slice(a,b) for a,b in zip(bas,haut))]
        choix={}
        for ident in np.unique(fenetre):
            if ident==0:continue
            ids=np.column_stack(np.where(fenetre==ident))+bas
            ds=np.sum((ids-p)**2,axis=1)
            i=ds.argmin()
            choix[ident]=(tuple(ids[i]),round(np.sqrt(ds[i])*PAS,1))
        return choix
    dep,arr=approches(debut),approches(fin)
    commun=dep.keys() & arr.keys()
    if not commun:return None,None,None
    ident=min(commun,key=lambda i:max(dep[i][1],arr[i][1]))
    a,da=dep[ident];b,db=arr[ident]
    if max(da,db)>14:return None,da,db
    cellules=np.argwhere(composantes==ident)
    index=np.full(DIM,-1,dtype=np.int32)
    index[tuple(cellules.T)]=np.arange(len(cellules))
    ii=[];jj=[];poids=[]
    for delta in itertools.product((-1,0,1),repeat=3):
        if delta<=(0,0,0):continue
        voisins=cellules+delta
        valides=((voisins>=0)&(voisins<DIM)).all(axis=1)
        p=np.flatnonzero(valides)
        voisins=voisins[valides]
        q=index[tuple(voisins.T)]
        ok=q>=0
        ii.append(p[ok]);jj.append(q[ok])
        cout=1+.4/champs[tuple(voisins[ok].T)]
        if occupation is not None and not strict:
            cout+=30*np.maximum(0.,rayon+PAS/2-occupation[tuple(voisins[ok].T)])**2
        poids.append(np.linalg.norm(delta)*cout)
    graphe=coo_matrix((np.concatenate(poids),(np.concatenate(ii),np.concatenate(jj))),shape=(len(cellules),len(cellules))).tocsr()
    distances,avant=dijkstra(graphe,indices=index[a],directed=False,return_predecessors=True)
    i=index[b]
    if not np.isfinite(distances[i]):return None,da,db
    ids=[i]
    while i!=index[a]:
        i=avant[i];ids.append(i)
    pts=(cellules[ids[::-1]]*PAS+ORIGINE).tolist()
    return pts,da,db


def plan(mesures, sortie=None):
    """Vue de dessus de chaque nappe de fils, dans le repère du robot."""
    pages = [("Alimentations et coupures",0,11),("Données, son et capteurs du corps",11,19),
             ("Liaisons des servos et caméra",19,28),("Départs dans la tête",28,len(mesures))]
    palette=("#006e82","#a14300","#4d5bb0","#21824d","#a13965","#5e5e30")
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="2100" viewBox="0 0 1140 2100">',
         '<rect width="1140" height="2100" fill="#fff"/><g font-family="Segoe UI,Arial" fill="#173442">',
         '<text x="24" y="46" font-size="32">Passages de câbles au neutre</text>',
         '<text x="25" y="76" font-size="16">Vue de dessus · avant à droite (+X). Les cercles blancs repèrent les retenues d’alimentation moteurs, USB et radar.</text>']
    from retenues_cablage import EMPLACEMENTS
    points_retenus = {(de,vers): i for de,vers,_,i,_,_ in EMPLACEMENTS}
    for index,(titre,debut,fin) in enumerate(pages):
        dx=24+(index%2)*560;dy=117+(index//2)*485
        svg.append(f'<g transform="translate({dx},{dy})"><text font-size="20" font-weight="bold">{titre}</text>')
        svg.append('<circle cx="125" cy="158" r="118" fill="#f3f5f5" stroke="#adb9bb"/>')
        for numero,route in enumerate(mesures[debut:fin]):
            couleur=palette[numero%len(palette)];pts=route["points_mm"] + route.get("raccord_ext_mm", []) + route.get("raccord_usb_mm", [])
            label=escape(route["de"]+" → "+route["vers"])
            if pts:
                coords=" ".join(f"{125+x*1.52:.1f},{158-y*1.52:.1f}" for x,y,z in pts)
                tirets = 'stroke-dasharray="4 3"' if not route.get("espacement_branches_sur_grille") else ""
                svg.append(f'<polyline {tirets} points="{coords}" fill="none" stroke="{couleur}" stroke-width="2.5"><title>{label}</title></polyline>')
                sommet = points_retenus.get((route["de"],route["vers"]))
                if sommet is not None:
                    x,y,_ = route["centre_retenue_mm"] if "centre_retenue_mm" in route else pts[sommet]
                    svg.append(f'<circle cx="{125+x*1.52:.1f}" cy="{158-y*1.52:.1f}" r="5" stroke="#1b2224" stroke-width="2" fill="white"><title>Retenue {label}</title></circle>')
            yy=43+numero*24
            svg.append(f'<path d="M253 {yy}h18" stroke="{couleur}" stroke-width="3"/><text x="277" y="{yy+4}" font-size="15">{label}</text>')
        svg.append('</g>')
    svg.append('<text x="24" y="1060" font-weight="bold" font-size="21">Repérage dans les deux lumières et devant les fiches JR</text>')
    svg.append('<text x="24" y="1090" font-size="15">Vue en coupe X/Z · Z depuis le dessous du pied · cercles au diamètre nominal du câble, cotes en mm.</text>')
    for col,(y,x0,z0,label) in enumerate(((34,-13,41,"Fusible moteurs F2"),(-34,-13,44,"Fusible principal"),(19,3,78,"Sorties des servos"))):
        dx=25+col*375
        svg.append(f'<g transform="translate({dx},1130)"><text font-weight="bold" font-size="18">{label} · Y = {y:+}</text>')
        svg.append('<path d="M66 113h160m-142 15V37" fill="none" stroke="#aab7bf"/><text x="229" y="118" font-size="12">X</text><text x="72" y="34" font-size="12">Z</text>')
        rang=0
        for t in mesures:
            p=np.asarray(t["points_mm"] + t.get("raccord_ext_mm", []) + t.get("raccord_usb_mm", []))
            for a,b in zip(p[:-1],p[1:]):
                if (a[1]>y)==(b[1]>y):continue
                q=a+(y-a[1])/(b[1]-a[1])*(b-a)
                if abs(q[0]-x0)>10 or abs(q[2]-z0)>8:continue
                clr=palette[rang%len(palette)]
                cx=137+(q[0]-x0)*8
                cy=79-(q[2]-z0)*8
                svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{8*t["rayon_enveloppe_mm"]:.1f}" fill="{clr}"/>')
                leg=escape(f'{t["de"]} → {t["vers"]}   X {q[0]:.1f}   Z {q[2]:.1f}'.replace(".",","))
                svg.append(f'<rect x="0" y="{151+rang*26}" width="12" height="12" fill="{clr}"/><text x="20" y="{163+rang*26}" font-size="15">{leg}</text>')
                rang+=1
        svg.append("</g>")
    # Profil propre à JR 13, dont la montée puis la descente se superposent
    # sur la projection du faisceau complet.
    jr = next(t for t in mesures if t["de"] == "JR 13")
    profil = " ".join(f"{78+4.3*y:.1f},{1540-1.6*z:.1f}" for x,y,z in jr["points_mm"])
    svg.append('<text x="24" y="1360" font-weight="bold" font-size="21">JR 13 vers le moteur de lacet · profil Y/Z</text>')
    svg.append(f'<polyline points="{profil}" fill="none" stroke="#006e82" stroke-width="3"/>')
    svg.append('<text x="365" y="1415">1 · Sortir de JR 13 par la contre-plaque vers le flanc Y positif.</text>')
    svg.append('<text x="365" y="1460">2 · Descendre dans le dégagement de la platine Henge / Servo.</text>')
    svg.append('<text x="365" y="1505">3 · Revenir vers le centre par la lumière du plateau tournant.</text>')
    q2 = next(t for t in mesures if t["de"] == "Q2" and t["vers"] == "bornier")
    if q2.get("raccord_ext_mm"):
        from raccord_ext import jusqu_au_repere
        raccord = np.asarray([q2["points_mm"][-1], *q2["raccord_ext_mm"]])
        borne = np.asarray(SORTIES["bornier"])
        def projeter(point):
            return 255+12*(point[0]-borne[0]), 1585-12*(point[2]-borne[2])
        svg.append('<text x="24" y="1565" font-weight="bold" font-size="21">Q2 vers EXT · détail de l’arrivée, profil X/Z</text>')
        for ligne, couleur in ((q2["points_mm"][-7:], "#006e82"), (raccord, "#a14300")):
            profil = " ".join("%.1f,%.1f" % projeter(v) for v in ligne)
            svg.append(f'<polyline points="{profil}" fill="none" stroke="{couleur}" stroke-width="4"/>')
        repere = jusqu_au_repere(raccord, borne)[-1]
        for lettre, point in zip("ABC", (raccord[0], repere, borne)):
            x,y = projeter(point)
            svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#173442"/><text x="{x-18}" y="{y-4}">{lettre}</text>')
        svg.append('<text x="365" y="1615">A · Fin du trajet libre de la paire Ø5,6 mm.</text>')
        svg.append('<text x="365" y="1650">B · Repère de comparaison à 6,36 mm de l’entrée du bornier.</text>')
        svg.append('<text x="365" y="1685">C · Entrée électrique EXT sur la Servo 2040.</text>')
        svg.append('<text x="365" y="1730">Le trait représente l’axe de la paire. Les jeux se mesurent en 3D.</text>')
    svg.append('<text x="24" y="1790" font-weight="bold" font-size="21">Pose de S3 et du fil du voyant</text>')
    svg.append('<text x="24" y="1822">Vue de dessus. Avant (+X) à droite, +Y vers le haut. Z est mesuré depuis le dessous du pied.</text>')
    details = (
        ("JR 5", "S3", "JR 5 → S3 · flanc de la coque", [(-38,34,51),(-51,26,52),(-57,15,46)]),
        ("LED", "Henge", "Voyant → Henge · bord du plateau", [(-18,48,24),(4,54,28),(4,39,43)]),
    )
    for col, (de, vers, titre, reperes) in enumerate(details):
        trace = next(t for t in mesures if (t["de"], t["vers"]) == (de, vers))
        p = np.asarray(trace["points_mm"])
        indices = [np.linalg.norm(p-repere, axis=1).argmin() for repere in reperes]
        centre = (p[:, :2].min(axis=0) + p[:, :2].max(axis=0))/2
        echelle = 176/max(1., np.ptp(p[:, :2], axis=0).max())
        xy = (p[:, :2]-centre)*[echelle, -echelle] + [120, 120]
        ligne = " ".join(f"{x:.1f},{y:.1f}" for x,y in xy)
        svg.append(f'<g transform="translate({24+555*col},1865)"><text font-weight="bold">{titre}</text>')
        svg.append(f'<polyline points="{ligne}" stroke="#006e82" stroke-width="3" fill="none"/>')
        svg.append('<text x="242" y="58">Axe du câble (X, Y, Z en mm)</text>')
        for rang, idx in enumerate(indices, start=1):
            x, y = xy[idx]
            cote = " / ".join(f"{v:.1f}".replace(".", ",") for v in p[idx])
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#a14300"/><text x="{x+6:.1f}" y="{y-4:.1f}">{rang}</text>')
            svg.append(f'<text x="242" y="{64+rang*28}">{rang} · {cote}</text>')
        svg.append('</g>')
    svg.append('</g></svg>')
    (sortie if sortie is not None else ICI/"plan-passages.svg").write_text("\n".join(svg),encoding="utf-8")


def router(champ, champ_mobile):
    traces={}
    reservations={}

    def autres_branches(a,b):
        espace_libre=np.full(DIM,1000.,dtype=np.float32)
        for autres,dist in reservations.items():
            if autres==(a,b):continue
            commun={a,b}&set(autres)
            obstacle=dist
            if commun:
                obstacle=dist.copy()
                for nom in commun:
                    centre=np.rint((np.array(SORTIES[nom])-ORIGINE)/PAS).astype(int)
                    voisin=tuple(slice(max(0,c-8),min(t,c+9)) for c,t in zip(centre,DIM))
                    obstacle[voisin]=1000.
            np.minimum(espace_libre,obstacle,out=espace_libre)
        return espace_libre

    def indices(pts):
        return tuple(np.rint((np.asarray(pts)-ORIGINE)/PAS).astype(int).T)

    def tracer(a,b,r):
        libre=autres_branches(a,b)
        pts,da,db=chemin(champ_mobile,SORTIES[a],SORTIES[b],r,libre)
        if pts is None:pts,da,db=chemin(champ_mobile,SORTIES[a],SORTIES[b],r,libre,False)
        mobile=pts is not None
        if not mobile:pts,da,db=chemin(champ,SORTIES[a],SORTIES[b],r,libre,False)
        if pts:
            occ=np.ones(DIM,dtype=bool)
            occ[indices(pts)]=False
            reservations[a,b]=(distance_transform_edt(occ)*PAS-r).astype(np.float32)
        traces[a,b]=dict(de=a,vers=b,rayon_enveloppe_mm=r,approche_depart_mm=da,
                          approche_arrivee_mm=db,recherche_initiale_hors_balayage=mobile,points_mm=pts)

    # Réserver en premier la section des deux gros conducteurs du pied.
    ordre=sorted(ROUTES, key=lambda ligne: -ligne[2])
    meilleur=None
    for essai in range(4):
        for a,b,r in ordre:tracer(a,b,r)
        conflits=[]
        for a,b,r in ROUTES:
            ligne=traces[a,b]
            pts=ligne["points_mm"]
            manques=(np.maximum(0,r+PAS/2-autres_branches(a,b)[indices(pts)]) if pts else np.array([1000.]))
            ligne["espacement_branches_sur_grille"]=bool(manques.max()<.001)
            if not ligne["espacement_branches_sur_grille"]:
                conflits.append((float(manques.sum()),(a,b,r)))
        score=(len(conflits),sum(c for c,_ in conflits))
        print("Itération",essai+1,"branches à espacer",score,flush=True)
        if meilleur is None or score<meilleur[0]:
            meilleur=score,[dict(traces[a,b]) for a,b,r in ROUTES]
        if not conflits:break
        ordre=[branche for _,branche in sorted(conflits,reverse=True)]
    return meilleur[1]


if __name__=="__main__":
    m=mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d=mj.MjData(m);mj.mj_forward(m,d)
    champ=espace(m,d)
    from espacer_branches import espacer
    from verifier_passages import CellulesOccupees, verifier_routes, minimums
    from balayage_gaine import detourner, nuages, mesurer_jeux
    from separer_fils import separer
    champ_mobiles=balayage(m,d)
    mobile=np.minimum(champ,champ_mobiles-1.)
    destination=ICI/"passages-branches.json"
    if destination.exists():
        mesures=json.loads(destination.read_text(encoding="utf-8"))
    else:
        mesures=espacer(router(champ,mobile),mobile,ORIGINE,PAS,SORTIES)
    gaine=nuages(m)
    verifier_routes(mesures,champ,champ_mobiles)
    mesurer_jeux(mesures,gaine)
    if min(minimums(mesures).values())<=0 or min(t["jeu_gaine_cycle_gestes_mm"] for t in mesures)<3:
        detourner(mesures,mobile,gaine)
        separer(mesures,mobile,ORIGINE,PAS,SORTIES,surfaces=(CellulesOccupees(champ),CellulesOccupees(champ_mobiles)),gaine=gaine)
        verifier_routes(mesures,champ,champ_mobiles)
        mesurer_jeux(mesures,gaine)
    if min(minimums(mesures).values())<=0 or min(t["jeu_gaine_cycle_gestes_mm"] for t in mesures)<3:
        raise ValueError("Jeu insuffisant. Les tracés précédents sont conservés.")
    jr = next(t for t in mesures if t["de"] == "JR 13")
    if jr["jeu_fixe_verifie_mm"] < 3.01:
        raise ValueError("Jeu de 3 mm sur JR 13 insuffisant pour le cycle de sommeil.")
    temporaire=destination.with_suffix(".tmp")
    temporaire.write_text(json.dumps(mesures,ensure_ascii=False)+"\n","utf-8")
    temporaire.replace(destination)
    plan(mesures)
