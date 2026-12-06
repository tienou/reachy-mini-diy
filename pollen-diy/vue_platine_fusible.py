"""Plan de montage de F1, tiré de la platine et du pied de la scène exportée."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from verifier import ICI, geometrie, mj, monde, solide


def dessiner():
    m = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    i = m.geom("platine-amovible-fusible-F1").id
    v,f = geometrie(m,i)
    plateau = solide(monde(d,i,v),f)
    image = Image.new("RGB",(1110,630),"#f9faf7")
    dessin = ImageDraw.Draw(image)
    police = ICI.parent/"simulation/atelier/polices/NotoSans-Regular.ttf"
    def texte(x,y,s,taille,couleur="#132f38"):
        dessin.text((x,y),s,font=ImageFont.truetype(str(police),taille),fill=couleur,anchor="lt")
    def xy(x,y):return (round(335+13*x),round(331-13*(y-17)))
    texte(38,30,"Platine démontable du fusible principal",35)
    texte(39,94,"Vue de dessus de F1 · pied ouvert · cotes en mm",20)
    # Couper le maillage à plusieurs hauteurs pour révéler les lèvres et les bossages.
    for z,col in ((3.25,"#b2d8d1"),(4.5,"#468c83"),(6.3,"#32756d")):
        mask=Image.new("1",image.size)
        pen=ImageDraw.Draw(mask)
        for boucle in sorted(plateau.slice(z).to_polygons(),key=lambda p:-abs(
                np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))):
            pts=[xy(x,y) for x,y in boucle]
            signe=np.sum(boucle[:,0]*np.roll(boucle[:,1],-1)-boucle[:,1]*np.roll(boucle[:,0],-1))
            pen.polygon(pts,fill=1 if signe>0 else 0)
        image.paste(col,mask=mask)
    # Le trait ocre délimite exclusivement la réserve pour le boîtier.
    dessin.rectangle([xy(-18,24),xy(18,10)],outline="#ac6421",width=3)
    for x in (-14,14):
        px,_=xy(x,17)
        for y in range(xy(x,25)[1],xy(x,9)[1],15):
            dessin.line([(px,y),(px,y+8)],fill="#204c71",width=3)
    for x in (-10,10):
        px,py=xy(x,27)
        dessin.line([(px-7,py),(px+7,py)],fill="white",width=2)
        dessin.line([(px,py-7),(px,py+7)],fill="white",width=2)
    for y,mark,note in ((161,"Deux vis M2 × 5","Sous le pied · entraxe 20 mm"),
                         (256,"Deux colliers de 2,5 mm","Passer sous la platine avant vissage"),
                         (351,"Réserve du porte-fusible","36 × 14 mm au sol · 22 mm en hauteur")):
        texte(620,y,mark,22)
        texte(620,y+36,note,18)
    dessin.line([(45,510),(1065,510)],fill="#c9d2cc",width=2)
    texte(44,537,"En ocre, l’encombrement prévu. Tester le boîtier avec sa lame et ses cosses isolées.",19)
    texte(44,574,"Pour remplacer le support, conserver l’entraxe des vis. Débrancher la source avant dépose.",18)
    image.save(ICI/"platine-phonocar.png")


if __name__=="__main__":
    dessiner()
