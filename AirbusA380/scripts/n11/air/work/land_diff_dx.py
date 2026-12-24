import sys, json, zipfile, collections, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from dep_read import moves
V, Rf, SP = sys.argv[1:4]
pl = json.load(open(SP))["place"]["fore"]; R, T = np.asarray(pl["bed_rot_body_to_bed"]), np.asarray(pl["bed_offset"])
def get(a):
    raw = zipfile.ZipFile(a).read("Metadata/plate_1.gcode"); out = collections.defaultdict(list)
    for i, obj, z, h, role, tool, w, e, pts in moves(raw):
        zz = round(z - T[2], 4)
        if zz > 19.995: continue
        P = (pts - T[:2]) @ R[:2, :2].T
        if ((P[:, 0] >= 17.5) & (P[:, 0] <= 29.5) & (np.abs(P[:, 1]) <= 2.5)).any(): out[zz].append((role, tool, w, e, P))
    return out
a, b = get(V), get(Rf)
for z in sorted(set(a) | set(b)):
    A, B = a.get(z, []), b.get(z, [])
    ka = collections.Counter((r, t, w, round(e, 5), tuple(np.round(P, 4).ravel())) for r, t, w, e, P in A)
    kb = collections.Counter((r, t, w, round(e, 5), tuple(np.round(P, 4).ravel())) for r, t, w, e, P in B)
    oa, ob = ka - kb, kb - ka
    if not oa and not ob: continue
    roles = collections.Counter(k[0] for k in list(oa) + list(ob))
    pa = np.vstack([np.reshape(k[4], (-1, 2)) for k in oa]) if oa else np.zeros((0, 2))
    pb = np.vstack([np.reshape(k[4], (-1, 2)) for k in ob]) if ob else np.zeros((0, 2))
    # max distance from each changed point to nearest point of other set's changed moves
    dm = 0
    if len(pa) and len(pb):
        from scipy.spatial import cKDTree
        dm = max(cKDTree(pb).query(pa)[0].max(), cKDTree(pa).query(pb)[0].max())
    ea = sum(k[3] for k in oa); eb = sum(k[3] for k in ob)
    bb = np.vstack([pa, pb]); 
    print("z %.4f var %d ref %d roles %s maxpt-dist %.4f E %.4f/%.4f bbox X %.2f-%.2f Y %.2f-%.2f" % (z, sum(oa.values()), sum(ob.values()), dict(roles), dm, ea, eb, bb[:,0].min(), bb[:,0].max(), bb[:,1].min(), bb[:,1].max()))
