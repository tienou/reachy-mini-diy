"""Rejouer et mesurer le repli, le réveil et six gestes avec les options installées."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from bride import jeux_bride
from cablage_nfc import mesurer as mesurer_nfc
from controle_repli import enveloppe, jeux_antennes
from extension import extension_maximale
from faisceau import mesurer
from mouvements import gestes
from palonniers import jeux_deplacement
from verifier import verifier

CONSIGNES = {
    'oui+': (1, 24), 'oui-': (1, -24),
    'curiosite+': (0, 24), 'curiosite-': (0, -24),
    'non+': (2, 22), 'non-': (2, -22),
}


def simuler():
    bilan, cycle, repos = {}, [], []
    modele, eveil, _ = verifier(cycle, True, 'scene-platine-options.xml', bilan, repos)
    expressifs, bilan['expressions'] = gestes(modele, eveil, CONSIGNES)
    manuel, extension, bilan['reglage'] = extension_maximale(modele)
    groupes = {'dodo_reveil': cycle, 'extension': extension, 'reglage_manuel': [manuel], **expressifs}
    toutes = np.vstack(list(groupes.values()))
    bilan['empreinte_depuis_coupure'] = enveloppe(modele, repos)
    with ThreadPoolExecutor(max_workers=3) as pool:
        travaux = {
            'antennes': pool.submit(jeux_antennes, modele, toutes),
            'electronique': pool.submit(jeux_deplacement, modele, toutes),
            'bride': pool.submit(jeux_bride, modele, toutes),
        }
        bilan['faisceau'] = {}
        for nom, poses in groupes.items():
            bilan['faisceau'][nom] = mesurer(modele, poses, cartes=True)
            print(f'{nom} : {len(poses)} poses du faisceau contrôlées', flush=True)
        bilan.update({k: task.result() for k, task in travaux.items()})
    nfc = bilan['nfc'] = mesurer_nfc(modele)
    colonnes = ('jeux_cartes_mm', 'jeux_parois_borne_inferieure_mm',
                'jeux_tete_borne_inferieure_mm', 'jeux_liaisons_borne_inferieure_mm')
    retour = bilan['reveil_corrige']
    empreinte = bilan['empreinte_depuis_coupure']
    bilan['criteres'] = {
        'empreinte_dodo': not empreinte['debord_mm'] and empreinte['dimensions_mm'][2] <= 240,
        'corps_porteur': bilan['zones_min'] == 4,
        'reveil_neutre': retour['maintien_conforme_s'] >= 1 and bilan['derive_premiers_5mm'] < .5,
        'antennes_libres': min(bilan['antennes'].values()) > 0,
        'electronique': bilan['electronique']['jeux_avant_passage_conserves'],
        'faisceau': all(c['poses_impossibles'] == 0 and c['poses_parois'] == c['poses']
                        and all(min(c[k].values()) >= 3 for k in colonnes)
                        for c in bilan['faisceau'].values()),
        'bride_et_nfc': min(*bilan['bride'].values(), *nfc['coaxial_nfc']['jeux_mm'].values(),
                            *nfc['liaison_grove_nfc']['jeux_mm'].values(), nfc['entre_cables_mm'],
                            *nfc['bornes_jeux_antennes_mobile_mm'].values()) >= 3,
        'gestes_tete': all(v['atteint_deg'] * np.sign(v['consigne_deg']) >= 12
                           for v in bilan['expressions'].values()),
        'simulation_stable': bilan['avertissements'] == 0,
    }
    return bilan


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapport', type=Path, required=True)
    options = parser.parse_args()
    rapport = simuler()
    options.rapport.write_text(json.dumps(rapport, ensure_ascii=False, indent=2, allow_nan=False)
                              + '\n', encoding='utf8')
    print(rapport['criteres'])
    raise SystemExit(0 if all(rapport['criteres'].values()) else 1)
