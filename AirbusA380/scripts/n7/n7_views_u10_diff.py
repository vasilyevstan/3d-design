"""N7 u10 views: differences for the critic, u9 as-seated vs u10 as-seated.
usage: python3 n7_views_u10_diff.py VIEWS_DIR U9_VIEWS_DIR U10_SEATED U9_SEATED U10_DESIGN U9_DESIGN
Reads VIEWS_DIR/raw (u10 as-seated 'after' and published N6 'before'), VIEWS_DIR/diff-u9/raw (u9 as-seated through this
pipeline), VIEWS_DIR/diff-u9-at-u10-seats/raw (u9 design units at the u10 seats, this pipeline) and U9_VIEWS_DIR/raw.
Changed pixel = differs by more than 8/255 in any channel.
- diff-u9.json + diff-u9.log: every raw render of this run vs the same file in U9_VIEWS_DIR/raw.
  GATE BEFORE: every 'before' render (AMS and grey) 0 px vs views-u9 (the published N6 re-renders unchanged).
  GATE U9-CONTROL: every diff-u9 render 0 px vs views-u9/raw 'after' (the boards' left side is the views-u9 u9 render).
  NEGATIVE CONTROL: the same detector on owner-cam before vs after (D15 vs D5 pose) must report > 0 px.
- diff-split.json: per shot, seat = u9 at the u9 seats vs u9 at the u10 seats; u10 geometry = u9 vs u10, both at the u10 seats;
  total = u9 as-seated vs u10 as-seated. GATE SEAT-ZERO (only when the u9 and u10 seats are equal): seat 0 px in every shot.
- diff-u9-u10-{blg,wlg,nlg}-{ams,grey}.png: rows = close-up / side close-up; columns = u9 as-seated | u10 as-seated |
  difference (red over the dimmed u10 render). If the seats differ, also diff-u9s10-u10-*: u9 at the u10 seats | u10 | difference
  (geometry only). diff-boards.json holds the counts.
- units-vs-u9.log: per unit and colour, u10 vs u9 design and as-seated meshes (vertex count, bbox, where the mesh changed).
Exit 1 if a gate fails or the negative control passes."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

V, V9, U10S, U9S, U10D, U9D = (Path(x) for x in sys.argv[1:7])
SU = json.load(open(V/"seats-used.json"))
L9, L9S = V/"diff-u9", V/"diff-u9-at-u10-seats"
FT = "/System/Library/Fonts/Helvetica.ttc"
f22, f18 = ImageFont.truetype(FT, 22), ImageFont.truetype(FT, 18)
TH = 8
U = ("N", "WR", "WL", "BR", "BL")


def changed(a, b):
    a, b = np.asarray(Image.open(a).convert("RGB"), int), np.asarray(Image.open(b).convert("RGB"), int)
    if a.shape != b.shape:
        return None
    return (np.abs(a-b) > TH).any(axis=2)


def npx(a, b):
    m = changed(a, b)
    return -1 if m is None else int(m.sum())


ok, lines, D9 = True, [], {}
# ---- 1. this run vs views-u9 (raw renders, AMS and grey)
for p in sorted((V/"raw").glob("*.png")):
    q = V9/"raw"/p.name
    if not q.exists():
        continue
    m = changed(p, q)
    n = int(m.sum()) if m is not None else -1
    ys, xs = np.nonzero(m) if m is not None and n > 0 else ([], [])
    bb = [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))] if n > 0 else None
    D9[p.name] = dict(changed_px=n, frac=round(n/m.size, 5) if m is not None else None, bbox=bb)
    lines.append("%-42s vs views-u9 changed px %7d (%.3f%%) bbox %s" % (p.name, n, 100.0*n/m.size if m is not None else -1, bb))
nb = [k for k in D9 if "-before-" in k]
g_before = "PASS" if nb and all(D9[k]["changed_px"] == 0 for k in nb) else "FAIL"
lines.append("GATE BEFORE (%d published-N6 'before' renders == views-u9, 0 px each): %s" % (len(nb), g_before))
ok &= g_before == "PASS"
# ---- u9 control renders == views-u9 'after'
C9 = {}
for p in sorted((L9/"raw").glob("*-after-*.png")):
    q = V9/"raw"/p.name
    C9[p.name] = npx(p, q) if q.exists() else -2
    lines.append("%-42s u9 control vs views-u9 changed px %d" % (p.name, C9[p.name]))
g_u9 = "PASS" if len(C9) == 30 and all(v == 0 for v in C9.values()) else "FAIL"
lines.append("GATE U9-CONTROL (%d diff-u9 renders == views-u9 'after', 0 px each): %s" % (len(C9), g_u9))
ok &= g_u9 == "PASS"
nc = npx(V/"raw"/"owner-cam-before-ams.png", V/"raw"/"owner-cam-after-ams.png")
ctl = "NEGATIVE CONTROL OK" if nc > 0 else "CONTROL PASSED (BAD)"
lines.append("CONTROL detector on owner-cam before vs after (D15 vs D5): %d px -> %s" % (nc, ctl))
ok &= nc > 0
json.dump(dict(threshold=TH, against=str(V9/"raw"), shots=D9, before_gate=g_before, u9_control=C9, u9_control_gate=g_u9,
               detector_control=dict(pair="owner-cam before vs after (ams)", changed_px=nc, result=ctl)),
          open(V/"diff-u9.json", "w"), indent=1)
(V/"diff-u9.log").write_text("\n".join(lines)+"\n")
print("\n".join(lines))

# ---- 2. seat / geometry split (AMS)
s10 = SU["applied_dz"]
s9 = json.load(open(L9/"seats-used.json"))["applied_dz"]
s9s = json.load(open(L9S/"seats-used.json"))["applied_dz"] if (L9S/"seats-used.json").exists() else None
same_seats = all(abs(s9[u]-s10[u]) < 1e-9 for u in U)
SPL, slines = {}, []
if s9s is not None and (L9S/"raw").exists():
    if any(abs(s9s[u]-s10[u]) > 1e-9 for u in U):
        raise SystemExit("diff-u9-at-u10-seats seats %s != u10 seats %s" % (s9s, s10))
    for p in sorted((V/"raw").glob("*-after-ams.png")):
        k = p.name[:-len("-after-ams.png")]
        a9, a9s = L9/"raw"/p.name, L9S/"raw"/p.name
        SPL[k] = dict(seat_shift_px=npx(a9, a9s), u10_geometry_px=npx(a9s, p), total_u9_to_u10_px=npx(a9, p),
                      total_vs_views_u9_px=D9.get(p.name, {}).get("changed_px"))
        slines.append("SPLIT %-24s seat %6d  u10 geometry %6d  total %6d" % (k, SPL[k]["seat_shift_px"], SPL[k]["u10_geometry_px"],
                                                                         SPL[k]["total_u9_to_u10_px"]))
    g_seat = None
    if same_seats:
        g_seat = "PASS" if all(v["seat_shift_px"] == 0 for v in SPL.values()) else "FAIL"
        slines.append("GATE SEAT-ZERO (u9 and u10 seats equal, so the seat-only render must not change): %s" % g_seat)
        ok &= g_seat == "PASS"
    json.dump(dict(threshold=TH, seats_u9=s9, seats_u10=s10, seats_equal=same_seats, seat_zero_gate=g_seat, shots=SPL),
              open(V/"diff-split.json", "w"), indent=1)
    print("\n".join(slines))

# ---- 3. units: u10 vs u9 (design and as-seated)
ulog, uch, udet = [], {}, {}
for u in U:
    row = []
    for col in ("white", "alloy", "charcoal"):
        res = []
        for tag, A, Bd in (("design", U9D, U10D), ("seated", U9S, U10S)):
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
            row.append("%s CHANGED (%d->%d verts; bbox z %.3f..%.3f -> %.3f..%.3f, bbox dev %.3f; u9-only %d verts in %s; "
                       "u10-only %d verts in %s)" % (col, t[2], t[3], t[4][2], t[5][2], t[6][2], t[7][2], t[8], len(gone), box(gone),
                                                     len(new), box(new)))
        if res[1][1] != dsame:
            row[-1] += " [as-seated %s]" % ("same" if res[1][1] else "differs")
        udet[(u, col)] = row[-1]
    ulog.append("u10 vs u9 %s-stand: %s" % (u, "; ".join(row)))
(V/"units-vs-u9.log").write_text("\n".join(ulog)+"\n")
print("\n".join(ulog))

# ---- 4. diff boards (u9 as-seated | u10 as-seated | difference): BLG, WLG, NLG
S, gap, hdr = 0.75, 12, 40
seat_txt = lambda d: "N %+.3f W %+.3f B %+.3f mm" % (d["N"], d["WR"], d["BR"]) if d else "?"
boards = {}


def board(left_raw, left_lab, left_note, prefix, g, units, mode):
    rows = []
    for shot in ("stand-%s" % g, "stand-%s-side" % g):
        lp, rp = left_raw/("%s-after-%s.png" % (shot, mode)), V/"raw"/("%s-after-%s.png" % (shot, mode))
        L, Rr = Image.open(lp).convert("RGB"), Image.open(rp).convert("RGB")
        m = changed(lp, rp)
        n = int(m.sum())
        dim = (np.asarray(Rr, float)*0.45+255*0.55).astype(np.uint8)
        dim[m] = (230, 30, 30)
        w, h = int(L.width*S), int(L.height*S)
        # the mask is thresholded after the resize so single changed pixels stay visible
        Dm = Image.fromarray(dim).resize((w, h), Image.LANCZOS)
        mm = np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 40
        da = np.asarray(Dm).copy()
        da[mm] = (230, 30, 30)
        rows.append((shot, L.resize((w, h), Image.LANCZOS), Rr.resize((w, h), Image.LANCZOS), Image.fromarray(da), n, m.size))
        boards["%s%s-%s" % (prefix, shot, mode)] = dict(changed_px=n, frac=round(n/m.size, 5))
    w, h = rows[0][1].size
    notes = [
        "Left: %s. Middle: u10 as-seated (views-u10/u10-seated; seats %s, %s)." % (left_note, seat_txt(s10), SU["source_kind"]),
        "Both through the same pipeline (n7_blend_pose.py at D5, n7_views_u7_render.py, published rig-parented gear camera / world-level ortho 40), same crop.",
        "Right: red = pixel differs by more than %d/255 in any channel (left vs u10), over the dimmed u10 render." % TH,
    ] + ["u10 vs u9 %s-stand %s" % (u, udet[(u, c)]) for u in units for c in ("white", "alloy", "charcoal")]
    ftr = 30 + 24*len(notes)
    cv = Image.new("RGB", (3*w+2*gap, len(rows)*(h+hdr)+ftr), (250, 250, 248))
    d = ImageDraw.Draw(cv)
    for r, (shot, a, b, c, n, tot) in enumerate(rows):
        y0 = r*(h+hdr)
        for i, (im, lab) in enumerate(((a, "%s  |  %s" % (left_lab, shot)), (b, "u10 as-seated  |  %s" % shot),
                                       (c, "difference: %d px (%.3f%%) > %d/255" % (n, 100.0*n/tot, TH)))):
            x0 = i*(w+gap)
            cv.paste(im, (x0, y0+hdr))
            d.text((x0+8, y0+9), lab, fill=(200, 30, 30) if i == 2 else (20, 20, 20), font=f22)
    y = len(rows)*(h+hdr)+6
    d.text((8, y), "%s vs u10 stand units, %s close-ups | %s | Workbench paint.sl + cavity, shadows OFF" % (
        left_lab, g.upper(), "AMS print colours" if mode == "ams" else "grey 0.62"), fill=(20, 20, 20), font=f18)
    for k, t in enumerate(notes):
        d.text((8, y+24*(k+1)), t[:330], fill=(60, 60, 60), font=f18)
    fp = V/("%s%s-%s.png" % ("diff-u9-u10-" if not prefix else "diff-u9s10-u10-", g, mode))
    cv.save(fp)
    print("BOARD", fp.name, " ".join("%s %d px" % (r[0], r[4]) for r in rows))


GEARS = (("blg", ("BR", "BL")), ("wlg", ("WR", "WL")), ("nlg", ("N",)))
for g, units in GEARS:
    for mode in ("ams", "grey"):
        board(L9/"raw", "u9 as-seated", "u9 as-seated (views-u9/u9-seated; seats %s, u9 G-JOINT absolute_offset)" % seat_txt(s9),
              "", g, units, mode)
        if not same_seats and (L9S/"raw").exists():
            board(L9S/"raw", "u9 at u10 seats", "u9 design units at the u10 seats (geometry change only; seats %s)" % seat_txt(s10),
                  "geom:", g, units, mode)
json.dump(dict(threshold=TH, left="u9 as-seated (views-u10/diff-u9/raw == views-u9/raw after)", right="u10 as-seated",
               seats_left=s9, seats_right=s10, seats_equal=same_seats, shots=boards,
               units_changed={u: [c for c in v if c] for u, v in uch.items()}), open(V/"diff-boards.json", "w"), indent=1)
print("DIFF gates: before %s, u9-control %s, detector control %s -> %s" % (g_before, g_u9, ctl, "PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
