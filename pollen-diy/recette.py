"""Rejouer les scènes de la migration et écrire les résultats même en cas de refus."""
import argparse
import json
from pathlib import Path
import numpy as np
from faisceau import mesurer
from implantation import controler
from levee import essayer
from palonniers import jeux_deplacement, mesurer_palonniers
from verifier import verifier
from cablage_nfc import mesurer as mesurer_nfc


def recette(avec_options, platine=False):
    scene='scene-options.xml' if avec_options else 'scene.xml'
    if platine:
        scene='scene-platine-options.xml' if avec_options else 'scene-platine.xml'
    resultats={}
    for mg90s in (False,True):
        trajet=[]
        bilan={}
        m,eveil,dodo=verifier(trajet,mg90s,scene,bilan)
        vertical=[]
        if mg90s:
            bilan['essai_levee_verticale']=essayer(m,dodo,vertical if platine else None)
        # Le premier point de la levée contrôlée repart du dodo passif.
        poses=[*trajet[::16],trajet[-1],eveil,dodo,*vertical[::6]]
        if vertical:
            poses.append(vertical[-1])
        bilan['faisceau']=mesurer(m,np.vstack([*trajet,eveil,dodo,*vertical]),cartes=platine)
        bilan['implantation']=controler(m,poses)
        bilan['poses_implantation']=len(poses)
        if platine and mg90s:
            bilan['palonniers_jeu_mm_intersection_mm3']=mesurer_palonniers(m,poses)
            bilan['deplacement_electronique']=jeux_deplacement(m,[*trajet,eveil,dodo,*vertical])
            if avec_options:
                bilan['cablage_nfc']=mesurer_nfc(m)
        resultats['MG90S' if mg90s else 'reference']=bilan
    return resultats


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platine',action='store_true')
    parser.add_argument('--options',action='store_true')
    parser.add_argument('--rapport',type=Path,required=True)
    args=parser.parse_args()
    res=recette(args.options,args.platine)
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
    if args.platine:
        lev=b['essai_levee_verticale']
        valide=(valide and b['deplacement_electronique']['trois_criteres_atteints']
                and b['deplacement_electronique']['jeux_avant_passage_conserves']
                and min(v[0] for v in b['palonniers_jeu_mm_intersection_mm3'].values())>=3.
                and min(b['faisceau']['jeux_cartes_mm'].values(),default=0.)>=3.
                and min(b['faisceau']['jeux_parois_borne_inferieure_mm'].values(),default=0.)>=3.
                and min(b['faisceau']['jeux_liaisons_borne_inferieure_mm'].values(),default=0.)>=3.
                and min(b['faisceau']['jeux_tete_borne_inferieure_mm'].values(),default=0.)>=3.
                and lev['trajet_accessible'] and abs(lev['levee_mm']-lev['consigne_mm'])<=.5
                and lev['ecart_horizontal_5mm'] is not None and lev['ecart_horizontal_5mm']<=.5)
        if args.options:
            nfc=b['cablage_nfc']
            valide=(valide and all(min(nfc[n]['jeux_mm'].values())>=3.
                                   for n in ('coaxial_nfc','liaison_grove_nfc'))
                    and nfc['entre_cables_mm']>=3.
                    and min(nfc['bornes_jeux_antennes_mobile_mm'].values())>=3.)
    res['controles_numeriques_reussis']=valide
    args.rapport.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n','utf8')
    raise SystemExit(0 if valide else 1)
