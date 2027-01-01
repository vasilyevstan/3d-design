"""Shared helpers for the N15 display blend (build_n15_blend.py, gate_n15_blend.py, render_n15_blend.py).
STL bytes are read with numpy (no Blender importer in the loop): a mesh built from an STL holds exactly its non-degenerate
facets, and a facet digest of a saved mesh can be compared with the digest of the file on disk."""
import hashlib, json, math, os
import numpy as np

ROOT = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012"
B = ROOT + "/n15/build"
# A20 port: N15_BLEND_RUN / N15_BLEND_KIT / N15_BLEND_KIT_SHA / N15_BLEND_G1 select the gear build, kit and G1 slice
# (defaults = the A19 run2 inputs, so run2 rebuilds unchanged)
RUN = B + "/" + os.environ.get("N15_BLEND_RUN", "gear/run7/run_v01")   # A19: run_v01 (G1 = lay_v01); A20: run_v02b (G1 = lay_v02b)
RUNTAG = os.path.basename(RUN)
KIT = os.environ.get("N15_BLEND_KIT", "kit/a19")
G1TAG = os.environ.get("N15_BLEND_G1", "lay_v01")
AMD = os.environ.get("N15_BLEND_AMD", "A19")
STLB = RUN + "/stl/body"
P1F = B + "/blend/p1f-1Rb"                     # p1f_body_1rb.py: 1Rb aircraft parts in the body frame
GEARCAD = B + "/gear/run6/stand/gear-cad/stl/body"   # stand-chain mk_gear15 CAD hang files (run_c994; same trucks/stops)
CAMJ = ROOT + "/n14/critic/owner_n14_cam.json"
KIT_SHA = os.environ.get("N15_BLEND_KIT_SHA", "8646d0d4d9d4fc632ce30888ebdb281e8fa737ef26b841361b3fa1b187e720d0")
ZP, HANDS = 3.50, ("WR", "WL", "BR", "BL")
GEAR_PARTS = [(h, p, c) for h in HANDS for p, c in (("leg", "white"), ("leg", "alloy"), ("truck", "alloy"), ("truck", "charcoal"))] + \
             [("N", "", c) for c in ("white", "alloy", "charcoal")]
P1F_PARTS = [("fore-white", "white"), ("fore-charcoal", "charcoal"), ("fore-alloy", "alloy"), ("Mouth-pad-R", "white"), ("Mouth-pad-L", "white")]
MATN = {"white": "AMS1 white #F3F1E9", "charcoal": "AMS2 charcoal #383C42", "alloy": "AMS3 alloy #A9ADB2"}


def gear_name(h, p, c): return "%s-%s-%s" % (h, p, c) if p else "N-%s" % c
def gear_stl(h, p, c): return os.path.join(STLB, ("%s-%s__%s.stl" % (h, p, c)) if p else ("N__%s.stl" % c))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def read_stl(p):
    """binary STL -> (N, 3, 3) float32 triangles"""
    b = open(p, "rb").read()
    n = int(np.frombuffer(b, "<u4", 1, 80)[0])
    assert 84 + 50 * n == len(b), "not a binary STL: %s" % p
    dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(b, dt, n, 84)["v"].copy()


def nondegenerate(T):
    bad = (T[:, 0] == T[:, 1]).all(1) | (T[:, 1] == T[:, 2]).all(1) | (T[:, 0] == T[:, 2]).all(1)
    return T[~bad], int(bad.sum())


def mesh_arrays(T):
    V, inv = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
    return V.astype(np.float32), inv.reshape(-1, 3).astype(np.int64)


def canon(T):
    """facet set in canonical order: each triangle rotated (orientation kept) to start at its lexicographically smallest
    vertex, rows sorted"""
    T = np.asarray(T, np.float32).reshape(-1, 3, 3); N = len(T)
    rots = [T.reshape(N, 9), T[:, [1, 2, 0]].reshape(N, 9), T[:, [2, 0, 1]].reshape(N, 9)]
    best = rots[0].copy(); ar = np.arange(N)
    for r in rots[1:]:
        d = r - best; nz = d != 0; idx = nz.argmax(1)
        less = nz.any(1) & (d[ar, idx] < 0)
        best[less] = r[less]
    o = np.lexsort(best.T[::-1])
    return best[o]


def digest(T):
    C = canon(T); return hashlib.sha256(C.astype("<f4").tobytes()).hexdigest(), len(C)


def stl_digest(p):
    T, nd = nondegenerate(read_stl(p)); d, n = digest(T); return d, n, nd


def hang_params(h):
    U = json.load(open(RUN + "/build.json")); S = json.load(open(RUN + "/gates_cad.json"))["res"]
    u = U["units"][h]; drop = float(U["args"].get("drop", 1.80))
    dt = np.array(u["d_table_cad"]); dh = np.array(u["d_hang_cad"]); sh = dh - dt
    ang = float(S[h]["stops"]["hang_cad"][0])
    pin = (u["Xpin"] + sh[0], 0.0, ZP - drop + sh[1])
    return dict(ang=ang, sh=(float(sh[0]), float(sh[1])), pin=tuple(float(x) for x in pin), drop=drop, Xpin=u["Xpin"])


def pitch_deg(M):
    """nose-up pitch of an airframe world matrix (body X aft, Z up)"""
    return math.degrees(math.atan2(-M[2][0], M[0][0]))
