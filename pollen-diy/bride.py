"""Selle solidaire du cou et chapeau démontable. Cotes en mm dans le repère tête."""
import xml.etree.ElementTree as ET

import numpy as np
from scipy.interpolate import CubicSpline

from cao import M, boite, exporter, union
from construire import ICI
from verifier import geometrie, mj, solide

INDEX_BRIDE = 2
ENTRAXE = 16.8
DOSSIER = ICI / "pieces/platine"


def pente_bride(guides):
    """Tangente par unité du paramètre de spline, orientée du cou vers la tête."""
    return CubicSpline(np.arange(len(guides))*7., guides, bc_type="natural")(7.*INDEX_BRIDE, 1)


def composants(cou, guides):
    origine = guides[INDEX_BRIDE]
    z = pente_bride(guides)
    z /= np.linalg.norm(z)
    y = np.array([0., 0., 1.])
    y -= z*(y@z)
    y /= np.linalg.norm(y)
    axes = np.column_stack((np.cross(y, z), y, z))

    def dans_tete(piece):
        return piece.transform(np.c_[axes, origine])

    def suivant_vis(x, r, debut, fin):
        return M.cylinder(fin-debut, r, r, 48).rotate([-90, 0, 0]).translate([x, debut, 0])

    # Deux oreilles arrondies. Les faces planes en Y=0 sont les butées de serrage.
    xs = [-ENTRAXE/2, ENTRAXE/2]
    base = M.batch_hull([suivant_vis(x, 3.2, -6.8, 0.) for x in xs])
    oreilles = M.batch_hull([suivant_vis(x, 3.2, 0., 1.8) for x in xs])
    arceau = M.cylinder(6.4, 6.4, 6.4, 96, center=True) ^ boite([-7, 0, -4], [7, 7, 4])
    capot = oreilles + arceau
    # Une gorge évasée à chaque lèvre. Diamètre de butée 8,9 mm au milieu.
    gorge = M.cylinder(3.2, 4.45, 4.45, 96, center=True)
    gorge += M.cylinder(2., 4.45, 5.05, 96).translate([0, 0, 1.6])
    gorge += M.cylinder(2., 5.05, 4.45, 96).translate([0, 0, -3.6])
    base -= gorge
    capot -= gorge
    vis = []
    for x in xs:
        base -= suivant_vis(x, .8, -4.85, .3)
        capot -= suivant_vis(x, 1.15, -.1, 2.)
        vis.append(suivant_vis(x, 1., -4.2, 1.9) + suivant_vis(x, 1.95, 1.8, 3.5))
    # Deux pieds rejoignent des zones pleines du cou à l'extérieur de l'ouverture.
    pieds = []
    for a,b in [((-6.,-5.8,0.),(-12.1,-6.,-5.5)), ((6.,-5.8,0.),(7.,-6.,-8.5))]:
        pied = dans_tete(M.batch_hull([M.sphere(2.6,32).translate(pt) for pt in (a,b)]))
        if (pied ^ cou).volume() < 5.:
            raise ValueError("Surface d'ancrage insuffisante pour un pied de selle")
        pieds.append(pied)
    selle = dans_tete(base) + union(pieds)
    piece = cou + selle
    capot = dans_tete(capot)
    if len(piece.decompose()) != 1 or len(capot.decompose()) != 1:
        raise ValueError("La selle ou son chapeau est déconnecté")
    if (piece ^ capot).volume() > .001:
        raise ValueError("Le chapeau pénètre dans le cou équipé")
    return piece, selle-cou, capot, dans_tete(union(vis))


