#!/usr/bin/env python3
"""N14 S1 PREP: D2 drop + D3 axle-vector attitude from a pose dump (n14_pose_reader.py). usage: n14_pose_post.py DUMP.npz
World attitude = atan2(dZ, dX) of the front->rear axle-centre vector in world; body attitude = the same vector mapped by the
airframe (fore-white) matrix inverse. D2 = body mid-axle Z(table) - body mid-axle Z(stand)."""
import sys

import numpy as np
import trimesh

sys.path.insert(0, __import__("os").path.dirname(__file__))
from n14_readers import axle_centres, attitude_deg  # noqa: E402

Z = np.load(sys.argv[1])
keys = list(Z.keys())
scenes = sorted({k.split("|")[0] for k in keys})
res = {}
for sc in scenes:
    Mi = np.linalg.inv(Z["%s|airframe_M" % sc])
    for h in ("WR", "WL", "BR", "BL"):
        vs, fs, n0 = [], [], 0
        for part in ("A", "B"):
            k = "%s|%s|%s|" % (sc, h, part)
            if k + "v" not in Z:
                continue
            v, f = Z[k + "v"], Z[k + "f"]
            vs.append(v); fs.append(f + n0); n0 += len(v)
        if not vs:
            continue
        wm = trimesh.Trimesh(np.vstack(vs), np.vstack(fs), process=False)
        ax_w = axle_centres(wm)
        ax_b = (np.c_[ax_w, np.ones(len(ax_w))] @ Mi.T)[:, :3]
        res[(sc, h)] = dict(world=attitude_deg(ax_w), body=attitude_deg(ax_b), mid_body_z=float(ax_b[:, 2].mean()),
                            n_axles=len(ax_w))
        print("D3 %s %s: %d axles, axle-vector world %.3f deg, body %.3f deg; mid-axle body Z %.3f" % (
            sc, h, len(ax_w), res[(sc, h)]["world"], res[(sc, h)]["body"], res[(sc, h)]["mid_body_z"]))
for h in ("WR", "WL", "BR", "BL"):
    if ("Table", h) in res and ("Stand", h) in res:
        print("D2 %s: drop table -> stand %.3f (body mid-axle Z)" % (h, res[("Table", h)]["mid_body_z"] - res[("Stand", h)]["mid_body_z"]))
