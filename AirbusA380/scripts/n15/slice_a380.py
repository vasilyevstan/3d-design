#!/usr/bin/env python3
"""N15 slice of the gear plates (G1, PJ-A15) with Bambu Studio 02.09.01.70 CLI and the N12 e1 P2S recipe
(0.12 HQ, 0.20 first course; f1 white / f2 charcoal / f3 alloy). PJ-A15: f1 only, prime tower off.
Assemble -> extruder check (every part keeps its plates.json tool) -> slice. Deletes only the CLI's own exited-PID temp folders.
usage: slice_a380.py LAYOUT_OUT [G1|PJ-A15 ...]"""
import json, os, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path

BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILE = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
HOME = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/work/bshome")
PROTECT = {29153, 91978, 14870}


def fix_extruders(d):
    want = {}
    for pl in json.loads((d / "plates.json").read_text())["plates"]:
        for o in pl["objects"]:
            want[Path(o["path"]).name] = o["filaments"][0]
    src = d / "assembled.3mf"
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    log = []
    for k, (info, data) in enumerate(items):
        if info.filename != "Metadata/model_settings.config":
            continue
        txt = data.decode()

        def obj(m):
            body = m.group(0)
            parts = re.findall(r"<part .*?</part>", body, re.S)
            for p in parts:
                sf = Path(re.search(r'key="source_file" value="([^"]+)"', p).group(1)).name
                pe = re.search(r'key="extruder" value="(\d+)"', p)
                pe = int(pe.group(1)) if pe else None
                if len(parts) > 1 and pe != want[sf]:
                    raise RuntimeError("part %s extruder %s, wanted %d" % (sf, pe, want[sf]))
                log.append("object %s part %s extruder %s (want %d)" % (m.group(1), sf, pe, want[sf]))
            if len(parts) == 1:
                w = want[Path(re.search(r'key="source_file" value="([^"]+)"', parts[0]).group(1)).name]
                head = body.split("<part ", 1)[0]
                if 'key="extruder"' in head:
                    head2 = re.sub(r'(<metadata key="extruder" value=")\d+("/>)', r"\g<1>%d\g<2>" % w, head, count=1)
                else:
                    head2 = re.sub(r'(<metadata key="name" value="[^"]*"/>)', r'\g<1>\n    <metadata key="extruder" value="%d"/>' % w, head, count=1)
                body = head2 + body[len(head):]
            return body
        txt = re.sub(r'<object id="(\d+)">.*?</object>', obj, txt, flags=re.S)
        items[k] = (info, txt.encode())
    tmp = d / "assembled.fix.3mf"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in items:
            z.writestr(info, data)
    tmp.replace(src)
    (d / "extruder-check.log").write_text("\n".join(log) + "\n")


def clean_tmp(pids):
    root = Path(os.environ.get("TMPDIR", "/tmp")) / "bamboo_model"
    if not root.is_dir():
        return []
    gone = []
    for leaf in root.glob("*/*#*#*"):
        try:
            pid = int(leaf.name.split("#")[1])
        except (IndexError, ValueError):
            continue
        if pid in pids and pid not in PROTECT:
            try:
                os.kill(pid, 0); continue           # still alive
            except ProcessLookupError:
                shutil.rmtree(leaf, ignore_errors=True); gone.append(str(leaf))
    return gone


def slice_plate(d, name):
    pj = name == "PJ-A15"
    shutil.copy(PROFILE / "machine.json", d / "machine.json")
    p = json.loads((PROFILE / "process.json").read_text())
    if pj:
        p["enable_prime_tower"] = "0"
    if os.environ.get("A380_LAYER"):          # F1 fallback 2: the 0.16 process on G1 and PJ-A15 only (first course 0.20 kept)
        p["layer_height"] = os.environ["A380_LAYER"]
    (d / "process.json").write_text(json.dumps(p, indent=1))
    fils = ["f1.json"] if pj else ["f1.json", "f2.json", "f3.json"]
    for f in fils:
        shutil.copy(PROFILE / f, d / f)
    env = dict(os.environ, CFFIXED_USER_HOME=str(HOME))
    pids = []
    for label, cmd in [
        ("assemble", ["--load-settings", "machine.json;process.json", "--load-filaments", ";".join(fils),
                      "--load-assemble-list", str(d / "plates.json"), "--arrange", "0", "--orient", "0", "--export-3mf", str(d / "assembled.3mf")]),
        ("slice", ["--slice", "0", "--export-3mf", str(d / ("%s.gcode.3mf" % name)), str(d / "assembled.3mf")])]:
        if label == "slice":
            fix_extruders(d)
        t0 = time.time()
        with open(d / ("%s.log" % label), "wb") as lf:
            pr = subprocess.Popen([BS, *cmd], cwd=d, stdout=lf, stderr=subprocess.STDOUT, env=env)
            pids.append(pr.pid); rc = pr.wait()
        print("%s %s rc %d (%.0fs)" % (name, label, rc, time.time() - t0), flush=True)
        if rc:
            raise SystemExit("%s %s rc %d: %s" % (name, label, rc, (d / ("%s.log" % label)).read_text(errors="replace")[-1500:]))
    (d / "slicer_pids.json").write_text(json.dumps(pids))
    print("cleaned", clean_tmp(set(pids)))


def slice_project(src, d, name):
    """A13: slice a complete Studio project (P1F fore.3mf with its project_settings and per-part overrides) as is:
    the F10 recipe is the one embedded in the project; nothing is re-loaded or arranged."""
    src, d = Path(src).resolve(), Path(d).resolve(); d.mkdir(parents=True, exist_ok=True)
    proj = d / ("%s.3mf" % name); shutil.copy(src, proj)
    env = dict(os.environ, CFFIXED_USER_HOME=str(HOME))
    t0 = time.time()
    with open(d / "slice.log", "wb") as lf:
        pr = subprocess.Popen([BS, "--slice", "0", "--export-3mf", str(d / ("%s.gcode.3mf" % name)), str(proj)],
                              cwd=d, stdout=lf, stderr=subprocess.STDOUT, env=env)
        rc = pr.wait()
    print("%s project slice rc %d (%.0fs)" % (name, rc, time.time() - t0), flush=True)
    (d / "slicer_pids.json").write_text(json.dumps([pr.pid]))
    print("cleaned", clean_tmp({pr.pid}))
    if rc:
        raise SystemExit("%s slice rc %d: %s" % (name, rc, (d / "slice.log").read_text(errors="replace")[-1500:]))


if __name__ == "__main__":
    if sys.argv[1] == "--project":          # slice_a380.py --project SRC.3mf OUTDIR NAME
        slice_project(sys.argv[2], sys.argv[3], sys.argv[4]); raise SystemExit(0)
    out = Path(sys.argv[1]).resolve()
    for n in (sys.argv[2:] or ["G1", "PJ-A15"]):
        slice_plate(out / n, n)
