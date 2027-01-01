"""N15 A13 packed-delivery gates on the PACKED kit (read-only), N15-lead-final F14 step 7 / A13 as amended by Amendment 5 and
Amendment 13 (A13 line: 6 kit members + PB-N15; plate 7 "PB-N15: print before P1F"; new must-fail control: PB-N15 omitted;
including PJ-A15 still fails).
K-MEMBERS:   exactly the spec's G-code members plate_1..7.gcode (6 kit members + 1 proof member; G1 not split), each with
             .md5/.json/png stems, the rels list exactly those G-codes, no other *.gcode member.
K-ROLES:     plate-role inventory: plate n carries spec slot n (model_settings plater_name, the spec's plater_name if set), and its packed slice_info <object>
             names == the gated source plate's object names; G1 tools (M620 S<n>A) [0,1,2] and filament records 1-3;
             inventory: no PJ-A15 plate (A5.3: archived "PJ-A15 white rehearsal (not a proof)", G-code sha 69053a4a... file,
             never packed): no plater_name PJ-A15 and no member equal to the archived PJ-A15 G-code.
K-PASSED:    per member, MD5 file == md5(member G-code) AND sha256(member G-code) == sha256 of the toolpath that PASSED:
             the plate G-code inside the gated source file, whose file sha256 prefix is the one written by the gate log
             (P1F: gmouth/padp2.out; G1: gear/run6/lay_c/paths-gear.log (lay_a3 before A9)); P1A, P2, P3, STAND: the kit-n12 e62fb58e member
             (BYTE-ID, inherits the N12 gates). P1F = 1R (the log written by G-MOUTH on 1R); PB-N15: the plate G-code sha
             written by PB G-FINISH K1 (gpattern: compared with the plate G-code sha256).
K-NOMODEL:   3D/3dmodel.model has 0 <object, 0 <mesh, 0 <item (resources and build empty).
"Gates re-read from the exact packed file" = K-PASSED byte identity (sha256) of every packed member with the gated bytes.
Controls (each must FAIL, all in memory on a copy of the packed members):
  (c1) the archived PJ-A15 member included as plate 7 (inventory);  (c2) G1 omitted (member, stems, records, rel removed);
  (c3) an <object> with a <mesh> and a build <item> injected;     (c4) old P1F: the kit-n12 P1F G-code with its own valid MD5;
  (c5) one flipped byte in the G1 member (MD5 file kept);    (c6) PB-N15 omitted (member, stems, records, rel removed; A13).
usage: kit_gates_a16.py SPEC.json KIT.gcode.3mf GATED.json"""
import sys, re, json, zipfile, hashlib, copy
from pathlib import Path
SPEC, KIT, GATED = json.load(open(sys.argv[1])), Path(sys.argv[2]), json.load(open(sys.argv[3]))
sha = lambda b: hashlib.sha256(b).hexdigest(); md5 = lambda b: hashlib.md5(b).hexdigest().upper()
slots = [p["slot"] for p in SPEC["plates"]]; PN = {p["slot"]: p.get("plater_name", p["slot"]) for p in SPEC["plates"]}
z = zipfile.ZipFile(KIT)
M = {n: z.read(n) for n in z.namelist()}
print("INPUT kit %s sha256 %s; %d members; spec slots %s" % (KIT, sha(KIT.read_bytes()), len(M), slots))

