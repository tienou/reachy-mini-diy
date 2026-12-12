from pathlib import Path
from verifier import verifier
import sys
if __name__ == '__main__':
    for variante in (sys.argv[1:] or ['AliExpress', 'Pollen']):
        if variante not in ('AliExpress','Pollen'):
            raise ValueError(variante)
        bilan={}
        verifier([],True,str(Path(__file__).parent.resolve()/variante/'scene.xml'),bilan,[],pose_video=True)
        assert bilan['zones_min']==4 and bilan['avertissements']==0
        assert bilan['repos_sans_couple']['releves_avec_quatre_zones']==120
        assert bilan['retour_mm']<1 and bilan['reveil_corrige']['orientation_deg']<1
        print(variante, bilan)
