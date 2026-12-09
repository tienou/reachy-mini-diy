"""Comparer la matière des deux bras avec les mêmes axes et les mêmes trajectoires."""
from base_etude import *
from poche_dht import lire_stl
from controle import balayage
folder=ROOT/'impression-mm/biellettes-pollen/compartiment-28mm'
shapes={n:lire_stl(folder/f) for n,f in [('commun','bras-commun-S1-S6-40mm.stl'),('droit','variante-S1-droit/adaptateur-S1-droit-40mm.stl')]}
res={}
for k in range(1,7):
 b=m.geom_bodyid[m.geom(f'S{k}_adaptateur').id]
 rod=m.body('stewart_link_rod'+('_'+str(k) if k>1 else '')).id
 i=next(i for i in range(m.ngeom) if m.geom_bodyid[i]==rod and name(i).endswith('/stewart_link_rod'))
 local=solide(*geometrie(m,i));R0=d.xmat[b].reshape(3,3).copy()
 for ph,seq in poses.items():
  rr=[];tt=[]
  for q in seq:
   setpose(q);r=d.geom_xmat[i].reshape(3,3).T
   rr.append(r@d.xmat[b].reshape(3,3));tt.append(r@((d.xpos[b]-d.geom_xpos[i])*1000))
  for n,s in shapes.items():
   val=balayage(s,local,np.array(rr),np.array(tt),np.array(local.bounding_box()),5.)
   if val:res.setdefault(n,{}).setdefault(f'S{k}',{})[ph]=val['min_borne_mm']
sauver(HERE/'comparaison-bras.json',res)
print({n:{k:min(row.values()) for k,row in branches.items()} for n,branches in res.items()})