# ---------------------------------------------------------------- the toolpaths that passed (independent of the pack)
REF = {}
for s in slots:
    g = GATED[s]; src = Path(g["src"]); fb = src.read_bytes(); fs = sha(fb)
    if g.get("log") and not g.get("gpattern"):
        txt = Path(g["log"]).read_text(errors="ignore") if Path(g["log"]).exists() else ""; m = re.search(g["pattern"], txt)
        logged = m.group(1) if m else None
        okf = logged is not None and fs.startswith(logged)
        print("  PASSED %-6s gated file %s sha %s; gate log %s writes %s -> %s" % (s, src.name, fs[:16], Path(g["log"]).name, logged, "==" if okf else "DIFF"))
    elif g.get("gpattern"):
        txt = Path(g["log"]).read_text(errors="ignore") if Path(g["log"]).exists() else ""; m = re.search(g["gpattern"], txt); logged = m.group(1) if m else None
        gs_ = sha(zipfile.ZipFile(src).read("Metadata/plate_%d.gcode" % g["plate"]))
        okf = logged is not None and gs_.startswith(logged)
        print("  PASSED %-6s gated file %s sha %s plate G-code sha %s; gate log %s writes G-code %s -> %s" % (s, src.name, fs[:16], gs_[:16], Path(g["log"]).name, logged, "==" if okf else "DIFF"))
    else:
        okf = True
    zz = zipfile.ZipFile(src); gb = zz.read("Metadata/plate_%d.gcode" % g["plate"])
    si = zz.read("Metadata/slice_info.config").decode()
    pr = [r for r in re.findall(r"<plate>.*?</plate>", si, re.S) if re.search(r'key="index" value="%d"' % g["plate"], r)][0]
    REF[s] = dict(sha=sha(gb), file_ok=okf, objs=sorted(re.findall(r'<object identify_id="\d+" name="([^"]*)"', pr)), note=g.get("note", ""))
    if g.get("byte_ref"):
        kz = zipfile.ZipFile(g["byte_ref"]); kb = kz.read("Metadata/plate_%d.gcode" % g["byte_ref_plate"])
        REF[s]["byte_ref_eq"] = sha(kb) == REF[s]["sha"]
        print("  PASSED %-6s source plate sha %s; kit-n12 plate %d sha %s -> %s" % (s, REF[s]["sha"][:12], g["byte_ref_plate"], sha(kb)[:12], "==" if REF[s]["byte_ref_eq"] else "DIFF"))


pj = GATED["PJ-A15"]; ARCH = sha(zipfile.ZipFile(pj["src"]).read("Metadata/plate_%d.gcode" % pj["plate"]))
print("  ARCHIVED PJ-A15 white rehearsal (not a proof, not packed): %s file sha %s, plate G-code sha %s" % (Path(pj["src"]).name, sha(Path(pj["src"]).read_bytes())[:16], ARCH[:16]))


def gates(M, verbose=True):
    bad = []
    pnames = re.findall(r'key="plater_name" value="([^"]*)"', M.get("Metadata/model_settings.config", b"").decode())
    arch = [n for n, v in M.items() if n.endswith(".gcode") and sha(v) == ARCH]
    if "PJ-A15" in pnames or arch: bad.append(("K-ROLES", "inventory: PJ-A15 packed (plater_names %s, archived G-code members %s)" % (pnames, arch)))
    if sorted(pnames) != sorted(PN.values()): bad.append(("K-ROLES", "inventory: plater_names %s != spec %s" % (pnames, list(PN.values()))))
    names = sorted(M)
    gcs = sorted(n for n in names if n.endswith(".gcode"))
    want = ["Metadata/plate_%d.gcode" % (i + 1) for i in range(len(slots))]
    if gcs != sorted(want): bad.append(("K-MEMBERS", "gcode members %s != %s" % (gcs, want)))
    rels = M.get("Metadata/_rels/model_settings.config.rels", b"").decode()
    rt = sorted(re.findall(r'Target="/(Metadata/plate_\d+\.gcode)"', rels))
    if rt != sorted(want): bad.append(("K-MEMBERS", "rels targets %s" % rt))
    ms = M.get("Metadata/model_settings.config", b"").decode(); si = M.get("Metadata/slice_info.config", b"").decode()
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S); ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    if len(pm) != len(slots) or len(ps) != len(slots): bad.append(("K-ROLES", "plate records ms %d si %d != %d" % (len(pm), len(ps), len(slots))))
    rows = []
    for i, s in enumerate(slots):
        n = i + 1; gk = "Metadata/plate_%d.gcode" % n
        if gk not in M: bad.append(("K-MEMBERS", "%s missing (%s)" % (gk, s))); continue
        gb = M[gk]; mf = M.get(gk + ".md5", b"").decode().strip().upper()
        pn = re.search(r'key="plater_name" value="([^"]*)"', pm[i]).group(1) if i < len(pm) and "plater_name" in pm[i] else None
        objs = sorted(re.findall(r'<object identify_id="\d+" name="([^"]*)"', ps[i])) if i < len(ps) else None
        tools = sorted(set(int(x) for x in re.findall(r"^M620 S(\d+)A", gb.decode(errors="ignore"), re.M)))
        md5ok = mf == md5(gb); shaok = sha(gb) == REF[s]["sha"] and REF[s]["file_ok"] and REF[s].get("byte_ref_eq", True)
        fil = sorted(int(x) for x in re.findall(r'<filament id="(\d+)"', ps[i])) if i < len(ps) else []
        roleok = pn == PN[s] and objs == REF[s]["objs"]
        if s == "G1": roleok &= tools == [0, 1, 2] and fil == [1, 2, 3]
        for st in ("plate_%d.gcode.md5", "plate_%d.json", "plate_%d.png"):
            if "Metadata/" + st % n not in M: bad.append(("K-MEMBERS", "Metadata/" + st % n + " missing"))
        if not md5ok: bad.append(("K-PASSED", s, "md5 file %s != md5 %s" % (mf[:12], md5(gb)[:12])))
        if not shaok: bad.append(("K-PASSED", s, "sha %s != passed %s" % (sha(gb)[:12], REF[s]["sha"][:12])))
        if not roleok: bad.append(("K-ROLES", s, "plater_name %s, objects %d vs %d, tools %s filaments %s" % (pn, len(objs or []), len(REF[s]["objs"]), tools, fil)))
        rows.append("  plate %d %-6s plater_name %-6s objects %2d (== source %s) tools %-9s filaments %-9s md5 %s sha256 %s passed %s" % (
            n, s, pn, len(objs or []), objs == REF[s]["objs"], tools, fil, "OK" if md5ok else "BAD", sha(gb)[:16], "==" if shaok else "DIFF"))
    mo = M.get("3D/3dmodel.model", b"").decode()
    cnt = dict(objects=mo.count("<object"), meshes=mo.count("<mesh"), items=mo.count("<item"))
    if any(cnt.values()): bad.append(("K-NOMODEL", cnt))
    if verbose: print("\n".join(rows)); print("  .model counts %s" % cnt)
    return bad, cnt


