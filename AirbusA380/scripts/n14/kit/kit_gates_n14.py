"""N14 kit gates (= N13 gates; caps unchanged; C1 absent in N14)
N13 kit gates on the PACKED kit + its spec (read-only).
CAPS-N14: per plate and kit, from the packed slice_info (re-derived, not the totals file):
  P1F <= 21:55 / 244 g / 195 (amend4); P2 <= N12 P2 +2 % (8.808 h, 106.55 g, 0 changes -> 8.984 h / 108.68 g / 0);
  P3 <= 9:25 / 128.0 g / 235 (N12 amend1); GEAR G1W+G1A+P0W+P0A <= 4:15:00 / 48 g / 95 (gear G-CAP-GEAR, amend5);
  STAND <= 1:45 / 30 g / 0; KIT (costed plates, C1 excluded) <= 68 h / 920 g / 800 changes / 4 colours.
AMS: per plate, every slice_info <filament> record (id, colour, type) is a slot of the kit palette (project_settings filament_colour /
  filament_type), <= 4 colours, and every tool the plate's G-code selects (M620 S<n>A) is one of the plate's filament ids.
OBJ: for every object on every packed plate (source 3MF recipe): an object-level extruder is present; every normal part's
  effective extruder (part's own, else the object's: the patch3mf single-part failure mode) == the palette slot of its colour suffix
  (__white/__charcoal/__alloy/__red) and is one of the plate's filament ids. Names assemble_N and object defaults are INFO.
Controls (each must FAIL): CAPS with P1F planted at 244.5 g; AMS with a 5th colour planted in P2's record; OBJ with the first G1A
  object's part extruders flipped to the next slot (in memory).
usage: kit_gates_n13.py SPEC.json KIT.gcode.3mf"""
import sys, re, json, zipfile, copy, hashlib
SPEC, KIT = json.load(open(sys.argv[1])), sys.argv[2]
z = zipfile.ZipFile(KIT); proj = json.loads(z.read("Metadata/project_settings.config"))
PAL = [c.upper() for c in proj["filament_colour"]]; TYP = proj["filament_type"]
si = z.read("Metadata/slice_info.config").decode(); recs = re.findall(r"  <plate>.*?</plate>", si, re.S)
slots = [p["slot"] for p in SPEC["plates"]]; assert len(recs) == len(slots)
COLN = {"white": 1, "charcoal": 2, "alloy": 3, "red": 4}
print("INPUT kit %s sha256 %s; palette %s" % (KIT, hashlib.sha256(open(KIT, "rb").read()).hexdigest(), PAL))
P = {}
for n, (s, r) in enumerate(zip(slots, recs), 1):
    t = int(re.search(r'key="prediction" value="(\d+)"', r).group(1)); w = float(re.search(r'key="weight" value="([\d.]+)"', r).group(1))
    fil = [dict(re.findall(r'(\w+)="([^"]*)"', f)) for f in re.findall(r"<filament [^>]*/>", r)]
    g = z.read("Metadata/plate_%d.gcode" % n).decode(errors="ignore"); tools = [int(x) for x in re.findall(r"^M620 S(\d+)A", g, re.M)]
    P[s] = dict(n=n, time_h=t / 3600, grams=w, changes=max(len(tools) - 1, 0), fil=fil, tools=sorted(set(tools)))
