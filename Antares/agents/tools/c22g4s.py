"""c22 G4S, A-pillar trim smoothness (ruling-c22 item 3), near (R, +y) side, finished mm.
Path: the c21 trim centre line (mid of each outer column pair) from the header end (s of the x = -15.670 seed + 6.0 mm of arc)
down the front frame trim, round the A-foot trim sweep, and 2.0 mm into the front belt trim (the F1 ramp), in 0.25 mm arc stations.
At each station (x, z) a -y ray on the owning object gives the trim outer y; on frame-trim stations the A-pillar skin is ray-sampled
at 5 z between the trim top (+0.05) and the pillar's mid-height (door-side half) and averaged.
  (i)   offset = trim y - skin y stays within +-0.10 of c21's at every station;
  (ii)  trim/sweep and sweep/belt junctions: every sweep end-column outer vertex lies <= 0.10 from the neighbour's end column;
  (iii) delta(s) = y_new - y_c21 deviates <= 0.10 from its local quadratic over +-1.5 mm.
  blender -b <c21.blend> --python c22g4s.py -- sample c21.json
  blender -b <x.blend> --python c22g4s.py -- sample x.json --path c21.json
  python3 c22g4s.py compare c21.json x.json label [out.json]"""
import sys, json
import numpy as np

TRIM, SWEEP, BELT, PILLAR = "R front frame trim", "R A-foot trim sweep", "R front belt trim", "R A-pillar"


def outer_cols(V):   # first half of the vertices are the outer face, in (lower, upper) pairs per column
    n = len(V) // 2
    return V[:n].reshape(-1, 2, 3)