b, cnt = gates(M)
for g_ in ("K-MEMBERS", "K-ROLES", "K-PASSED", "K-NOMODEL"):
    bb = [x for x in b if x[0] == g_]
    print("GATE %s %s -> %s %s" % (g_, {"K-MEMBERS": "%d G-code members (6 kit + %d proof; G1 not split), rels and stems" % (len(slots), len(slots) - 6),
                                         "K-ROLES": "plate-role inventory (plater_name, object list == gated source, G1 tools [0,1,2] / filaments 1-3; plate 7 'PB-N15: print before P1F'; no PJ-A15 plate or archived PJ-A15 G-code)",
                                         "K-PASSED": "member MD5 == md5(G-code) and G-code sha256 == the toolpath that passed (gate-logged file / kit-n12 BYTE-ID)",
                                         "K-NOMODEL": ".model 0 objects / 0 meshes / 0 build items"}[g_], "PASS" if not bb else "FAIL", bb[:4]))
ok = not b
nctl = 0


def ctl(name, M2, why):
    global nctl
    b2, _ = gates(M2, verbose=False); f = bool(b2); nctl += f
    print("CONTROL %s (%s) -> %s %s" % (name, why, "FAIL (as required) NEGATIVE CONTROL OK" if f else "PASS -> NEGATIVE CONTROL BROKEN", sorted({x[0] for x in b2})))


# (c1) the archived PJ-A15 member included as plate N+1 (member, stems, records and rel copied from its gated source)
def add_plate(M, src, o, name):
    M1 = dict(M); zz = zipfile.ZipFile(src); n = len(slots) + 1
    for st in ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.json", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
        if "Metadata/" + st % o in zz.namelist(): M1["Metadata/" + st % n] = zz.read("Metadata/" + st % o)
    pm_ = re.findall(r"  <plate>.*?</plate>", zz.read("Metadata/model_settings.config").decode(), re.S)[o - 1]
    pm_ = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm_, flags=re.S)
    pm_ = re.sub(r'key="plater_name" value="[^"]*"', 'key="plater_name" value="%s"' % name, pm_)
    M1["Metadata/model_settings.config"] = M["Metadata/model_settings.config"].decode().replace("</config>", pm_ + "\n</config>").encode()
    ps_ = re.findall(r"  <plate>.*?</plate>", zz.read("Metadata/slice_info.config").decode(), re.S)[o - 1]
    ps_ = re.sub(r'key="index" value="\d+"', 'key="index" value="%d"' % n, ps_, count=1)
    M1["Metadata/slice_info.config"] = M["Metadata/slice_info.config"].decode().replace("</config>", ps_ + "\n</config>").encode()
    M1["Metadata/_rels/model_settings.config.rels"] = M["Metadata/_rels/model_settings.config.rels"].decode().replace(
        "</Relationships>", ' <Relationship Target="/Metadata/plate_%d.gcode" Id="rel-%d" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n</Relationships>' % (n, n)).encode()
    return M1, n


