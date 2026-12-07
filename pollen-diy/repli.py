"""Réorienter le logement des tiges entières dans les deux pastilles Pollen."""
import numpy as np
from scipy.spatial.transform import Rotation
from cao import exporter
from construire import ICI, quaternion, texte
from verifier import geometrie, monde, solide

ANGLE_DEGRES = 6.
FOND_MM = np.array([0.,-4.,-10.3])
PASTILLE = 'pastille_antenne_repli'


def incliner_pastilles(xml, m, d):
    rotation=Rotation.from_euler('x',ANGLE_DEGRES,degrees=True)
    for cote in ('right','left'):
        body=m.jnt_bodyid[m.joint(cote+'_antenna').id]
        parent=xml.find(f".//worldbody//body[@name='{m.body(body).name}']")
        limites=texte(np.deg2rad([-180.,0.] if cote=='right' else [0.,180.]))
        parent.find('joint').set('range',limites)
        xml.find(f"actuator/position[@joint='{cote}_antenna']").set('ctrlrange',limites)
        pastille=parent.find("geom[@mesh='antenna_body_3dprint']")
        if cote=='right':
            g=next(i for i in np.flatnonzero(m.geom_bodyid==body)
                   if m.mesh(m.geom_dataid[i]).name=='antenna_body_3dprint')
            v,f=geometrie(m,g)
            native=solide((monde(d,g,v)-1000*d.xpos[body])@d.xmat[body].reshape(3,3),f)
            def deformer(points):
                points=np.asarray(points)
                def raccord(t):
                    u=np.clip(t,0.,1.)
                    return u*u*(3.-2.*u)
                # Le logement Ø6 et sa portée de fond tournent ensemble. Le
                # palonnier, la vis centrale et la face côté servo restent en place.
                poids=raccord((-points[:,1]-2.)/1.9)*raccord((-points[:,2]-5.65)/1.55)
                bascules=FOND_MM+rotation.apply(points-FOND_MM)
                return points+poids[:,None]*(bascules-points)
            piece=native.refine_to_length(.8).warp_batch(deformer)
            if len(piece.decompose())!=1:
                raise ValueError("Pastille d'antenne déconnectée")
            fichier=ICI/'pieces'/'platine'/(PASTILLE+'.stl')
            exporter(fichier,piece)
            mesh=xml.find("asset/mesh[@name='antenna_body_3dprint']")
            mesh.set('file',fichier.relative_to(ICI).as_posix())
            mesh.set('scale','.001 .001 .001')
        pastille.set('pos','0 0 0')
        pastille.set('quat','1 0 0 0')
        tige=parent.find("geom[@mesh='antenna']")
        pos=np.fromstring(tige.get('pos'),sep=' ')
        orientation=Rotation.from_quat(np.roll(np.fromstring(tige.get('quat'),sep=' '),-1))
        tige.set('pos',texte(FOND_MM/1000+rotation.apply(pos-FOND_MM/1000)))
        tige.set('quat',quaternion((rotation*orientation).as_matrix()))


def ajuster_flancs(xml,m,d):
    """Raccorder les deux joues au-delà des supports, intérieur et extérieur ensemble."""
    tete=d.site('head')
    r=tete.xmat.reshape(3,3)
    for nom in ('head_front_3dprint','head_back_3dprint','head_one_3dprint_collider_0'):
        i=next(i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and m.mesh(m.geom_dataid[i]).name==nom)
        v,f=geometrie(m,i)
        xyz=(monde(d,i,v)-1000*tete.xpos)@r
        u=np.clip((abs(xyz[:,1])-67.)/8.,0.,1.)
        xyz[:,1]-=np.sign(xyz[:,1])*1.15*u*u*(3.-2.*u)
        fichier=ICI/'pieces'/'platine'/(nom+'_repli.stl')
        exporter(fichier,solide(xyz,f))
        mesh=xml.find(f"asset/mesh[@name='{nom}']")
        mesh.set('file',fichier.relative_to(ICI).as_posix())
        mesh.set('scale','.001 .001 .001')
        geom=xml.find(f".//worldbody//geom[@mesh='{nom}']")
        site=xml.find(".//site[@name='head']")
        geom.set('pos',site.get('pos'))
        geom.set('quat',site.get('quat'))
