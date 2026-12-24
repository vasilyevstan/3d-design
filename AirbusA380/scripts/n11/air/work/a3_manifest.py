"""A3 display-blend manifest. Airframe parts in the body frame (fore/aft from the FORE/AFT slice dirs, wings/engines/spars/
stabilisers/N-doors from air-prep n9x125); gear (g1 rN body STLs, hang + fixed) and stand (g2 stand-body.stl) are linked by
absolute path, so a new gear run / stand run is a manifest edit + re-run.  usage: a3_manifest.py [--fore DIR] [--gear DIR] [--stand STL]"""
import sys, json, hashlib, glob, os, numpy as np, trimesh
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10"
A = lambda k, d: sys.argv[sys.argv.index(k)+1] if k in sys.argv else d
FORE = A("--fore", R+"/air/a2/b8/c88n"); AFT = A("--aft", R+"/air/a2/ncg")
GEAR = A("--gear", R+"/gear/g1/r4/stl/body" if os.path.isdir(R+"/gear/g1/r4/stl/body") else R+"/gear/g1/r3/stl/body")
STAND = A("--stand", R+"/gear/g2/run1/stand-body.stl")
KIT = A("--kit", "")
COL = {1: "white", 2: "charcoal", 3: "alloy", 4: "red"}
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
OUT = R+"/air/a3/blend"; parts = []
for d, pre in ((FORE, "fore"), (AFT, "aft")):
    for f in sorted(glob.glob(d+f"/{pre}-body-*.stl")):
        k = int(f.split("-")[-1][:-4]); parts.append(dict(name=f"{pre}-{COL[k]}", group="airframe", colour=COL[k], path=f, sha=sha(f)))
D = np.load(R+"/air-prep/work/n9x125.npz", allow_pickle=True)
N9GEAR = {"BL-leg", "BR-leg", "WL-leg", "WR-leg", "N-leg", "N-wheels", "BL-bogie", "BR-bogie", "WL-bogie", "WR-bogie"}
for k in D.keys():
    if k.startswith(("Fuselage", "Stand", "N7_")): continue
    if k in N9GEAR: continue   # B-INV (18:27): N9 gear display meshes are not kit parts; the gear comes from GEAR only
    c = COL[int(k[-1])] if k[-2] == "-" and k[-1].isdigit() else "white"
    p = f"{OUT}/airframe/{k}.stl"; trimesh.Trimesh(D[k].reshape(-1, 3), np.arange(len(D[k])*3).reshape(-1, 3), process=True).export(p)
    parts.append(dict(name=k, group="airframe", colour=c, path=p, sha=sha(p), note="n9x125 display mesh (P2 chamfer / N-door B10 not shown)" if k in ("Wing-L", "Wing-R", "N-doors") else ""))
for f in sorted(glob.glob(GEAR+"/*.stl")):
    n = os.path.basename(f)[:-4]; part, pose, c = n.split("__")
    if pose == "table": continue
    parts.append(dict(name=f"{part}-{c}", group="gear", colour=c, path=f, sha=sha(f), pose=pose))
parts.append(dict(name="stand", group="stand", colour="charcoal", path=STAND, sha=sha(STAND)))
sys.path.insert(0, R+"/gear/g2/src"); import g2_common as G
HM = json.load(open(os.path.dirname(STAND)+"/build.json"))["HM"]
T = np.eye(4); T[:3, :3] = G.rot(G.PITCH); T[:3, 3] = -G.rot(G.PITCH)@G.M+np.array([0, 0, HM])   # p_w = R(p_b - M) + (0,0,HM)
assert np.allclose((T@np.r_[G.M, 1])[:3], [0, 0, HM])
m = dict(frame="all parts in the body frame; root empty 'DISPLAY' carries body->world p_w = R(p_b-M)+(0,0,HM), pitch +10.0 (g2_common)",
         pitch_deg=G.PITCH, M=G.M.tolist(), HM=HM, body_to_world=T.round(9).tolist(), colours={"white": "#F3F1E9", "charcoal": "#383C42", "alloy": "#A9ADB2", "red": "#CF263B"},
         inputs=dict(fore=FORE, aft=AFT, gear=GEAR, stand=STAND), parts=parts)
# F3 (18:3x): display colours = the kit extruder map (P2/P3 object/part extruders, stand slice extruder), so the blend looks like the print
if KIT:
    import zipfile, re
    K = json.load(open(KIT)); src = {p["slot"]: (p["src"] if p["src"].startswith("/") else R+"/air/"+p["src"]) for p in K["plates"]}
    CN = {1: "white", 2: "charcoal", 3: "alloy", 4: "red"}; ext = {}
    for slot in ("P2", "P3"):
        t = zipfile.ZipFile(src[slot]).read("Metadata/model_settings.config").decode()
        for ob in re.findall(r'<object id="\d+">.*?</object>', t, re.S):
            n = re.search(r'key="name" value="([^"]+)"', ob)[1]; oe = re.search(r'key="extruder" value="(\d+)"', ob.split("<part ")[0])
            pts = re.findall(r'<part .*?</part>', ob, re.S)
            for pt in pts:
                pn = re.sub(r"^P\d-", "", re.sub(r"_\d+$", "", re.search(r'key="name" value="([^"]+)"', pt)[1])); pe = re.search(r'key="extruder" value="(\d+)"', pt)
                ext[pn] = int(pe[1]) if pe else int(oe[1]) if oe else 1
            if len(pts) == 1: ext[n] = ext[pn]
    se = int(re.findall(r'key="extruder" value="(\d+)"', zipfile.ZipFile(src["STAND"]).read("Metadata/model_settings.config").decode())[0]); ext["stand"] = se
    for p in parts:
        if p["name"] in ext and CN[ext[p["name"]]] != p["colour"]:
            p["note"] = (p.get("note", "") + " colour %s->%s (kit extruder %d)" % (p["colour"], CN[ext[p["name"]]], ext[p["name"]])).strip(); p["colour"] = CN[ext[p["name"]]]
            print("colour", p["name"], p["note"])
    m["kit"] = KIT
json.dump(m, open(OUT+"/manifest.json", "w"), indent=1); print(len(parts), "parts;", {g: sum(p["group"] == g for p in parts) for g in ("airframe", "gear", "stand")}, "HM", HM)
