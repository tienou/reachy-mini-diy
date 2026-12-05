"""Logements des MG90S d’antenne moulés dans la paroi arrière. Toutes les cotes sont en mm."""
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from butees_antennes import ICI, md, lire, butee
from repli_antennes import DECALAGE_LOGEMENT, LOGEMENTS, SUPPORTS_VERTICAUX

M=md.Manifold
SIM=ICI.parent/'simulation'


def logements(peau,facade):
    modele=mj.MjModel.from_xml_path(str(SIM/'reachy_105.xml'))
    data=mj.MjData(modele)
    mj.mj_forward(modele,data)
    parent=data.body('xl_330')
    toit=lire(ICI.parent/'toit-flex/pollen_head_mic.stl')
    enveloppe=(peau+facade+toit).hull()
    with np.load(ICI.parent/'toit-flex/gabarits-nappe.npz') as data_guide:
        guide=M(md.Mesh(data_guide['guide_xyz'],data_guide['guide_tri']))
    # Réserver 3,3 mm autour du gabarit majorant de la carte reSpeaker.
    reserve=M.cube([77.101,60.795,29.705]).translate([-41.647,-26.401,227.])
    origine=peau
    for cote,(pivot,rotvec) in LOGEMENTS.items():
        p=np.array(pivot)
        base=data.body(modele.joint(cote+'_antenna').bodyid.item()).xmat.reshape(3,3)
        axes=Rotation.from_rotvec(rotvec).as_matrix()@base
        repere=np.c_[axes,p+DECALAGE_LOGEMENT]
        moteur=lire(SIM/'maillages'/f'mg90s_antenna_{cote}.stl')
        moteur=moteur.transform(np.c_[base.T@parent.xmat.reshape(3,3),base.T@(parent.xpos*1000-p)])
        # Refermer localement l'ancien passage en prolongeant la courbure du crâne.
        ancien=M.cylinder(20,9,9,64).translate([0,0,-12]).transform(np.c_[base,p])
        peau+=(enveloppe-enveloppe.translate(2.4*base[:,2]))^ancien
        corps=moteur.slice(10).hull()
        oreilles=moteur.slice(14.5).hull()
        def plaque(profil,z1,z2):
            return profil.extrude(z2-z1).translate([0,0,z1])
        # Semelle ajourée, sous les deux oreilles. Le moteur s'insère de l'intérieur.
        brut=plaque(oreilles.offset(1.5),-10,13.3)
        alesage=M.cylinder(25,6.6,6.6,80).translate([0,0,-16.2])
        alesage+=plaque(corps.offset(.35),8.65,46)+plaque(oreilles.offset(.35),13.3,46)
        signe=1 if cote=='right' else -1
        for x,y in [(-.518,-8.5844),(1.1566,19.1651)]:
            alesage+=M.cylinder(6, .82,.82,48).translate([signe*x,y,7.6])
        peau=(peau+((brut.transform(repere)^enveloppe)-reserve))-alesage.transform(repere)
        # Dégagement balayé du talon à l'extérieur de la paroi. La butée de
        # parking est ajoutée ensuite sur sa portée, indépendamment de ce passage.
        support=SUPPORTS_VERTICAUX[cote]
        talon=np.array(support.talon)
        raccord=talon.copy()
        raccord[:2]*=7.6/np.linalg.norm(raccord[:2])
        raccord[2]=-12.5
        volume=M.batch_hull([M.sphere(rad,24).translate(pt)
                             for pt,rad in [(raccord,3.8),(talon,4.2)]])
        poses=[volume.rotate([0,0,a]) for a in np.arange(-82,83,4)]
        passage=M.batch_boolean([M.batch_hull([a,b]) for a,b in zip(poses,poses[1:])],md.OpType.Add)
        peau-=passage.transform(repere)
        talon_pose=lire(ICI/(support.fichier+'.stl')).rotate([0,0,support.butee]).transform(repere)
        pion=butee(origine,-45.3135 if cote=='right' else 42.9286)
        peau+=pion-talon_pose
    return peau+(guide^origine)
