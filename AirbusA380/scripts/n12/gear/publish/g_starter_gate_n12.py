"""N12 A2.4.3 G-STARTER gate + the A1.1 lit matched crop (PY g_starter_gate_n12.py N12.json N11.json N12-ENGINE-AMS.png N11-ENGINE-AMS.png
N12-CAMS.json N11-CAMS.json OUT.txt BOARD.png [--printset-log LOG] [--blend-sha SHA]).
Inputs: g_starter_n12.py ID-render records of the final blend (N12) and of the N11 blend (control), and the lit views/engine-ams.png of
both blends rendered by the same render_views.py (render-cams.json of each run). Gate (per blend): every engine's starter (the one
starter-sized loose part over GP7270-<E>-1/2/3) sits in GP7270-<E>-2 with ams_colour charcoal and an AMS2 charcoal material; at both
cameras (engine-ams, its starboard mirror) zero starter-white and zero starter-other pixels over the whole frame, every pixel an exact
ID, no two starter boxes overlapping; every starter seen charcoal (> 0 px) at one of the two cameras. N12 must PASS; the N11 blend
(white starters) is the control and must FAIL, plus three in-memory controls (one white starter pixel, InL starter hidden, InL host
-1 white). CHECK footprint: per starter, N12 charcoal px vs N11 white px at the same camera within 5 % (same starter, same place).
Board: the same pixel box (the InL nacelle at engine-ams) cropped from both lit renders, x2, N11 left, N12 right."""
import json, re, sys, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
opt = {}
for k in ("--printset-log", "--blend-sha"):
    if k in a:
        i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
J12, J11, L12, L11, C12, C11, OT, BO = a[:8]
d12, d11 = json.load(open(J12)), json.load(open(J11))
ENG = ("InL", "InR", "OutL", "OutR")
CAMS = ("engine-ams", "engine-ams-stbd-mirror")
out = []


def say(s):
    print(s, flush=True); out.append(s)


def problems(d):
    p = []
    for E in ENG:
        r = d["starters"][E]
        if r["host_n"] != 2 or r["host_colour"] != "charcoal" or not any("charcoal" in m.lower() for m in r["host_materials"]):
            p.append("%s starter in %s (%s, %s)" % (E, r["host"], r["host_colour"], "/".join(r["host_materials"])))
    for cn in CAMS:
        c = d["renders"][cn]
        if c["counts"]["SW"]:
            p.append("%s starter-white px %d" % (cn, c["counts"]["SW"]))
        if c["counts"]["SX"]:
            p.append("%s starter-other px %d" % (cn, c["counts"]["SX"]))
        if c["exact_id_fraction"] < 1.0:
            p.append("%s exact-ID fraction %.6f < 1" % (cn, c["exact_id_fraction"]))
        if c["box_overlaps"]:
            p.append("%s starter boxes overlap %s" % (cn, c["box_overlaps"]))
    for E in ENG:
        if not any(d["renders"][cn]["per_starter"][E]["charcoal"] > 0 for cn in CAMS):
            p.append("%s starter not seen charcoal at either camera" % E)
    if d["camera_rotation_maxdiff_deg"] > 1e-3:
        p.append("camera rotation off render-cams.json by %.2e deg" % d["camera_rotation_maxdiff_deg"])
    return p


for tag, d in (("N12", d12), ("N11", d11)):
    for E in ENG:
        r = d["starters"][E]
        say("STARTER-HOST %s %s: %s (ams %s, %s), %d verts, extents %s, host STL %s sha %s" % (
            tag, E, r["host"], r["host_colour"], "/".join(r["host_materials"]), r["starter_verts"], r["ext_sorted"], r["host_stl"],
            r["host_source_sha256"][:12]))
    for cn in CAMS:
        c = d["renders"][cn]
        say("RENDER-ID %s %s: starter white %d, charcoal %d, other %d px; exact-ID %.6f; per starter (white/charcoal px) %s" % (
            tag, cn, c["counts"]["SW"], c["counts"]["SC"], c["counts"]["SX"], c["exact_id_fraction"],
            ", ".join("%s %d/%d" % (E, c["per_starter"][E]["white"], c["per_starter"][E]["charcoal"]) for E in ENG)))

