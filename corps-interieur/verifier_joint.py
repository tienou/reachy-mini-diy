"""Contrôle optique du joint au repos sur les STL assemblés (millimètres)."""
import argparse
import sys
import numpy as np
from butees_antennes import ICI, lire, md

sys.path.insert(0,str(ICI.parent/'simulation'))
from fermeture_interieure import ORIGINE


from optique import monture_et_verres


def verifier(trace):
    data=np.load(trace)
    p=data['pose'][int(data['depart_reveil'])]
    r=p[3:].reshape(3,3)
    coque=lire(ICI/'tete-fermeture.stl')+lire(ICI/'facade-fermeture.stl')
    # Les ouvertures des yeux sont fermées par leurs verres dans l'assemblage.
    tete=(coque+monture_et_verres()).transform(np.c_[r,p[:3]-r@ORIGINE])
    corps=lire(ICI/'corps-fermeture.stl')
    reference=lire(ICI/'corps-haut-reserves.stl')
    joint=corps+tete
    for inclinaison in (-35,-20,-12,0,12,20,35):
        libres=[]
        for deg in range(360):
            u=np.array([np.cos(np.radians(deg)),np.sin(np.radians(deg))])
            def segment(r,z):
                return [*(r*u),z+(r-65)*np.tan(np.radians(inclinaison))]
            z_base=next(z for z in np.arange(190,123,-.25)
                        if reference.ray_cast([*(100*u),z],[*(25*u),z]))
            for z in np.arange(z_base-6,z_base+16,.25):
                if not joint.ray_cast(segment(100,z),segment(25,z)):
                    libres.append((deg,round(z,2)))
        print(inclinaison,'degrés, rayons traversants',len(libres),libres[:4],flush=True)
        assert not libres, 'Ouverture sur la ligne de fermeture'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace')
    verifier(parser.parse_args().trace)
