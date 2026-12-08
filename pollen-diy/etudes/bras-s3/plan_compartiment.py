"""Vue de dessus à l'échelle et coupe cotée de l'étude."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import ConvexHull
import compartiment_bas as bas


def dessiner(sortie):
    etude=json.loads((bas.OUT/"implantation.json").read_bytes())
    h=etude["h"]
    c=bas.charger(bas.SOURCE)
    eq,routes=bas.implantation(c,h,etude["pose"])
    im=Image.new("RGB",(1220,680),"#f9f8f4")
    d=ImageDraw.Draw(im)
    def police(t,b=False):
        return ImageFont.truetype("C:/Windows/Fonts/"+("segoeuib.ttf" if b else "segoeui.ttf"),t)
    def texte(x,y,s,t=20,b=False):
        d.text((x,y),s,font=police(t,b),fill="#213438")
    texte(38,25,"Reachy en dodo · implantation du compartiment bas",34,True)
    texte(42,84,"Vue de dessus",22,True)
    def xy(x,y): return (306+2.88*x,362-2.88*y)
    def contour(o):
        v=o.to_mesh().vert_properties[:,:2]
        return [xy(*v[i]) for i in ConvexHull(v).vertices]
    mur=bas.fixe(c,bas.COQUE).slice(bas.Z).to_polygons()
    bord=max(mur,key=lambda p:np.ptp(p[:,0]))
    d.polygon([xy(*v) for v in bord],fill="#e7e5df",outline="#878e8c",width=3)
    for noms,fac,coul in [(bas.PI,"#7da99b","#416a60"),(bas.HENGE,"#eab57a","#925f34")]:
        for n in sorted(noms,key=lambda s:0 if s.endswith("pcb") or s=="henge" else 1):
            d.polygon(contour(eq[n]),fill=fac,outline=coul,width=2)
    for n,(_,p) in routes.items():
        d.line([xy(x,y) for x,y,_ in p],fill="#963f35" if "Henge" in n else "#3c6b8c",width=4)
    for nom,lib in (("pi4_pcb","Pi 4"),("henge","Henge")):
        b=np.array(eq[nom].bounding_box()).reshape(2,3).mean(0)
        d.text(xy(*b[:2]),lib,font=police(20,True),anchor="mm",fill="#182e33")
    texte(57,600,"Fils de puissance",16);d.line((42,635,95,635),fill="#963f35",width=4)
    texte(254,600,"USB et GPIO",16);d.line((254,635,307,635),fill="#3c6b8c",width=4)
    texte(589,84,"Coupe verticale · cotes en mm",22,True)
    x=628; y=494;zoom=3.8
    def sy(z):return round(y-(z-bas.FOND)*zoom)
    for z,col in ((bas.FOND,"#708582"),(bas.Z+h-bas.PAROI,"#708582")):
        d.rectangle((x,sy(z+bas.PAROI),1008,sy(z)),fill=col)
    for noms,x1,x2,color,nom in [(bas.PI,640,788,"#7da99b","Pi 4 équipé"),(bas.HENGE,827,986,"#eab57a","Henge")]:
        lo=min(eq[n].bounding_box()[2] for n in noms)
        hi=max(eq[n].bounding_box()[5] for n in noms)
        d.rectangle((x1,sy(hi),x2,sy(lo)),fill=color)
        d.text(((x1+x2)/2,(sy(hi)+sy(lo))/2),nom,font=police(18,True),anchor="mm",fill="#213438")
    z1,z2=sy(bas.FOND),sy(bas.Z+h)
    d.line((1030,z1,1030,z2),fill="#213438",width=2)
    for z in (z1,z2):d.line((1022,z,1038,z),fill="#213438",width=2)
    texte(1040,(z1+z2)//2-16,f"{bas.Z+h-bas.FOND:.1f}".replace(".",","),22,True)
    texte(612,158,"Le mécanisme et la Servo 2040 centrale",21)
    texte(612,188,f"remontent ensemble de {h:g} mm.",21)
    texte(612,246,"Couvercle ajouré · 2 mm",17)
    texte(612,510,"Plancher · 2 mm",17)
    texte(612,555,"Le pied et le roulement gardent leur hauteur.",19)
    texte(612,611,"Le dessin montre les sorties dans le compartiment.",15)
    sortie.parent.mkdir(parents=True,exist_ok=True)
    im.save(sortie)


if __name__=="__main__":
    dessiner(Path(__file__).parent/"lot-six"/"compartiment-bas"/"implantation.png")
