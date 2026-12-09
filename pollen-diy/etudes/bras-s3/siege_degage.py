"""Siège de rotule du bras commun et contrôle des surfaces de l'articulation S3."""
import json
import numpy as np

from bras_communs import bas, charger
from adapter import cyl


def siege(forme, hauteur, deplacement_bille):
    dz = deplacement_bille - hauteur
    def tranche(x1, x2):
        return forme ^ bas.boite([x1,-12,-12], [x2,12,12])
    racine=tranche(-12,20)
    bout=tranche(28,48)
    # La bague porte sur une face plane ; la lèvre autour de l'ancien siège disparaît.
    bout-=bas.boite([34,-8,.4],[48,8,7])
    liaison=bas.M.batch_hull([tranche(19.8,20),tranche(28,28.2).translate((0,0,dz))])
    return racine + liaison + bout.translate((0,0,dz))


def bague(hauteur, deplacement_bille):
    haut=.4+deplacement_bille
    return cyl(40,0,2.5,haut-hauteur,haut)-cyl(40,0,1.6,haut-hauteur-1,haut+1)


def mesurer_articulation(dest):
    from jeux_bras_communs import certifier
    c=charger(dest)
    m=c.m
    tige=next(g for g in c.geoms if c.names[g]=='stewart_link_rod_3/stewart_link_rod')
    resultat={}
    for nom in ('adaptateur','bague','vis_m3x14_5','ecrou_m3'):
        g=m.geom('S3_'+nom).id
        forme=c.shapes[g]
        obstacle=c.shapes[tige]
        resultat[nom]={}
        for ph,(rs,ts) in c.phases.items():
            inv=rs[:,tige].transpose(0,2,1)
            r,t=inv@rs[:,g],(inv@(ts[:,g]-ts[:,tige])[:,:,None])[:,:,0]
            # Une mesure témoin et une borne sur l'ensemble des poses de la phase.
            indices=np.unique(np.linspace(0,len(r)-1,13,dtype=int))
            temoin=min(forme.transform(np.c_[r[i],t[i]]).min_gap(obstacle,10) for i in indices)
            seuil=np.floor(temoin*20)/20
            while seuil>0 and certifier(forme,obstacle,r,t,seuil) is not None:
                seuil=round(seuil-.05,2)
            resultat[nom][ph]=dict(borne_mm=float(seuil),temoin_mm=round(temoin,4))
        print(nom,resultat[nom],flush=True)
    (dest/'articulation-S3.json').write_text(json.dumps(resultat,indent=2),'utf8')


def verifier_autres_jeux(dest):
    from controle import balayage
    from jeux_bras_communs import certifier
    c=charger(dest)
    m=c.m
    tiges=[next(g for g in c.geoms if c.names[g]=='stewart_link_rod'+
                ('' if n==1 else f'_{n}')+'/stewart_link_rod') for n in range(1,7)]
    bilan={}
    for ph,(rs,ts) in c.phases.items():
        valeurs={}
        def relation(g,h):
            inv=rs[:,h].transpose(0,2,1)
            return inv@rs[:,g],(inv@(ts[:,g]-ts[:,h])[:,:,None])[:,:,0]
        for n,tige in enumerate(tiges,1):
            if n==3:
                continue
            for nom in ('adaptateur','vis_m3x14_5','ecrou_m3'):
                g=m.geom(f'S{n}_{nom}').id
                r,t=relation(g,tige)
                erreur=certifier(c.shapes[g],c.shapes[tige],r,t,1.)
                valeurs[f'S{n}_{nom}_avec_tige']=erreur if erreur else 1.
        for i in (0,2,4):
            g,h=tiges[i:i+2]
            r,t=relation(g,h)
            seuil=1.95
            while seuil>0 and certifier(c.shapes[g],c.shapes[h],r,t,seuil):
                seuil=round(seuil-.05,2)
            valeurs[f'tiges_S{i+1}_S{i+2}']=seuil
        g,h=(m.geom(f'S{n}_vis_m3x14_5').id for n in (3,2))
        r,t=relation(g,h)
        valeurs['vis_S3_S2']=balayage(c.shapes[g],c.shapes[h],r,t,np.array(c.shapes[h].bounding_box()),5.)
        bilan[ph]=valeurs
        print(ph,valeurs,flush=True)
    (dest/'jeux-complementaires.json').write_text(json.dumps(bilan,indent=2),'utf8')


if __name__=='__main__':
    import argparse
    from bras_communs import SOURCE, assembler
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['cycle','articulation','autres'])
    action=cli.parse_args().action
    dest=SOURCE.parent/'siege-S3-retenu'
    if action=='cycle':
        assembler(dest,range(1,7),hauteur_bague=2.5,avance=2.2,longueur_vis=18,bague_s3_seule=True)
    elif action=='articulation':
        mesurer_articulation(dest)
    else:
        verifier_autres_jeux(dest)
