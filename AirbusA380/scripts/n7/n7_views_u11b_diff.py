"""N7 u11b views: differences for the critic, u10 as-seated vs u11b as-seated (A13 = u11 + changes 1-4: BR/BL-stand only), and the WLG/NLG
zero-diff check. A u11b copy of n7_views_u11_diff.py (u10 -> u11 there; itself a copy of n7_views_u10_diff.py).
usage: python3 n7_views_u11b_diff.py VIEWS_DIR U10_VIEWS_DIR U11_SEATED U10_SEATED U11_DESIGN U10_DESIGN U9_DESIGN [MUT_DZ]
Reads VIEWS_DIR/raw (u11b as-seated 'after' and published N6 'before'), VIEWS_DIR/diff-u10/raw (u10 as-seated through this
pipeline), VIEWS_DIR/diff-u10-at-u11b-seats/raw (u10 design units at the u11b seats), the BLG-hidden renders
VIEWS_DIR/iso-u11b/raw, VIEWS_DIR/diff-u10/iso/raw and VIEWS_DIR/iso-mut/raw, U10_VIEWS_DIR/raw and U10_VIEWS_DIR/diff-u9/raw
(u9 as-seated, == views-u9). Changed pixel = differs by more than 8/255 in any channel.
- diff-u10.json + diff-u10.log: every raw render of this run vs the same file in U10_VIEWS_DIR/raw.
  GATE BEFORE: every 'before' render (30, AMS and grey) 0 px vs views-u10 (the published N6 re-renders unchanged).
  GATE U10-CONTROL: every diff-u10 render (30) 0 px vs views-u10/raw 'after' (the boards' left side is the views-u10 u10).
  NEGATIVE CONTROL: the same detector on owner-cam before vs after (D15 vs D5 pose) must report > 0 px.
- diff-split.json: per shot, seat = u10 at the u10 seats vs u10 at the u11b seats; u11b geometry = u10 vs u11b, both at the u11b
  seats; total = u10 as-seated vs u11b as-seated. GATE SEAT-ZERO (only when the u10 and u11b seats are equal): seat 0 px.
- units-vs-u10.log: per unit and colour, u11b vs u10 design and as-seated meshes (vertex count, bbox, where the mesh changed).
- wn-zero.json + wn-zero.log + diff-u10-u11b-wlg-nlg-zero-{ams,grey}.png: WLG/NLG zero-diff check (A12 s0, A13: N, WR, WL frozen).
  GATE WN-UNITS-ZERO: every N/WR/WL parts npz (stand and table) sha256-identical u11b vs u10 design and no file added or
  removed; units.json entries identical; seats (applied dz) identical; as-seated stand meshes identical (v and f arrays).
  CONTROL: the same comparator on the u9 WR/WL-stand white (changed in u10, A10 STAY 1) must report a change.
  GATE WN-PIXEL-ZERO: BLG-hidden renders (stand-wlg, stand-wlg-side, stand-nlg, stand-nlg-side; AMS and grey) u11b vs u10
  0 px each, and the full stand-nlg / stand-nlg-side renders vs views-u10 0 px each.
  CONTROL: the same BLG-hidden renders with 'N7 WL-stand white' and 'N7 N-stand white' moved MUT_DZ mm along body z (in
  memory) must differ from u11b (> 0 px) in every shot and mode.
- diff-u10-u11b-blg-{ams,grey}.png: rows = close-up / side close-up; columns = u10 as-seated | u11b as-seated | difference
  (red over the dimmed u11b render). If the seats differ, also diff-u10s11b-u11b-blg-*: u10 at the u11b seats | u11b | difference.
- strip-u9-u10-u11b-blg-top-{ams,grey}.png (A13 views = A12 s3): u9 | u10 | u11b as-seated, same crop at the BLG top (crop = the top of
  the u10 -> u11b change box in each shot, padded; shown 2x nearest-neighbour), close-up and side close-up.
- diff-boards.json holds the counts. Exit 1 if a gate fails or a negative control passes."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

V, V10, U11S, U10S, U11D, U10D, U9D = (Path(x) for x in sys.argv[1:8])
MUT_DZ = float(sys.argv[8]) if len(sys.argv) > 8 else 0.05
SU = json.load(open(V/"seats-used.json"))
L10, L10S = V/"diff-u10", V/"diff-u10-at-u11b-seats"
ISO11, ISO10, ISOM = V/"iso-u11b"/"raw", L10/"iso"/"raw", V/"iso-mut"/"raw"
U9R = V10/"diff-u9"/"raw"
FT = "/System/Library/Fonts/Helvetica.ttc"
f22, f18 = ImageFont.truetype(FT, 22), ImageFont.truetype(FT, 18)
TH = 8
U = ("N", "WR", "WL", "BR", "BL")
WN = ("N", "WR", "WL")
ISO = ("stand-wlg", "stand-wlg-side", "stand-nlg", "stand-nlg-side")
MODES = ("ams", "grey")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def changed(a, b):
    a, b = np.asarray(Image.open(a).convert("RGB"), int), np.asarray(Image.open(b).convert("RGB"), int)
    if a.shape != b.shape:
        return None
    return (np.abs(a-b) > TH).any(axis=2)


def npx(a, b):
    if not (Path(a).exists() and Path(b).exists()):
        return -2
    m = changed(a, b)
    return -1 if m is None else int(m.sum())


ok, lines, D10 = True, [], {}
# ---- 1. this run vs views-u10 (raw renders, AMS and grey)
for p in sorted((V/"raw").glob("*.png")):
    q = V10/"raw"/p.name
    if not q.exists():
        continue
    m = changed(p, q)
    n = int(m.sum()) if m is not None else -1
    ys, xs = np.nonzero(m) if m is not None and n > 0 else ([], [])
    bb = [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))] if n > 0 else None
    D10[p.name] = dict(changed_px=n, frac=round(n/m.size, 5) if m is not None else None, bbox=bb)
    lines.append("%-42s vs views-u10 changed px %7d (%.3f%%) bbox %s" % (p.name, n, 100.0*n/m.size if m is not None else -1, bb))
nb = [k for k in D10 if "-before-" in k]
g_before = "PASS" if len(nb) == 30 and all(D10[k]["changed_px"] == 0 for k in nb) else "FAIL"
lines.append("GATE BEFORE (%d published-N6 'before' renders == views-u10, 0 px each): %s" % (len(nb), g_before))
ok &= g_before == "PASS"
# ---- u10 control renders == views-u10 'after'
C10 = {}
for p in sorted((L10/"raw").glob("*-after-*.png")):
    q = V10/"raw"/p.name
    C10[p.name] = npx(p, q)
    lines.append("%-42s u10 control vs views-u10 changed px %d" % (p.name, C10[p.name]))
g_u10 = "PASS" if len(C10) == 30 and all(v == 0 for v in C10.values()) else "FAIL"
lines.append("GATE U10-CONTROL (%d diff-u10 renders == views-u10 'after', 0 px each): %s" % (len(C10), g_u10))
ok &= g_u10 == "PASS"
nc = npx(V/"raw"/"owner-cam-before-ams.png", V/"raw"/"owner-cam-after-ams.png")
ctl = "NEGATIVE CONTROL OK" if nc > 0 else "CONTROL PASSED (BAD)"
lines.append("CONTROL detector on owner-cam before vs after (D15 vs D5): %d px -> %s" % (nc, ctl))
ok &= nc > 0
json.dump(dict(threshold=TH, against=str(V10/"raw"), shots=D10, before_gate=g_before, u10_control=C10, u10_control_gate=g_u10,
               detector_control=dict(pair="owner-cam before vs after (ams)", changed_px=nc, result=ctl)),
          open(V/"diff-u10.json", "w"), indent=1)
(V/"diff-u10.log").write_text("\n".join(lines)+"\n")
print("\n".join(lines))

# ---- 2. seat / geometry split (AMS)
s11 = SU["applied_dz"]
s10 = json.load(open(L10/"seats-used.json"))["applied_dz"]
s10s = json.load(open(L10S/"seats-used.json"))["applied_dz"] if (L10S/"seats-used.json").exists() else None
same_seats = all(abs(s10[u]-s11[u]) < 1e-9 for u in U)
SPL, slines, g_seat = {}, [], None
if s10s is not None and (L10S/"raw").exists():
    if any(abs(s10s[u]-s11[u]) > 1e-9 for u in U):
        raise SystemExit("diff-u10-at-u11b-seats seats %s != u11b seats %s" % (s10s, s11))
    for p in sorted((V/"raw").glob("*-after-ams.png")):
        k = p.name[:-len("-after-ams.png")]
        a10, a10s = L10/"raw"/p.name, L10S/"raw"/p.name
        SPL[k] = dict(seat_shift_px=npx(a10, a10s), u11b_geometry_px=npx(a10s, p), total_u10_to_u11b_px=npx(a10, p),
                      total_vs_views_u10_px=D10.get(p.name, {}).get("changed_px"))
        slines.append("SPLIT %-24s seat %6d  u11b geometry %6d  total %6d" % (k, SPL[k]["seat_shift_px"], SPL[k]["u11b_geometry_px"],
                                                                         SPL[k]["total_u10_to_u11b_px"]))
    if same_seats:
        g_seat = "PASS" if all(v["seat_shift_px"] == 0 for v in SPL.values()) else "FAIL"
        slines.append("GATE SEAT-ZERO (u10 and u11b seats equal, so the seat-only render must not change): %s" % g_seat)
        ok &= g_seat == "PASS"
    json.dump(dict(threshold=TH, seats_u10=s10, seats_u11b=s11, seats_equal=same_seats, seat_zero_gate=g_seat, shots=SPL),
              open(V/"diff-split.json", "w"), indent=1)
    print("\n".join(slines))
else:
    ok = False
    print("SPLIT missing diff-u10-at-u11b-seats -> FAIL")

# ---- 3. units: u11b vs u10 (design and as-seated)
ulog, uch, udet = [], {}, {}
for u in U:
    row = []
    for col in ("white", "alloy", "charcoal"):
        res = []
        for tag, A, Bd in (("design", U10D, U11D), ("seated", U10S, U11S)):
            a = np.asarray(np.load(A/"parts"/("%s-stand-%s.npz" % (u, col)))["v"], float)
            b = np.asarray(np.load(Bd/"parts"/("%s-stand-%s.npz" % (u, col)))["v"], float)
            same = a.shape == b.shape and float(np.abs(a-b).max()) < 1e-6
            bbd = float(np.abs(np.r_[a.min(0)-b.min(0), a.max(0)-b.max(0)]).max())
            res.append((tag, same, len(a), len(b), a.min(0), a.max(0), b.min(0), b.max(0), bbd, a, b))
        dsame = res[0][1]
        uch.setdefault(u, []).append(None if dsame else col)
        t = res[0]
        if dsame:
            row.append("%s same" % col)
        else:
            ka, kb = {tuple(p) for p in np.round(t[9], 4)}, {tuple(p) for p in np.round(t[10], 4)}
            gone = np.array(sorted(ka-kb)).reshape(-1, 3)
            new = np.array(sorted(kb-ka)).reshape(-1, 3)
            box = lambda q: ("x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(),
                                                                         q[:, 2].min(), q[:, 2].max())) if len(q) else "-"
            row.append("%s CHANGED (%d->%d verts; bbox z %.3f..%.3f -> %.3f..%.3f, bbox dev %.3f; u10-only %d verts in %s; "
                       "u11b-only %d verts in %s)" % (col, t[2], t[3], t[4][2], t[5][2], t[6][2], t[7][2], t[8], len(gone), box(gone),
                                                     len(new), box(new)))
        if res[1][1] != dsame:
            row[-1] += " [as-seated %s]" % ("same" if res[1][1] else "differs")
        udet[(u, col)] = row[-1]
    ulog.append("u11b vs u10 %s-stand: %s" % (u, "; ".join(row)))
(V/"units-vs-u10.log").write_text("\n".join(ulog)+"\n")
print("\n".join(ulog))

# ---- 4. WLG / NLG zero-diff check
wl, W = [], dict(mut_dz_mm=MUT_DZ, threshold=TH)


def unit_files(D, u):
    return sorted(p.name for p in (D/"parts").glob("%s-*.npz" % u))


def files_same(DA, DB, u):
    fa, fb = unit_files(DA, u), unit_files(DB, u)
    rows = {n: (n in fb and sha(DA/"parts"/n) == sha(DB/"parts"/n)) for n in fa}
    return rows, sorted(set(fb)-set(fa))


def arrays_same(DA, DB, u, col):
    za, zb = np.load(DA/"parts"/("%s-stand-%s.npz" % (u, col))), np.load(DB/"parts"/("%s-stand-%s.npz" % (u, col)))
    return all(k in zb and za[k].shape == zb[k].shape and np.array_equal(za[k], zb[k]) for k in ("v", "f"))


uj10, uj11 = json.load(open(U10D/"units.json")), json.load(open(U11D/"units.json"))
uu = {}
for u in WN:
    rows, extra = files_same(U10D, U11D, u)
    js = {k: uj10.get(k) == uj11.get(k) and uj10.get(k) is not None for k in ("%s-stand" % u, "%s-table" % u)}
    seat = abs(s10[u]-s11[u]) < 1e-12
    arr = {col: arrays_same(U10S, U11S, u, col) for col in ("white", "alloy", "charcoal")}
    good = len(rows) == 8 and all(rows.values()) and not extra and all(js.values()) and seat and all(arr.values())
    uu[u] = dict(files_sha256_identical=rows, files_added_in_u11b=extra, units_json_entries_identical=js,
                 seat_dz_u10=s10[u], seat_dz_u11b=s11[u], seat_identical=seat, as_seated_v_f_identical=arr,
                 result="ZERO" if good else "DIFFERS")
    wl.append("WN units %-2s: %d/%d parts npz sha256-identical (u11b adds %s), units.json %s, seat dz %+.3f/%+.3f %s, as-seated "
              "v+f %s -> %s" % (u, sum(rows.values()), len(rows), extra or "none", js, s10[u], s11[u], "same" if seat else "DIFFERS",
                                arr, uu[u]["result"]))
g_wnu = "PASS" if all(r["result"] == "ZERO" for r in uu.values()) else "FAIL"
ok &= g_wnu == "PASS"
cu = {}
for u in ("WR", "WL"):
    rows, _ = files_same(U9D, U11D, u)
    cu[u] = dict(white_npz_sha256_identical=rows.get("%s-stand-white.npz" % u),
                 white_v_f_identical=arrays_same(U9D, U11D, u, "white"))
c_wnu = "NEGATIVE CONTROL OK" if all(not r["white_npz_sha256_identical"] and not r["white_v_f_identical"] for r in cu.values()) \
    else "CONTROL PASSED (BAD)"
ok &= c_wnu == "NEGATIVE CONTROL OK"
binfo = {}
for u in ("BR", "BL"):
    rows, extra = files_same(U10D, U11D, u)
    binfo[u] = dict(changed_files=sorted(n for n, s in rows.items() if not s), files_added_in_u11b=extra,
                    units_json_stand_identical=uj10.get("%s-stand" % u) == uj11.get("%s-stand" % u))
wl.append("GATE WN-UNITS-ZERO (N/WR/WL u11b == u10: parts npz sha256, units.json entries, seats, as-seated v+f): %s" % g_wnu)
wl.append("CONTROL same comparator, u9 vs u11b WR/WL-stand white (A10 STAY 1 changed them): %s -> %s" % (cu, c_wnu))
wl.append("INFO BR/BL u10 -> u11b (A13 scope): %s" % binfo)
px, mut, full = {}, {}, {}
for shot in ISO:
    for mode in MODES:
        f = "%s-after-%s.png" % (shot, mode)
        px[f] = npx(ISO10/f, ISO11/f)
        mut[f] = npx(ISO11/f, ISOM/f)
        wl.append("WN pixels %-30s BLG hidden: u10 vs u11b %d px; control (WL/N white %+.3f mm) vs u11b %d px" % (f, px[f], MUT_DZ, mut[f]))
for shot in ("stand-nlg", "stand-nlg-side"):
    for mode in MODES:
        f = "%s-after-%s.png" % (shot, mode)
        full[f] = npx(V10/"raw"/f, V/"raw"/f)
        wl.append("WN pixels %-30s full render: u11b vs views-u10 %d px" % (f, full[f]))
hide = {m: npx(V/"raw"/("stand-wlg-after-%s.png" % m), ISO11/("stand-wlg-after-%s.png" % m)) for m in MODES}
wl.append("INFO stand-wlg full vs BLG-hidden (u11b): %s px (the BLG is in the WLG frame; hiding it removes the BR/BL change)" % hide)
g_wnp = "PASS" if len(px) == 8 and len(full) == 4 and all(v == 0 for v in list(px.values())+list(full.values())) else "FAIL"
c_wnp = "NEGATIVE CONTROL OK" if len(mut) == 8 and all(v > 0 for v in mut.values()) else "CONTROL PASSED (BAD)"
ok &= g_wnp == "PASS" and c_wnp == "NEGATIVE CONTROL OK"
wl.append("GATE WN-PIXEL-ZERO (BLG-hidden WLG/NLG close-ups u11b == u10, full NLG close-ups u11b == views-u10, 0 px each): %s" % g_wnp)
wl.append("CONTROL WL-stand white and N-stand white moved %+.3f mm along body z: every shot differs -> %s" % (MUT_DZ, c_wnp))
W.update(units=uu, units_gate=g_wnu, units_control=dict(u9_vs_u11b=cu, result=c_wnu), blg_info=binfo,
         pixels_blg_hidden_u10_vs_u11b=px, pixels_full_nlg_vs_views_u10=full, pixel_gate=g_wnp,
         pixel_control=dict(mutation="'N7 WL-stand white' and 'N7 N-stand white' %+.3f mm body z, BLG hidden, in memory" % MUT_DZ,
                            changed_px=mut, result=c_wnp), info_full_vs_blg_hidden_stand_wlg=hide)
json.dump(W, open(V/"wn-zero.json", "w"), indent=1)
(V/"wn-zero.log").write_text("\n".join(wl)+"\n")
print("\n".join(wl))

# ---- 5. boards
S, gap, hdr = 0.75, 12, 40
seat_txt = lambda d: "N %+.3f W %+.3f B %+.3f mm" % (d["N"], d["WR"], d["BR"]) if d else "?"
boards = {}


def red_over(Rr, m, w, h):
    dim = (np.asarray(Rr, float)*0.45+255*0.55).astype(np.uint8)
    dim[m] = (230, 30, 30)
    # the mask is thresholded after the resize so single changed pixels stay visible
    Dm = Image.fromarray(dim).resize((w, h), Image.LANCZOS)
    mm = np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 40
    da = np.asarray(Dm).copy()
    da[mm] = (230, 30, 30)
    return Image.fromarray(da)


def board(left_raw, left_lab, left_note, prefix, g, units, mode):
    rows = []
    for shot in ("stand-%s" % g, "stand-%s-side" % g):
        lp, rp = left_raw/("%s-after-%s.png" % (shot, mode)), V/"raw"/("%s-after-%s.png" % (shot, mode))
        L, Rr = Image.open(lp).convert("RGB"), Image.open(rp).convert("RGB")
        m = changed(lp, rp)
        n = int(m.sum())
        w, h = int(L.width*S), int(L.height*S)
        rows.append((shot, L.resize((w, h), Image.LANCZOS), Rr.resize((w, h), Image.LANCZOS), red_over(Rr, m, w, h), n, m.size))
        boards["%s%s-%s" % (prefix, shot, mode)] = dict(changed_px=n, frac=round(n/m.size, 5))
    w, h = rows[0][1].size
    notes = [
        "Left: %s. Middle: u11b as-seated (views-u11b/u11b-seated; seats %s, %s)." % (left_note, seat_txt(s11), SU["source_kind"]),
        "Both through the same pipeline (n7_blend_pose.py at D5, n7_views_u7_render.py, published rig-parented gear camera / world-level ortho 40), same crop.",
        "Right: red = pixel differs by more than %d/255 in any channel (left vs u11b), over the dimmed u11b render." % TH,
    ] + ["u11b vs u10 %s-stand %s" % (u, udet[(u, c)]) for u in units for c in ("white", "alloy", "charcoal")]
    ftr = 30 + 24*len(notes)
    cv = Image.new("RGB", (3*w+2*gap, len(rows)*(h+hdr)+ftr), (250, 250, 248))
    d = ImageDraw.Draw(cv)
    for r, (shot, a, b, c, n, tot) in enumerate(rows):
        y0 = r*(h+hdr)
        for i, (im, lab) in enumerate(((a, "%s  |  %s" % (left_lab, shot)), (b, "u11b as-seated  |  %s" % shot),
                                       (c, "difference: %d px (%.3f%%) > %d/255" % (n, 100.0*n/tot, TH)))):
            x0 = i*(w+gap)
            cv.paste(im, (x0, y0+hdr))
            d.text((x0+8, y0+9), lab, fill=(200, 30, 30) if i == 2 else (20, 20, 20), font=f22)
    y = len(rows)*(h+hdr)+6
    d.text((8, y), "%s vs u11b stand units, %s close-ups | %s | Workbench paint.sl + cavity, shadows OFF" % (
        left_lab, g.upper(), "AMS print colours" if mode == "ams" else "grey 0.62"), fill=(20, 20, 20), font=f18)
    for k, t in enumerate(notes):
        d.text((8, y+24*(k+1)), t[:330], fill=(60, 60, 60), font=f18)
    fp = V/("%s%s-%s.png" % ("diff-u10-u11b-" if not prefix else "diff-u10s11b-u11b-", g, mode))
    cv.save(fp)
    print("BOARD", fp.name, " ".join("%s %d px" % (r[0], r[4]) for r in rows))


for mode in MODES:
    board(L10/"raw", "u10 as-seated", "u10 as-seated (views-u10/u10-seated; seats %s, u10 G-JOINT absolute_offset)" % seat_txt(s10),
          "", "blg", ("BR", "BL"), mode)
    if not same_seats and (L10S/"raw").exists():
        board(L10S/"raw", "u10 at u11b seats", "u10 design units at the u11b seats (geometry change only; seats %s)" % seat_txt(s11),
              "geom:", "blg", ("BR", "BL"), mode)

# WLG/NLG zero board: u10 (BLG hidden) | u11b (BLG hidden) | difference | control difference
S2 = 0.5
for mode in MODES:
    rows = []
    for shot in ISO:
        f = "%s-after-%s.png" % (shot, mode)
        A, Bm, Cm = (Image.open(p/f).convert("RGB") for p in (ISO10, ISO11, ISOM))
        w, h = int(A.width*S2), int(A.height*S2)
        m0, m1 = changed(ISO10/f, ISO11/f), changed(ISO11/f, ISOM/f)
        rows.append((shot, A.resize((w, h), Image.LANCZOS), Bm.resize((w, h), Image.LANCZOS), red_over(Bm, m0, w, h),
                     red_over(Cm, m1, w, h), int(m0.sum()), int(m1.sum())))
    w, h = rows[0][1].size
    notes = ["WLG / NLG zero-diff (A12 s0, A13: N, WR, WL units, trims and seats frozen). BR/BL-stand hidden in all four columns "
             "(hide_render, in memory) so the BLG change does not enter the WLG frames.",
             "Columns: u10 as-seated | u11b as-seated | difference u10 vs u11b (red > %d/255) | control: u11b with 'N7 WL-stand white' and "
             "'N7 N-stand white' moved %+.3f mm along body z (in memory), difference vs u11b." % (TH, MUT_DZ),
             "GATE WN-UNITS-ZERO %s (N/WR/WL parts npz sha256-identical, units.json entries, seats, as-seated v+f). GATE WN-PIXEL-ZERO %s. "
             "Controls: units %s, pixels %s." % (g_wnu, g_wnp, c_wnu, c_wnp)]
    ftr = 30 + 24*len(notes)
    cv = Image.new("RGB", (4*w+3*gap, len(rows)*(h+hdr)+ftr), (250, 250, 248))
    d = ImageDraw.Draw(cv)
    for r, (shot, a, b, c, e, n0, n1) in enumerate(rows):
        y0 = r*(h+hdr)
        for i, (im, lab) in enumerate(((a, "u10 (BLG hidden) | %s" % shot), (b, "u11b (BLG hidden) | %s" % shot),
                                       (c, "u10 vs u11b: %d px" % n0), (e, "control %+.2f mm: %d px" % (MUT_DZ, n1)))):
            x0 = i*(w+gap)
            cv.paste(im, (x0, y0+hdr))
            d.text((x0+8, y0+9), lab, fill=(200, 30, 30) if i >= 2 else (20, 20, 20), font=f22)
            boards["wn-zero:%s-%s" % (shot, mode)] = dict(u10_vs_u11b_px=n0, control_px=n1)
    y = len(rows)*(h+hdr)+6
    d.text((8, y), "WLG / NLG close-ups | %s | Workbench paint.sl + cavity, shadows OFF | same cameras and crops as the boards" % (
        "AMS print colours" if mode == "ams" else "grey 0.62"), fill=(20, 20, 20), font=f18)
    for k, t in enumerate(notes):
        d.text((8, y+24*(k+1)), t[:330], fill=(60, 60, 60), font=f18)
    fp = V/("diff-u10-u11b-wlg-nlg-zero-%s.png" % mode)
    cv.save(fp)
    print("BOARD", fp.name, " ".join("%s %d/%d px" % (r[0], r[5], r[6]) for r in rows))

# A13 (A12 s3) strip: u9 | u10 | u11b as-seated at the BLG top (crop from the u10 -> u11b change box)
strips = {}
for mode in MODES:
    rows = []
    for shot in ("stand-blg", "stand-blg-side"):
        f = "%s-after-%s.png" % (shot, mode)
        m = changed(L10/"raw"/("%s-after-ams.png" % shot), V/"raw"/("%s-after-ams.png" % shot))
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            strips[shot] = None
            continue
        x0, x1, y0 = max(0, int(xs.min())-60), min(m.shape[1], int(xs.max())+60), max(0, int(ys.min())-60)
        y1 = min(m.shape[0], y0+max(300, min(420, int(ys.max())+60-y0)))
        box = (x0, y0, x1, y1)
        strips[shot] = dict(crop_xyxy=list(box), change_bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
        ims = [Image.open(p/f).convert("RGB").crop(box) for p in (U9R, L10/"raw", V/"raw")]
        ims = [im.resize((im.width*2, im.height*2), Image.NEAREST) for im in ims]
        rows.append((shot, ims))
    if not rows:
        continue
    w = max(im.width for _, ims in rows for im in ims)
    hs = [ims[0].height for _, ims in rows]
    W = 3*w+2*gap
    notes = ["BLG top, u9 | u10 | u11b as-seated (A13, as A12 s3), %s. Crops of the board renders shown 2x nearest-neighbour (no "
             "resampling); crop = top of the u10 -> u11b change box + 60 px." % ("AMS print colours" if mode == "ams" else "grey 0.62"),
             "Crop (x0, y0, x1, y1) px: " + "; ".join("%s %s" % (s, strips[s]["crop_xyxy"]) for s, _ in rows) + ".",
             "u9 = views-u10/diff-u9 (== views-u9 'after', 0 px); u10 = views-u11b/diff-u10, u10 units re-rendered in this run "
             "(== views-u10 'after', 0 px); u11b = this run. Same cameras, same crop."]
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    lines = []
    for k, t in enumerate(notes):
        cur = ""
        for wd in t.split(" "):
            if cur and probe.textlength(cur+" "+wd, font=f18) > W-16:
                lines.append((k, cur))
                cur = wd
            else:
                cur = (cur+" "+wd).strip()
        lines.append((k, cur))
    cv = Image.new("RGB", (W, sum(hs)+len(rows)*hdr+16+26*len(lines)), (250, 250, 248))
    d = ImageDraw.Draw(cv)
    y = 0
    for (shot, ims), hh in zip(rows, hs):
        for i, (im, lab) in enumerate(zip(ims, ("u9", "u10", "u11b"))):
            cv.paste(im, (i*(w+gap), y+hdr))
            d.text((i*(w+gap)+8, y+9), "%s as-seated  |  %s" % (lab, shot), fill=(20, 20, 20), font=f18)
        y += hh+hdr
    for j, (k, t) in enumerate(lines):
        d.text((8, y+8+26*j), t, fill=(20, 20, 20) if k == 0 else (60, 60, 60), font=f18)
    fp = V/("strip-u9-u10-u11b-blg-top-%s.png" % mode)
    cv.save(fp)
    print("STRIP", fp.name, strips)
json.dump(dict(threshold=TH, left="u10 as-seated (views-u11b/diff-u10/raw == views-u10/raw after)", right="u11b as-seated",
               seats_left=s10, seats_right=s11, seats_equal=same_seats, shots=boards, strip=strips,
               units_changed={u: [c for c in v if c] for u, v in uch.items()}, wn_zero=dict(units=g_wnu, pixels=g_wnp,
               units_control=c_wnu, pixel_control=c_wnp)), open(V/"diff-boards.json", "w"), indent=1)
print("DIFF gates: before %s, u10-control %s, detector control %s, seat-zero %s, WN-units-zero %s (ctl %s), WN-pixel-zero %s "
      "(ctl %s) -> %s" % (g_before, g_u10, ctl, g_seat, g_wnu, c_wnu, g_wnp, c_wnp, "PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
