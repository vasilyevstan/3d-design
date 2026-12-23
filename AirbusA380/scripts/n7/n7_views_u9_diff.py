"""N7 u9 views: differences for the critic.
usage: python3 n7_views_u9_diff.py VIEWS_DIR U8_VIEWS_DIR U9_SEATED U8FB2_SEATED U9_DESIGN U8FB2_DESIGN
- VIEWS_DIR/diff-u8.json + diff-u8.log: every AMS raw render of this run vs the same file in U8_VIEWS_DIR/raw (pixels that differ
  by more than 8/255 in any channel). Gate: every 'before' render 0 px (the published N6 re-renders unchanged).
- VIEWS_DIR/diff-u8fb2-u9-{blg,nlg}-{ams,grey}.png: rows = close-up / side close-up; columns = u8-fb2 as-seated
  (VIEWS_DIR/diff-u8fb2/raw, same pipeline and cameras) | u9 as-seated (VIEWS_DIR/raw) | difference (red = differs > 8/255,
  over the dimmed u9 render). diff-boards.json holds the counts.
- VIEWS_DIR/units-vs-u8fb2.log: per unit and colour, u9 vs u8-fb2 design and as-seated meshes (vertex count, bbox, max dev).
Exit 1 if a 'before' render differs from views-u8."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

V, V8, U9S, U8S, U9D, U8D = (Path(x) for x in sys.argv[1:7])
SU = json.load(open(V/"seats-used.json"))
FT = "/System/Library/Fonts/Helvetica.ttc"
f22, f18 = ImageFont.truetype(FT, 22), ImageFont.truetype(FT, 18)
TH = 8


def changed(a, b):
    a, b = np.asarray(a.convert("RGB"), int), np.asarray(b.convert("RGB"), int)
    if a.shape != b.shape:
        return None
    return (np.abs(a-b) > TH).any(axis=2)


# ---- 1. this run vs views-u8 (raw AMS renders)
ok, D8, lines = True, {}, []
for p in sorted((V/"raw").glob("*-ams.png")):
    q = V8/"raw"/p.name
    if not q.exists():
        continue
    m = changed(Image.open(p), Image.open(q))
    n = int(m.sum()) if m is not None else -1
    ys, xs = np.nonzero(m) if m is not None and n else ([], [])
    bb = [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))] if n > 0 else None
    D8[p.name] = dict(changed_px=n, frac=round(n/m.size, 5) if m is not None else None, bbox=bb)
    lines.append("%-40s changed px %7d (%.3f%%) bbox %s" % (p.name, n, 100.0*n/m.size if m is not None else -1, bb))
    if "-before-" in p.name and n != 0:
        ok = False
gate = "PASS" if ok else "FAIL"
lines.append("GATE before renders == views-u8 (0 px each): %s" % gate)
json.dump(dict(threshold=TH, against=str(V8/"raw"), shots=D8, before_gate=gate), open(V/"diff-u8.json", "w"), indent=1)
(V/"diff-u8.log").write_text("\n".join(lines)+"\n")
print("\n".join(lines))

# ---- 2. units: u9 vs u8-fb2 (design and as-seated)
ulog, uch, udet = [], {}, {}
for u in ("N", "WR", "WL", "BR", "BL"):
    row = []
    for col in ("white", "alloy", "charcoal"):
        res = []
        for tag, A, Bd in (("design", U8D, U9D), ("seated", U8S, U9S)):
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
            # where the mesh changed: vertices only in one of the two design meshes (rounded 1e-4 mm), body frame
            ka, kb = {tuple(p) for p in np.round(t[9], 4)}, {tuple(p) for p in np.round(t[10], 4)}
            gone = np.array(sorted(ka-kb)).reshape(-1, 3)
            new = np.array(sorted(kb-ka)).reshape(-1, 3)
            box = lambda q: ("x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(),
                                                                         q[:, 2].min(), q[:, 2].max())) if len(q) else "-"
            row.append("%s CHANGED (%d->%d verts; bbox z %.3f..%.3f -> %.3f..%.3f, bbox dev %.3f; u8-fb2-only %d verts in %s; "
                       "u9-only %d verts in %s)" % (col, t[2], t[3], t[4][2], t[5][2], t[6][2], t[7][2], t[8], len(gone), box(gone),
                                                    len(new), box(new)))
        if res[1][1] != dsame:
            row[-1] += " [as-seated %s]" % ("same" if res[1][1] else "differs")
        udet[(u, col)] = row[-1]
    ulog.append("u9 vs u8-fb2 %s-stand: %s" % (u, "; ".join(row)))
(V/"units-vs-u8fb2.log").write_text("\n".join(ulog)+"\n")
print("\n".join(ulog))

# ---- 3. diff boards (u8-fb2 as-seated | u9 as-seated | difference), BLG and NLG
LR = V/"diff-u8fb2"/"raw"
S, gap, hdr = 0.75, 12, 40
s9 = SU["applied_dz"]
s8 = json.load(open(V/"diff-u8fb2"/"seats-used.json"))["applied_dz"] if (V/"diff-u8fb2"/"seats-used.json").exists() else None
seat_txt = lambda d: "N %+.3f W %+.3f B %+.3f mm" % (d["N"], d["WR"], d["BR"]) if d else "?"
boards = {}
for g, units in (("blg", ("BR", "BL")), ("nlg", ("N",))):
    for mode in ("ams", "grey"):
        rows = []
        for shot in ("stand-%s" % g, "stand-%s-side" % g):
            L = Image.open(LR/("%s-after-%s.png" % (shot, mode))).convert("RGB")
            Rr = Image.open(V/"raw"/("%s-after-%s.png" % (shot, mode))).convert("RGB")
            m = changed(L, Rr)
            n = int(m.sum())
            dim = (np.asarray(Rr, float)*0.45+255*0.55).astype(np.uint8)
            dim[m] = (230, 30, 30)
            w, h = int(L.width*S), int(L.height*S)
            # dilate the mask once after the resize so single changed pixels stay visible
            Dm = Image.fromarray(dim).resize((w, h), Image.LANCZOS)
            mm = np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 40
            da = np.asarray(Dm).copy()
            da[mm] = (230, 30, 30)
            rows.append((shot, L.resize((w, h), Image.LANCZOS), Rr.resize((w, h), Image.LANCZOS), Image.fromarray(da), n, m.size))
            boards["%s-%s" % (shot, mode)] = dict(changed_px=n, frac=round(n/m.size, 5))
        w, h = rows[0][1].size
        notes = [
            "Left: u8-fb2 as-seated (units/u8-fb2-seated; seats %s). Middle: u9 as-seated (views-u9/u9-seated; seats %s, %s)." % (
                seat_txt(s8), seat_txt(s9), SU["source_kind"]),
            "Both through the same pipeline (n7_blend_pose.py at D5, n7_views_u7_render.py, published rig-parented gear camera / world-level ortho 40), same crop.",
            "Right: red = pixel differs by more than %d/255 in any channel (u8-fb2 vs u9), over the dimmed u9 render." % TH,
        ] + ["u9 vs u8-fb2 %s-stand %s" % (u, udet[(u, c)]) for u in units for c in ("white", "alloy", "charcoal")]
        ftr = 30 + 24*len(notes)
        cv = Image.new("RGB", (3*w+2*gap, len(rows)*(h+hdr)+ftr), (250, 250, 248))
        d = ImageDraw.Draw(cv)
        for r, (shot, a, b, c, n, tot) in enumerate(rows):
            y0 = r*(h+hdr)
            for i, (im, lab) in enumerate(((a, "u8-fb2 as-seated  |  %s" % shot), (b, "u9 as-seated  |  %s" % shot),
                                           (c, "difference: %d px (%.3f%%) > %d/255" % (n, 100.0*n/tot, TH)))):
                x0 = i*(w+gap)
                cv.paste(im, (x0, y0+hdr))
                d.text((x0+8, y0+9), lab, fill=(200, 30, 30) if i == 2 else (20, 20, 20), font=f22)
        y = len(rows)*(h+hdr)+6
        d.text((8, y), "u8-fb2 vs u9 stand units, %s close-ups | %s | Workbench paint.sl + cavity, shadows OFF" % (
            g.upper(), "AMS print colours" if mode == "ams" else "grey 0.62"), fill=(20, 20, 20), font=f18)
        for k, t in enumerate(notes):
            d.text((8, y+24*(k+1)), t[:330], fill=(60, 60, 60), font=f18)
        fp = V/("diff-u8fb2-u9-%s-%s.png" % (g, mode))
        cv.save(fp)
        print("BOARD", fp.name, " ".join("%s %d px" % (r[0], r[4]) for r in rows))
json.dump(dict(threshold=TH, left="u8-fb2 as-seated", right="u9 as-seated", seats_left=s8, seats_right=s9, shots=boards,
               units_changed={u: [c for c in v if c] for u, v in uch.items()}), open(V/"diff-boards.json", "w"), indent=1)
print("DIFF before-gate", gate)
sys.exit(0 if ok else 1)