foot = []
for E in ENG:
    cn = max(CAMS, key=lambda k: d11["renders"][k]["per_starter"][E]["white"])
    w11 = d11["renders"][cn]["per_starter"][E]["white"]; c12 = d12["renders"][cn]["per_starter"][E]["charcoal"]
    ok = w11 > 0 and abs(c12 - w11) <= 0.05 * w11
    foot.append(ok)
    say("CHECK footprint %s at %s: N12 charcoal %d px vs N11 white %d px (%+.1f %%) -> %s" % (
        E, cn, c12, w11, 100.0 * (c12 - w11) / max(w11, 1), "PASS" if ok else "FAIL"))
cam12, cam11 = json.load(open(C12))["cameras"]["engine"], json.load(open(C11))["cameras"]["engine"]
keys = ("scene", "location", "target", "lens", "shift", "res", "type")
camok = all(cam12[k] == cam11[k] for k in keys) and all(cam12[k] == d12["camera"][k] == d11["camera"][k] for k in keys)
say("CHECK matched camera: engine camera of both lit runs and both ID runs identical (%s) -> %s" % (", ".join(keys), "PASS" if camok else "FAIL"))
psok = True
if "--printset-log" in opt:
    pl = open(opt["--printset-log"]).read()
    m = re.search(r"^KIT-SLOT P3 .*?plate_\d+\.gcode ([0-9a-f]{16}) == source (\S+) plate_\d+\.gcode ([0-9a-f]{16}) -> MATCH$", pl, re.M)
    st = re.search(r"^STARTER P3 .*$", pl, re.M)
    psok = bool(m and m.group(1) == m.group(3) and st and all("GP7270-%s-2 = " % E in st.group(0) for E in ENG))
    say("CHECK P3 on its own hash: print-set KIT-SLOT P3 kit plate %s == %s %s; STARTER P3: starter in GP7270-<E>-2 for %s -> %s" % (
        m.group(1) if m else "?", m.group(2) if m else "?", m.group(3) if m else "?",
        "/".join(E for E in ENG if st and "GP7270-%s-2 = " % E in st.group(0)), "PASS" if psok else "FAIL"))

p12, p11 = problems(d12), problems(d11)
say("GATE G-STARTER N12 final blend %s: %s -> %s" % (opt.get("--blend-sha", "?")[:12], "; ".join(p12) or "four starters in GP7270-<E>-2 charcoal, "
    "white 0 / other 0 px at both cameras, all seen charcoal", "PASS" if not p12 else "FAIL"))
say("CONTROL N11 blend (white starters): %s -> %s" % ("; ".join(p11) or "no problem", "FAIL (as required) NEGATIVE CONTROL OK" if p11 else "PASS - CONTROL NOT CAUGHT"))
ctl = []
for name, f in (("one white starter pixel at engine-ams", lambda d: d["renders"]["engine-ams"]["counts"].__setitem__("SW", 1)),
                ("InL starter hidden at both cameras", lambda d: [d["renders"][cn]["per_starter"]["InL"].__setitem__("charcoal", 0) for cn in CAMS]),
                ("InL starter in GP7270-InL-1 white", lambda d: d["starters"]["InL"].update(host="GP7270-InL-1", host_n=1, host_colour="white",
                                                                                          host_materials=["AMS1 white #F3F1E9"]))):
    x = json.loads(json.dumps(d12)); f(x); q = problems(x)
    ctl.append(bool(q))
    say("CONTROL in memory, N12 + %s: %s -> %s" % (name, "; ".join(q) or "no problem", "FAIL (as required) NEGATIVE CONTROL OK" if q else "PASS - CONTROL NOT CAUGHT"))
ctl.append(bool(p11))

