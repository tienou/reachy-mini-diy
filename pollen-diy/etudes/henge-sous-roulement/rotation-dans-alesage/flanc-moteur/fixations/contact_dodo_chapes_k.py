"""Contrôles des zones retouchées dans les repères tête et corps."""
from argparse import ArgumentParser
import numpy as np
from base_etude import M, ROOT, sauver
from champ import CACHE
from poche_dht import lire_stl
from verifier import mj, geometrie, solide


def verifier_contacts(tag, controle):
    dsortie=ROOT/"build/analyse-chapes-K"/controle
    p=ROOT/"build/analyse-chapes-K"/tag
    m=mj.MjModel.from_xml_path(str(CACHE/(controle+".xml")));d=mj.MjData(m)
    poses=np.load(dsortie/"poses.npz")["repos"]
    avant=lire_stl(ROOT/"impression-mm/communes/head_front_3dprint_repli.stl")
    apres=lire_stl(p/"head_front_3dprint-Ki.stl")
    usinage=avant-apres
    coupe_jupe=lire_stl(p/"volume-retrait.stl")
    mesures={"tete":[], "corps":[]}
    for q in poses:
        d.qpos[:]=q
        mj.mj_forward(m,d)
        for c in d.contact:
            noms=[m.mesh(m.geom_dataid[g]).name for g in c.geom if m.geom_type[g]==mj.mjtGeom.mjGEOM_MESH]
            if not any(n.startswith("head_one_3dprint_collider_0") for n in noms):continue
            if not any(n.startswith("body_top_3dprint_collider_") for n in noms):continue
            for key,repere in (("tete",d.site("head")),("corps",d.body("body_down_3dprint"))):
                mesures[key].append((c.pos-repere.xpos)@repere.xmat.reshape(3,3)*1000)
    bilan={}
    for cle,volume in (("tete",usinage),("corps",coupe_jupe)):
        pts=np.unique(np.round(mesures[cle],1),axis=0)
        if not len(pts):raise ValueError("Aucun point de contact enregistré")
        # Sphère témoin R0,12 qui couvre l'arrondi des coordonnées.
        temoin=M.sphere(.12,12)
        bilan[cle+"_contact_retrait_mm"]=min(volume.min_gap(temoin.translate(x),50) for x in pts)
    repere=d.site("head")
    cou=lire_stl(p/"cou-avec-selle-K-incline.stl")
    ajout=cou-lire_stl(ROOT/"impression-mm/communes/cou_avec_selle.stl")
    bilan["ajout_cou_mm3"]=ajout.volume()
    for nom in ("ov4689_camera","flex_circular4","nappe_flex","antenne_nfc","cassette_nfc","lecteur_pn532",
                "coaxial_nfc","liaison_grove_nfc","prise_gy521","mg90s_antenna_left","mg90s_antenna_right"):
        g=m.geom(nom).id
        v,f=geometrie(m,g)
        local=(v@d.geom_xmat[g].reshape(3,3).T+1000*(d.geom_xpos[g]-repere.xpos))@repere.xmat.reshape(3,3)
        bilan["ajout_cou_vers_"+nom]=round(ajout.min_gap(solide(local,f),50),3)
    print(bilan,flush=True)
    sauver(dsortie/"contact-et-electronique.json",bilan)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("tag")
    cli.add_argument("controle")
    args=cli.parse_args()
    verifier_contacts(args.tag,args.controle)
