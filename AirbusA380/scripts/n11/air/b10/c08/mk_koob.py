"""G-DIFF v2 control K-OOB (lead C08 ruling): s3c with a +0.06 radial offset of the neck over world Z 40.0-40.5 (vertices in the
band moved 0.06 outward in XY from the band's section centroid)."""
import numpy as np, trimesh, hashlib
W = trimesh.load("s3c/stand-world.stl", process=False); v = np.array(W.vertices, float)
k = (v[:, 2] >= 40.0) & (v[:, 2] <= 40.5)
c = trimesh.load("s3c/stand-world.stl").section([0, 0, 1], [0, 0, 40.25]).to_2D(to_2D=np.eye(4))[0].polygons_full
c = max(c, key=lambda p: p.area).centroid; d = v[k, :2] - [c.x, c.y]; d /= np.linalg.norm(d, axis=1)[:, None]
v[k, :2] += 0.06*d; print("K-OOB: %d vertices in Z 40.0-40.5 moved +0.06 radially about (%.3f, %.3f)" % (k.sum(), c.x, c.y))
trimesh.Trimesh(v, W.faces, process=False).export("c08/k-oob/stand-world.stl"); print("sha", hashlib.sha256(open("c08/k-oob/stand-world.stl", "rb").read()).hexdigest()[:16])
