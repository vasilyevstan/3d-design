#!/usr/bin/env python3
"""C31b z8 run4 carry wrapper (deviation D-C31b-Z8RUN4).  c31z8.py itself is unchanged (REPOINT-ONLY vs 8caf095).

The C30 run4 kit (FF.RUN4 = C30_ROOT/build/run4) is deleted; it is not in git and cannot be rebuilt (C30 mid-pass code).
c31z8 reads it in exactly two functions, both on Fuselage_Aft* triangles aft of x 240 (1:200 frame):
  * pinned_registration(ms): the INFO dz re-measured on the pinned span;
  * crown_registration(ms): the Z8-REG validity GATE (on the --built kit) and the 'registration re-read' CONTROL (on KIT).
Its ref2 camera (run4/views/cams.json) is regenerated exactly by `c30g10.py fit` (declared rms 2.93 px = 0.724 mm).

Carry mode (run4 STLs absent): those two functions return the SEALED C31 values (REPORT.md of run82case, c31case.json),
and ONLY for a mesh whose read region is byte-identical to the sealed input it was measured on:
  * read region = every Fuselage_Aft* triangle (load_scaled, 1:200) with a vertex at x > X_READ (240.0); every section
    c31z8 takes for the registration (centre crown 245-255, fin-root LE keep x > 240, crown line 266-308) lies in it;
  * the sealed C31 kit (run78kitS) is identified by file SHA-256 against c31case.json (the repo's 8caf095 stl/ = run78kitS),
    the sealed --built kit (run65kit) likewise; their read-region hashes are then the carry keys;
  * every carried dict must reproduce its sealed 12-hex reg_hash (c17d73ee9edc re-read, 278c47eb8904 pinned / validity);
  * any other mesh reaching crown_registration / pinned_registration -> RuntimeError (no live run4 read, no silent pass).
GATE Z8B-RUN4-IDENT prints the identity; controls (must FAIL): C30 K1.0 kit as subject (read region differs), one
read-region vertex +0.01 z, a carried dict with dz +0.0001 (hash mismatch).

usage: PY c31z8b.py make-carry CASE_JSON REPORT_MD OUT_JSON
       PY c31z8b.py KIT OUT --carry DATA.json --sealed-kit SEALED_STL_DIR [--ctl-subject KIT_C30] [c31z8 args ...]
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

import c31z8 as Z

FF = Z.FF
X_READ = 240.0
KEYS = {"reread": "CONTROL Z8-R11-c registration re-read at the moved fin root",
        "pinned": "GATE Z8-REG ref2 crown registration PINNED",
        "validity": "GATE Z8-REG validity"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def parse_dict(s):
    m = re.search(r"\{'dx'.*?\}", s)
    d = eval(m.group(0).replace(" ... ", ""), {"__builtins__": {}})          # noqa: S307  (sealed literal)
    return {k: d[k] for k in Z.REG_KEYS}


def make_carry(case_json, report_md, out_json):
    case = json.loads(Path(case_json).read_text())
    body = case["body"]
    lines = {}
    for ln in Path(report_md).read_text().splitlines():
        if not ln.startswith("| z8 |"):
            continue
        if ln.count("`") < 2:
            continue
        txt = ln.split("`")[1]
        for k, pre in KEYS.items():
            if txt.startswith(pre):
                lines[k] = txt
    assert set(lines) == set(KEYS), lines.keys()
    # the REPORT shortens the re-read line; the span is the run4 fin-root station span (le4 .. le4 + 40), as in 'pinned'
    rr = lines["reread"]
    rr_d = re.search(r"re-read (\{'dx'.*?)\}; rows", rr)
    pinned = parse_dict(lines["pinned"])
    reread = eval(rr_d.group(1).split(" ... ")[0].rsplit(",", 1)[0] + "}", {"__builtins__": {}})   # noqa: S307
    reread.update(fin_root_station_span=pinned["fin_root_station_span"],
                  dx_finroot_le_info=float(re.search(r"'dx_finroot_le_info': (-?[\d.]+)\}; rows", rr).group(1)))
    reread = {k: reread[k] for k in Z.REG_KEYS}
    validity = parse_dict(lines["validity"])
    d = dict(ref="8caf095", sealed_case=dict(path=str(case_json), sha256=sha(case_json), manifest=case.get("sha256")),
             sealed_report=dict(path=str(report_md), sha256=sha(report_md)),
             lines=lines,
             carried=dict(reread=dict(reg=reread, sha12=re.search(r"re-read sha ([0-9a-f]{12})", rr).group(1)),
                          pinned=dict(reg=pinned, sha12=re.search(r"PASS sha ([0-9a-f]{12})", lines["pinned"]).group(1),
                                      info_dz=float(re.search(r"\(INFO\) (-?[\d.]+)", lines["pinned"]).group(1))),
                          validity=dict(reg=validity, sha12=re.search(r"PASS sha ([0-9a-f]{12})", lines["pinned"]).group(1))),
             run4_inputs={p: s for p, s in body["inputs"].items() if "boeing747_c30/build/run4/" in p},
             sealed_kit={Path(p).name: s for p, s in body["inputs"].items()
                         if "/build/run78kitS/stl/Fuselage_Aft" in p},
             sealed_built={Path(p).name: s for p, s in body["inputs"].items()
                           if "/build/run65kit/stl/Fuselage_Aft" in p})
    assert d["sealed_kit"] and d["sealed_built"], "sealed kit SHAs missing"
    Path(out_json).write_text(json.dumps(d, indent=1))
    print(f"make-carry: {out_json} reread {reread} pinned {pinned} validity {validity}; sealed kit {len(d['sealed_kit'])} "
          f"built {len(d['sealed_built'])} Fuselage_Aft files")


# ------------------------------------------------------------------ identity
def read_region(ms):
    T = FF.tris(ms, lambda k, m: k.startswith("Fuselage_Aft"))
    T = T[T[:, :, 0].max(1) > X_READ].reshape(-1, 9)
    T = T[np.lexsort(T.T[::-1])]
    return T


def read_hash(ms):
    T = read_region(ms)
    return hashlib.sha256(np.ascontiguousarray(T, dtype=np.float64).tobytes()).hexdigest(), len(T)


def file_ident(stldir, want):
    p = Path(stldir)
    p = p / "stl" if (p / "stl").is_dir() else p
    bad = {n: (sha(p / n)[:12] if (p / n).exists() else "missing", s[:12]) for n, s in want.items()
           if not (p / n).exists() or sha(p / n) != s}
    have = {f.name for f in p.glob("Fuselage_Aft*.stl")}
    extra = sorted(have - set(want))
    return not bad and not extra, bad, extra


def main():
    if sys.argv[1] == "make-carry":
        return make_carry(*sys.argv[2:5])
    a = sys.argv
    opt = lambda k: a[a.index(k) + 1] if k in a else None          # noqa: E731
    carry_p, sealed_kit, ctl_subject = opt("--carry"), opt("--sealed-kit"), opt("--ctl-subject")
    for k in ("--carry", "--sealed-kit", "--ctl-subject"):
        if k in a:
            i = a.index(k)
            del a[i:i + 2]
    built = opt("--built")
    live = any(Path(FF.RUN4, "stl").glob("*.stl")) or any(Path(FF.RUN4).glob("*.stl"))
    if live:
        Z.out(f"INFO Z8B run4 meshes present at {FF.RUN4}: c31z8 runs live (no carry)")
        return Z.main()
    if not carry_p or not sealed_kit or not built:
        print("CONTROL-INVALID z8: run4 meshes absent and no --carry/--sealed-kit/--built (D-C31b-Z8RUN4)")
        sys.exit(1)
    C = json.loads(Path(carry_p).read_text())
    cams = Path(FF.CAM_SIDE)
    Z.info("Z8B ref2 camera regenerated (c30g10.py fit; declared rms 2.93 px = 0.724 mm)", f"{cams} sha {sha(cams)[:12]}")
    # 1. carried dicts reproduce their sealed hashes
    hok = {k: Z.reg_hash(v["reg"])[:12] == v["sha12"] for k, v in C["carried"].items()}
    Z.gate("Z8B-RUN4-IDENT carried registrations reproduce their sealed reg_hash (REPORT run82case)", all(hok.values()),
           {k: (Z.reg_hash(v["reg"])[:12], v["sha12"]) for k, v in C["carried"].items()})
    tam = dict(C["carried"]["reread"]["reg"]); tam["dz"] = round(tam["dz"] + 0.0001, 4)
    Z.control("Z8B-RUN4-c carried re-read with dz +0.0001 must not reproduce the sealed hash",
              Z.reg_hash(tam)[:12] == C["carried"]["reread"]["sha12"], f"{Z.reg_hash(tam)[:12]} vs {C['carried']['reread']['sha12']}")
    # 2. the sealed kits by file SHA, then the read-region keys
    okk, badk, exk = file_ident(sealed_kit, C["sealed_kit"])
    okb, badb, exb = file_ident(built, C["sealed_built"])
    Z.gate("Z8B-RUN4-IDENT sealed inputs by file SHA-256: --sealed-kit = run78kitS, --built = run65kit (Fuselage_Aft*)",
           okk and okb, f"kit {len(C['sealed_kit'])} files bad {badk} extra {exk}; built {len(C['sealed_built'])} files bad {badb} extra {exb}")
    ms_seal, _ = Z.load_scaled(sealed_kit)
    ms_built, _ = Z.load_scaled(built)
    ms_kit, _ = Z.load_scaled(Path(a[1]))
    h_seal, n_seal = read_hash(ms_seal)
    h_built, n_built = read_hash(ms_built)
    h_kit, n_kit = read_hash(ms_kit)
    Z.gate(f"Z8B-RUN4-IDENT KIT read region (Fuselage_Aft tris with x > {X_READ}, 1:200) = the sealed C31 kit's", h_kit == h_seal,
           f"KIT {h_kit[:12]} ({n_kit} tris) vs sealed {h_seal[:12]} ({n_seal}); built {h_built[:12]} ({n_built})")
    if ctl_subject:
        hc, nc = read_hash(Z.load_scaled(ctl_subject)[0])
        Z.control(f"Z8B-RUN4-c C30 K1.0 kit as subject ({Path(ctl_subject).name}): read region = sealed", hc == h_seal,
                  f"{hc[:12]} ({nc}) vs {h_seal[:12]}")
    mp = {k: m.copy() for k, m in ms_kit.items()}
    k0 = sorted(k for k in mp if k.startswith("Fuselage_Aft"))[0]
    v = np.asarray(mp[k0].vertices).copy()
    i = int(np.nonzero(v[:, 0] > X_READ + 20)[0][0]); v[i, 2] += 0.01; mp[k0].vertices = v
    hp, _ = read_hash(mp)
    Z.control(f"Z8B-RUN4-c one read-region vertex +0.01 z ({k0} v{i}): read region = sealed", hp == h_seal, f"{hp[:12]} vs {h_seal[:12]}")
    if Z.BAD[0] or Z.BAD[1]:
        Z.out(f"SUMMARY c31z8: gate fails {Z.BAD[0]}, controls passing (BAD) {Z.BAD[1]} (carry identity failed; c31z8 not run)")
        sys.exit(1)
    # 3. carried registration functions (identity-keyed)
    tag = (f"[CARRIED D-C31b-Z8RUN4 (b): run4 deleted; read region identical to the sealed input; sealed case "
           f"{C['sealed_case']['sha256'][:12]}, REPORT {C['sealed_report']['sha256'][:12]}]")

    def no_run4():
        raise RuntimeError("run4 meshes absent: live run4 read forbidden in carry mode (D-C31b-Z8RUN4)")

    def crown_registration(ms):
        h = read_hash(ms)[0]
        k = "reread" if h == h_seal else "validity" if h == h_built else None
        if k is None:
            raise RuntimeError(f"crown_registration on a mesh whose read region {h[:12]} is neither sealed key (no live run4)")
        return dict(C["carried"][k]["reg"], carried=k)

    def pinned_registration(ms):
        if read_hash(ms)[0] != h_seal:
            raise RuntimeError("pinned_registration INFO needs run4 on a non-sealed read region (no live run4)")
        reg = dict(Z.Z8_CROWN_REG)
        reg["dz_remeasured_on_pinned_span_info"] = C["carried"]["pinned"]["info_dz"]
        reg["sha256"] = Z.reg_hash(reg)
        return reg

    Z.run4_ms, Z.crown_registration, Z.pinned_registration = no_run4, crown_registration, pinned_registration
    out0 = Z.out

    def out(s):
        if any(s.startswith(p) for p in KEYS.values()):
            s = f"{s} {tag}"
        out0(s)
    Z.out = out
    Z.main()


if __name__ == "__main__":
    main()
