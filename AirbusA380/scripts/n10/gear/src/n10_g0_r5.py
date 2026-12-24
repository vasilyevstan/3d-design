#!/usr/bin/env python3
"""N10 G0 run5: evidence re-run on the run4 DEPOSITS (no geometry change, no re-slice; sha-proven).

Reader fixes over n10_g0_screen.stopfree:
  G-FREE  front-up sweep to 60 deg on the whole bogie (wide clip); every row is a measured first-contact angle with the
          touching features named, or the literal text "no contact to 60.00"; a blocked pose reports its overlap.
  G-STOP  +0.30 pad control: measured hang plus the interference (overlap depth/area) at the candidate's hang angle.
  G-STOP-C / G-STOP-RING  centred seat and the 12-direction play ring gated at ruled +-1.0, plus the stop-trim re-tune
          table (tail deposit rotated about the eye) and the minimum arm / maximum seat play that would fit.
usage: n10_g0_r5.py RUN4_DIR RUN5_DIR [--also RUN2_DIR,RUN3_DIR]   (exit 1 on any gate fail or passing control)
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n10_g0_geom as G                      # noqa: E402
import n10_g0_screen as S                    # noqa: E402

FREE_SWEEP = 60.0
WIDE = Polygon([(-16, -9), (16, -9), (16, 12), (-16, 12)])
RUN4_3MF = "637c1514b308357699130e5c8f5c80719285e8414b6e77363d2b3345fe2db5c3"
RUN4_P1 = "50698e535272a55ef99601a321102fdf8f6f187deff5fbd1d02f44eb8f0e5b8d"
ROOT = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear")


def log(msg):
    line = "g0r5 %s %s" % (time.strftime("%H:%M"), msg)
    print(line, flush=True)
    with open(ROOT / "progress.log", "a") as f:
        f.write(line + "\n")


def prep(bog, piv_b, clip):
    b = bog.difference(Point(piv_b).buffer(1.9))
    b = affinity.translate(b, -piv_b[0], -piv_b[1])
    return b.intersection(clip).simplify(0.002)


def place(bp, a, eye, seat):
    return affinity.translate(affinity.rotate(bp, a, origin=(0, 0)), eye[0] + seat[0], eye[1] + seat[1])


def width(q):
    """penetration depth = diameter of the largest circle inside the overlap (pole of inaccessibility)."""
    from shapely.ops import polylabel
    c = polylabel(q, tolerance=0.0005)
    return 2.0 * float(q.exterior.distance(c))


def overlap(bp, pad, a, eye, seat):
    ix = place(bp, a, eye, seat).intersection(pad)
    parts = [q for q in sh.get_parts(ix) if q.area > 1e-6]
    return ix, float(ix.area), (max(width(q) for q in parts) if parts else 0.0)


def first_contact(bp, pad, eye, seat, lo, hi, direction, step=0.5):
    hit = lambda a: place(bp, a, eye, seat).intersection(pad).area > 1e-6
    if hit(lo):
        return lo, True
    a = lo
    while (a - hi) * direction < 0:
        b = a + step * direction
        if (b - hi) * direction > 0:
            b = hi
        if hit(b):
            x0, x1 = a, b
            for _ in range(14):
                m = (x0 + x1) / 2
                if hit(m): x1 = m
                else: x0 = m
            return x1, False
        a = b
    return None, False


def ctx(meta, layers, fr, aname, bname, pname, pk):
    p = meta[aname]["params"]
    piv_b = S.to_b(meta, aname, [fr["axle_centre"]])[0]
    ec = np.array(fr["eye_centre"]); eye = np.array([ec[0] - meta[pname]["cx"], -(ec[1] - meta[pname]["cy"])])
    c = max(fr["eye_r_mean"] - fr["axle_r_mean"], 0.0)
    down = np.array([math.sin(math.radians(G.PITCH)), -math.cos(math.radians(G.PITCH))])
    seats = dict(centred=np.zeros(2), hang=c * down, table=-c * down)
    halves = {n: prep(S.proj_halves(meta, layers, [n], pk), piv_b, WIDE) for n in (aname, bname)}
    return dict(p=p, piv_b=piv_b, eye=eye, c=c, seats=seats, halves=halves,
                bog=prep(S.proj_halves(meta, layers, [aname, bname], pk), piv_b, WIDE),
                bog_raw=S.proj_halves(meta, layers, [aname, bname], pk), pad=S.proj_paddle(meta, layers, pname))


def paddle_feature(p, pt):
    th = math.radians(G.stop_geo(p))
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    L, lo, hi = p["arm"] + p["pad_len"] + 0.40, -p["d"], -p["d"] + p["tail_t"]
    comp = {"stop tail": Polygon([lo * n, L * u + lo * n, L * u + hi * n, hi * n]),
            "eye boss": Point(0, 0).buffer(p["boss_d"] / 2),
            "dog-leg bar": LineString([(0, 0), (-p["pin_off"], p["strut_dz"]), (-p["pin_off"], p["strut_dz"] + 1.5)]).buffer(
                p["bar_w"] / 2, cap_style="flat", join_style="round").difference(Point(0, 0).buffer(p["boss_d"] / 2))}
    return min(comp, key=lambda k: comp[k].distance(Point(pt)))


def bogie_feature(p, pt_b):
    xa = [a - p["pin_off"] for a in p["axles"]]
    zlo, zhi = p["band"]; x_end = p["arm"] + p["pad_len"] + 0.20
    comp = {"pivot disc r%.2f" % p["piv_r"]: Point(0, 0).buffer(p["piv_r"]),
            "beam band": box(xa[0], zlo, xa[-1], zhi),
            "stop pad": box(p["arm"], -p["d"] - 1.10, p["arm"] + p["pad_len"], -p["d"] + p["pad_extra"]),
            "tail box": box(min(xa[-1], 0.0), -p["d"] - 1.10, x_end, -p["d"] + 0.40)}
    comp.update({"hub disc x%.2f" % x: Point(x, 0).buffer(p["hub_r"]) for x in xa})
    return min(comp, key=lambda k: comp[k].distance(Point(pt_b)))


def free_row(C, k, ctl=False):
    """Measured front-up freedom past level for one seat; never returns a sweep bound as a number."""
    p, seat, eye = C["p"], C["seats"][k], C["eye"]
    a, at0 = first_contact(C["bog"], C["pad"], eye, seat, 0.0, -FREE_SWEEP, -1)
    row = dict(seat=k)
    if at0:
        _, area, depth = overlap(C["bog"], C["pad"], 0.0, eye, seat)
        hit = lambda x: place(C["bog"], x, eye, seat).intersection(C["pad"]).area > 1e-6
        af = next((float(x) for x in np.arange(0.5, p["stop"] + 10.01, 0.5) if not hit(x)), None)
        row.update(status="blocked at level", level_overlap_area=area, level_overlap_depth=depth, free_pose=af)
        if af is not None:
            ac, _ = first_contact(C["bog"], C["pad"], eye, seat, af, -FREE_SWEEP, -1)
            row.update(free=-ac, contact_angle=ac)
        else:
            row.update(free=None, note="no free pose 0..%.1f" % (p["stop"] + 10))
        a = row.get("contact_angle", 0.0)
    elif a is None:
        row.update(status="no contact to %.2f" % FREE_SWEEP, free=None)
        return row
    else:
        row.update(status="first contact", free=-a, contact_angle=a)
    ix, area, depth = overlap(C["bog"], C["pad"], a, eye, seat)
    if ix.area > 0:
        cen = np.array(ix.centroid.coords[0])
        pb = np.array(affinity.rotate(Point(cen - eye - seat), -a, origin=(0, 0)).coords[0]) + C["piv_b"]
        who = [n for n, hb in C["halves"].items() if place(hb, a, eye, seat).intersection(C["pad"]).area > 1e-6]
        row.update(contact_body=(cen - eye).tolist(), contact_b=pb.tolist(),
                   feature="paddle %s on %s %s (b x %.2f z %.2f)" % (paddle_feature(p, cen - eye), "+".join(who) or "bogie",
                                                   bogie_feature(p, pb), pb[0], pb[1]))
    return row


def free_text(rows):
    out = []
    for r in rows:
        if r["status"].startswith("no contact"):
            out.append("%s no contact to %.2f" % (r["seat"], FREE_SWEEP))
        elif r["status"] == "first contact":
            out.append("%s %.2f" % (r["seat"], r["free"]))
        else:
            out.append("%s %s (level overlap %.3f mm depth, %.3f mm2)" % (
                r["seat"], "%.2f" % r["free"] if r["free"] is not None else "blocked", r["level_overlap_depth"],
                r["level_overlap_area"]))
    return ", ".join(out)


def stops(meta, layers, fr, aname, bname, pname, pk, rot=0.0):
    """Hang/centred/table + 12-direction ring with S.contact_angle (run4 reader); rot = tail deposit rotation (deg)."""
    C = ctx(meta, layers, fr, aname, bname, pname, pk)
    pad = C["pad"]
    if rot:
        e = C["eye"]; tail = pad.intersection(box(e[0] + 3.0, -20, 40, 20))
        pad = sh.union_all([pad.difference(box(e[0] + 3.0, -20, 40, 20)), affinity.rotate(tail, rot, origin=tuple(e))])
    p, c = C["p"], C["c"]
    ca = lambda seat, w=None: S.contact_angle(C["bog_raw"], pad, C["piv_b"], C["eye"], seat, 0.0, p["stop"] + 10, +1, w)[0]
    contact = {}
    st = {k: ca(v, contact.setdefault(k, {})) for k, v in C["seats"].items()}
    ring = [ca(c * np.array([math.cos(t), math.sin(t)])) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    return C, st, contact, [min(ring), max(ring)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run4", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--also", default="")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sha3 = hashlib.sha256((a.run4 / "sliced.3mf").read_bytes()).hexdigest()
    meta = json.loads((a.run4 / "objects.json").read_text())
    shaobj = hashlib.sha256((a.run4 / "objects.json").read_bytes()).hexdigest()
    sha, layers, mass = S.read_deposits(a.run4, meta)
    same = sha3 == RUN4_3MF and sha == RUN4_P1
    log("run5 evidence re-run on run4 deposits: sliced.3mf %s plate_1 %s objects.json %s -> %s" % (
        sha3[:12], sha[:12], shaobj[:12], "UNCHANGED (= run4 report)" if same else "CHANGED"))
    if not same:
        sys.exit(2)
    lines, fails, res = [], 0, dict(sliced_3mf_sha256=sha3, p1_sha256=sha, objects_json_sha256=shaobj, deposits_from=str(a.run4))

    def gate(name, ok, txt):
        nonlocal fails
        s = "GATE %s %s %s" % (name, "PASS" if ok else "FAIL", txt); lines.append(s); print(s, flush=True)
        if not ok: fails += 1

    def ctl(name, passed, txt):
        nonlocal fails
        s = "CONTROL %s %s %s" % (name, "PASSED (BAD)" if passed else "NEGATIVE CONTROL OK", txt); lines.append(s); print(s, flush=True)
        if passed: fails += 1

    pk = {n: S.top_at(layers[n], (meta[n]["cx"], meta[n]["cy"] + meta[n]["s"] * -1.95)) for n in meta if meta[n]["kind"] == "half"}
    for gear in "WB":
        g = gear + "R"; A, B, P = f"{gear}-A", f"{gear}-B", f"{gear}-P"
        ok, fr = S.fit(meta, layers, P, A, B)
        gate(f"G-FIT {g} eye {fr['eye_d']:.2f}", ok, "radial %.3f..%.3f (0.08-0.20) axial/side %.3f (0.08-0.25)" % (
            fr["radial_cons"], fr["radial_upper"], fr["axial_side"]))
        okc, frc = S.fit(meta, layers, f"{gear}-P-fitctl250", A, B)
        ctl(f"G-FIT {g} eye 2.50", okc, "radial %.3f..%.3f" % (frc["radial_cons"], frc["radial_upper"]))
        okcap, cr = S.capture(meta, layers, P)
        gate(f"G-CAP {g}", okcap, "closed eye on %d/%d layers, escape directions %d" % (
            sum(l["closed"] for l in cr["layers"]), len(cr["layers"]), cr["escape_dirs_total"]))
        okcc, crc = S.capture(meta, layers, f"{gear}-P-capctl")
        ctl(f"G-CAP {g} eye cut open 1.0", okcc, "closed on %d/%d layers, escape directions %d" % (
            sum(l["closed"] for l in crc["layers"]), len(crc["layers"]), crc["escape_dirs_total"]))
        okr, ctl_r, rr = S.bias(meta, mass, fr, A, B)
        gate(f"G-R {g} pin 2.10", okr, "b %.3f h %.3f p %.3f r %.3f -> R(%.1f) %.2f R(0) %.2f" % (
            rr["b"], rr["h"], rr["p"], rr["r"], rr["alpha_world"], rr["R_world"], rr["R_level"]))
        ctl(f"G-R {g} CG moved under the pin", ctl_r, "R(%.1f) %.2f R(0) %.2f" % (rr["alpha_world"], rr["ctl_R_world"], rr["ctl_R_level"]))
        # G-STOP: hang (run4 gate), centred, ring
        C, st, contact, ring = stops(meta, layers, fr, A, B, P, pk)
        p, ruled = C["p"], C["p"]["stop"]
        inb = lambda x: abs(x - ruled) <= 1.0
        ch = contact["hang"]
        gate(f"G-STOP {g}", inb(st["hang"]), "hang %.2f deg body (ruled %.1f +-1.0; world %.2f; CAD %.2f), contact arm %.2f" % (
            st["hang"], ruled, st["hang"] - G.PITCH, G.stop_geo(p), ch["arm"]))
        gate(f"G-STOP-C {g}", inb(st["centred"]), "centred %.2f deg (ruled %.1f +-1.0, miss %+.2f)" % (
            st["centred"], ruled, st["centred"] - ruled))
        wid = ring[1] - ring[0]
        gate(f"G-STOP-RING {g}", ring[0] >= ruled - 1.0 and ring[1] <= ruled + 1.0,
             "ring [%.2f, %.2f] width %.2f deg (band %.1f..%.1f width 2.00; seat play c %.3f, arm %.2f, 2c/arm %.2f deg)" % (
                 ring[0], ring[1], wid, ruled - 1, ruled + 1, C["c"], ch["arm"], math.degrees(2 * C["c"] / ch["arm"])))
        # G-STOP control: +0.30 stock on the pad
        ctlA = f"{gear}-A-stopctl"
        _, frC = S.fit(meta, layers, P, ctlA, B)
        Cc, stc, cc, ringc = stops(meta, layers, frC, ctlA, B, P, pk)
        _, ar, dp = overlap(Cc["bog"], Cc["pad"], st["hang"], Cc["eye"], Cc["seats"]["hang"])
        _, ar0, dp0 = overlap(C["bog"], C["pad"], st["hang"], C["eye"], C["seats"]["hang"])
        ctl(f"G-STOP {g} +0.30 stock on the pad", inb(stc["hang"]),
            "hang %.2f deg (ruled %.1f +-1.0, miss %+.2f), contact arm %.2f; interference at the candidate hang %.2f: "
            "depth %.3f mm area %.3f mm2 (candidate %.3f / %.3f)" % (stc["hang"], ruled, stc["hang"] - ruled, cc["hang"]["arm"],
                                                                     st["hang"], dp, ar, dp0, ar0))
        ctl(f"G-STOP-C {g} +0.30 stock on the pad", inb(stc["centred"]), "centred %.2f deg (miss %+.2f)" % (stc["centred"], stc["centred"] - ruled))
        ctl(f"G-STOP-RING {g} +0.30 stock on the pad", ringc[0] >= ruled - 1 and ringc[1] <= ruled + 1,
            "ring [%.2f, %.2f]" % tuple(ringc))
        # G-FREE (measured first contact, 60 deg sweep)
        rows = [free_row(C, k) for k in ("centred", "hang", "table")]
        meas = [r["free"] for r in rows if r["free"] is not None]
        nocon = all(r["status"].startswith("no contact") for r in rows)
        fmin = min(meas) if meas else None
        okf = (nocon or (fmin is not None and fmin >= 3.0 and all(r["free"] is not None or r["status"].startswith("no contact") for r in rows)))
        feat = sorted({r.get("feature") for r in rows if r.get("feature")})
        gate(f"G-FREE {g}", okf, "front-up past level: %s; first contact: %s; sweep 0..-%.0f deg, whole bogie" % (
            free_text(rows), "; ".join(feat) if feat else "none to %.0f deg" % FREE_SWEEP, FREE_SWEEP))
        _, frF = S.fit(meta, layers, P, f"{gear}-A-freectl", B)
        CF = ctx(meta, layers, frF, f"{gear}-A-freectl", B, P, pk)
        rowsF = [free_row(CF, k) for k in ("centred", "hang", "table")]
        measF = [r["free"] for r in rowsF if r["free"] is not None]
        passF = bool(measF) and min(measF) >= 3.0 and len(measF) == 3
        ctl(f"G-FREE {g} slot closed at level", passF, "front-up past level: %s; contact: %s" % (
            free_text(rowsF), "; ".join(sorted({r.get("feature") for r in rowsF if r.get("feature")}))))
        # stop-trim re-tune table (proxy: tail deposit rotated about the eye centre by the trim change)
        lo, hi, cen = ring[0], ring[1], st["centred"]
        win = (ruled - 1 - lo, ruled + 1 - hi)
        tab = []
        for lab, d in (("run4", 0.0), ("centred on ruled", ruled - cen), ("ring mid on ruled", ruled - (lo + hi) / 2),
                       ("centred+hang balanced", (max(ruled - 1 - cen, ruled - 1 - st["hang"]) + min(ruled + 1 - cen, ruled + 1 - st["hang"])) / 2)):
            if d == 0.0:
                s2, r2 = st, ring
            else:
                _, s2, _, r2 = stops(meta, layers, fr, A, B, P, pk, rot=d)
            tab.append(dict(label=lab, d_trim=d, cad=G.stop_geo(p) + d, centred=s2["centred"], hang=s2["hang"], lo=r2[0], hi=r2[1],
                            c_ok=inb(s2["centred"]), h_ok=inb(s2["hang"]), r_ok=r2[0] >= ruled - 1 and r2[1] <= ruled + 1))
        arm = ch["arm"]
        arm_min = arm * wid / 2.0
        c_max = C["c"] * 2.0 / wid
        cons_at = fr["radial_cons"] - (C["c"] - c_max)
        xa_aft = p["axles"][-1] - p["pin_off"]
        tyre_end = xa_aft + G.TYRE["d"] / 2
        cad_arm_min = p["arm"] + (arm_min - arm)            # pad moved aft by the contact-arm deficit
        x_end_min = cad_arm_min + p["pad_len"] + 0.20
        tail_box = box(cad_arm_min, -p["d"] - 1.10, x_end_min, -p["d"] + 0.40)
        beyond = tail_box.difference(Point(xa_aft, 0).buffer(G.TYRE["d"] / 2, 64))
        res[g] = dict(stop=st, contact=contact, ring=ring, width=wid, c=C["c"], arm=arm, ctl=dict(stop=stc, ring=ringc, interference_depth=dp,
                      interference_area=ar, candidate_depth=dp0), free=rows, free_ctl=rowsF, retune=tab, trim_window=win,
                      arm_min=arm_min, cad_arm_min=cad_arm_min, c_max=c_max, cons_at_cmax=cons_at, tyre_end=tyre_end, arm_min_tail_end=x_end_min,
                      shows_beyond_tyre=None if beyond.is_empty else [beyond.bounds[0] - tyre_end if beyond.bounds[0] > tyre_end else 0.0,
                                                                     beyond.bounds[2] - tyre_end, beyond.area])
        print("RETUNE %s (ruled %.1f, band %.1f..%.1f; proxy = run4 tail deposit rotated about the eye):" % (g, ruled, ruled - 1, ruled + 1))
        print("  %-24s %7s %6s %8s %6s %13s %4s %4s %4s" % ("row", "dtrim", "CAD", "centred", "hang", "ring", "C", "H", "RING"))
        for t in tab:
            print("  %-24s %+7.2f %6.2f %8.2f %6.2f [%5.2f,%5.2f] %4s %4s %4s" % (
                t["label"], t["d_trim"], t["cad"], t["centred"], t["hang"], t["lo"], t["hi"],
                *("ok" if t[k] else "MISS" for k in ("c_ok", "h_ok", "r_ok"))))
        sb = res[g]["shows_beyond_tyre"]
        print("  concealment at min arm: CAD pad %.2f..%.2f, beam tail end %.2f vs aft tyre end %.2f aft of the pin -> %s" % (
            cad_arm_min, cad_arm_min + p["pad_len"], x_end_min, tyre_end,
            "hidden inside the aft tyre disc" if sb is None else "shows %.2f..%.2f mm behind the aft tyre (%.2f..%.2f m full size)" % (
                max(cad_arm_min - tyre_end, 0.0), x_end_min - tyre_end, max(cad_arm_min - tyre_end, 0.0) * 0.2, (x_end_min - tyre_end) * 0.2)))
        print("  ring trim window [%+.2f, %+.2f] -> %s; width %.2f > 2.00 -> no trim fits the ring; min arm %.2f (now %.2f) "
              "or max seat play c %.3f (now %.3f; conservative radial then %.3f vs G-FIT floor 0.080)" % (
                  win[0], win[1], "EMPTY" if win[0] > win[1] else "open", wid, arm_min, arm, c_max, C["c"], cons_at))
    res["lines"] = lines; res["fails"] = fails
    (a.out / "g0r5-results.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "g0r5-lines.txt").write_text("\n".join(lines) + "\nG0 run5 %s: %d failures\n" % ("PASS" if not fails else "FAIL", fails))
    for l in lines:
        log(l)
    print("G0 run5 %s: %d failures" % ("PASS" if not fails else "FAIL", fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
