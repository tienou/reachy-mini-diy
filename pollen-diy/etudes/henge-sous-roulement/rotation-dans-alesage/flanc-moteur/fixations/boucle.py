"""Boucles en U roulant de longueur constante entre le plateau et une reprise tournante."""
from champ import *
from scipy.spatial import cKDTree
FORMES=lire(HERE/'formes-entree.json')
nom={'F2':([-9.85,-5.35],2.8),'Pi':([-9.45,5.35],2.4),'JR':([8.65,0],1.4)}
def rotation(p,t):
 x,y,z=p.transpose(2,0,1);a=np.cos(t)[:,None];b=np.sin(t)[:,None]
 return np.stack((a*x-b*y,b*x+a*y,z),axis=-1)
def roue(angle):
 return np.stack([np.cos(angle),np.sin(angle)],axis=-1)
def controles_entree(label,v):
 q=np.array(nom[label][0]);ri,l,z1,z2,a,f,e,ss=v
 sg=np.sign(ss);shift,H,reach,dx,dy,z,tx,ty,tz=FORMES[label]
 ang=np.arctan2(q[1],q[0])+np.radians(a+sg*shift)
 A=np.r_[q,23.8];B=np.r_[ri*roue(ang),z1]
 D0=np.array([0,0,H]);D2=np.r_[sg*roue(ang+np.pi/2),0]*reach
 mid=np.r_[.5*(A[:2]+B[:2])+[dx,dy],z];Dm=np.array([tx,ty,tz])
 hull=np.array([[A,A+D0/3,mid-Dm/3,mid],[mid,mid+Dm/3,B-D2/3,B]])
 return hull,ang

def entree(label,v,u):
 hull,ang=controles_entree(label,v)
 interval=(u>.5).astype(int);x=(2*u-interval)[:,None]
 a,b,c,d=hull[interval].transpose(1,0,2)
 p=(1-x)**3*a+3*x*(1-x)**2*b+3*x*x*(1-x)*c+x**3*d
 return p,ang,6*np.linalg.norm(np.diff(hull,axis=1),axis=2).max(),np.linalg.norm(hull[:,:,:2],axis=2).max()

def points(label,v,angle,n=18):
 guide,rayon=nom[label];guide=np.array(guide)
 ri,largeur,z1,z2,depart,fin,exc,sens=v;sg=1 if sens>=0 else -1
 ro=ri+largeur; a0=np.arctan2(guide[1],guide[0])+np.radians(depart);a1=a0+sg*np.radians(fin)
 w=ro/(ro+ri);beta=a0+sg*np.radians(max(w*90,fin+(1-w)*90)+exc)+w*angle
 t=np.linspace(0,1,n)[None,:];b=beta[:,None];yaw=angle[:,None]
 def points3(xy,z):return np.concatenate([xy,np.broadcast_to(z,xy.shape[:-1])[...,None]],axis=-1)
 intro,a0,_,_=entree(label,v,t[0]);
 c1=points3(ri*roue(a0+(b-a0)*t),z1)
 xy=((ri+ro)/2-largeur/2*np.cos(t*np.pi))[...,None]*roue(b)+sg*(largeur/2*np.sin(t*np.pi))[...,None]*roue(b+np.pi/2)
 arc=points3(xy,z1+(z2-z1)*(3*t*t-2*t**3))
 c2=points3(ro*roue(b+(a1+yaw-b)*t),z2)
 return np.concatenate([np.broadcast_to(intro,(len(angle),n,3)),c1[:,1:],arc[:,1:],c2[:,1:]],axis=1)
