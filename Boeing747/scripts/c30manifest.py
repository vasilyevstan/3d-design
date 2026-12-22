"""C30 FF10 C10/C15: hashed input manifest written AT EVALUATION TIME by every gate, and a verifier that rejects stale inputs.

A gate calls
    man = Manifest("G11", project=PJ, slice_json=SJ, run=RUN)       # any of the three may be None
    man.input("c29_archive", path); man.control("g14ctl", path); ...
    ok, why = man.bind()        # binding check BEFORE the gate result is trusted (stale input -> gate FAIL)
    man.write(OUT_DIR / "g11.manifest.json", result={...})
The manifest records SHA-256 of: the archive, every archive member (plate G-code, .md5, model_settings.config, slice_info.config,
project_settings.config, 3D models), the slice JSON, geometry.json/layout, every STL of RUN/stl, the gate code and every local module
it imported, and every control input.

Binding (what makes a substituted input FAIL, not just "hash recorded"):
  B1 every plate G-code has its .md5 member and it matches (absence is a rejection, not "optional");
  B2 the slice JSON's per-plate costs[k].sha256 equals the archive's plate_k.gcode SHA-256 for EVERY plate.  Plates whose bytes are
     identical between two candidate archives (P2/P4 v4 -> v4w) are accepted as "reused identical"; a differing plate is STALE;
  B3 the slice JSON's layout object set and plate numbers equal the archive's slice_info.config object set per plate;
  B4 (RUN given) every RUN/stl/*.stl SHA-256 equals RUN/data/geometry.json stl_sha256 when that file exists (CAD = shipped STLs);
  B5 the slice JSON argv run dir resolves to the same directory as RUN (when both are given).
verify(manifest) re-hashes every recorded file and re-runs the binding; any changed byte -> STALE.

CLI
  c30manifest.py verify MANIFEST_JSON
  c30manifest.py control PROJECT GOOD_SLICE_JSON SUBSTITUTED_SLICE_JSON OUT_JSON [RUN]
      binds both; the substituted JSON (e.g. run4/slice_c30_v4.json against the v4w archive) must FAIL -> "NEGATIVE CONTROL OK".
"""
import hashlib
import json
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def archive_members(project):
    out = {}
    with zipfile.ZipFile(project) as z:
        for n in sorted(z.namelist()):
            if n.endswith(".png"):
                continue
            out[n] = sha_bytes(z.read(n))
    return out


def archive_plates(project):
    """{k: dict(sha256, md5_member, md5_actual)} for every Metadata/plate_k.gcode."""
    res = {}
    with zipfile.ZipFile(project) as z:
        names = set(z.namelist())
        for n in sorted(names):
            if n.startswith("Metadata/plate_") and n.endswith(".gcode"):
                k = int(n[len("Metadata/plate_"):-len(".gcode")])
                b = z.read(n)
                md5m = z.read(n + ".md5").decode().strip().lower() if n + ".md5" in names else None
                res[k] = dict(sha256=sha_bytes(b), md5_member=md5m, md5_actual=hashlib.md5(b).hexdigest())
        cfg = ET.fromstring(z.read("Metadata/slice_info.config")) if "Metadata/slice_info.config" in names else None
    objs = {}
    if cfg is not None:
        for p in cfg.findall("plate"):
            idx = [m.get("value") for m in p.findall("metadata") if m.get("key") == "index"]
            if idx:
                objs[int(idx[0])] = sorted((o.get("name"), o.get("skipped")) for o in p.findall("object"))
    return res, objs


def bind(project=None, slice_json=None, run=None):
    """Return (ok, problems, detail).  See module doc B1..B5."""
    probs, det = [], {}
    plates, objs = ({}, {})
    if project is not None:
        plates, objs = archive_plates(project)
        for k, p in plates.items():
            if p["md5_member"] is None:
                probs.append(f"B1 P{k}: .md5 member ABSENT")
            elif p["md5_member"] != p["md5_actual"]:
                probs.append(f"B1 P{k}: md5 member {p['md5_member']} != bytes {p['md5_actual']}")
        det["plates"] = {k: p["sha256"] for k, p in plates.items()}
    if slice_json is not None:
        sj = json.loads(Path(slice_json).read_text())
        if project is not None:
            reused, stale = [], []
            costs = sj.get("costs", {})
            for k, p in plates.items():
                c = costs.get(str(k), {})
                if c.get("sha256") is None:
                    stale.append(k); probs.append(f"B2 P{k}: slice JSON has no plate digest")
                elif c["sha256"] != p["sha256"]:
                    stale.append(k); probs.append(f"B2 P{k}: slice JSON digest {c['sha256'][:12]} != archive {p['sha256'][:12]} (STALE)")
                else:
                    reused.append(k)
            extra = sorted(set(costs) - {str(k) for k in plates})
            if extra:
                probs.append(f"B2 slice JSON plates {extra} not in the archive")
            det.update(plates_bound=reused, plates_stale=stale)
            lay = sj.get("layout", {})
            for k, ol in objs.items():
                want = sorted(n for n, l in lay.items() if l.get("plate") == k)
                have = sorted(n for n, s in ol)
                skipped = sorted(n for n, s in ol if str(s).lower() != "false")
                if have and want != have:
                    probs.append(f"B3 P{k}: layout objects {want} != archive objects {have}")
                if skipped:
                    probs.append(f"B3 P{k}: skipped objects {skipped}")
        if run is not None and sj.get("argv"):
            a = Path(sj["argv"][0])
            cand = [a, HERE / a]
            if not any(c.exists() and c.resolve() == Path(run).resolve() for c in cand):
                probs.append(f"B5 slice JSON run dir {sj['argv'][0]} != RUN {run}")
    if run is not None:
        g = Path(run) / "data" / "geometry.json"
        if g.exists():
            want = json.loads(g.read_text()).get("stl_sha256", {})
            bad = [n for n, h in want.items() if not (Path(run) / "stl" / n).exists() or sha_file(Path(run) / "stl" / n) != h]
            if bad:
                probs.append(f"B4 {len(bad)} STL(s) differ from data/geometry.json: {bad[:4]}")
            det["stl_bound_to_data_geometry"] = len(want) - len(bad)
    return not probs, probs, det


