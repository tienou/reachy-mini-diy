"""Plan à l'échelle 1 du fil DHT22. Origine des deux vues sur l'axe S3 au neutre."""
import json
import numpy as np
from encoche import ICI, encoche, repere_et_cycle, solide_monde


def plan(points, sortie):
    m,d,tr=repere_et_cycle()
    pivot=d.joint("stewart_3").xanchor.copy()*1000
    _,plaque,vis,_=encoche(m,d,tr)
    s3=solide_monde(m,d,m.geom("mg90s_stewart_3").id)
    vis=vis.transform(tr["descente"][0])
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="190mm" height="103mm" viewBox="0 0 190 103">',
         '<title>Passage du cordon GPIO – DHT22, au neutre</title><rect width="190" height="103" fill="white"/>',
         '<g font-family="sans-serif" fill="#162832"><text x="5" y="7" font-size="4.3">Passage du DHT22 autour du MG90S S3</text>',
         '<text x="5" y="13" font-size="2.8">Deux projections à la même échelle. Croix = centre de l’axe S3. Imprimer à 100 %.</text>']
    pages=[(np.array([[0,1,0],[1,0,0],[0,0,-1]]),[35.,41.],"Dessus · Y vers la droite, X vers le haut"),
           (np.array([[0,1,0],[0,0,1],[1,0,0]]),[128.,42.],"Côté · Y vers la droite, Z vers le haut")]
    for index,(axes,decalage,titre) in enumerate(pages):
        dx,dy=decalage
        x=4+92*index
        svg.append(f'<text x="{x}" y="20" font-size="3">{titre}</text><defs><clipPath id="cadre{index}"><rect x="{x}" y="23" width="88" height="55"/></clipPath></defs><g clip-path="url(#cadre{index})">')
        affine=np.c_[axes,-axes@pivot]
        def coords(v):
            return " ".join(f"{dx+a:.2f},{dy-b:.2f}" for a,b in v)
        for obj,couleur in [(plaque,"#e1e4e6"),(s3,"#a4b9c9"),(vis,"#d4a756")]:
            p=obj.transform(affine).project().to_polygons()
            chemin=" ".join("M "+coords(poly)+" Z" for poly in p)
            svg.append(f'<path d="{chemin}" fill="{couleur}" fill-rule="evenodd"/>')
        pp=(points-pivot)@axes[:2].T
        svg.append(f'<polyline points="{coords(pp)}" fill="none" stroke="#98404c" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
        svg.append(f'<path d="M {dx-2},{dy}h4 M {dx},{dy-2}v4" stroke="#162832" stroke-width=".35"/>')
        for v,nom in [(pp[0],"GPIO"),(pp[-1],"DHT22")]:
            xx,yy=dx+v[0],dy-v[1]
            svg.append(f'<circle cx="{xx:.2f}" cy="{yy:.2f}" r=".8" fill="white"/><text x="{xx:.2f}" y="{yy-2:.2f}" text-anchor="middle" font-size="2.4">{nom}</text>')
        svg.append('</g>')
    svg += ['<text x="5" y="84" font-size="2.9">Gris clair : contre-plaque   ·   bleu : S3   ·   ocre : M2 en début de descente   ·   rouge : cordon Ø 2,4 mm</text>',
            '<text x="5" y="91" font-size="2.8">Suivre la courbe entre les prises. Contrôler le passage à blanc avec le faisceau maintenu dans sa position de montage.</text>',
            '<path d="M 6,96 v3 m0,-1.5 h10 m0,-1.5 v3" stroke="#182932" fill="none" stroke-width=".35"/><text x="19" y="98.5" font-size="2.7">10 mm</text></g></svg>']
    sortie.write_text("\n".join(svg)+"\n","utf8")


if __name__=="__main__":
    dossier=ICI.parents[2]/"impression-mm"/"passage-dht22"
    fil=json.loads((dossier/"fil-dht22.json").read_text("utf8"))
    plan(np.array(fil["points_avec_extremites_mm"]),dossier/"plan-dht22.svg")
