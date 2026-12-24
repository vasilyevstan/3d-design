#!/usr/bin/env python3
"""B13d s1 G-CONCEAL v3-B (B hands) on deposited G-code; the W hands stay on gate_c02_conceal.py (B13 fallback <= 0.75).

  Lower-leg tail stock of the B gear under test (gate_c02_conceal.split_lower: tail outside the r 2.75 pivot round) is split
  per pose by the BEAM PRISM of the same bogie: y over both beam cheeks' outer faces (deposited bogie stock at the pin
  station, X = pin +-1.9 within the band), z over the band -1.45..+1.10 in the bogie pin frame +-0.05, extruded along x,
  posed with the bogie (table / hang, as the bogie slabs).
    (a) exposed tail stock outside r 2.75 AND outside the prism <= 0.05 mm2 per gear per pose at owner, 3/4 front and
        3/4 front-low; side view 0 px
    (b) exposed tail stock inside the prism (beam / brake-rod hardware): the leg-lower must be alloy (G-COLOUR) and the
        exposure <= 2.50 mm2 at the gated 3/4 cameras and <= 0.10 mm2 at owner
    report: 3/4 aft and aft-low
  Controls (must fail): K1 the round's B tail with +0.30 stock on its top edge outside r 2.75 -> (a); K2 the challenger's
  BR d 0.50 lateral patch Y 12.91..18.86 at (189.355, 3.800) -> (a); K4 the in-prism stock painted charcoal -> (b).
  (K3, the contact patch at arm 6.77, is a G-STOP control run by n10_g1_gates.py on its own round.)
usage: gate_c02_v3b.py ROUND [--json OUT]   exit 0 = every gate passes and every control fails"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity as af

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_c02_conceal as C2                           # noqa: E402
from gate_c02_conceal import (MG, gear_plate, _slabs, shift, PINX, CAMS, ZP, RPIV, GATE, PIX, nearest, split_lower,
                              posed, poses, TAIL_OUT, TAIL_IN, OTHER)  # noqa: E402

TAIL_PR = 3
BAND = (-1.45 - 0.05, 1.10 + 0.05)
CAP34, CAPOWN = 2.50, 0.10
GCAMS = ("side", "owner", "34f", "34fl")
RCAMS = ("34a", "34al")


def cheeks(Sb, C):
    """beam prism y range: the beam cheeks = deposited bogie slabs continuous through the pin station
    (stock at both X = pin - 1.9 and pin + 1.9, z in the band; a wheel/hub reaches only one side) -> (y0, y1)"""
    ys = []
    for l, h, g, z in Sb:
        if all(g.intersects(sh.box(C[0] + dx - 0.05, C[1] - 0.3, C[0] + dx + 0.05, C[1] + 0.3)) for dx in (-1.9, 1.9)):
            ys += [l, h]
    return (min(ys), max(ys)) if ys else (None, None)


def prism_split(low, C, ang, seat, yr):
    """split TAIL_OUT entries by the posed beam prism (XZ band, y range yr) -> entries with class 0 / 1 / 2 / 3"""
    band = sh.box(C[0] - 40, C[1] + BAND[0], C[0] + 40, C[1] + BAND[1])
    pb = shift(band, ang, *C, seat) if ang else af.translate(band, *seat)
    out = []
    for l, h, g, cls in low:
        if cls != TAIL_OUT:
            out.append((l, h, g, cls))
            continue
        cuts = sorted({l, h} | {y for y in yr if l < y < h})
        for a_, b_ in zip(cuts[:-1], cuts[1:]):
            inside_y = yr[0] - 1e-9 <= a_ and b_ <= yr[1] + 1e-9
            if inside_y:
                for c_, q in ((TAIL_PR, g.intersection(pb)), (TAIL_OUT, g.difference(pb))):
                    if not q.is_empty and q.area > 1e-7:
                        out.append((a_, b_, q, c_))
            else:
                out.append((a_, b_, g, TAIL_OUT))
    return out


def measure3(lower, occ, cam, side):
    cx, cz = cam
    cand = [e for e in lower if e[3] != OTHER]
    if not cand:
        return dict(out=0.0, prism=0.0, inside=0.0, px_out=0)
    bb = np.array([[e[2].bounds[0] - max(cx * e[0], cx * e[1]), e[2].bounds[1] - max(cz * e[0], cz * e[1]),
                    e[2].bounds[2] - min(cx * e[0], cx * e[1]), e[2].bounds[3] - min(cz * e[0], cz * e[1])] for e in cand])
    us = np.arange(bb[:, 0].min() - PIX, bb[:, 2].max() + PIX, PIX)
    vs = np.arange(bb[:, 1].min() - PIX, bb[:, 3].max() + PIX, PIX)
    U, V = [a.ravel() for a in np.meshgrid(us, vs)]
    _, w0 = nearest(cand, U, V, cam, side)
    keep = w0 >= 0
    U, V = U[keep], V[keep]
    _, w = nearest(lower + occ, U, V, cam, side)
    a2 = PIX * PIX
    return dict(out=int((w == TAIL_OUT).sum()) * a2, prism=int((w == TAIL_PR).sum()) * a2,
                inside=int((w == TAIL_IN).sum()) * a2, px_out=int((w == TAIL_OUT).sum()))


def top_plus(S, C, d=0.30):
    """K1: +d stock on the top edge of the tail outside r 2.75 (body +Z)"""
    tail = sh.union_all([sh.box(C[0], -20, C[0] + 40, 30), sh.box(C[0] - 40, -20, C[0] + 40, C[1])])
    disc = sh.Point(C).buffer(RPIV, quad_segs=96)
    out = []
    for l, h, g, z in S:
        q = g.intersection(tail).difference(disc)
        if not q.is_empty and q.area > 1e-7:
            g = sh.union_all([g] + [af.translate(q, 0, s) for s in np.linspace(0.02, d, 15)])
        out.append((l, h, g, z))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rd = Path(a.round)
    P = MG.parts(rd)
    G = {}
    for pl, no in (("G1W", 1), ("G1A", 2)):
        sub = {k: v for k, v in P.items() if v["plate"] == pl}
        _, Lp, _, _ = gear_plate(rd / "sliced.3mf", no, sub)
        G.update(Lp)
    piv = json.loads((rd / "g1-gates.json").read_text())["pivot"]
    PS = {k: poses(piv[k]) for k in ("WR", "WL", "BR", "BL")}
    SL = {}

    def slabs(name):
        if name not in SL:
            SL[name] = _slabs(G, P, name)
        return SL[name]

    def occluders(k, pose):
        occ = []
        for t in "WB":
            gk = t + k[1]
            ang, seat = PS[gk][pose]
            Cg = (PINX[t], ZP)
            for part in ("-bogie-A", "-bogie-B"):
                occ += posed(slabs(gk + part), ang, Cg, seat)
            occ += [(l, h, g, OTHER) for l, h, g, z in slabs(gk + "-leg-upper")]
            if gk != k:
                occ += [(l, h, g, OTHER) for l, h, g, z in slabs(gk + "-leg-lower")]
        return occ

    res, fails = {}, 0

    def run(k, S0, colour, tag, control=None):
        C = (PINX[k[0]], ZP)
        side = 1 if k[1] == "R" else -1
        yr = cheeks(slabs(k + "-bogie-A") + slabs(k + "-bogie-B"), C)
        low0 = split_lower(S0, C)
        rows, fa, fb = [], [], []
        for pose in ("table", "hang"):
            ang, seat = PS[k][pose]
            low = prism_split(low0, C, ang, seat, yr)
            occ = occluders(k, pose)
            for cn in GCAMS + RCAMS:
                cam = CAMS[cn] if side > 0 else (-CAMS[cn][0], -CAMS[cn][1])
                r = measure3(low, occ, cam, side)
                gated = cn in GCAMS
                la = 1e-9 if cn == "side" else GATE
                lb = CAPOWN if cn == "owner" else CAP34 if cn in ("34f", "34fl") else None
                oka = r["out"] <= la
                okb = lb is None or r["prism"] <= lb
                if gated and not oka:
                    fa.append("%s/%s %.4f" % (pose, cn, r["out"]))
                if gated and not okb:
                    fb.append("%s/%s %.4f" % (pose, cn, r["prism"]))
                rows.append((pose, cn, r, gated))
        okc = colour == "alloy"
        return dict(yr=yr, rows=rows, fa=fa, fb=fb, colour_ok=okc)

    for k in ("BR", "BL"):
        col = P[k + "-leg-lower"]["vols"]
        colour = "alloy" if list(col) == ["alloy"] else ",".join(col)
        r = run(k, slabs(k + "-leg-lower"), colour, k)
        print("G-CONCEAL v3-B %s beam prism: y %.3f..%.3f (cheeks' outer faces at the pin station), z %.2f..%.2f pin frame "
              "(band -1.45..+1.10 +-0.05), posed with the bogie" % (k, r["yr"][0], r["yr"][1], BAND[0], BAND[1]))
        for pose, cn, m, gated in r["rows"]:
            print("  %s %s %s: outside r2.75 & outside prism %.4f mm2 (%d px), inside prism %.4f, inside r2.75 %.4f%s" % (
                k, pose, cn, m["out"], m["px_out"], m["prism"], m["inside"], "" if gated else " (report)"))
        oka = not r["fa"]
        okb = not r["fb"] and r["colour_ok"]
        fails += (not oka) + (not okb)
        mx = lambda key, cams: max(m[key] for _, c_, m, _ in r["rows"] if c_ in cams)
        print("GATE G-CONCEAL v3-B (a) %s: max outside-prism exposure %.4f mm2 at owner/34f/34fl (<= %.2f), side %.4f (0) "
              "%s-> %s" % (k, mx("out", ("owner", "34f", "34fl")), GATE, mx("out", ("side",)),
                           ("[fails %s] " % ", ".join(r["fa"])) if r["fa"] else "", "PASS" if oka else "FAIL"))
        print("GATE G-CONCEAL v3-B (b) %s: in-prism exposure max %.4f at 34f/34fl (<= %.2f), %.4f at owner (<= %.2f); "
              "leg-lower colour %s (alloy) %s-> %s" % (k, mx("prism", ("34f", "34fl")), CAP34, mx("prism", ("owner",)),
                                                      CAPOWN, colour, ("[fails %s] " % ", ".join(r["fb"])) if r["fb"] else
                                                      "", "PASS" if okb else "FAIL"))
        print("REPORT G-CONCEAL v3-B %s 3/4 aft: outside-prism %.4f, in-prism %.4f mm2 (max over poses, 34a/34al)" % (
            k, mx("out", RCAMS), mx("prism", RCAMS)))
        res[k] = dict(yr=r["yr"], rows=[(p_, c_, m) for p_, c_, m, _ in r["rows"]], a=oka, b=okb, colour=colour)
    # controls
    C = (PINX["B"], ZP)
    for name, k, S, colour, cl in (
            ("K1 +0.30 stock on the B tail top edge outside r2.75", "BR", top_plus(slabs("BR-leg-lower"), C), "alloy", "a"),
            ("K1 +0.30 stock on the B tail top edge outside r2.75", "BL", top_plus(slabs("BL-leg-lower"), C), "alloy", "a"),
            ("K2 challenger BR d 0.50 lateral patch Y 12.91..18.86 at (189.355, 3.800)", "BR",
             slabs("BR-leg-lower") + [(12.91, 18.86, sh.Point(189.355, 3.800).buffer(0.25, quad_segs=32), -1.0)], "alloy", "a"),
            ("K4 in-prism stock painted charcoal", "BR", slabs("BR-leg-lower"), "charcoal", "b")):
        r = run(k, S, colour, name)
        ok = (not r["fa"]) if cl == "a" else (not r["fb"] and r["colour_ok"])
        fails += ok
        mxo = max(m["out"] for _, c_, m, _ in r["rows"] if c_ in ("owner", "34f", "34fl"))
        print("CONTROL G-CONCEAL v3-B %s %s: clause (%s) %s -> %s" % (
            name, k, cl, ("outside-prism max %.4f mm2 [%s]" % (mxo, ", ".join(r["fa"]) or "none over")) if cl == "a" else
            ("colour %s" % colour), "NEGATIVE CONTROL OK (fails as required)" if not ok else "CONTROL DID NOT FAIL"))
        res["ctl %s %s" % (name, k)] = dict(fa=r["fa"], fb=r["fb"], colour=colour)
    print("G-CONCEAL v3-B: %d failure(s)" % fails)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=float))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
