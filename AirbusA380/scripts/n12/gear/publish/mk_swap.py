"""N12 kit / print-set handoff -> body-frame reference map (stand-env python): PY mk_swap.py -> swap-kit.json + handoff.json (next to this script).
Generalised from mk_swap_b16.py for final_run.sh: parses the airframe builder's handoff (inputs.json kit_handoff: 'kit <path> sha256 <64>' or, for the N12
pre-kit print set, 'printset <path>/SHA256SUMS sha256 <64>'
and one '<sha256>  <body-frame STL>  <label>' row per changed part), re-hashes every row (exit 1 on any mismatch) and the kit itself.
The rows are the BODY-FRAME REFERENCES that kit_rows.py registers the kit print parts onto: aft-body-1..4 (aft-white/charcoal/alloy/red)
replace the N10 f139c aft-body; a Stabilizer-L/R-3 row replaces the N10 manifest stabiliser unless it is that same file (then N10 verbatim);
the stand row must be the inputs.json stand. old_* = the N10 file the row replaces (record: n10/air/a3/SHA256SUMS-b15G or the N10 owner
objects-manifest). The display blend itself is built from the kit print STLs (kit-rows.json), not from these rows."""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = json.loads((HERE / "inputs.json").read_text())
R = Path(IN["R"])
HO = R / IN["kit_handoff"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def resolve(p):
    """handoff paths are relative to R (n11/air/...) or to n11/air (t1/w4/...)."""
    for base in (R, R / "n11/air"):
        if (base / p).exists():
            return base / p
    return R / p


txt = HO.read_text()
kit = re.search(r"\b(?:kit|printset) (\S+) sha256 ([0-9a-f]{64})", txt)
assert kit, "handoff has no 'kit|printset <path> sha256 <64 hex>' line"
kit_ok = sha(R / IN["kit"]) == kit.group(2)
print(("OK  " if kit_ok else "BAD ") + "kit %s sha256 %s (handoff %s)" % (IN["kit"], kit.group(2), kit.group(1)))
rows = []
for m in re.finditer(r"^([0-9a-f]{64})  (\S+\.stl)  (.+)$", txt, re.M):
    p = resolve(m.group(2))
    got = sha(p)
    rows.append(dict(sha256=m.group(1), path=str(p), rel=str(p.relative_to(R)), label=m.group(3).strip(), got=got, ok=got == m.group(1)))
    print(("OK  " if got == m.group(1) else "BAD ") + got[:16] + "  " + m.group(2) + "  " + m.group(3).strip())
assert len(rows) == 7, len(rows)
B15G = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (R / "n10/air/a3/SHA256SUMS-b15G").read_text().splitlines()))
MAN = {p["name"]: p for p in json.loads((R / IN["manifest_b14pre"]).read_text())["parts"]}
OWN = {o["source_file"]: o["source_sha256"] for o in json.loads((R / "n10/gear/owner/final/objects-manifest.json").read_text())["objects"]
       if o["type"] == "MESH" and o.get("source_file", "").endswith(".stl")}
meshes, verbatim = [], []
for r in rows:
    name = Path(r["rel"]).stem
    if name.startswith("aft-body-"):
        meshes.append(dict(name=name, old_stl="n10/air/a2/b15/f139c/%s.stl" % name, old_sha256=B15G["a2/b15/f139c/%s.stl" % name],
                           old_record="n10/air/a3/SHA256SUMS-b15G", new=r["path"], new_sha256=r["sha256"],
                           record="%s (%s)" % (IN["kit_handoff"], r["label"])))
    elif name.startswith("Stabilizer-"):
        n10 = Path(MAN[name]["path"]).resolve()
        if n10 == Path(r["path"]).resolve():
            verbatim.append(name)
        else:
            meshes.append(dict(name=name, old_stl=str(n10.relative_to(R)), old_sha256=OWN[str(n10)], old_record="n10/gear/owner/final/objects-manifest.json",
                               new=r["path"], new_sha256=r["sha256"], record="%s (%s)" % (IN["kit_handoff"], r["label"])))
    else:
        assert name == "stand-body" and Path(r["path"]).resolve() == (R / IN["b10s2_dir"] / "stand-body.stl").resolve(), r
assert len([m for m in meshes if m["name"].startswith("aft-body-")]) == 4
bad = [r for r in rows if not r["ok"]] + ([] if kit_ok else ["kit"])
(HERE / "handoff.json").write_text(json.dumps(dict(handoff=str(HO), handoff_sha256=sha(HO), kit=kit.group(1), kit_sha256=kit.group(2), kit_ok=kit_ok,
                                                   rows=rows, bad=len(bad)), indent=1))
(HERE / "swap-kit.json").write_text(json.dumps(dict(src="%s (mk_swap.py)" % IN["kit_handoff"], names=[m["name"] for m in meshes], meshes=meshes,
                                                    not_swapped=dict(Stabilizer="N10 n10/air/a3/blend/airframe rows verbatim: %s" % (", ".join(verbatim) or "none"),
                                                                     stand="%s/stand-body.stl (the handoff stand row)" % IN["b10s2_dir"])), indent=1))
print("HANDOFF %s %s rows %d (body-frame refs replacing N10: %s; N10 verbatim: %s) bad %d -> %s" % (
    IN["kit_tag"], kit.group(2)[:8], len(rows), ", ".join(m["name"] for m in meshes), ", ".join(verbatim) or "none", len(bad), "PASS" if not bad else "FAIL"))
sys.exit(1 if bad else 0)
