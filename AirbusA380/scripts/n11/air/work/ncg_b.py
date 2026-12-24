"""B4 N-CG-B: worst case = gear mass x1.5 at its own CG + 5 % of the variant's CG shift (vs the no-modifier kit) added aft; f=0 share >= 2.0 %.
usage: ncg_b.py  (reads a2/ncg-*.json, plate stats) -> a2/ballast-options.json"""
import json, math, subprocess, sys, numpy as np
XW = 169.975-0.40*1.38; XB = 186.355-0.40*1.38; XN = 24.85
M = np.array([173.615, 8.3]); T = math.radians(10)          # stand-socket mouth centre (body X,Z), axis dX/dZ = -tan10
V = [("no-mod (15 %)", "ctl-nomod", "a2/s10")]+[(n, "b2-"+k, "a2/bal2/"+k) for n, k in (("35 % X6-100", "d35"), ("50 % X6-100", "d50"),
     ("100 % X6-60", "x60"), ("70 % X6-100", "d70"), ("100 % X6-100", "d100"))]
V += [(n, "b5-"+k, "a2/b5/"+k) for n, k in (("50 % X6-100 inset 2.00", "i200d50"), ("70 % X6-100 inset 2.00", "i200d70")) if __import__("os").path.exists("a2/ncg-b5-%s.json" % k)]   # bal2 = colour-fixed modifier (no extruder key)
import os
if os.environ.get("B6"):   # B5/B6: only the inset (W-SKIN) family; chamfered fore c88 = i260d70 + B6 chamfer; P2 re-sliced with the chamfer
    V = [V[0], ("50 % X6-100 inset 2.00", "b5-i200d50", "a2/b5/i200d50"), ("70 % X6-100 inset 2.60 + chamfer 0.88 (c88)", "b6-c88", "a2/b6/c88")]
    if os.environ.get("B8"): V += [("c88 + B8 NLG socket X 27.490, bay wall 29.20 (c88n)", "b8-c88n", "a2/b8/c88n")]
    if os.environ.get("B10"): V = [V[0], V[1], ("70 % X6-100 inset 2.60 + chamfer 1.20 + B8 (c120)", "b10-c120", "a2/b10/c120")]
    if os.environ.get("B11"): V = [V[0], V[1], ("B10 c120 + B11 fallback belly closure (b11-f120)", "b11-f120", "a2/b11/f120")]
    if os.environ.get("B12"): V = [V[0], V[1], ("B11 f120 + B12 NLG leg clearance cut (b12-f120)", "b12-f120", "a2/b12/f120")]
    if os.environ.get("B12B"): V = [V[0], V[1], ("B12 f120 + B12b ideal-leg cut + flange footprint (b12b-f120)", "b12b-f120", "a2/b12b/f120")]
    if os.environ.get("B15"): V = [V[0], V[1], ("B12b + B13 C07 fill/blocker + B13a r8 swept cut (b15-%s)" % os.environ["B15"], "b15-"+os.environ["B15"], "a2/b15/"+os.environ["B15"])]
x0 = json.load(open("a2/ncg-ctl-nomod.json"))["cg"][0]
rest = dict(aft=(9.602, 150.36, 194), P2=(8.761, 106.72, 0), P3=(8.795, 118.20, 214))
if os.environ.get("B6"): rest["P2"] = tuple(float(x) for x in os.environ["B6_P2"].split(","))
out = []
for name, lab, d in V:
    J = json.load(open(f"a2/ncg-{lab}.json")); Mt = 0; Mx = np.zeros(3)
    for r in J["rows"]:
        k = 1.5 if "src" in r else 1.0; Mt += k*r["grams"]; Mx += k*r["grams"]*np.array(r["cg"])
    c = Mx/Mt; shift = x0-J["cg"][0]; xwc = c[0]+0.05*shift
    sh = lambda f, x: ((1-f)*XW+f*XB-x)/((1-f)*XW+f*XB-XN)
    st = json.loads(subprocess.run([sys.executable, "work/plate_stats.py", f"{d}/fore.gcode.3mf"], capture_output=True, text=True).stdout.split(" ", 1)[1])[0]
    cn = np.array([J["cg"][0], J["cg"][2]]); v = cn-M
    d_perp = float(v@np.array([math.cos(T), math.sin(T)]))       # + = CG aft of the socket axis; world-horizontal distance on the 10 deg stand
    kit = (st["time_h"]+sum(r[0] for r in rest.values()), st["grams"]+sum(r[1] for r in rest.values()), st["changes"]+sum(r[2] for r in rest.values()))
    out.append(dict(variant=name, label=lab, X_CG=J["cg"][0], Z_CG=J["cg"][2], shares={k: 100*sh(f, J["cg"][0]) for k, f in (("0", 0), ("0.5", .5), ("1", 1))},
                    X_CG_wc=xwc, shift=shift, shares_wc={k: 100*sh(f, xwc) for k, f in (("0", 0), ("0.5", .5), ("1", 1))},
                    fore=dict(h=st["time_h"], g=st["grams"], changes=st["changes"]), kit_airframe=dict(h=kit[0], g=kit[1], changes=kit[2]),
                    socket_dX_table=float(M[0]-J["cg"][0]), socket_axis_ahead_world=-d_perp,
                    gate=bool(xwc <= 164.50 and sh(0, xwc) >= .02)))
out.sort(key=lambda o: o["kit_airframe"]["h"])
json.dump(out, open("a2/ballast-options%s.json" % ("-b6" if os.environ.get("B6") else ""), "w"), indent=1)
for o in out:
    print("%-14s X_CG %.3f wc %.3f (shift %.2f) n f0/0.5/1 %.2f/%.2f/%.2f wc %.2f/%.2f/%.2f fore %.3f h %.2f g %d | kit %.2f h %.2f g %d | ahead of socket: dX %.2f, world %.2f | %s" % (
        o["variant"], o["X_CG"], o["X_CG_wc"], o["shift"], *o["shares"].values(), *o["shares_wc"].values(), o["fore"]["h"], o["fore"]["g"], o["fore"]["changes"],
        *o["kit_airframe"].values(), o["socket_dX_table"], o["socket_axis_ahead_world"], "PASS" if o["gate"] else "FAIL"))
pas = [o for o in out if o["gate"] and o["label"] != "ctl-nomod"]; ch = pas[0]; i = out.index(ch)
ctl1 = out[i-1] if i > 0 and out[i-1]["label"] != "ctl-nomod" else None
def gl(o, tag): return "N-CG-B %s (%s): worst-case X_CG %.3f (gear x1.5 + 5 %% of shift %.2f aft; <= 164.50), nominal %.3f, wc nose share f=0 %.2f%% (>= 2.0) f=0.5 %.2f%% f=1 %.2f%%, kit airframe %.2f h -> %s" % (
    tag, o["variant"], o["X_CG_wc"], o["shift"], o["X_CG"], *o["shares_wc"].values(), o["kit_airframe"]["h"], "PASS" if o["gate"] else "FAIL")
L = ["CHOSEN (lowest kit time passing): " + ch["variant"], gl(ch, ch["label"])]
for o, t in ((ctl1, "ctl-next-cheaper"), (out[[x["label"] for x in out].index("ctl-nomod")], "ctl-nomod")):
    if o is None: continue
    L.append(gl(o, t)); L.append(("NEGATIVE CONTROL OK N-CG-B %s" % t) if not o["gate"] else "NEGATIVE CONTROL BROKEN N-CG-B %s" % t)
print("\n".join(L)); open("a2/ncg-b%s.txt" % ("-b6" if os.environ.get("B6") else ""), "w").write("\n".join(L)+"\n")