def installer(xml, cou, guides):
    piece, selle, chapeau, vis = composants(cou, guides)
    exporter(DOSSIER / "cou_avec_selle.stl", piece)
    corps = xml.find(".//body[@name='xl_330']")
    site = corps.find("site[@name='head']")
    # Le cou et la matière ajoutée sont séparés dans la scène pour distinguer
    # le contact prévu avec la gorge du jeu exigé avec les parois libres.
    for nom, obj, couleur in [("selle_bride", selle, ".13 .49 .51 1"),
                             ("chapeau_bride", chapeau, ".93 .57 .12 1"),
                             ("vis_bride", vis, ".39 .42 .44 1")]:
        fichier = DOSSIER / (nom+".stl")
        exporter(fichier, obj)
        ET.SubElement(xml.find("asset"), "mesh", name=nom, file=fichier.relative_to(ICI).as_posix(), scale=".001 .001 .001")
        ET.SubElement(corps, "geom", name=nom, mesh=nom, type="mesh", group="1", mass="0", contype="0",
                      conaffinity="0", rgba=couleur, pos=site.get("pos"), quat=site.get("quat"))


def jeux_bride(m, poses):
    """Jeux hors portées du cou. Bornes plafonnées à 15 mm en tête et 4 mm en mouvement."""
    from cablage_nfc import obstacles_tete
    from jeu_faisceau import LIAISONS
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    pieces=obstacles_tete(m,d)
    assemblage=union([pieces.pop(n) for n in ('selle_bride','chapeau_bride','vis_bride')])
    pieces.pop('neck_reference_3dprint')
    limites={n:assemblage.min_gap(p,15.) for n,p in pieces.items()}
    a=np.array(assemblage.bounding_box())
    obstacles=[]
    for i in range(m.ngeom):
        if m.geom_group[i]==3 or m.geom_bodyid[i] in (0,m.body('xl_330').id):
            continue
        n=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
        if n in LIAISONS:
            n=n+'/'+m.body(m.geom_bodyid[i]).name
        p=solide(*geometrie(m,i))
        bb=np.array(p.bounding_box())
        obstacles.append((i,n,p,(bb[:3]+bb[3:])/2,(bb[3:]-bb[:3])/2))
        limites.setdefault(n,4.)
    ids=np.array([item[0] for item in obstacles])
    centres=np.array([item[3] for item in obstacles])
    tailles=np.array([item[4] for item in obstacles])
    rayons_locaux=np.linalg.norm(tailles,axis=1)
    derniers_centres=np.zeros_like(centres)
    dernieres_rotations=np.zeros((len(ids),3,3))
    derniers_jeux=np.full(len(ids),-np.inf)
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        tete=d.site('head')
        r=tete.xmat.reshape(3,3).T
        rotations=r@d.geom_xmat[ids].reshape(-1,3,3)
        translations=1000*(d.geom_xpos[ids]-tete.xpos)@r.T
        centres_tete=np.einsum('ijk,ik->ij',rotations,centres)+translations
        rayons=np.einsum('ijk,ik->ij',abs(rotations),tailles)
        ecarts=np.maximum(0,np.maximum(a[:3]-centres_tete-rayons,centres_tete-rayons-a[3:]))
        distances=np.linalg.norm(ecarts,axis=1)
        # La translation du centre + norme matricielle majorée × rayon borne
        # le déplacement de toute la pièce depuis la dernière mesure exacte.
        deplacement=(np.linalg.norm(centres_tete-derniers_centres,axis=1)
                     + np.linalg.norm(rotations-dernieres_rotations,axis=(1,2))*rayons_locaux)
        distances=np.maximum(distances,derniers_jeux-deplacement)
        for j in np.flatnonzero(distances < [limites[item[1]] for item in obstacles]):
            _,n,p,_,_=obstacles[j]
            mobile=p.transform(np.c_[rotations[j],translations[j]])
            jeu=assemblage.min_gap(mobile,5.5)
            limites[n]=min(limites[n],jeu)
            derniers_jeux[j]=jeu
            derniers_centres[j]=centres_tete[j]
            dernieres_rotations[j]=rotations[j]
    return {n:float(np.floor(x*100)/100) for n,x in limites.items()}
