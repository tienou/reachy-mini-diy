"""Borne spatiale sur la boucle idéale, paramètre longitudinal et lacet continus."""
from distance_reelle import *
import os
def courbe(n,v,section,u,t,repere):
 guide=np.array(nom[n][0]);ri,l,z1,z2,a,f,e,s=v;sg=1 if s>=0 else -1
 ro=ri+l;w=ro/(ro+ri);a0=np.arctan2(guide[1],guide[0])+np.radians(a);a1=a0+sg*np.radians(f)
 base=a0+sg*np.radians(max(w*90,f+(1-w)*90)+e)
 b=base+w*t
 if section==0:
  p,_,du,dr=entree(n,v,u)
  if not repere:dr=0
 else:
  if section in (1,3):
   if section==1:
    a0+=sg*np.radians(FORMES[n][0])
    ang=a0+(b-a0)*u;r=ri;z=np.full(len(u),z1)
    du=ri*(abs(base-a0)+w*np.pi/2);dr=ri*(1 if repere else w)
   else:
    ang=b+(a1+t-b)*u;r=ro;z=np.full(len(u),z2)
    du=ro*(abs(base-a1)+(1-w)*np.pi/2);dr=ro*((1-w) if repere else 1)
   xy=r*roue(ang)
  else:
   xy=((ro+ri)/2-l/2*np.cos(u*np.pi))[:,None]*roue(b)+sg*(l/2*np.sin(np.pi*u))[:,None]*roue(b+np.pi/2)
   z=z1+(z2-z1)*(3*u*u-2*u**3);du=np.hypot(l*np.pi/2,1.5*(z2-z1));dr=ro*((1-w) if repere else w)
  p=np.column_stack([xy,z])
 if repere:p=rotation(p[:,None,:],-t)[:,0,:]
 return p,du,dr
def cert(n,v,srf,moving,floor):
 r=nom[n][1];best=[1e3,None,None,None];lowest=1e3
 for sec in range(4):
  U,T=np.meshgrid((np.arange(12)+.5)/12,-np.pi/2+(np.arange(18)+.5)*np.pi/18)
  u=U.ravel();t=T.ravel();hu=.5/12;ht=np.pi/36
  for level in range(12):
   p,du,dr=courbe(n,v,sec,u,t,moving);D=du*hu+dr*ht
   # Un centroïde plus éloigné que le rayon de son triangle donne une borne sûre.
   dd=srf.tree.query(p)[0]-srf.r-r
   keep=dd-D<floor;u,t,p=u[keep],t[keep],p[keep]
   if not len(u):break
   ds,labels=srf.proche(p);ds-=r;ix=np.argmin(ds)
   if ds[ix]<best[0]:best=[float(ds[ix]),str(labels[ix]),float(np.degrees(t[ix])),sec]
   if best[0]<floor:return {'ok':False,'temoin':best}
   near=ds-D<floor
   if not np.any(near):break
   if level==11:return {'ok':False,'incertitude':D,'temoin':best}
   u=u[near];t=t[near]
   if du*hu>dr*ht:hu/=2;t=np.tile(t,2);u=np.r_[u-hu,u+hu]
   else:ht/=2;u=np.tile(u,2);t=np.r_[t-ht,t+ht]
 return {'ok':True,'borne_mm':floor,'temoin':best}
if __name__=='__main__':
 p=lire(HERE/'boucle-parametres.json');rot,fix=surfaces();res={}
 for n in p:
  res[n]={'pieces_mobiles':cert(n,p[n],rot,True,3.015),'pieces_fixes':cert(n,p[n],fix,False,.055)};sauver(HERE/'jeux-boucle.json',res);print(n,res[n],flush=True)
