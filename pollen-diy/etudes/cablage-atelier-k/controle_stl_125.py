"""Contrôle du STL relu et des poses du cycle qui inclut les dix entrées."""
import json
import numpy as np
from essai_bague import Etude, bvh, ecart, passage_audio
from jupe_125 import SORTIE
from cycle_entrees_125 import FINAL
from cordons_125 import NOMS

def verifier():
    d=json.loads((SORTIE/"ancrages.json").read_text(encoding="utf-8"))
    triangles=np.frombuffer((SORTIE/"jupe-supports-K-125.stl").read_bytes()[84:],
                            dtype=[("n","<f4",3),("p","<f4",(3,3)),("a","<u2")])["p"]
    v,indices=np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
    v=v.astype(float)+[0,0,d["stl_z_min_monde_mm"]]
    jupe=v,indices.reshape(-1,3)
    b=bvh(*jupe)
    e=Etude(FINAL/"scene.xml")
    jeux={n:ecart(b,bvh(*e.fixe("cordon_"+n))) for n in NOMS}
    jeux["DHT22"]=ecart(b,bvh(*e.fixe("fil_option_dht22")))
    v,f=passage_audio();jeux["audio"]=ecart(b,bvh(v-[0,0,1.25],f))
    mobile=[j for j,n in enumerate(e.mobiles) if not n.startswith("mg90s_stewart_")]
    e.ids=[e.ids[j] for j in mobile];e.objets=[e.objets[j] for j in mobile];e.mobiles=[e.mobiles[j] for j in mobile]
    result={"jeux_stl_fils_mm":jeux,"phases":{}}
    with np.load(FINAL/"poses.npz") as archive:
        for ph,qs in archive.items():
            tr=e.trace(qs)
            result["phases"][ph]={"poses":len(qs),"jupe_imprimee_vers_mecanisme_mobile":e.minimum(tr,jupe)}
    (FINAL/"controle-stl.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(min(jeux.items(),key=lambda x:x[1]),min((j["jupe_imprimee_vers_mecanisme_mobile"][0],p) for p,j in result["phases"].items()))
if __name__=="__main__":
    verifier()
