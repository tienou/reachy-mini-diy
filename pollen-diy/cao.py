"""Primitives de construction et export des pièces en millimètres."""
import struct
import manifold3d as md
import numpy as np
from pathlib import Path

M=md.Manifold
def union(pieces):
    return M.batch_boolean(list(pieces), md.OpType.Add)


def cyl(x, y, r, a, b):
    return M.cylinder(b-a, r, r, 72).translate([x,y,a])


def tube(a, b, rayon):
    a,b = np.array(a, dtype=float),np.array(b, dtype=float)
    w = b-a
    longueur = np.linalg.norm(w)
    w /= longueur
    u = np.eye(3)[np.argmin(abs(w))]
    u = np.cross(u,w)
    u /= np.linalg.norm(u)
    return M.cylinder(longueur,rayon,rayon,64).transform(np.column_stack([u,np.cross(w,u),w,a]))


def boite(a,b):
    return M.cube(np.subtract(b,a)).translate(a)



def exporter(path, piece):
    if piece.is_empty() or piece.status()!=md.Error.NoError:
        raise ValueError(f"Solide incorrect : {path}")
    mesh=piece.to_mesh64()
    triangles=mesh.vert_properties[mesh.tri_verts,:3]
    facets=np.zeros(len(triangles),dtype=[("n","<f4",3),("p","<f4",(3,3)),("a","<u2")])
    facets["p"]=triangles
    n=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    facets["n"]=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-20)
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(bytes(80)+struct.pack("<I",len(triangles))+facets.tobytes())
