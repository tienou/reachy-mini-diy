"""Distances euclidiennes exactes centre de gaine / triangles près du pivot."""
from boucle import *
from scipy.spatial.distance import cdist
def triangles():
 from poche_dht import lire_stl
 meshes=geometries();items=[]
 for key in ('Pi-support','Servo-support','HP-support','Pi-vis','Servo-vis','HP-vis','HP-clips'):
  meshes[key]=lire_stl(CACHE/(key+'.stl'))
 meshes['couvercle_etage']=lire_stl(CACHE/'paroi.stl')
 meshes['pi-axial']=meshes['pi-axial'].translate([0,0,1.9])
 for n,s in meshes.items():
  if n=='plateau_rotation_modifie' and (CACHE/'plateau-revise.stl').exists():
   s=lire_stl(CACHE/'plateau-revise.stl')
  b=s.bounding_box()
  if b[2]>60 or b[5]<15:continue
  t=s.to_mesh();a=t.vert_properties[t.tri_verts,:3].astype(float)
  a=a[(a[:,:,2].max(1)>=15)&(a[:,:,2].min(1)<=60)]
  if len(a)==0:continue
  # Subdivision sans déplacement des surfaces : la distance au centroïde borne l'élagage.
  pieces=[]
  while len(a):
   edges=np.roll(a,-1,axis=1)-a;lengths=(edges**2).sum(axis=2)
   long=lengths.max(1)>16
   pieces.append(a[~long]);a=a[long];lengths=lengths[long]
   if not len(a):break
   ix=np.arange(len(a));j=lengths.argmax(1);v0=a[ix,j];v1=a[ix,(j+1)%3];v2=a[ix,(j+2)%3];mid=(v0+v1)/2
   a=np.concatenate([np.stack((v0,mid,v2),axis=1),np.stack((mid,v1,v2),axis=1)])
  a=np.concatenate(pieces);items.append((n,a))
 return items
def primitive(p,t):
 a,b,c=t[:,0],t[:,1],t[:,2];v=b-a;w=c-a;q=p-a
 normal=np.cross(v,w);nn=(normal*normal).sum(1)
 inside=np.ones(len(p),bool);edge=np.full(len(p),np.inf)
 for v0,v1 in ((a,b),(b,c),(c,a)):
  u=v1-v0;y=p-v0
  inside &= (np.cross(u,y)*normal).sum(1)>=-1e-10
  proj=np.clip((y*u).sum(1)/np.maximum((u*u).sum(1),1e-14),0,1);edge=np.minimum(edge,((y-proj[:,None]*u)**2).sum(1))
 return np.sqrt(np.where(inside&(nn>1e-14),((q*normal).sum(1)**2)/np.maximum(nn,1e-14),edge))
class Surface:
 def __init__(self,lst):
  self.t=np.concatenate([a for _,a in lst]);cent=self.t.mean(axis=1);self.tree=cKDTree(cent)
  self.r=np.linalg.norm(self.t-cent[:,None],axis=2).max()
  self.names=np.repeat([n for n,_ in lst],[len(a) for _,a in lst])
 def proche(self,p,step=5000):
  best=np.full(len(p),1.e3);ix=np.zeros(len(p),int)
  for start in range(0,len(p),step):
   sub=p[start:start+step];ids=self.tree.query(sub)[1]
   ds=primitive(sub,self.t[ids]);box=np.minimum(ds,9)+self.r+.0001
   qr=self.tree.query_ball_point(sub,box)
   ks=np.array([len(row) for row in qr]);indices=np.repeat(np.arange(len(sub)),ks)
   if not len(indices):continue
   cols=np.concatenate(qr).astype(int);vals=primitive(sub[indices],self.t[cols])
   vals0=ds.copy();np.minimum.at(vals0,indices,vals)
   pick=vals<=vals0[indices]+1e-9;ids[indices[pick]]=cols[pick]
   best[start:start+len(sub)]=vals0;ix[start:start+len(sub)]=ids
  return best,self.names[ix]
def surfaces():
 gr=triangles()
 # Les guides et le flanc fixe du servo n'ont pas d'exigence de 3 mm.
 fix={'plateau_rotation_modifie','mg90s_yaw','bearing_6012zz','pied_etude'}
 # Tous les maillages supplémentaires proches du pied appartiennent au corps ou au pied selon le parent.
 noms_pied={name(i) for i in range(1,m.ngeom) if m.geom_bodyid[i]==m.body('body_foot_3dprint').id}
 return Surface([(n,a) for n,a in gr if n not in noms_pied or n=='bearing_6012zz']),Surface([(n,a) for n,a in gr if n in noms_pied])
def check(params,angles,div=27):
 rot,fix=surfaces();res={};lines={}
 for lab,v in params.items():
  p=points(lab,v,angles,div);r=nom[lab][1];lines[lab]=p
  res[lab]={}
  for label,s,u in [('mobiles',rot,rotation(p,-angles)),('fixes',fix,p)]:
   # Dédupliquer les arcs fixes et arrondir uniquement les clés de recherche.
   xyz=u.reshape(-1,3)
   _,sel,inv=np.unique(xyz.round(5),axis=0,return_index=True,return_inverse=True)
   dist,names=s.proche(xyz[sel]);ds=(dist[inv]-r).reshape(u.shape[:2]);nm=names[inv].reshape(ds.shape)
   for typ,mask in [('total',np.ones(ds.shape,bool)),('apres_guide',np.broadcast_to(np.arange(ds.shape[1])>=div,ds.shape))]:
    ind=np.unravel_index(np.argmin(np.where(mask,ds,np.inf)),ds.shape)
    res[lab][label+'_'+typ]=[float(ds[ind]),nm[ind],float(np.rad2deg(angles[ind[0]])),int(ind[1]),p[ind].round(2).tolist()]
  print(lab,res[lab],flush=True)
 for i,(l,p) in enumerate(lines.items()):
  for n,q in list(lines.items())[i+1:]:
   v=min(cdist(a,b).min() for a,b in zip(p,q))-nom[l][1]-nom[n][1];res[l+'-'+n]=float(v)
 return res
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('fichier');p.add_argument('--pas',type=float,default=5);p.add_argument('--div',type=int,default=26);args=p.parse_args()
 data=lire(CACHE/args.fichier);data=data.get('cables',data)
 result=check(data,np.radians(np.arange(-90,90.0001,args.pas)),args.div);sauver(CACHE/('exact-'+args.fichier),result)
