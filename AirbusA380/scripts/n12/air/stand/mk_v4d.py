"""Make src/g_lift_v4d.py from g_lift_v4c.py: the K-NECK bump-placement search (nearest gear point to the stand cloud over the
in-between angles, distance_upper_bound 5.0) gets a LOSSLESS voxel pre-filter: stand cloud voxels (1.0 mm) dilated by a 13-voxel cube
(>= ceil(5.0/1.0)+1 each way); a gear point outside the dilated set is > 5.0 from every stand point and would return inf anyway.
The argmin (and hence the bump) is identical to v4c. Gate sweeps unchanged."""
from pathlib import Path
d = Path(__file__).parent / "src"
s = (d / "g_lift_v4c.py").read_text()
o = """            w = W["b2w"](v[var], HM, th) + off_c; d, i = tree0.query(w, workers=-1, distance_upper_bound=5.0)
            k = int(np.argmin(d))"""
assert s.count(o) == 1
n = """            w = W["b2w"](v[var], HM, th) + off_c
            vi = np.floor((w - _VX0) / 1.0).astype(int); okv = np.all((vi >= 0) & (vi < np.array(_VOX.shape)), axis=1)
            okv[okv] = _VOX[vi[okv, 0], vi[okv, 1], vi[okv, 2]]; w = w[okv]; _KN[0] += len(okv); _KN[1] += len(w)
            if not len(w): continue
            d, i = tree0.query(w, workers=-1, distance_upper_bound=5.0)
            k = int(np.argmin(d))"""
s = s.replace(o, n)
o2 = "tree0 = cKDTree(SC); bestm = (np.inf,)\n"
assert s.count(o2) == 1
s = s.replace(o2, o2 + """from scipy.ndimage import maximum_filter as _mxf
_VX0 = SC.min(0) - 8.0; _vi = np.floor((SC - _VX0) / 1.0).astype(int); _VOX = np.zeros(tuple(_vi.max(0) + 9), bool); _VOX[_vi[:, 0], _vi[:, 1], _vi[:, 2]] = True
_VOX = _mxf(_VOX, size=13, mode="constant", cval=False); _KN = [0, 0]
""")
o3 = 'print("INFO K-NECK search done", flush=True)'
assert s.count(o3) == 1
s = s.replace(o3, 'print("INFO K-NECK search done: voxel filter kept %d/%d gear points" % (_KN[1], _KN[0]), flush=True)')
s = s.replace("gate-lines-glift-v4c.txt", "gate-lines-glift-v4d.txt")
(d / "g_lift_v4d.py").write_text(s); print("wrote v4d")
