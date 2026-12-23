"""N7 R7 views: compose before | after pairs (same camera, same crop) with labels, ground/horizon lines and world angles.
usage: PY n7_views_compose.py VIEWS_DIR   (reads VIEWS_DIR/raw/*.png, meta-*.json, world-angles.json, clashes.json)"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

V = Path(sys.argv[1]); RAW = V/"raw"
MB, MA = json.load(open(RAW/"meta-before.json")), json.load(open(RAW/"meta-after.json"))
for M, t in ((MB, "before"), (MA, "after")):  # R7.5 per-unit side close-ups (n7_views_units.py), if rendered
    if (RAW/("meta-units-%s.json" % t)).exists():
        M["shots"].update(json.load(open(RAW/("meta-units-%s.json" % t)))["shots"])
WA = json.load(open(V/"world-angles.json"))
FT = "/System/Library/Fonts/Helvetica.ttc"
f22, f18 = ImageFont.truetype(FT, 22), ImageFont.truetype(FT, 18)
S = 0.75  # each side 1200 x 750
B = WA["bogies"]
ANG = "World front-low, measured on the posed after scene (tyre-mesh axle centres): WR %.2f  WL %.2f  (target 11.0 +/- 0.5)   BR %.2f  BL %.2f  (target 6.0 +/- 0.5)   pitch %.3f deg" % (
    B["WR"]["world_front_low_deg"], B["WL"]["world_front_low_deg"], B["BR"]["world_front_low_deg"], B["BL"]["world_front_low_deg"], WA["pitch_deg"])
NOTE = {
    "stand-side": "camera 'stand-side' (ortho, level port elevation) pinned to its published world matrix: stand base fixed in frame. Blue line = world z 0 (stand base plane, horizontal).",
    "stand-nlg": "camera 'gear-nose' rides with the airframe (rig-parented, as published): same view of the airframe, world horizon turns 7 deg between the halves.",
    "stand-wlg": "camera 'gear-wing' rides with the airframe (rig-parented, as published): port WLG; world horizon turns 7 deg between the halves.",
    "stand-blg": "camera 'gear-body' rides with the airframe (rig-parented, as published): port BLG; world horizon turns 7 deg between the halves.",
    "table-side": "camera 'side (table)' (ortho, level). Blue line = table plane z 0.",
    "table-nlg": "camera 'gear-nose (table)' = published gear-nose rig-local matrix in the table frame (as gear-body/gear-wing (table)).",
    "table-wlg": "camera 'gear-wing (table)' (published).",
    "table-blg": "camera 'gear-body (table)' (published).",
}
for pre in ("stand", "table"):
    for u in ("nlg", "wlg", "blg"):
        NOTE["%s-%s-side" % (pre, u)] = ("port %s, world-level ortho (scale 40) centred on the same body point on both halves; " % u.upper()) + (
            "airframe pitch 15 deg before / 8 deg after, horizon horizontal." + ("" if u == "nlg" else " Red = after axle line, grey = horizontal through front axle.")
            if pre == "stand" else "table set, level. Blue line = table plane z 0.")
done = []
for key in MB["shots"]:
    for mode in ("ams", "grey"):
        ims = [Image.open(RAW/("%s-%s-%s.png" % (key, t, mode))).convert("RGB") for t in ("before", "after")]
        w, h = int(ims[0].width*S), int(ims[0].height*S)
        ims = [im.resize((w, h), Image.LANCZOS) for im in ims]
        notes = [NOTE[key]]
        th = [MB["shots"][key]["table_hidden"], MA["shots"][key]["table_hidden"]]
        if any(th):
            notes.append("TABLE HIDDEN on both halves: the published close-up camera sits 0.109 mm below the table plane, which would cover the view.")
        if key == "stand-side":
            notes.append(ANG)
        if key in ("stand-wlg-side", "stand-blg-side"):
            u = "WL" if "wlg" in key else "BL"
            notes.append("After, measured world front-low %s %.2f deg (target %s); before (N6 D15) not measured here." % (
                u, B[u]["world_front_low_deg"], "11.0 +/- 0.5" if u == "WL" else "6.0 +/- 0.5"))
        hdr, ftr, gap = 40, 30 + 26*len(notes), 12
        cv = Image.new("RGB", (2*w+gap, h+hdr+ftr), (250, 250, 248)); d = ImageDraw.Draw(cv)
        for i, (im, m, lab) in enumerate(zip(ims, (MB, MA), ("BEFORE  N6 published (D15 15.0 deg, k16 gear)",
                                                           "AFTER  N7 r1 (D8 8.0 deg, u1 units, run4 stand)"))):
            x0 = i*(w+gap); cv.paste(im, (x0, hdr)); dd = ImageDraw.Draw(cv)
            dd.text((x0+8, 9), lab, fill=(20, 20, 20), font=f22)
            sm = m["shots"][key]
            if "ground_z0" in sm:
                (ax, ay), (bx, by) = sm["ground_z0"]
                dd.line([(x0, hdr+ay*S), (x0+w, hdr+by*S)], fill=(40, 110, 230), width=2)
            if i == 1 and "axles" in sm:
                if sm.get("hline"):
                    (fx, fy) = list(sm["axles"].values())[0][0]
                    dd.line([(x0, hdr+fy*S), (x0+w, hdr+fy*S)], fill=(150, 150, 150), width=1)
                for u in (list(sm["axles"]) if sm.get("hline") else ("WL", "BL")):  # full view: port units only (starboard coincide)
                    pts = sm["axles"][u]; (fx, fy), (bx, by) = pts[0], pts[-1]
                    ex = 0.6*(bx-fx); ey = 0.6*(by-fy)
                    dd.line([(x0+(fx-ex)*S, hdr+(fy-ey)*S), (x0+(bx+ex)*S, hdr+(by+ey)*S)], fill=(230, 60, 30), width=2)
                    for (px, py) in pts:
                        dd.ellipse([x0+px*S-3, hdr+py*S-3, x0+px*S+3, hdr+py*S+3], outline=(230, 60, 30), width=2)
                    lx, ly = ((bx+ex)*S+8, (by+ey)*S-12) if sm.get("hline") else (bx*S+14, by*S+(4 if u == "BL" else -26))
                    dd.text((x0+lx, hdr+ly), "%s %+.2f deg" % (u, B[u]["world_front_low_deg"]), fill=(200, 40, 20), font=f22 if sm.get("hline") else f18)
        y = h+hdr+8
        d.text((8, y), "%s | %s | camera '%s' | Workbench, studio light, shadows OFF%s" % (key, "AMS colours" if mode == "ams" else "grey",
               MA["shots"][key]["camera"], "" if mode == "ams" else " (single colour 0.62)"), fill=(20, 20, 20), font=f18)
        for k, n in enumerate(notes):
            d.text((8, y+26*(k+1)), n, fill=(60, 60, 60), font=f18)
        fp = V/("%s-%s.png" % (key, mode)); cv.save(fp); done.append(fp.name)
print("COMPOSED", len(done), done)
