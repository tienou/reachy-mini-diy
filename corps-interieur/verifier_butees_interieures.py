"""Contrôler les butées de parking sur les STL à imprimer, des deux côtés."""
import sys
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from butees_antennes import ICI, lire

SIM=ICI.parent/'simulation'
sys.path.insert(0,str(SIM))
from repli_antennes import EVEIL_ANTENNES, SUPPORTS_VERTICAUX


def verifier():
    fichier=SIM/'reachy_fermeture.xml'
    modele=mj.MjModel.from_xml_path(str(fichier))
    data=mj.MjData(modele)
    mj.mj_forward(modele,data)
    assets={m.get('name'):SIM/m.get('file') for m in ET.parse(fichier).findall('asset/mesh[@file]')}

    def pose_stl(nom):
        g=modele.geom(nom).id
        j=modele.geom_dataid[g]
        repere=np.empty(9)
        mj.mju_quat2Mat(repere,modele.mesh_quat[j])
        axes=data.geom_xmat[g].reshape(3,3)@repere.reshape(3,3).T
        return axes,1000*(data.geom_xpos[g]-axes@modele.mesh_pos[j])

    tete,origine=pose_stl('pollen_head_back')
    coque=lire(assets['pollen_head_back'])
    exterieur = coque + lire(assets['pollen_head_front']) + lire(assets['pollen_head_mic'])
    for i,(cote,support) in enumerate(SUPPORTS_VERTICAUX.items()):
        moyeu=f'pollen_antenna_body_{i}'
        mobile=lire(assets[moyeu])+lire(assets['antenna_interface_'+cote])
        axes, pivot = pose_stl(moyeu)
        def dans_le_rotor(nom, mesh):
            rotation, position = pose_stl(nom)
            return lire(assets[mesh]).transform(np.c_[axes.T @ rotation, axes.T @ (position-pivot)])
        cap = dans_le_rotor('moyeu_pollen_' + cote, 'moyeu_pollen')
        tige = dans_le_rotor(f'pollen_antenna_{i}', f'pollen_antenna_{i}')
        assert abs((cap ^ tige).volume()) < .001
        assert abs((cap ^ mobile).volume()) < .001 and cap.min_gap(mobile, 1.) < .002
        assert cap.min_gap(tige, 1.) < .002
        parties_visibles = cap + tige
        sens=np.sign(support.butee)
        def placer(angle, piece=mobile):
            data.joint(cote+'_antenna').qpos[0]=np.deg2rad(angle)
            mj.mj_forward(modele,data)
            rot,pos=pose_stl(moyeu)
            return piece.transform(np.c_[tete.T@rot,tete.T@(pos-origine)])
        for angle in np.linspace(EVEIL_ANTENNES[i],support.butee-sens*.2,145):
            assert abs((placer(angle)^coque).volume())<.001,(cote,angle)
        jeu = 10.
        for angle in np.linspace(-sens * 90., support.butee, 181):
            piece = placer(angle, parties_visibles)
            jeu = min(jeu, piece.min_gap(exterieur, jeu))
            assert jeu > .01, (cote, angle, (piece ^ exterieur).volume())
        print(cote, 'jeu moyeu et tige / tête (mm)', round(jeu, 3))
        avant=placer(support.butee-sens*.2).min_gap(coque,.5)
        touche=placer(support.butee).min_gap(coque,.5)
        depasse=(placer(support.butee+sens*.2)^coque).volume()
        assert avant>.01 and touche<.002 and depasse>.1,(cote,avant,touche,depasse)
        print(cote,support.butee,'degrés, garde à 0,2 degré',round(avant,3),'mm')


if __name__=='__main__':
    verifier()
