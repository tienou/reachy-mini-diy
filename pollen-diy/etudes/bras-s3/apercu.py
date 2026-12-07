"""Vue de la branche n° 3 isolée, à la même échelle dans les deux poses."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from adapter import SORTIE, BASE, ICI
import mujoco as mj

m=mj.MjModel.from_xml_path(str(SORTIE/"scene.xml"))
d=mj.MjData(m)
bras=m.body("dc15_a01_horn_dummy_3").id
tige=m.body("stewart_link_rod_3").id
visibles=[g for g in range(m.ngeom) if m.geom_bodyid[g] in (bras,tige) or m.geom(g).name=="mg90s_stewart_3"]
m.geom_group[:]=5
m.geom_group[visibles]=0
opts=mj.MjvOption()
opts.geomgroup[:]=0
opts.geomgroup[0]=1
poses=np.load(BASE/"cycle.npz")
page=Image.new("RGB",(1100,470),"#172b39")
draw=ImageDraw.Draw(page)
try:
    titre=ImageFont.truetype("arial.ttf",22)
except OSError:
    titre=ImageFont.load_default(size=22)
with mj.Renderer(m,height=400,width=550) as rendu:
    for j,(phase,legende) in enumerate([("descente","Dodo"),("levee","Réveil")]):
        d.qpos[:]=poses[phase][-1]
        mj.mj_forward(m,d)
        cam=mj.MjvCamera()
        cam.lookat[:]=(d.xpos[bras]+d.site("closing_3_1").xpos)/2
        # Point d'observation constant dans le repère du corps du robot.
        face=d.xmat[bras].reshape(3,3)[:,2]
        cam.azimuth=np.degrees(np.arctan2(-face[1],-face[0]))+15
        cam.elevation=-12
        cam.distance=.170
        rendu.update_scene(d,camera=cam,scene_option=opts)
        page.paste(Image.fromarray(rendu.render()),(j*550,45))
        draw.text((j*550+14,11),legende,fill="white",font=titre)
draw.text((14,447),"S3   |   Adaptateur de 40 mm en bleu   •   Fixation inférieure M3 × 18 et écrou frein",fill="white")
page.save(ICI/"dodo-reveil-S3.png")