def build_path(W):
    T, S, B = (outer_cols(np.array(W[k])) for k in (TRIM, SWEEP, BELT))
    assert np.allclose(T[0], S[0], atol=1e-3) and np.allclose(B[0][::-1], S[-1], atol=1e-3), "c21 junction layout"
    pts, own = [], []
    for c in T[::-1]: pts.append(c.mean(0)); own.append(TRIM)
    for c in S[1:]: pts.append(c.mean(0)); own.append(SWEEP)
    for c in B[1:6]: pts.append(c.mean(0)); own.append(BELT)
    P = np.array(pts)[:, [0, 2]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    i_seed = np.searchsorted(-P[:len(T), 0], 15.670)   # trim x falls from the header to the foot
    xs = P[i_seed - 1:i_seed + 1, 0]; f = (-15.670 - xs[0]) / (xs[1] - xs[0]); s_seed = s[i_seed - 1] + f * (s[i_seed] - s[i_seed - 1])
    s_xb = s[len(T) + len(S) - 2]; s0, s1 = s_seed - 6.0, s_xb + 2.0
    st = []
    for q in np.arange(s0, s1 + 1e-9, 0.25):
        k = min(max(np.searchsorted(s, q) - 1, 0), len(s) - 2); f = (q - s[k]) / (s[k + 1] - s[k])
        x, z = P[k] + f * (P[k + 1] - P[k])
        o = own[k + 1]   # segment k ends on a column of own[k + 1]; junction columns are shared
        st.append(dict(s=float(q - s0), x=float(x), z=float(z), obj=o))
    return dict(stations=st, s_xa=float(s[len(T) - 1] - s0), s_xb=float(s_xb - s0))


def sample(out, path_json):
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    W = {k: [list(bpy.data.objects[k].matrix_world @ v.co) for v in bpy.data.objects[k].data.vertices] for k in (TRIM, SWEEP, BELT)}
    path = json.load(open(path_json))["path"] if path_json else build_path(W)

    def ray(name, x, z):
        o = bpy.data.objects[name].evaluated_get(dg); M = o.matrix_world.inverted()
        a = M @ Vector((x, 80.0, z)); b = M @ Vector((x, -80.0, z))
        hit, loc, *_ = o.ray_cast(a, (b - a).normalized())
        return (o.matrix_world @ loc).y if hit else None
    res = []
    for p in path["stations"]:
        r = dict(p); x, z = p["x"], p["z"]; r["y"] = ray(p["obj"], x, z)
        if p["obj"] == TRIM:
            zs = np.arange(z - 3, z + 8, 0.02); top = max(zz for zz in zs if ray(TRIM, x, zz) is not None)
            ph = [zz for zz in zs if ray(PILLAR, x, zz) is not None]
            if ph:
                zmid = (min(ph) + max(ph)) / 2; za = top + .05
                if zmid > za:
                    ys = [ray(PILLAR, x, zz) for zz in np.linspace(za, zmid, 5)]; ys = [y for y in ys if y is not None]
                    if ys: r["skin"] = float(np.mean(ys)); r["trim_top"] = float(top); r["pillar_mid"] = float(zmid)
        res.append(r)
    ends = {k: outer_cols(np.array(W[k])) for k in W}
    jn = dict(trim_sweep=float(max(np.min(np.linalg.norm(ends[TRIM][0] - v, axis=1)) for v in ends[SWEEP][0])),
              sweep_belt=float(max(np.min(np.linalg.norm(ends[BELT][0] - v, axis=1)) for v in ends[SWEEP][-1])))
    json.dump(dict(path=path, samples=res, junctions=jn), open(out, "w"), indent=1)
    print("G4S sample", out, len(res), "stations", jn)


def compare(ref, new, lab):
    R, N = ref["samples"], new["samples"]; assert len(R) == len(N)
    miss = [r["s"] for r, n in zip(R, N) if r["y"] is None or n["y"] is None]; assert not miss, ("ray misses at s", miss)
    s = np.array([r["s"] for r in R]); d = np.array([n["y"] - r["y"] for r, n in zip(R, N)])
    off = [(r["s"], r["x"], (n["y"] - n["skin"]) - (r["y"] - r["skin"])) for r, n in zip(R, N) if "skin" in r and "skin" in n]
    oi = max(abs(o[2]) for o in off); worst = max(off, key=lambda o: abs(o[2]))
    res = []
    for k, q in enumerate(s):
        m = np.abs(s - q) <= 1.5; c = np.polyfit(s[m] - q, d[m], 2); res.append(abs(d[k] - c[2]))
    res = np.array(res); ki = int(res.argmax())
    jn = new["junctions"]; jmax = max(jn.values())
    out = dict(label=lab, stations=len(s), offset_stations=len(off), i_max=oi, i_worst_x=worst[1], i_offset_c21_range=
               [min(r["y"] - r["skin"] for r in R if "skin" in r), max(r["y"] - r["skin"] for r in R if "skin" in r)],
               ii=jn, iii_max=float(res.max()), iii_worst_s=float(s[ki]), iii_worst_x=R[ki]["x"], delta_range=[float(d.min()), float(d.max())],
               delta=[[float(a), float(b)] for a, b in zip(s, d)])
    out["pass_i"], out["pass_ii"], out["pass_iii"] = bool(oi <= .10), bool(jmax <= .10), bool(res.max() <= .10)
    out["result"] = "PASS" if out["pass_i"] and out["pass_ii"] and out["pass_iii"] else "FAIL"
    print(f"G4S {lab}: (i) max |offset - c21| {oi:.3f} at x {worst[1]:.2f} ({worst[2]:+.3f}; {len(off)} stations, c21 offset "
          f"{out['i_offset_c21_range'][0]:.2f}..{out['i_offset_c21_range'][1]:.2f}) {'PASS' if out['pass_i'] else 'FAIL'}; "
          f"(ii) junctions trim/sweep {jn['trim_sweep']:.3f} sweep/belt {jn['sweep_belt']:.3f} {'PASS' if out['pass_ii'] else 'FAIL'}; "
          f"(iii) max quad residual {res.max():.3f} at x {R[ki]['x']:.2f} {'PASS' if out['pass_iii'] else 'FAIL'}; "
          f"delta {d.min():+.3f}..{d.max():+.3f} over {len(s)} stations -> {out['result']}")
    return out


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0] == "sample":
        sample(a[1], a[a.index("--path") + 1] if "--path" in a else None)
    else:
        o = compare(json.load(open(a[1])), json.load(open(a[2])), a[3] if len(a) > 3 else a[2])
        if len(a) > 4: json.dump(o, open(a[4], "w"), indent=1)
