from pathlib import Path
import numpy as np,sys,json
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[6]
sys.path[:0]=[str(ROOT/'pollen-diy'),str(ROOT/'pollen-diy/etudes/bras-s3'),str(ROOT/'simulation')]
from verifier import mj,geometrie,solide
from cao import cyl,boite,tube,exporter,union,M
HERE=Path(__file__).resolve().parent
STAGE=ROOT/'build/variante-rotation/empilage/montage-1'
# A fresh checkout obtains the same mesh set and cycle as the original study.
if not (STAGE/'scene.xml').is_file() or __import__('os').environ.get('REACHY_ETUDE_AUTONOME')=='1':
 from hashlib import sha256
 from uuid import uuid4
 import shutil
 from zipfile import ZipFile
 archive=HERE/'scene-base.zip'
 directory=ROOT/'build/empilage-public'
 directory.mkdir(parents=True,exist_ok=True)
 STAGE=directory/sha256(archive.read_bytes()).hexdigest()[:16]
 if not STAGE.is_dir():
  extracted=directory/uuid4().hex
  extracted.mkdir()
  try:
   with ZipFile(archive) as source:
    for member in source.infolist():
     if Path(member.filename).name!=member.filename:raise ValueError(member.filename)
     (extracted/member.filename).write_bytes(source.read(member))
   try:extracted.rename(STAGE)
   except OSError:
    if not STAGE.is_dir():raise
  finally:
   if extracted.exists():shutil.rmtree(extracted)
m=mj.MjModel.from_xml_path(str(STAGE/'scene.xml'));d=mj.MjData(m)
poses=np.load(STAGE/'cycle.npz')
def setpose(q):
 d.qpos[:]=q;mj.mj_kinematics(m,d)
def name(i):
 return m.geom(i).name or m.body(m.geom_bodyid[i]).name+'/'+m.mesh(m.geom_dataid[i]).name
def geo(i):
 v,f=geometrie(m,i);return solide(v@d.geom_xmat[i].reshape(3,3).T+1000*d.geom_xpos[i],f)
setpose(poses['repos'][0])
def geometries():
 return {name(i):geo(i) for i in range(1,m.ngeom) if m.geom_group[i]!=3 and m.geom_type[i]==mj.mjtGeom.mjGEOM_MESH}
def lire(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def sauver(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
