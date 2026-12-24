"""N11 gear items (ruling N11 §3). One module per item: gN_<name>.py with build(parts, cfg) registering GEOM hooks in
`parts` (the GEOM HOOKS registry), plus its deposited-path gate and failing control (python -m items.gN_<name> gate ...).
load(K, "g1,g2,...") is called by GEOM (n10_g1_geom.py) when env N11_ITEMS is set. Item options come from env
N11_<ITEM>_FB (ruled fallback level, 0 = as ruled) and N11_<ITEM>_<KEY> overrides used only by controls."""
import importlib
import os

MODULES = dict(g1="g1_wheels", g2="g2_wdoor", g3="g3_lamp", g4="g4_steer", g5="g5_ntl", g6="g6_bta", m2="m2_brakes",
               g1v2="g1v2_wheels", m1="m1_links", m3="m3_knuckles")


def cfg_for(name, K):
    fb = int(os.environ.get("N11_%s_FB" % name.upper(), "0"))
    pre = "N11_%s_" % name.upper()
    over = {k[len(pre):].lower(): float(v) for k, v in os.environ.items() if k.startswith(pre) and k != pre + "FB"}
    return dict(K=K, fb=fb, over=over)


def load(K, spec):
    done = {}
    for name in [s.strip().lower() for s in spec.split(",") if s.strip()]:
        mod = importlib.import_module("items." + MODULES[name])
        cfg = cfg_for(name, K)
        done[name] = dict(module=MODULES[name], fb=cfg["fb"], over=cfg["over"], info=mod.build(K.HOOKS, cfg))
    return done


# STLs each item may change (regex on paths relative to prod/) and the sliced plates it touches (1 G1W, 2 G1A, 3 C1): the
# allow-lists of the N11 re-based BYTE-ID (g_r9e.py) and G-FROZEN (g_ridge_r9e.py) gates. A new item adds its row here.
STL_ALLOW = {"g1": r"stl/(body/)?([BW][LR]-bogie-[AB]|N-wheel-[LR])__.*\.stl", "g2": r"stl/(body/)?W[LR]-leg-upper__(fixed__)?white\.stl",
             "g3": r"stl/(body/)?N-leg__.*\.stl", "g4": r"stl/(body/)?N-leg__.*\.stl", "g5": r"stl/(body/)?N-leg__.*\.stl",
             "m2": r"stl/(body/)?[BW][LR]-bogie-[AB]__((hang|table)__)?alloy\.stl",
             "g1v2": r"stl/(body/)?([BW][LR]-bogie-[AB]|N-wheel-[LR])__.*\.stl", "m1": r"stl/(body/)?[BW][LR]-leg-lower__(fixed__)?alloy\.stl",
             "m3": r"stl/(body/)?W[LR]-leg-upper__(fixed__)?white\.stl"}
PLATE_OF = {"g1": {2}, "g2": {1}, "g3": {1}, "g4": {1}, "g5": {1}, "m2": {2}, "g1v2": {2}, "m1": {2}, "m3": {1}}


def round_items(prod):
    """the N11 items a round was built with (prod/build_args.txt N11_ITEMS=...); [] for a non-N11 round"""
    from pathlib import Path as _P
    f = _P(prod) / "build_args.txt"
    t = [w.split("=", 1)[1] for w in (f.read_text().split() if f.exists() else []) if w.startswith("N11_ITEMS=")]
    return [i for i in (t[-1].split(",") if t else []) if i]
