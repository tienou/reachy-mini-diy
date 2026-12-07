"""Contrôles géométriques sur les STL utilisés par MuJoCo, en millimètres."""
import numpy as np
from verifier import mj, geometrie, solide


def controler(m, poses):
    d=mj.MjData(m)
    d.qpos[:]=poses[0]
    mj.mj_forward(m,d)
    mesh_ids={}
    for i in range(m.ngeom):
        if not m.geom_bodyid[i] or m.geom_group[i]==3:
            continue
        nom=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
        mesh_ids.setdefault(nom,[]).append(i)
    cache={}
    def place(g):
        if g not in cache:
            cache[g]=solide(*geometrie(m,g))
        return cache[g].transform(np.c_[d.geom_xmat[g].reshape(3,3),1000*d.geom_xpos[g]])
    def paire(nom,autre):
        return [(g,h) for g in mesh_ids[nom] for h in mesh_ids[autre]]
    # Les pièces de tête sont sur un même corps rigide. Mesurer une fois.
    fixes=[('nappe_flex',nom) for nom in ('ov4689_camera','mg90s_antenna_left',
            'mg90s_antenna_right','head_back_3dprint','head_front_3dprint','head_mic_3dprint')]
    for nom in ('flex_circular4','flex_xiao','ov4689_camera'):
        fixes.extend((nom,panneau) for panneau in ('head_back_3dprint','head_front_3dprint','head_mic_3dprint'))
    for option in ('coaxial_nfc','lecteur_pn532','antenne_nfc','cassette_nfc','gy521','prise_gy521'):
        if option in mesh_ids:
            fixes.extend((option,n) for n in ('nappe_flex','ov4689_camera','flex_circular4','flex_xiao',
                         'head_back_3dprint','head_front_3dprint','head_mic_3dprint'))
    def mesurer(g,h):
        a,b=place(g),place(h)
        gap=a.min_gap(b,50.)
        return round(gap,3),round(abs((a^b).volume()),3) if gap<.005 else 0.
    stat={}
    for a,b in fixes:
        for g,h in paire(a,b):
            stat[a+'/'+b]=mesurer(g,h)
    obstacles=['henge','henge_connectique','servo2040_cablee','hp_5w_gabarit',
               *(n for n in mesh_ids if n.startswith('pi4_')),
               *(n for n in ('LD2450','prise_radar','DHT22','couvercle_DHT','LTR-303','prise_LTR') if n in mesh_ids)]
    mobiles=['neck_reference_3dprint','antenna_body_3dprint','stewart_link_rod']
    if 'platine_henge_servo' in mesh_ids:
        connectique=['fiches_jr','sortie_fils_jr','fiche_usb_servo','sortie_bornier_servo']
        obstacles+=connectique+['platine_henge_servo']
        groupes=[['henge','henge_connectique'],['servo2040_cablee',*connectique],
                 [n for n in mesh_ids if n.startswith('pi4_')],['hp_5w_gabarit'],['platine_henge_servo']]
        for i,groupe in enumerate(groupes):
            for autre in groupes[i+1:]:
                for a in groupe:
                    for b in autre:
                        for g,h in paire(a,b):
                            stat[a+'/'+b]=mesurer(g,h)
        cartes=[n for groupe in groupes for n in groupe]
        for option in ('LD2450','prise_radar','DHT22','couvercle_DHT','LTR-303','prise_LTR'):
            if option in mesh_ids:
                for carte in [*cartes,'contreplaque_henge_servo']:
                    for g,h in paire(carte,option):
                        stat[carte+'/'+option]=mesurer(g,h)
        structures=['contreplaque_henge_servo','body_top_3dprint','body_down_3dprint','body_foot_3dprint','mg90s_yaw',
                    'body_turning_3dprint','bearing_6012zz',*(n for n in mesh_ids if n.startswith('mg90s_stewart_'))]
    else:
        cartes=['pi4_pcb','pi4_ports','pi4_fiches','servo2040_cablee','henge','hp_5w_gabarit']
        structures=['stewart_tricap_3dprint','stewart_main_plate_3dprint','body_top_3dprint','body_down_3dprint']
    for carte in cartes:
        for piece in structures:
            for g,h in paire(carte,piece):
                stat[carte+'/'+piece]=mesurer(g,h)
    if 'contreplaque_henge_servo' in mesh_ids:
        obstacles.append('contreplaque_henge_servo')
    couples=[(a,b,g,h) for a in mobiles for b in obstacles for g,h in paire(a,b)]
    if 'platine_henge_servo' in mesh_ids:
        for coque in ('head_back_3dprint','head_front_3dprint','head_mic_3dprint'):
            for piece in ('hp_5w_gabarit','henge','henge_connectique'):
                couples.extend((coque,piece,g,h) for g,h in paire(coque,piece))
    dyn={(g,h):[50.,0.] for a,b,g,h in couples}
    # Les obstacles du corps sont fixes dans le repère du torse, même pendant
    # le lacet. Réutiliser leurs solides et leurs boîtes sur tout le cycle.
    torse=d.body('body_down_3dprint')
    def dans_torse(g):
        rotation=torse.xmat.reshape(3,3).T
        if g not in cache:
            cache[g]=solide(*geometrie(m,g))
        return cache[g].transform(np.c_[rotation@d.geom_xmat[g].reshape(3,3),
                                        rotation@(1000*(d.geom_xpos[g]-torse.xpos))])
    fixes_torse={h:dans_torse(h) for _,_,_,h in couples if m.geom_bodyid[h]==torse.id}
    boites_fixes={h:np.array(obj.bounding_box()) for h,obj in fixes_torse.items()}
    a_placer={i for _,_,g,h in couples for i in (g,h)}-fixes_torse.keys()
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        mobiles_torse={g:dans_torse(g) for g in a_placer}
        mondes=fixes_torse|mobiles_torse
        boites=boites_fixes|{g:np.array(obj.bounding_box()) for g,obj in mobiles_torse.items()}
        for a,b,g,h in couples:
            r=dyn[g,h]
            x,y=boites[g],boites[h]
            limite=max(r[0],.005)
            if np.maximum(x[:3]-y[3:],y[:3]-x[3:]).max()>limite:
                continue
            jeu=mondes[g].min_gap(mondes[h],limite)
            r[0]=min(r[0],jeu)
            if jeu<.005:
                r[1]=max(r[1],abs((mondes[g]^mondes[h]).volume()))
    mouv={}
    for a,b,g,h in couples:
        cle=f'{a}({m.body(m.geom_bodyid[g]).name})/{b}'
        mouv[cle]=[round(v,3) for v in dyn[g,h]]
    return {'statiques_jeu_mm_intersection_mm3':stat,'mobiles_jeu_mm_intersection_mm3':mouv}
