"""Exporter le prototype étudié, son témoin et les résultats des contrôles complets."""
import json
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

from base_etude import ROOT, sauver
from champ import CACHE
from poche_dht import lire_stl


def exporter_prototype():
    tag="chapes-reglables-bas-0-haut-1.65-bras-3.2"
    source=ROOT/"build/analyse-chapes-K"/tag
    controle=source.parent/("controle-cou-incline-"+tag+"-bille-6-cale-0.4")
    base=ROOT/"impression-mm/biellettes-aliexpress"
    dossier=base/"prototype-chapes-K"
    def lire(p):
        return json.loads(p.read_bytes())
    cycle=lire(controle/"cycle.json")
    phases=lire(controle/"distances.json")
    contacts=lire(controle/"contact-et-electronique.json")
    cable=lire(controle/"faisceau-167-140--16-0-0-0-pas1-0.352-0.801-0.791.json")
    attendues={"descente","repos","reveil","expressions_atelier","oui+","oui-","non+","non-","curiosite+","curiosite-"}
    if set(phases)!=attendues:raise ValueError("Le contrôle de mouvement est incomplet")
    alertes={}
    for phase,groupe in phases.items():
        for v in groupe["passages"]:
            if v["min_borne_mm"]<3.:
                alertes.setdefault(v["famille"],set()).add((v["a"],v["b"]))
    assert set(alertes)=={"tete-vis-propre"} and cycle["cycle"]["zones_min"]==4
    assert cable["poses_impossibles"]==0 and cable["poses"]==sum(g["poses"] for g in phases.values())
    assert all(v>=3 for k,d in cable.items() if isinstance(d,dict) for v in d.values())
    rapport=dict(etat="PROTOTYPE — validation de la chape réelle et de sa propre vis requise",
                 bras_mm=40,bielle_mm=85,enveloppe_chape_mm=[10,15],largeur_bille_hypothese_mm=6.,
                 cale_exterieure_hypothese_mm=.4,
                 phases={k:v["poses"] for k,v in phases.items()},cycle=cycle,
                 jeux=lire(controle/"jeux-cibles.json"),faisceau=cable,contact_et_electronique=contacts,
                 alertes={k:sorted(v) for k,v in alertes.items()},inclinaisons_bas_haut_deg=lire(controle/"inclinaisons.json"),
                 axes_vis_repere_tete=lire(source/"axes-M3-inclines.json"),
                 calage=lire(source/"calage.json"),jupe=lire(source/"jupe.json"))
    sauver(dossier/"mesures.json",rapport)
    fichiers={"essai-unitaire/bras-MG90S-K-40mm.stl": CACHE/"bras-K-reprofil-3.2.stl",
              "essai-unitaire/temoin-haut-S3-S4.stl":source/"temoin-haut-S3-S4.stl",
              "coque-prototype/jupe-supports-K.stl":source/"jupe-prototype.stl",
              "coque-prototype/cou-avec-selle-K.stl":source/"cou-avec-selle-K-incline.stl",
              "coque-prototype/avant-tete-K.stl":source/"head_front_3dprint-Ki.stl"}
    for nom,src in fichiers.items():
        cible=dossier/nom
        cible.parent.mkdir(parents=True,exist_ok=True)
        s=lire_stl(src)
        if not s.volume()>0 or len([p for p in s.decompose() if p.volume()>.01])!=1:
            raise ValueError(f"STL à revoir : {nom}")
        copyfile(src,cible)
    sortie=ROOT/"dist"/"Reachy-chapes-AliExpress-K-essai-unitaire.zip"
    sortie.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(sortie,"w",compression=ZIP_DEFLATED) as z:
        for path in ["README.md","mesures.json",*fichiers]:
            z.write(dossier/path,path)
        z.write(base/"gabarit-entraxe-85mm.stl","essai-unitaire/gabarit-entraxe-85mm.stl")
        for path in ("NOTICE","licenses/Varshil.md","licenses/CC-BY-NC-SA-4.0.txt"):
            z.write(ROOT/path,path)
    with ZipFile(sortie) as z: assert z.testzip() is None
    print(sortie)


if __name__=="__main__":
    exporter_prototype()
