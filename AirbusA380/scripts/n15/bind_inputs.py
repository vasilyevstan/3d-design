#!/usr/bin/env python3
"""A20.8 C13 / C14 input binding for readers that stay pinned (seat_mains.py 51a7c7ab, gates_cad.py): run the reader unchanged
(runpy, same argv) with recorders on its input calls, and write the SHA-256 of every input it actually read, at read time.
usage:
  bind_inputs.py seat LAYOUT_DIR RUN --log F     seat_mains.py LAYOUT_DIR RUN --log F; writes seat-mains-bound.json next to F:
                                                 {"bind": {g1_3mf, g1_plate_gcode (member sha at read time), layout, build, hosts,
                                                 parts, reader, recipe, read (every recorded read)}, "rows": the reader's RES}
  bind_inputs.py cad RUN [gates_cad.py args]     gates_cad.py RUN [args]; keeps RUN/gates_cad.{log,json} as they were (the new log is
                                                 RUN/gates_cad-bind.log), checks the recomputed 'res' equals gates_cad.json, then writes
                                                 RUN/gates_cad-bound.json = gates_cad.json + "inputs" {path: sha256 of every STL read at read
                                                 time} + "reader" (gates_cad.py sha) + "bound_json" (the sha of gates_cad.json it equals)."""
import sys, json, runpy, hashlib, shutil, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
import common_a380 as CA                 # noqa: E402
import a20_seat as S                     # noqa: E402  (zip_recorder, seat_files, UNITS, MAINS, SM, SM_SHA)


def fsha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def record_tm2mf(rec):
    orig = CA.tm2mf
    def tm2mf(p, *a, **k):
        rec[str(Path(p).resolve())] = fsha(p); return orig(p, *a, **k)
    CA.tm2mf = tm2mf
    return orig


def record_trimesh(rec):
    import trimesh
    orig = trimesh.load
    def load(p, *a, **k):
        if isinstance(p, (str, Path)): rec[str(Path(p).resolve())] = fsha(p)
        return orig(p, *a, **k)
    trimesh.load = load


def seat(argv):
    lay, run = Path(argv[0]).resolve(), Path(argv[1]).resolve(); log = argv[argv.index("--log") + 1]
    s = fsha(S.SM)
    if not s.startswith(S.SM_SHA): raise SystemExit("seat_mains.py sha %s != %s" % (s[:8], S.SM_SHA))
    zrec = S.zip_recorder(); frec = {}
    record_tm2mf(frec); record_trimesh(frec)
    G1 = lay / "G1/G1.gcode.3mf"
    g1_before, lay_b, build_b = fsha(G1), fsha(lay / "layout.json"), fsha(run / "build.json")
    sys.argv = [str(S.SM), str(lay), str(run), "--log", log]
    t0 = time.time()
    g = runpy.run_path(str(S.SM), run_name="__main__")
    RES = g["RES"]
    key = (str(G1.resolve()), "Metadata/plate_1.gcode")
    if key not in zrec: raise SystemExit("G1 member not read through zipfile: %s" % list(zrec)[:4])
    F = S.seat_files(run)
    hosts = {}
    for k, p in F["hosts"].items():
        rp = str(Path(p).resolve())
        if k.startswith("P1F"):
            kk = [q for q in zrec if q[0] == rp]
            if not kk: raise SystemExit("P1F host %s not read" % p)
            hosts[k] = fsha(p)
        else:
            if rp not in frec: raise SystemExit("host %s not read" % p)
            hosts[k] = frec[rp]
    parts = {}
    for p in F["parts"]:
        rp = str(Path(p).resolve())
        if rp not in frec: raise SystemExit("part %s not read by seat_mains" % p)
        parts[p] = frec[rp]
    bj = json.loads((run / "build.json").read_text())["units"]
    bind = dict(g1_3mf=g1_before, g1_plate_gcode=zrec[key], layout=lay_b, build=build_b, hosts=hosts, parts=parts, reader=s,
                recipe={n: {k: bj[n]["upper"]["a20"][k] for k in ("v", "c", "tenon_dy")} for n in S.MAINS},
                read=dict(zip={"%s::%s" % k: v for k, v in zrec.items()}, files=frec), lay=str(lay), run=str(run), seconds=round(time.time() - t0, 1))
    if fsha(G1) != g1_before: raise SystemExit("G1 changed during the read")
    miss = [n for n in S.UNITS if n not in RES]
    out = Path(log).parent / "seat-mains-bound.json"
    json.dump({"bind": bind, "rows": RES}, open(out, "w"), indent=1, default=str)
    print("BOUND %s: rows %s%s; G1 %s member %s; layout %s build %s; reader %s; %d files read" % (
        out, sorted(RES), (" MISSING %s" % miss) if miss else "", g1_before[:8], zrec[key][:8], lay_b[:8], build_b[:8], s[:8], len(frec)))


def cad(argv):
    run = Path(argv[0]).resolve(); gc = HERE / "gates_cad.py"
    J0p, L0p = run / "gates_cad.json", run / "gates_cad.log"
    sj, sl = fsha(J0p), fsha(L0p); J0 = json.loads(J0p.read_text())
    bk = run / "bind-tmp"; bk.mkdir(exist_ok=True); shutil.copy2(J0p, bk / "gates_cad.json"); shutil.copy2(L0p, bk / "gates_cad.log")
    frec = {}; record_tm2mf(frec)
    sys.argv = [str(gc)] + list(argv)
    try:
        runpy.run_path(str(gc), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0): print("gates_cad exit %s" % e.code)
    J1 = json.loads(J0p.read_text())
    shutil.copy2(L0p, run / "gates_cad-bind.log")
    shutil.copy2(bk / "gates_cad.json", J0p); shutil.copy2(bk / "gates_cad.log", L0p)      # the evidence files stay byte-identical
    if fsha(J0p) != sj or fsha(L0p) != sl: raise SystemExit("restore of gates_cad.json / .log failed")
    shutil.rmtree(bk)
    same = json.dumps(J1["res"], sort_keys=True) == json.dumps(J0["res"], sort_keys=True)
    if not same:
        json.dump(J1, open(run / "gates_cad.json.bind-differs", "w"), indent=1, default=str)
        raise SystemExit("REFUSE: recomputed gates_cad res differs from gates_cad.json (kept as gates_cad.json.bind-differs); not bound")
    J0["inputs"] = {p: s for p, s in sorted(frec.items()) if p.endswith(".stl")}
    J0["reader"] = fsha(gc); J0["bound_json"] = sj
    json.dump(J0, open(run / "gates_cad-bound.json", "w"), indent=1, default=str)
    print("BOUND %s: res identical to gates_cad.json (%s, left byte-identical); %d STL digests; gates_cad.py %s" % (run / "gates_cad-bound.json", sj[:8], len(J0["inputs"]), J0["reader"][:8]))


if __name__ == "__main__":
    dict(seat=seat, cad=cad)[sys.argv[1]](sys.argv[2:])
