"""Évaser les trois sorties des guidages sur le plateau fixe du lacet."""
from certifier_boucle import *
from poche_dht import lire_stl
from scipy.spatial.distance import cdist
def segment_libre(points,r):
 return union([tube(a,b,r) for a,b in zip(points,points[1:]) if np.linalg.norm(b-a)>.001]+[M.sphere(r,32).translate(t) for t in points])
def construire(sortie_stl=None):
 obs=geometries();orig=obs['plateau_rotation_modifie'];cuts=[];pars=lire(HERE/'boucle-parametres.json')
 for n,v in pars.items():
  g,rad=nom[n];u=np.linspace(0,1,25)
  p,_,_=courbe(n,v,0,u,np.zeros_like(u),False)
  cuts.append(segment_libre(np.vstack([np.r_[g,22.],p]),rad+.65))
  at_rest=points(n,v,np.array([0.]),38)[0];exporter(CACHE/('gaine-'+n+'.stl'),segment_libre(at_rest,rad))
 # Seulement le bossage supérieur du plateau dans le secteur traversé.
 cuts.append(boite([29,-10,32.0],[40,10,39]))
 plate=orig-union(cuts)
 components=sorted(plate.decompose(),key=lambda s:s.volume(),reverse=True)
 print('Volumes des fragments après fraisage', [round(s.volume(),3) for s in components[:7]])
 if any(s.volume()>20 for s in components[1:]):raise ValueError('Le guide se sépare du plateau')
 plate=components[0]
 exporter(CACHE/'plateau-revise.stl',plate)
 exporter(sortie_stl if sortie_stl is not None else HERE/'pieces/Plateau-guides-lacet.stl',plate.translate([0,0,-plate.bounding_box()[2]]))
 return plate
if __name__=='__main__':construire()
