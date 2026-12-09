from base_etude import *
from champ import CACHE
from verifier import verifier
from controle import balayage
import xml.etree.ElementTree as ET
import shutil,os
dest=CACHE/'sans-entretoise';dest.mkdir(exist_ok=True)
tree=ET.parse(CACHE/'robot.xml')
for e in tree.findall('./asset/*[@file]'):e.set('file',os.path.relpath((CACHE/e.get('file')).resolve(),dest).replace('\\','/'))
b=tree.find(".//body[@name='dc15_a01_horn_dummy_3']")
ref=tree.find(".//body[@name='dc15_a01_horn_dummy']")
b.remove(b.find("geom[@name='S3_bague']"));b.find("geom[@name='S3_vis_m3x14_5']").set('mesh','S1_vis_m3x14_5')
b.find('inertial').attrib.update(ref.find('inertial').attrib)
for el in (b.find('body'),b.find("geom[@mesh='stewart_link_ball']")):
 pt=np.fromstring(el.get('pos'),sep=' ');pt[2]-=.0025;el.set('pos',' '.join(map(str,pt)))
tree.write(dest/'robot.xml',encoding='utf-8');shutil.copyfile(CACHE/'scene.xml',dest/'scene.xml')
seq,rests,bilan=[],[],{}
try:verifier(seq,True,str((dest/'scene.xml').resolve()),bilan,rests,pose_video=True)
except (AssertionError,RuntimeError) as err:bilan['erreur']=str(err)
sauver(HERE/'S3-sans-entretoise.json',bilan)
model=mj.MjModel.from_xml_path(str(dest/'scene.xml'));st=mj.MjData(model)
i=next(i for i in range(model.ngeom) if model.geom_bodyid[i]==model.body('stewart_link_rod_3').id and model.geom_dataid[i]>=0 and model.mesh(model.geom_dataid[i]).name=='stewart_link_rod')
piece=solide(*geometrie(model,i));mes={}
a=bilan.get('debut_descente',0);j=bilan.get('debut_reveil',len(seq))
for ph,qs in [('descente',seq[a:j]),('dodo',rests),('reveil',seq[j:])]:
 if not len(qs):continue
 rr=[];tt=[]
 for q in qs:
  st.qpos[:]=q;mj.mj_kinematics(model,st);rr.append(st.geom_xmat.copy().reshape(-1,3,3));tt.append(st.geom_xpos.copy()*1000)
 rr=np.array(rr);tt=np.array(tt);inv=rr[:,i].transpose(0,2,1);mes[ph]={}
 for n in ('S3_adaptateur','S3_vis_m3x14_5'):
  k=model.geom(n).id;rot=inv@rr[:,k];t=(inv@(tt[:,k]-tt[:,i])[:,:,None])[:,:,0]
  mes[ph][n]=balayage(solide(*geometrie(model,k)),piece,rot,t,np.array(piece.bounding_box()),4)
 bilan['oeil_S3']=mes;sauver(HERE/'S3-sans-entretoise.json',bilan)
 print(ph,mes[ph],flush=True)