M1, n1 = add_plate(M, pj["src"], pj["plate"], "PJ-A15")
ctl("C-KIT-PJ-INCLUDED", M1, "archived PJ-A15 G-code (sha %s) packed as plate %d with its stems, records and rel" % (ARCH[:12], n1))
# (c2) G1 omitted: drop its member, stems and records (later plates keep their numbers -> the member list breaks too)
k = slots.index("G1") + 1
M1 = {n: v for n, v in M.items() if not re.match(r"Metadata/(plate|plate_no_light|top|pick)_%d(\.|_)" % k, n)}
M1["Metadata/model_settings.config"] = re.sub(r"  <plate>(?:(?!</plate>).)*?key=\"plater_name\" value=\"G1\".*?</plate>\n?", "", M["Metadata/model_settings.config"].decode(), flags=re.S).encode()
si_ = M["Metadata/slice_info.config"].decode(); recs = re.findall(r"  <plate>.*?</plate>\n?", si_, re.S)
M1["Metadata/slice_info.config"] = si_.replace(recs[k - 1], "").encode()
M1["Metadata/_rels/model_settings.config.rels"] = re.sub(r' <Relationship Target="/Metadata/plate_%d\.gcode"[^>]*/>\n' % k, "", M["Metadata/_rels/model_settings.config.rels"].decode()).encode()
ctl("C-KIT-G1-OMITTED", M1, "plate %d G1 member, stems, records and rel removed" % k)
# (c3) object injected
M2 = dict(M); mo = M["3D/3dmodel.model"].decode()
mo = mo.replace("<resources>", '<resources>\n  <object id="1" type="model"><mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices><triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>', 1)
mo = mo.replace("</build>", '  <item objectid="1"/>\n </build>', 1); M2["3D/3dmodel.model"] = mo.encode()
ctl("C-KIT-OBJECT-INJECTED", M2, "one <object>/<mesh> and a build <item> added to 3D/3dmodel.model")
# (c4) old P1F with a valid MD5 (kit-n12 member)
old = zipfile.ZipFile(GATED["P1F"]["old_kit"]).read("Metadata/plate_%d.gcode" % GATED["P1F"]["old_kit_plate"])
M3 = dict(M); i1 = slots.index("P1F") + 1; M3["Metadata/plate_%d.gcode" % i1] = old; M3["Metadata/plate_%d.gcode.md5" % i1] = md5(old).encode()
ctl("C-KIT-OLD-P1F", M3, "P1F member <- kit-n12 P1F (sha %s) with its own valid MD5 %s" % (sha(old)[:12], md5(old)[:12]))
# (c5) one flipped byte in G1 (MD5 file kept)
M4 = dict(M); ig = slots.index("G1") + 1; gb = bytearray(M["Metadata/plate_%d.gcode" % ig]); j = len(gb) // 2; gb[j] ^= 0x01; M4["Metadata/plate_%d.gcode" % ig] = bytes(gb)
ctl("C-KIT-FLIP-BYTE", M4, "G1 member byte %d xor 0x01" % j)
# (c6) A13: PB-N15 omitted (member, stems, records and rel removed)
if "PB-N15" in slots:
    k = slots.index("PB-N15") + 1
    M5 = {n: v for n, v in M.items() if not re.match(r"Metadata/(plate|plate_no_light|top|pick)_%d(\.|_)" % k, n)}
    M5["Metadata/model_settings.config"] = re.sub(r"  <plate>(?:(?!</plate>).)*?key=\"plater_name\" value=\"PB-N15[^\"]*\".*?</plate>\n?", "", M["Metadata/model_settings.config"].decode(), flags=re.S).encode()
    si_ = M["Metadata/slice_info.config"].decode(); recs = re.findall(r"  <plate>.*?</plate>\n?", si_, re.S)
    M5["Metadata/slice_info.config"] = si_.replace(recs[k - 1], "").encode()
    M5["Metadata/_rels/model_settings.config.rels"] = re.sub(r' <Relationship Target="/Metadata/plate_%d\.gcode"[^>]*/>\n' % k, "", M["Metadata/_rels/model_settings.config.rels"].decode()).encode()
    assert M5 != M and "Metadata/plate_%d.gcode" % k not in M5
    ctl("C-KIT-PB-OMITTED", M5, "plate %d PB-N15 member, stems, records and rel removed" % k)
NC = 5 + ("PB-N15" in slots)
print("KIT-GATES-N15-DONE gates %s controls_ok=%d/%d" % ("PASS" if ok else "FAIL", nctl, NC))
sys.exit(0 if ok and nctl == NC else 1)
