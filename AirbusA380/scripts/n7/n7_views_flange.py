"""N7 R7 views side-check (R3 rule 1, glue collar): slice each unit's white part with horizontal body-frame planes every 0.05
and report the white section's x/y extent within 2.6 of the leg axis. 'flange-like' = both extents > cylinder OD + 0.15
(a ring, not a one-sided lug). Gland collar OD (ruling table) = 1.70 / 1.90 / 2.25 -> cylinder OD 1.60 / 1.80 / 2.15.
Exempt parts (braces, links, door, bogie) are NOT separated here, so the WLG reading includes the leg door.
usage: PY n7_views_flange.py N7R1_DIR OUT_JSON"""
import sys, json
import numpy as np, trimesh

N7, OUT = sys.argv[1], sys.argv[2]
UJ = json.load(open(N7 + "/units/u1/units.json"))
OD = {"N": 1.60, "W": 1.80, "B": 2.15}
res = {}
for k in ("N-stand", "WL-stand", "BL-stand", "N-table", "WL-table", "BL-table"):
    d = np.load(N7 + "/units/u1/parts/%s-white.npz" % k)
    m = trimesh.Trimesh(d["v"].astype(float), d["f"], process=False)
    J = UJ[k]; P, T = np.array(J["P"]), np.array(J["top"]); ax = (T-P)/np.linalg.norm(T-P)
    lim = OD[k[0]]+0.15; rows = []
    for z in np.arange(T[2]-6.0, T[2]+0.5, 0.05):
        s = m.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        c = P+ax*((z-P[2])/ax[2])
        if s is None:
            rows.append([round(float(z), 3), None, None]); continue
        V = s.vertices; near = np.linalg.norm(V[:, :2]-c[:2], axis=1) < 2.6
        if not near.any():
            rows.append([round(float(z), 3), None, None]); continue
        rows.append([round(float(z), 3), round(float(np.ptp(V[near, 0])), 3), round(float(np.ptp(V[near, 1])), 3)])
    fl = [r[0] for r in rows if r[1] is not None and min(r[1], r[2]) > lim]
    one = [r[0] for r in rows if r[1] is not None and max(r[1], r[2]) > lim and min(r[1], r[2]) <= lim]
    res[k] = dict(top=list(map(float, T)), cyl_OD=OD[k[0]], limit_width=lim,
                  flange_like_z=[min(fl), max(fl)] if fl else None,
                  one_sided_wider_z=[min(one), max(one)] if one else None, sections=rows)
    print("FLANGE", k, "top z %.3f" % T[2], "flange-like z", res[k]["flange_like_z"], "one-sided z", res[k]["one_sided_wider_z"])
json.dump(res, open(OUT, "w"), indent=1)