def code_files(extra=()):
    """The calling script and every local module it imported (by file in the scripts dir)."""
    fs = {Path(sys.argv[0]).resolve()}
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if f and Path(f).resolve().parent == HERE and Path(f).suffix == ".py":
            fs.add(Path(f).resolve())
    fs |= {Path(e).resolve() for e in extra}
    return sorted(fs)


class Manifest:
    def __init__(self, gate, project=None, slice_json=None, run=None):
        self.gate, self.project, self.slice_json, self.run = gate, project, slice_json, run
        self.inputs, self.controls = {}, {}
        self.t0 = time.strftime("%Y-%m-%d %H:%M:%S")
        self._bind = None

    def input(self, label, path):
        self.inputs[label] = Path(path)

    def control(self, label, path):
        self.controls[label] = Path(path)

    def bind(self):
        self._bind = bind(self.project, self.slice_json, self.run)
        return self._bind[0], self._bind[1]

    def record(self):
        files = {}
        if self.project is not None:
            files["archive"] = dict(path=str(Path(self.project).resolve()), sha256=sha_file(self.project))
        if self.slice_json is not None:
            files["slice_json"] = dict(path=str(Path(self.slice_json).resolve()), sha256=sha_file(self.slice_json))
        if self.run is not None:
            r = Path(self.run)
            for n in ("geometry.json", "data/geometry.json", "data/layout.json"):
                if (r / n).exists():
                    files[f"run:{n}"] = dict(path=str((r / n).resolve()), sha256=sha_file(r / n))
            for p in sorted((r / "stl").glob("*.stl")):
                files[f"stl:{p.name}"] = dict(path=str(p.resolve()), sha256=sha_file(p))
        for k, p in self.inputs.items():
            files[f"input:{k}"] = dict(path=str(p.resolve()), sha256=sha_file(p) if p.is_file() else None)
        for k, p in self.controls.items():
            files[f"control:{k}"] = dict(path=str(p.resolve()), sha256=sha_file(p) if p.is_file() else None)
        for p in code_files():
            files[f"code:{p.name}"] = dict(path=str(p), sha256=sha_file(p))
        return files

    def write(self, out, result=None):
        if self._bind is None:
            self.bind()
        ok, probs, det = self._bind
        man = dict(gate=self.gate, evaluated_at=self.t0, written_at=time.strftime("%Y-%m-%d %H:%M:%S"), argv=sys.argv,
                   project=None if self.project is None else str(Path(self.project).resolve()),
                   slice_json=None if self.slice_json is None else str(Path(self.slice_json).resolve()),
                   run=None if self.run is None else str(Path(self.run).resolve()),
                   files=self.record(),
                   archive_members=archive_members(self.project) if self.project is not None else None,
                   binding=dict(ok=ok, problems=probs, detail=det), result=result)
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(man, indent=1, default=str))
        print(f"MANIFEST {self.gate}: {len(man['files'])} hashed files, binding {'OK' if ok else 'FAIL ' + '; '.join(probs)} -> {out}")
        return man


def verify(manifest_path):
    """Re-hash every recorded file and re-run the binding.  Returns (ok, problems)."""
    m = json.loads(Path(manifest_path).read_text())
    probs = []
    for label, f in m["files"].items():
        p = Path(f["path"])
        if f["sha256"] is None:
            continue
        if not p.exists():
            probs.append(f"{label}: MISSING {p}")
        elif sha_file(p) != f["sha256"]:
            probs.append(f"{label}: STALE (bytes changed since evaluation)")
    if m.get("archive_members") and m.get("project"):
        now = archive_members(m["project"]) if Path(m["project"]).exists() else {}
        d = sorted(n for n in set(now) | set(m["archive_members"]) if now.get(n) != m["archive_members"].get(n))
        if d:
            probs.append(f"archive members changed: {d[:6]}")
    ok_b, pb, _ = bind(m.get("project"), m.get("slice_json"), m.get("run"))
    probs += pb
    if not m.get("binding", {}).get("ok", False):
        probs.append("binding failed at evaluation time")
    return not probs, probs


def main():
    a = sys.argv[1:]
    if a and a[0] == "verify":
        ok, probs = verify(a[1])
        print(f"VERIFY {a[1]}: {'OK' if ok else 'REJECT'} {probs}")
        sys.exit(0 if ok else 1)
    if a and a[0] == "control":
        pj, good, bad, out = Path(a[1]), Path(a[2]), Path(a[3]), Path(a[4])
        run = Path(a[5]) if len(a) > 5 else None
        ok_g, pg, dg = bind(pj, good, run)
        ok_b, pb, db = bind(pj, bad, run)
        print(f"GATE manifest binding {good.name} vs {pj.name}: {'PASS' if ok_g else 'FAIL'} "
              f"(plates bound {dg.get('plates_bound')}, stale {dg.get('plates_stale')}) {pg}")
        print(f"CONTROL substituted {bad.name} vs {pj.name}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok_b else 'PASSED - CONTROL BROKEN'} "
              f"(reused identical {db.get('plates_bound')}, STALE {db.get('plates_stale')}) {pb}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(dict(good=dict(ok=ok_g, problems=pg, detail=dg), substituted=dict(ok=ok_b, problems=pb, detail=db)), indent=1))
        sys.exit(0 if ok_g and not ok_b else 1)
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
