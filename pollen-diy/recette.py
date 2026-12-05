"""Rejouer les scènes de la migration et écrire les résultats même en cas de refus."""
import argparse
import json
from pathlib import Path
import numpy as np
from faisceau import mesurer
from implantation import controler
from levee import essayer
from verifier import verifier


def recette(avec_options):
    scene='scene-options.xml' if avec_options else 'scene.xml'
    resultats={}
    for mg90s in (False,True):
        trajet=[]
        bilan={}
        m,eveil,dodo=verifier(trajet,mg90s,scene,bilan)
        # Donner au dodo et aux extrémités une place explicite dans chaque échantillon.
        poses=np.vstack([trajet[::16],trajet[-1],eveil,dodo])
        bilan['faisceau']=mesurer(m,np.vstack([trajet,eveil,dodo]))
        bilan['implantation']=controler(m,poses)
        bilan['poses_implantation']=len(poses)
        if mg90s:
            bilan['essai_levee_verticale']=essayer(m,dodo)
        resultats['MG90S' if mg90s else 'reference']=bilan
    return resultats


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--options',action='store_true')
    parser.add_argument('--rapport',type=Path,required=True)
    args=parser.parse_args()
    res=recette(args.options)
    b=res['MG90S']
    # Le cou ne doit pas traverser les boîtiers du corps. Les supports de
    # la tête touchent en revanche les surfaces qu'ils sont conçus pour porter.
    jeux=[v[0] for k,v in b['implantation']['mobiles_jeu_mm_intersection_mm3'].items()]
    stat=b['implantation']['statiques_jeu_mm_intersection_mm3']
    pieces_tete_sans_intersection=all(volume<.01 for _,volume in stat.values())
    valide=(pieces_tete_sans_intersection and b['derive_premiers_5mm'] is not None
            and b['derive_premiers_5mm']<=.5 and b['zones_min']==4 and b['retour_mm']<=1 and not b['avertissements']
            and max(b['emprise_mm'][:2])<=155.01 and b['emprise_mm'][2]<=240.
            and min(jeux)>=3. and b['faisceau']['poses_impossibles']==0
            and b['faisceau']['jeu_tiges_mm']>=3.)
    res['controles_numeriques_reussis']=valide
    args.rapport.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n','utf8')
    raise SystemExit(0 if valide else 1)
