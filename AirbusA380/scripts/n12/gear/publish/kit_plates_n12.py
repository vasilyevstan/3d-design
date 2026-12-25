"""KIT-PLATES (final run, kit e62fb58e): every plate G-code inside the conductor kit == its source 3MF plate G-code, by sha256 AND md5
(and the .gcode.md5 entry of both archives), plater_name == slot; P1F/P1A/P2 also == kit-b18 plates 1-3. Any mismatch is a stop (exit 1).
Controls that must FAIL: the N11 P3 (kit-b18 P3, white starter) vs the kit P3; the d9 C1 (kit-b18 C1) vs the kit C1; a 1-byte flip of the
kit P3 G-code (in memory) vs its source.
usage: python kit_plates_n12.py KIT.gcode.3mf kit-inputs.json KIT-B18.gcode.3mf packrec.json OUT.json"""
import hashlib, json, re, sys, zipfile

KIT, SPEC, B18, PACKREC, OUT = sys.argv[1:6]
spec = json.load(open(SPEC)); rec = json.load(open(PACKREC))


def plate_names(z):
    cfg = z.read("Metadata/model_settings.config").decode()
    out = {}
    for blk in re.findall(r"<plate>(.*?)</plate>", cfg, re.S):
        i = re.search(r'key="plater_id" value="(\d+)"', blk); n = re.search(r'key="plater_name" value="([^"]*)"', blk)
        if i:
            out[int(i.group(1))] = n.group(1) if n else ""
    return out


def plate(z, n):
    g = z.read("Metadata/plate_%d.gcode" % n)
    m = z.read("Metadata/plate_%d.gcode.md5" % n).decode().strip().lower() if "Metadata/plate_%d.gcode.md5" % n in z.namelist() else None
    return g, hashlib.sha256(g).hexdigest(), hashlib.md5(g).hexdigest(), m


kz = zipfile.ZipFile(KIT)
ksha = hashlib.sha256(open(KIT, "rb").read()).hexdigest()
names = plate_names(kz)
nplates = len([n for n in kz.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)])
print("KIT %s sha256 %s: %d plate G-codes, plater names %s" % (KIT, ksha, nplates, names))
assert ksha == rec["kit_sha256"], "kit sha != packrec"
rows = []; bad = []
kp = {}
for i, s in enumerate(spec["plates"], 1):
    slot = s["slot"]
    g, sh, md, m5 = plate(kz, i)
    kp[slot] = (i, g, sh, md)
    sz = zipfile.ZipFile(s["src"])
    g2, sh2, md2, m52 = plate(sz, s["plate"])
    ok = (sh == sh2 and md == md2 and (m5 is None or m5 == md) and (m52 is None or m52 == md2) and names.get(i) == slot
          and sh.startswith(rec["gcode"][slot]) and len(g) == len(g2))
    rows.append(dict(slot=slot, kit_plate=i, plater_name=names.get(i), kit_sha256=sh, kit_md5=md, kit_md5_entry=m5, src=s["src"],
                     src_plate=s["plate"], src_sha256=sh2, src_md5=md2, src_md5_entry=m52, bytes=len(g), packrec=rec["gcode"][slot], match=ok))
    print("PLATE %-5s kit plate %d (%s) sha %s md5 %s (entry %s) | src %s plate %d sha %s md5 %s (entry %s) | packrec %s | %d bytes -> %s"
          % (slot, i, names.get(i), sh[:16], md[:12], (m5 or "-")[:12], s["src"].split("A380-C3-12735012/")[-1], s["plate"], sh2[:16], md2[:12],
             (m52 or "-")[:12], rec["gcode"][slot], len(g), "MATCH" if ok else "MISMATCH"))
    if not ok:
        bad.append(slot)
bz = zipfile.ZipFile(B18)
bnames = plate_names(bz)
for slot, n in (("P1F", 1), ("P1A", 2), ("P2", 3)):
    g, sh, md, _ = plate(bz, n)
    ok = sh == kp[slot][2] and md == kp[slot][3] and bnames.get(n) == slot
    print("BYTE-ID %-4s kit-b18 plate %d (%s) sha %s md5 %s vs kit %s -> %s" % (slot, n, bnames.get(n), sh[:16], md[:12], kp[slot][2][:16],
                                                                              "MATCH" if ok else "MISMATCH"))
    rows.append(dict(slot=slot, byte_id_b18_plate=n, b18_sha256=sh, match=ok))
    if not ok:
        bad.append(slot + "-b18")
ctl = []
binv = {v: k for k, v in bnames.items()}
for slot in ("P3", "C1"):
    n = binv[slot]
    g, sh, md, _ = plate(bz, n)
    same = sh == kp[slot][2]
    ctl.append(not same)
    print("CONTROL KIT-PLATES N11 %s (kit-b18 plate %d sha %s) vs kit %s %s -> %s" % (slot, n, sh[:12], slot, kp[slot][2][:12],
          "FAIL (as required) NEGATIVE CONTROL OK" if not same else "MATCHED (BAD)"))
g = bytearray(kp["P3"][1]); j = len(g) // 2; g[j] ^= 1
fs = hashlib.sha256(bytes(g)).hexdigest()
ctl.append(fs != kp["P3"][2])
print("CONTROL KIT-PLATES flip: kit P3 byte %d xor 0x01 (in memory) sha %s vs source %s -> %s"
      % (j, fs[:12], kp["P3"][2][:12], "FAIL (as required) NEGATIVE CONTROL OK" if fs != kp["P3"][2] else "MATCHED (BAD)"))
okall = not bad and nplates == len(spec["plates"]) and all(ctl)
print("KIT-PLATES kit %s: %d/%d plates == source (sha256 + md5 + md5 entry + plater name + packrec), BYTE-ID P1F/P1A/P2 == kit-b18 %s; "
      "controls %d/%d NEGATIVE CONTROL OK -> %s" % (ksha[:8], len(spec["plates"]) - len([b for b in bad if not b.endswith("-b18")]),
                                                    len(spec["plates"]), "3/3" if not any(b.endswith("-b18") for b in bad) else "FAIL",
                                                    sum(ctl), len(ctl), "PASS" if okall else "FAIL (STOP) " + str(bad)))
json.dump(dict(kit=KIT, kit_sha256=ksha, rows=rows, bad=bad, controls_ok=sum(ctl), result="PASS" if okall else "FAIL"), open(OUT, "w"), indent=1)
sys.exit(0 if okall else 1)
