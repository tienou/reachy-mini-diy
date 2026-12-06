"""Rejouer les MG90S avec le câble bridé, les options NFC et le réglage en butée."""
import argparse
import json
from pathlib import Path
import numpy as np
from verifier import verifier
from extension import extension_maximale
from faisceau import mesurer
from levee import essayer
from cablage_nfc import mesurer as mesurer_nfc
from palonniers import jeux_deplacement
from bride import jeux_bride


def simuler():
    bilan={}
    trajet=[]
    m,eveil,dodo=verifier(trajet,True,'scene-platine-options.xml',bilan)
    vertical=[]
    bilan['reveil_vertical']=essayer(m,dodo,vertical)
    manuel,extension,bilan['reglage']=extension_maximale(m)
    groupes={'reglage_tete_soutenue':[manuel],'dodo_reveil':[*trajet,eveil,dodo,*vertical],
             'extension_MG90S':extension}
    bilan['faisceau']={}
    for nom,poses in groupes.items():
        bilan['faisceau'][nom]=mesurer(m,poses,cartes=True)
        print(f"Faisceau {nom} contrôlé sur {len(poses)} poses",flush=True)
    poses=np.vstack(list(groupes.values()))
    bilan['electronique']=jeux_deplacement(m,poses)
    print("Jeux du Pi, du haut-parleur et du Henge contrôlés",flush=True)
    bilan['bride']=jeux_bride(m,poses)
    print("Selle, chapeau et vis contrôlés",flush=True)
    bilan['nfc']=mesurer_nfc(m)
    bilan['jeux_du_faisceau_valides']=all(
        c['poses_impossibles']==0 and c['poses_parois']==c['poses'] and all(
            min(c[k].values())>=3. for k in ('jeux_cartes_mm','jeux_parois_borne_inferieure_mm',
                'jeux_tete_borne_inferieure_mm','jeux_liaisons_borne_inferieure_mm'))
        for c in bilan['faisceau'].values())
    n=bilan['nfc']
    bilan['jeux_bride_et_nfc_valides']=min(bilan['bride'].values())>=3. and min(
        *n['coaxial_nfc']['jeux_mm'].values(),*n['liaison_grove_nfc']['jeux_mm'].values(),
        *n['bornes_jeux_antennes_mobile_mm'].values(),n['entre_cables_mm'])>=3.
    return bilan


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapport',type=Path,required=True)
    args=parser.parse_args()
    bilan=simuler()
    args.rapport.write_text(json.dumps(bilan,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    raise SystemExit(0 if bilan['jeux_du_faisceau_valides'] and bilan['jeux_bride_et_nfc_valides'] else 1)