CAPS = {"P1F": (21 + 55 / 60, 244.0, 195), "P2": (8.808 * 1.02, 106.55 * 1.02, 0), "P3": (9 + 25 / 60, 128.0, 235), "STAND": (1.75, 30.0, 0)}
def caps(P):
    rows = [(s, P[s]["time_h"], P[s]["grams"], P[s]["changes"], CAPS[s]) for s in CAPS]
    g = [P[s] for s in ("G1W", "G1A", "P0W", "P0A")]
    rows.append(("GEAR", sum(x["time_h"] for x in g), sum(x["grams"] for x in g), sum(x["changes"] for x in g), (4.25, 48.0, 95)))
    c = [P[s] for s in slots if s != "C1"]
    rows.append(("KIT", sum(x["time_h"] for x in c), sum(x["grams"] for x in c), sum(x["changes"] for x in c), (68.0, 920.0, 800)))
    cols = {f["color"].upper() for s in slots for f in P[s]["fil"]}
    ok = all(t <= k[0] + 1e-9 and gr <= k[1] + 1e-9 and ch <= k[2] for _, t, gr, ch, k in rows) and len(cols) <= 4
    return ok, rows, cols
ok1, rows, cols = caps(P)
for s in slots: print("  plate %2d %-5s %7.3f h %7.2f g %4d ch  filaments %s tools %s" % (P[s]["n"], s, P[s]["time_h"], P[s]["grams"], P[s]["changes"], [(f["id"], f["color"], f.get("used_g")) for f in P[s]["fil"]], P[s]["tools"]))
for n_, t, gr, ch, k in rows: print("  CAP %-5s %7.3f h %7.2f g %4d ch  <= %.3f h / %.2f g / %d -> %s" % (n_, t, gr, ch, k[0], k[1], k[2], "PASS" if t <= k[0] + 1e-9 and gr <= k[1] + 1e-9 and ch <= k[2] else "FAIL"))
print("GATE CAPS-N14: kit colours %d (<= 4) %s -> %s" % (len(cols), sorted(cols), "PASS" if ok1 else "FAIL"))
C = copy.deepcopy(P); C["P1F"]["grams"] = 244.5
print("CONTROL CAPS-N14-P1F-244.5g -> %s" % ("PASS -> NEGATIVE CONTROL BROKEN" if caps(C)[0] else "FAIL (as required) NEGATIVE CONTROL OK"))
def ams(P):
    bad = []
    for s in slots:
        ids = set()
        for f in P[s]["fil"]:
            i = int(f["id"]); ids.add(i - 1)
            if i < 1 or i > len(PAL) or f["color"].upper() != PAL[i - 1] or f.get("type", TYP[i - 1]) != TYP[i - 1]: bad.append((s, "record", f["id"], f["color"]))
        if len({f["color"].upper() for f in P[s]["fil"]}) > 4: bad.append((s, ">4 colours"))
        if not set(P[s]["tools"]) <= ids: bad.append((s, "tool not in filaments", P[s]["tools"], sorted(ids)))
    return bad
b = ams(P); print("GATE AMS-N14: per-plate filament records in the kit palette, <= 4 colours, G-code tools in the plate's filaments: %s %s" % ("PASS" if not b else "FAIL", b))
C = copy.deepcopy(P); C["P2"]["fil"].append(dict(id="5", color="#00FF00", type="PLA"))
print("CONTROL AMS-N14-5th-colour -> %s" % ("FAIL (as required) NEGATIVE CONTROL OK" if ams(C) else "PASS -> NEGATIVE CONTROL BROKEN"))
def parts_eff(body):
    """effective extruder per normal part: the part's own extruder, else the object's (Bambu resolution)."""
    head = body.split("<part")[0]; ex = re.search(r'key="extruder" value="(\d+)"', head); oe = int(ex.group(1)) if ex else None
    out = []
    for pb in re.findall(r'<part id="\d+" subtype="normal_part".*?</part>', body, re.S):
        pe = re.search(r'key="extruder" value="(\d+)"', pb); cs = re.findall(r'__(white|charcoal|alloy|red)', pb)
        out.append((int(pe.group(1)) if pe else oe, COLN[cs[0]] if cs else None))
    return oe, out
