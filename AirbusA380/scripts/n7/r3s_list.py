#!/usr/bin/env python3
"""u11b R3-S lister (A13 s2): imports challenger-r3/r3_stock.py UNCHANGED and replays its exact scan to list EVERY
raw over-cap point per phase (erosion-stable or filtered), with its transverse Y and X over-cap run widths (the
script's own 201 x 0.0005 probe), and the A13 cylinder-continuity attribution (deep window 1.0: does the white
interval continue below its 0.22-window bottom into stock from below the u10 cylinder end Z 7.923?).
Usage: r3s_list.py P4 --host K --units U --layout L --seats S --gjoint-log G [--plate N] --out JSON"""
import argparse
import json
import sys
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1")
sys.dont_write_bytecode = True
sys.path.insert(0, str(R / "challenger-r3"))
import r3_stock as r  # noqa: E402  (unchanged challenger script; main() not executed)
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402
import zipfile  # noqa: E402

m = r.m
ZCYL = 7.923
AXIS = {"BR-stand": (148.0, 10.528), "BL-stand": (148.0, -10.528)}


def runs(p, cap, pts, axis):
    off = np.arange(-100, 101) * .0005
    d = np.zeros((len(off), 2)); d[:, axis] = off
    q = (pts[:, None, :] + d[None]).reshape(-1, 2)
    v = p.measure(q)[0].reshape(len(pts), -1)
    out = []
    for row in v:
        across = row > cap
        breaks = np.flatnonzero(~across)
        left = max((i for i in breaks if i < 100), default=-1)
        right = min((i for i in breaks if i > 100), default=len(off))
        out.append(round((right - left - 1) * .0005, 4))
    return out