# A1.1 lit matched crop
x0, x1, y0, y1 = d12["crop_inl_engine_ams"]
cropok = d12["crop_inl_engine_ams"] == d11["crop_inl_engine_ams"]
A12, A11 = Image.open(L12).convert("RGB"), Image.open(L11).convert("RGB")
sizeok = A12.size == A11.size == tuple(d12["renders"]["engine-ams"]["size"])
say("CHECK matched crop: InL nacelle pixel box x %d..%d y %d..%d from the N12 ID run == N11 ID run (%s); lit renders %s / %s -> %s" % (
    x0, x1, y0, y1, cropok, A12.size, A11.size, "PASS" if cropok and sizeok else "FAIL"))
S2 = 2
F = lambda s: ImageFont.load_default(size=s)
pan = []
for im, d, lab in ((A11, d11, "N11 (published blend 0f02364e): starter in GP7270-InL-1, white"),
                   (A12, d12, "N12 final (blend %s): starter in GP7270-InL-2, charcoal" % opt.get("--blend-sha", "?")[:8])):
    c = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * S2, (y1 - y0) * S2), Image.LANCZOS)
    b = d["renders"]["engine-ams"]["per_starter"]["InL"]["box"]
    dr = ImageDraw.Draw(c)
    dr.rectangle(((b[0] - x0) * S2 - 4, (b[2] - y0) * S2 - 4, (b[1] - x0) * S2 + 3, (b[3] - y0) * S2 + 3), outline=(220, 0, 0), width=2)
    pc = Image.new("RGB", (c.width, c.height + 40), "white"); pc.paste(c, (0, 40))
    ImageDraw.Draw(pc).text((6, 8), lab, fill="black", font=F(20))
    pan.append(pc)
gap, top = 20, 96
B = Image.new("RGB", (pan[0].width * 2 + gap * 3, pan[0].height + top + 16), "white")
for i, pc in enumerate(pan):
    B.paste(pc, (gap + i * (pc.width + gap), top))
dr = ImageDraw.Draw(B)
dr.text((gap, 10), "engine-ams lit crop, InL nacelle (Table scene, level, pitch 0): N11 vs N12, same camera, same pixel box x%d-%d y%d-%d, x2"
        % (x0, x1, y0, y1), fill="black", font=F(24))
dr.text((gap, 46), "red box = starter (ID render box). ID px at engine-ams + stbd mirror: N12 starter white %d / charcoal %d; N11 white %d"
        % (sum(d12["renders"][k]["counts"]["SW"] for k in CAMS), sum(d12["renders"][k]["counts"]["SC"] for k in CAMS),
           sum(d11["renders"][k]["counts"]["SW"] for k in CAMS)), fill=(60, 60, 60), font=F(20))
B.save(BO)
say("BOARD %s (%dx%d)" % (BO, B.width, B.height))
gate = not p12 and all(foot) and camok and psok and cropok and sizeok and all(ctl)
say("G-STARTER N12 four starters at engine-ams + stbd mirror: white px %d/%d, charcoal px %d/%d; N11 control white px %d/%d %s; "
    "controls %d/%d caught; footprint %d/4; camera %s; crop %s -> %s" % (
        d12["renders"]["engine-ams"]["counts"]["SW"], d12["renders"]["engine-ams-stbd-mirror"]["counts"]["SW"],
        d12["renders"]["engine-ams"]["counts"]["SC"], d12["renders"]["engine-ams-stbd-mirror"]["counts"]["SC"],
        d11["renders"]["engine-ams"]["counts"]["SW"], d11["renders"]["engine-ams-stbd-mirror"]["counts"]["SW"],
        "FAIL OK" if p11 else "NOT CAUGHT", sum(ctl), len(ctl), sum(foot), "PASS" if camok else "FAIL", "PASS" if cropok and sizeok else "FAIL",
        "PASS" if gate else "FAIL"))
open(OT, "w").write("\n".join(out) + "\n")
sys.exit(0 if gate else 1)