def objgate(flip=False):
    bad, info, nobj, multi = [], {}, 0, 0
    for p in SPEC["plates"]:
        ms = zipfile.ZipFile(p["src"]).read("Metadata/model_settings.config").decode()
        pids = {int(f["id"]) for f in P[p["slot"]]["fil"]}
        pr = re.findall(r"  <plate>.*?</plate>", ms, re.S)[p["plate"] - 1]
        for k, oid in enumerate(re.findall(r'key="object_id" value="(\d+)"', pr)):
            m = re.search(r'<object id="%s">(.*?)</object>' % oid, ms, re.S)
            if not m: bad.append((p["slot"], oid, "plate object missing")); continue
            oe, parts = parts_eff(m.group(1)); nobj += 1
            nm = re.search(r'key="name" value="([^"]*)"', m.group(1)).group(1)
            if nm.startswith("assemble_"): info[p["slot"]] = info.get(p["slot"], 0) + 1
            if len(parts) > 1 and oe not in {e for e, _ in parts}: multi += 1
            if flip and k == 0 and p["slot"] == "G1A": parts = [(e % 4 + 1, c) for e, c in parts]
            if oe is None: bad.append((p["slot"], nm, "no object extruder"))
            for e, c in parts:
                if c is not None and e != c: bad.append((p["slot"], nm, "part extruder %s != colour slot %s" % (e, c)))
                if pids and e not in pids: bad.append((p["slot"], nm, "part extruder %s not in plate filaments %s" % (e, sorted(pids))))
    return bad, info, nobj, multi
b, info, nobj, multi = objgate()
print("INFO OBJ unpatched names (assemble_N) per slot: %s; multi-part objects whose object default extruder is none of their parts' (parts override; GUI object row shows that default): %d" % (info, multi))
print("GATE OBJ-N14: %d plate objects: object-level extruder present; every part's effective extruder == its colour slot and in the plate's filaments -> %s %s" % (nobj, "PASS" if not b else "FAIL", b[:6]))
print("CONTROL OBJ-N14-flip-gear-extruder -> %s" % ("FAIL (as required) NEGATIVE CONTROL OK" if objgate(True)[0] else "PASS -> NEGATIVE CONTROL BROKEN"))
def objsingle(reset=False):
    """OBJ-SINGLE: every object whose parts' effective filaments are one filament carries that filament at object level (Bambu reloads
    volume-only assignments in the object colour); mixed objects keep per-part filaments and are listed."""
    bad, mixed, n, done, did = [], [], 0, set(), False
    for p in SPEC["plates"]:
        if p["src"] in done: continue
        done.add(p["src"]); ms = zipfile.ZipFile(p["src"]).read("Metadata/model_settings.config").decode()
        for oid, body in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
            oe, parts = parts_eff(body); nm = re.search(r'key="name" value="([^"]*)"', body.split("<part")[0]).group(1); n += 1
            f = {e for e, _ in parts}
            if len(f) == 1 and reset and not did and oe != 1: oe, did = 1, True; f = {e for e, _ in parts}   # in-memory reset of one non-white object to 1
            if len(f) > 1: mixed.append("%s:%s %s parts %s" % (p["slot"] if "gear" not in p["src"] else "gear", oid, nm, sorted(f))); continue
            if oe not in f: bad.append((p["src"].split("12735012/")[-1], oid, nm, "object %s != part filament %s" % (oe, sorted(f))))
    return bad, mixed, n
b2, mixed, n2 = objsingle()
print("INFO OBJ-SINGLE mixed objects (per-part filaments kept, %d): %s" % (len(mixed), mixed))
print("GATE OBJ-SINGLE: %d source objects, %d single-filament: object-level extruder == the single part filament -> %s %s" % (n2, n2 - len(mixed), "PASS" if not b2 else "FAIL", b2[:6]))
print("CONTROL OBJ-SINGLE-reset-to-1: -> %s" % ("FAIL (as required) NEGATIVE CONTROL OK" if objsingle(True)[0] else "PASS -> NEGATIVE CONTROL BROKEN"))
sys.exit(0 if ok1 and not ams(P) and not b and not b2 else 1)
