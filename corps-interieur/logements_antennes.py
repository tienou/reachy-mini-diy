"""Logements des MG90S d’antenne moulés dans la paroi arrière. Toutes les cotes sont en mm."""
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from butees_antennes import ICI, md, lire
from butee_interieure import butee_interieure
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
        alesage+=M.cylinder(26.65,11.4,11.4,128).translate([0,0,-20])
        alesage+=plaque(corps.offset(.35),8.65,46)+plaque(oreilles.offset(.35),13.3,46)
        signe=1 if cote=='right' else -1
        for x,y in [(-.518,-8.5844),(1.1566,19.1651)]:
            alesage+=M.cylinder(6, .82,.82,48).translate([signe*x,y,7.6])
        peau=(peau+((brut.transform(repere)^enveloppe)-reserve))-alesage.transform(repere)
        # La face d’arrêt se trouve au fond du passage, sous le moyeu.
        # Sa racine pénètre dans le fond de la gorge et dans la semelle.
        butee=butee_interieure(SUPPORTS_VERTICAUX[cote].butee).transform(repere)
        peau+=butee^enveloppe
    parties=(peau+(guide^origine)).decompose()
    # La découpe de l’ancien passage peut enfermer une bulle sous la peau.
    # Reboucher uniquement ces cavités submillimétriques.
    assert all(p.volume()>0 or abs(p.volume())<.01 for p in parties)
    paroi,=[p for p in parties if p.volume()>1e-6]
    return paroi