def deep(p, pts):
    keep = p.window_depth
    p.window_depth = 1.0
    try:
        val, w, h, missing, sat, valid = p.measure(pts)
    finally:
        p.window_depth = keep
    return w, sat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("p4", type=Path)
    ap.add_argument("--plate", type=int, default=4)
    ap.add_argument("--host", type=Path, required=True)
    for n in ("units", "layout", "seats", "gjoint-log", "out"):
        ap.add_argument("--" + n, type=Path, required=True)
    a = ap.parse_args()
    a.host_registration = m.GJ.P1F
    a.xy_step, a.cap, a.outer_band, a.window_depth, a.a12 = .005, .600, 0., .22, True
    raw = r.plate_bytes(a.p4, a.plate)
    host_raw = r.plate_bytes(a.host, 1)
    assert r.plate_bytes(a.host_registration, 1) == host_raw
    with zipfile.ZipFile(a.host_registration) as z:
        _, _, ob = m.groups(z)
        translation = m.tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    gear, host = r.parse(raw), r.parse(host_raw, 22)
    air = m.UA9.air_tris()
    res = {}
    for unit in ("BR-stand", "BL-stand"):
        p = r.Probe(a, unit, gear, host, translation, air)
        pin = np.array([147.65928, 9.3345] if unit.startswith("BR") else [147.797, -9.344])
        xmin, ymin, xmax, ymax = p.domain.bounds
        step, rad = a.xy_step, .025
        span = np.arange(-int(np.ceil(rad / step)), int(np.ceil(rad / step)) + 1) * step
        dx, dy = np.meshgrid(span, span)
        disc = dx ** 2 + dy ** 2 <= rad ** 2 + 1e-12
        rows = []
        for phase in (pin % step, (pin + step / 2) % step):
            xs = np.arange(np.floor(xmin / step) * step + phase[0], xmax + step, step)
            ys = np.arange(np.floor(ymin / step) * step + phase[1], ymax + step, step)
            x, y = np.meshgrid(xs, ys)
            xy = np.c_[x.ravel(), y.ravel()]
            val, w, h, missing, sat, valid = p.measure(xy)
            over = np.isfinite(val) & (val > a.cap)
            stable = ndimage.binary_erosion(over.reshape(x.shape), structure=disc).ravel()
            if stable.any():
                pitch = step / 2
                v = np.arange(-int(np.ceil(rad / pitch)), int(np.ceil(rad / pitch)) + 1) * pitch
                gx, gy = np.meshgrid(v, v)
                offs = np.c_[gx.ravel(), gy.ravel()]
                offs = offs[np.sum(offs ** 2, axis=1) <= rad ** 2 + 1e-12]
                for batch in np.array_split(np.flatnonzero(stable), max(1, (int(stable.sum()) + 63) // 64)):
                    more = p.measure((xy[batch, None, :] + offs).reshape(-1, 2))[0].reshape(len(batch), -1)
                    stable[batch] = np.all(more > a.cap, axis=1)
            ix = np.flatnonzero(over)
            pts = xy[ix]
            pts_list = []
            if len(ix):
                # transverse runs for every filtered point; for counted points only the strongest (cost)
                filt = ~stable[ix]
                wy = np.full(len(ix), np.nan); wx = np.full(len(ix), np.nan)
                sel = np.flatnonzero(filt)
                if len(sel) > 200:  # broad mutant rims only: runs for the 200 strongest filtered points
                    sel = sel[np.argsort(-val[ix][sel])[:200]]
                if len(sel):
                    wy[sel] = runs(p, a.cap, pts[sel], 1)
                    wx[sel] = runs(p, a.cap, pts[sel], 0)
                cnt = np.flatnonzero(~filt)
                if len(cnt):
                    top = cnt[np.argsort(-val[ix][cnt])[:5]]
                    wy[top] = runs(p, a.cap, pts[top], 1)
                    wx[top] = runs(p, a.cap, pts[top], 0)
                dw, dsat = deep(p, pts)
                ax = np.array(AXIS[unit])
                for k, j in enumerate(ix):
                    cont = bool(dsat[k] or (np.isfinite(dw[k]) and dw[k] < w[j] - 1e-6 and dw[k] < ZCYL))
                    pts_list.append(dict(
                        xy=[round(float(v), 5) for v in xy[j]], r3=round(float(val[j]), 4),
                        white_bottom=round(float(w[j]), 4), host_bottom=round(float(h[j]), 4),
                        counted=bool(stable[j]),
                        y_run=None if np.isnan(wy[k]) else float(wy[k]),
                        x_run=None if np.isnan(wx[k]) else float(wx[k]),
                        deep_white_bottom=None if not np.isfinite(dw[k]) else round(float(dw[k]), 4),
                        deep_window_saturated=bool(dsat[k]),
                        cylinder_continuous=cont,
                        r_from_cyl_axis=round(float(np.hypot(*(xy[j] - ax))), 4)))
            rows.append(dict(phase=phase.tolist(), raw_over_cap=int(over.sum()), counted_over_cap=int(stable.sum()),
                             points=pts_list))
        res[unit] = rows
    a.out.write_text(json.dumps(dict(p4=str(a.p4), plate=a.plate, units=res), indent=1))
    worst_f, worst_c, ncnt_attr = 0., 0., 0
    for unit, rows in res.items():
        for ph, row in enumerate(rows):
            for q in row["points"]:
                tag = "COUNTED" if q["counted"] else "filtered"
                print(f"{unit} phase{ph} {tag} xy {q['xy']} r3 {q['r3']:.4f} wb {q['white_bottom']:.4f} hb {q['host_bottom']:.4f} "
                      f"y_run {q['y_run']} x_run {q['x_run']} deep_wb {q['deep_white_bottom']} sat {q['deep_window_saturated']} "
                      f"cyl_cont {q['cylinder_continuous']} r_axis {q['r_from_cyl_axis']}")
                runw = max(q["y_run"] or 0, 0)
                if q["counted"]:
                    worst_c = max(worst_c, runw)
                    if not q["cylinder_continuous"]:
                        ncnt_attr += 1
                elif not q["cylinder_continuous"]:
                    worst_f = max(worst_f, runw)
    print(f"SUMMARY counted_over_cap(after cylinder attribution) {ncnt_attr}; widest filtered non-cylinder Y run {worst_f:.4f} (<= 0.02); "
          f"widest counted Y run {worst_c:.4f}")


if __name__ == "__main__":
    main()
