from base_etude import *
from champ import CACHE
from poche_dht import lire_stl
from controle import balayage
from verifier import verifier
import xml.etree.ElementTree as ET
import shutil,os
def creer_scene():
 tree=ET.parse(STAGE/'robot.xml')
 for el in tree.findall('./asset/*[@file]'):
  el.set('file',os.path.relpath((STAGE/el.get('file')).resolve(),CACHE).replace('\\','/'))
 torso=tree.find(".//body[@name='body_down_3dprint']");R=d.body('body_down_3dprint').xmat.reshape(3,3).T;off=-R@d.body('body_down_3dprint').xpos*1000
 pi=torso.find("geom[@name='pi-axial']")
 pt=np.fromstring(pi.get('pos','0 0 0'),sep=' ');pt[2]+=.0019;pi.set('pos',' '.join(map(str,pt)))
 points=lire_stl(CACHE/'paroi.stl').transform(np.c_[R,off]);exporter(CACHE/'paroi-corps.stl',points)
 ET.SubElement(tree.find('asset'),'mesh',name='paroi_poche',file='paroi-corps.stl',scale='.001 .001 .001')
 torso.find("geom[@name='couvercle_etage']").set('mesh','paroi_poche')
 for n in ('Pi-support','Servo-support','HP-support','Pi-vis','Servo-vis','HP-vis','HP-clips'):
  local=lire_stl(CACHE/(n+'.stl')).transform(np.c_[R,off]);exporter(CACHE/(n+'-corps.stl'),local)
  ET.SubElement(tree.find('asset'),'mesh',name=n,file=n+'-corps.stl',scale='.001 .001 .001');ET.SubElement(torso,'geom',name=n,type='mesh',mesh=n,group='1',mass='0',contype='0',conaffinity='0')
 plate=tree.find(".//geom[@name='plateau_rotation_modifie']")
 parent=next(body for body in tree.iter('body') if plate in list(body))
 frame=d.body(parent.get('name'));inv=frame.xmat.reshape(3,3).T
 revised=lire_stl(CACHE/'plateau-revise.stl').transform(np.c_[inv,-inv@frame.xpos*1000])
 exporter(CACHE/'plateau-local.stl',revised)
 ET.SubElement(tree.find('asset'),'mesh',name='plateau_final',file='plateau-local.stl',scale='.001 .001 .001')
 plate.set('mesh','plateau_final');plate.set('pos','0 0 0');plate.set('quat','1 0 0 0')
 tree.write(CACHE/'robot.xml',encoding='utf-8');shutil.copyfile(STAGE/'scene.xml',CACHE/'scene.xml')
 qs,rests,report=[],[],{};verifier(qs,True,str((CACHE/'scene.xml').resolve()),report,rests,pose_video=True)
 sauver(HERE/'mouvement.json',report);a,b=report['debut_descente'],report['debut_reveil']
 np.savez(CACHE/'poses.npz',descente=qs[a:b],repos=rests,reveil=qs[b:])
def jeux():
 mo=mj.MjModel.from_xml_path(str(CACHE/'scene.xml'));st=mj.MjData(mo);ids=[i for i in range(1,mo.ngeom) if mo.geom_group[i]!=3 and mo.geom_type[i]==mj.mjtGeom.mjGEOM_MESH]
 def nm(i):return mo.geom(i).name or mo.body(mo.geom_bodyid[i]).name+'/'+mo.mesh(mo.geom_dataid[i]).name
 def is_new(n):return n in ('Pi-support','Servo-support','HP-support','Pi-vis','Servo-vis','HP-vis','HP-clips')
 obj={i:solide(*geometrie(mo,i)) for i in ids}
 groups={'Pi':'pi-axial','Servo':'servo2040_cablee','HP':'makermind'};res={}
 for ph,seq in np.load(CACHE/'poses.npz').items():
  Rs=[];Ts=[]
  for q in seq:
   st.qpos[:]=q;mj.mj_kinematics(mo,st);Rs.append(st.geom_xmat[ids].reshape(-1,3,3).copy());Ts.append(st.geom_xpos[ids]*1000)
  rr,tt=np.array(Rs),np.array(Ts);res[ph]={}
  for k,i in enumerate(ids):
   n=nm(i)
   if not is_new(n) and n!='pi-axial':continue
   fam='Pi' if n=='pi-axial' else n.split('-')[0]
   vals=[]
   for j,l in enumerate(ids):
    other=nm(l)
    if other==n or other==groups[fam] or (is_new(other) and other.split('-')[0]==fam):continue
    if n.endswith('support') and (other=='couvercle_etage' or other.endswith('-support')):continue
    inv=rr[:,j].transpose(0,2,1);rot=inv@rr[:,k];t=(inv@(tt[:,k]-tt[:,j])[:,:,None])[:,:,0]
    if np.max(abs(t-t[:1]))<1e-8 and np.max(abs(rot-rot[:1]))<1e-11:rot,t=rot[:1],t[:1]
    result=balayage(obj[i],obj[l],rot,t,np.array(obj[l].bounding_box()),3.35)
    if result and result['min_observe_mm'] is not None:vals.append([other,result['min_borne_mm'],result['min_observe_mm'],result['pose']])
   res[ph][n]=sorted(vals,key=lambda v:v[1]);sauver(HERE/'jeux-fixations.json',res)
   print(ph,n,res[ph][n][:4],flush=True)
if __name__=='__main__':
 creer_scene();jeux()
