"""Supports intégrés à la jupe amovible. Coordonnées d'assemblage en mm."""
from champ import *
from scipy.spatial import cKDTree
import heapq,itertools
donnees=np.load(CACHE/'grilles.npz')
obs=geometries()
PI_DZ=1.9
obs['pi-axial']=obs['pi-axial'].translate([0,0,PI_DZ])
lid=obs['couvercle_etage']
garder=HERE/'pieces';garder.mkdir(exist_ok=True)
def points_trous(n,z,diam):
 centres=[]
 for v in obs[n].slice(z).to_polygons():
  if len(v)>=20 and np.max(np.abs(np.ptp(v,axis=0)-diam))<.09:
   centres.append((v.max(0)+v.min(0))/2)
 return np.array(centres)
def dist(mask):return ndimage.distance_transform_edt(~mask)
def plan(field,aa,targets):
 # Grille de 2 mm. Le terme de coût favorise les travées courtes, loin des bielles.
 a=tuple(np.rint((aa-ORIGIN)/2).astype(int))
 goal=cKDTree(targets);dgoal=ndimage.distance_transform_edt(~target_mask[::2,::2,::2])*2
 moves=[(np.array(v),2*np.linalg.norm(v)) for v in itertools.product((-1,0,1),repeat=3) if any(v)]
 heap=[(0.,0.,a)];prix={a:0.};parent={}
 shape=np.array(field.shape);best=None
 while heap:
  _,c,t=heapq.heappop(heap)
  if c>prix[t]:continue
  p=np.array(t)*2;coord=p+ORIGIN
  if dgoal[t]<.1:best=t;break
  for delta,dl in moves:
   s=p+2*delta;j=tuple(s//2)
   if (s<0).any() or (s>=shape).any() or s[2]+ORIGIN[2]<59 or s[2]+ORIGIN[2]>113:continue
   if np.dot((s+ORIGIN)[:2],(s+ORIGIN)[:2])>72**2:continue
   v=field[tuple(s)]
   if v<6.4:continue
   nc=c+dl*(1+.9/max(.15,v-5))
   if nc>=prix.get(j,1e15):continue
   prix[j]=nc;parent[j]=t;heapq.heappush(heap,(nc+dgoal[j],nc,j))
 if best is None:return
 seq=[best]
 while seq[-1]!=a:seq.append(parent[seq[-1]])
 path=np.vstack([aa,np.array(seq[::-1])*2+ORIGIN]);short=[path[0]];i=0
 while i<len(path)-1:
  last=i+1
  for j in range(i+2,len(path)):
   pp=np.linspace(path[i],path[j],int(np.linalg.norm(path[j]-path[i]))+3)
   if ndimage.map_coordinates(field,(pp-ORIGIN).T,order=1).min()<6.7:break
   last=j
  short.append(path[last]);i=last
 return np.array(short)
def ligament(path,r=2.85):
 return union([tube(a,b,r) for a,b in zip(path,path[1:]) if np.linalg.norm(b-a)>.1]+[M.sphere(r,32).translate(t) for t in path])
def fixations():
 global target_mask
 grille=donnees['couvercle_etage']
 i,j,k=np.ogrid[:SIZE[0],:SIZE[1],:SIZE[2]]
 target_mask=grille & ((i+ORIGIN[0])**2+(j+ORIGIN[1])**2<70**2)&(k+ORIGIN[2]>=69)&(k+ORIGIN[2]<=90)
 goals=np.argwhere(target_mask)+ORIGIN
 pins={};parts={};hardware={};cuts=[];degagements=[]; hpcentre=None
 groups=[('Pi','pi-axial',57.5+PI_DZ,2.75,58.56+PI_DZ,65.,1),('Servo','servo2040_cablee',75.3,2.06,79.28,70.,-1),('HP','makermind',112.1,2.2,110.54,104.,-1)]
 for groupe,n,z,diam,face,rail,sg in groups:
  centres=points_trous(n,z,diam);assert len(centres)==(3 if groupe=='HP' else 4)
  if groupe=='HP':
   mid=np.array([-8.88156,1.07343])
   def spoke(angle,r=28.7):return mid+r*np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))])
   centres=[spoke(a) for a in (110,225,310)];claws=[]
  field=dist(np.logical_or.reduce([donnees[key] for key in donnees.files if key not in ('couvercle_etage',)]))
  # Les contacts de vis et de portée ne sont autorisés qu'au bout du plot.
  parts[groupe]=[];hardware[groupe]=[];pins[groupe]=[]
  for num,(x,y) in enumerate(centres):
   rail={'Pi':65.,'Servo':70.,'HP':104.}[groupe]
   start=np.array([x,y,rail])
   path=plan(field,start,goals)
   if path is None and groupe=='HP':
    other=dist(np.logical_or.reduce([donnees[key] for key in donnees.files if key not in ('couvercle_etage','makermind')]))
    candidates=[]
    for height in (105.,107.,109.):
     for ang in np.radians(np.arange(0,360,12)):
      for length in (4.,7.,10.):
       start1=np.array([x,y,height]);end=start1+np.r_[length*np.cos(ang),length*np.sin(ang),0.]
       # La semelle sort vers l'extérieur du cylindre acoustique.
       if np.linalg.norm(end[:2]-[-8.88,1.07])<=29.:continue
       line=np.linspace(start1,end,12);score=ndimage.map_coordinates(other,(line-ORIGIN).T,order=1).min()
       if score>5.5:candidates.append((score,height,end,start1))
    for _,height,end,start1 in sorted(candidates,key=lambda v:-v[0])[:60]:
     pp=plan(field,end,goals)
     if pp is not None:
      rail=height;path=np.vstack([start1,pp]);break
   if path is None:raise ValueError((n,num,'liaison impossible'))
   tip=face
   # Aux trois oreilles du HP, la semelle porte sur la face inférieure de l'oreille.
   boss=cyl(x,y,2.75,min(rail,tip),max(rail,tip))
   if groupe=='HP':
    # Trois mâchoires serrent la périphérie métallique sans toucher le cône.
    angle0=(110,225,310)[num];angle1=(110,245,342)[num]
    levels=np.linspace(0,1,13)
    upright=np.array([np.r_[spoke(angle0+(angle1-angle0)*u),110+20*u] for u in levels])
    top=spoke(angle1);pad=spoke(angle1,24.7)
    seat,topface=132.95,134.36
    upright_solid=ligament(upright,2.55)
    shelf=M.batch_hull([cyl(*top,2.65,seat-1.6,seat),cyl(*pad,.6,seat-1.6,seat)])
    boss+=upright_solid+cyl(*top,2.65,128,seat)+shelf
    cuts.append(cyl(*top,.82,127,topface+3))
    claw=M.batch_hull([cyl(*top,2.55,topface,topface+1.6),cyl(*pad,.6,topface,topface+1.6)])-cyl(*top,1.15,topface-.2,topface+1.8)
    claws.append(claw)
    hardware[groupe].append(cyl(*top,1,topface-3.4,topface+1.6)+cyl(*top,1.9,topface+1.6,topface+3))

   ligament0=ligament(path)
   parts[groupe].append(ligament0+boss)
   pilot=1.0 if groupe=='HP' else .82
   if groupe!='HP':cuts.append(cyl(x,y,pilot,min(rail,tip)-.6,max(rail,tip)+.6))
   if groupe=='Pi':z0,z1=tip-1.6,tip+3.4
   elif groupe=='Servo':z0,z1=tip-5.0,tip+1.6
   else:z0,z1=tip-3.5,tip+2.55
   hx=z0 if groupe=='Pi' else z1
   screw=cyl(x,y,1,z0,z1)+cyl(x,y,1.9,hx-1.4 if groupe=='Pi' else hx,hx if groupe=='Pi' else hx+1.4)
   if groupe!='HP':hardware[groupe].append(screw)
   if groupe=='Servo':degagements.append(screw.minkowski_sum(M.sphere(3.35,32)))

   pins[groupe].append(dict(trou=[x,y],portee=face,chemin=path.tolist(),jonction_mm3=(ligament0^lid).volume()))
   print(groupe,num,len(path),'intersection',pins[groupe][-1]['jonction_mm3'],flush=True)
   if pins[groupe][-1]['jonction_mm3']<3:raise ValueError('ancrage insuffisant')
 exporter(CACHE/'HP-clips.stl',union(claws))
 one=claws[0];b=one.bounding_box();exporter(garder/'Bride-HP-imprimer-3.stl',one.translate([-b[0],-b[1],-b[2]]))
 for n in parts:
  parts[n]=union(parts[n])-union(cuts)
  if n=='Pi':parts[n]-=obs['pi-axial']
  exporter(CACHE/(n+'-support.stl'),parts[n])
  exporter(CACHE/(n+'-vis.stl'),union(hardware[n]))
 paroi=lid-union(degagements);exporter(CACHE/'paroi.stl',paroi)
 sleeve=paroi+union(parts.values());sleeve-=union(cuts)
 assert len([p for p in sleeve.decompose() if p.volume()>.02])==1
 from languettes import jupe_imprimable
 from poche_dht import lire_stl
 exporter(CACHE/'jupe.stl',sleeve)
 exporter(garder/'Jupe-supports-Pi-Servo-HP.stl',jupe_imprimable(lire_stl(CACHE/'jupe.stl')))
 sauver(HERE/'ancrages.json',pins)
if __name__=='__main__':fixations()
