"""Volumes occupés dans le corps, mécanisme balayé sur les poses de dodo et de réveil."""
from base_etude import *
from PIL import Image,ImageDraw
from scipy import ndimage
import itertools
ORIGIN=np.array([-81,-81,14])
SIZE=(163,163,138)
CACHE=STAGE/'fixations-et-boucle'
CACHE.mkdir(exist_ok=True)
def stamp(o,mask):
 lo,hi=np.array(o.bounding_box()).reshape(2,3)
 for k in range(max(0,int(np.ceil(lo[2]-ORIGIN[2]))),min(SIZE[2],int(np.floor(hi[2]-ORIGIN[2]))+1)):
  polys=o.slice(ORIGIN[2]+k+.001).to_polygons()
  if not polys:continue
  img=Image.new('1',SIZE[:2]);draw=ImageDraw.Draw(img)
  def area(p):return (p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]).sum()
  for p in sorted(polys,key=lambda v:-abs(area(v))):
   draw.polygon([tuple(t) for t in (p-ORIGIN[:2]).round().astype(int)],fill=int(area(p)>0))
  mask[:,:,k]|=np.asarray(img).T
def build():
 groups={}
 b=m.body('body_down_3dprint').id;setpose(poses['repos'][0])
 def rel(i):
  R=d.xmat[b].reshape(3,3).T
  return R@d.geom_xmat[i].reshape(3,3),R@(d.geom_xpos[i]-d.xpos[b])*1000
 torso=d.xmat[b].reshape(3,3).copy();pos=d.xpos[b].copy()*1000
 for i in range(1,m.ngeom):
  if m.geom_group[i]==3 or m.geom_type[i]!=mj.mjtGeom.mjGEOM_MESH:continue
  setpose(poses['repos'][0]);s=geo(i);n=name(i)
  rr,tt=rel(i);isfoot=m.geom_bodyid[i]==m.body('body_foot_3dprint').id
  if n in ('pi-axial','servo2040_cablee','makermind','couvercle_etage','fil_option_dht22','plateau_rotation_modifie','mg90s_yaw','DHT22','LD2450','support_rotation_essai','palonnier_rotation'):grp=n
  elif isfoot:grp='pied'
  elif m.geom_bodyid[i]==b:grp='corps'
  else:grp='mouvement'
  ar=groups.setdefault(grp,np.zeros(SIZE,bool))
  if s.bounding_box()[2]>155:
   setpose(poses['descente'][0]);o=geo(i)
   if o.bounding_box()[2]>175:continue
  mask=np.zeros(SIZE,bool);stamp(s,mask);ar|=mask
  if grp!='mouvement':continue
  v,f=geometrie(m,i);local=solide(v,f);bound=np.array(local.bounding_box()).reshape(2,3)
  corners=np.array(list(itertools.product(*zip(*bound))))
  last=None
  for ph in ('descente','reveil'):
   for q in list(poses[ph][::12])+[poses[ph][-1]]:
    setpose(q);r,t=rel(i);r=torso@r;t=torso@t+pos
    co=corners@r.T+t
    if co[:,2].min()>149:continue
    if last is None or np.linalg.norm(co-last,axis=1).max()>.65:
     trans=np.c_[r,t];stamp(local.transform(trans),ar);last=co
 np.savez_compressed(CACHE/'grilles.npz',**groups)
if __name__=='__main__':build()
