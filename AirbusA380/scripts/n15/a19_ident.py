"""N15 A19.3 'G-IDENT and A9-IDENT, with differences only in the zones' (CAD side): every STL of RUN (print/ and body/) is
SHA-256 identical to REF (run_c994) except the 4 main-truck alloy STLs (print/{WR,WL,BR,BL}__alloy.stl and their body-frame
copies body/{..}-truck__alloy.stl); the in-zone removal-only proof for those is G-TRANSFER (i) (a19-cad.log).
A9-IDENT / A10-IDENT (a9_cad.py, reader unchanged) read FAIL as written on RUN because their bases (run_b, run_c1014) predate
A19; this gate states which of their changed files are A19's.
Control C-A19-IDENT (must FAIL): the same reader on run_c1014 vs run_c994 (W white leg differs: outside the truck alloy).
usage: a19_ident.py RUN REF CTL_RUN --log F"""
import sys, hashlib
from pathlib import Path
a = [x for x in sys.argv[1:] if not x.startswith("--")]; log = sys.argv[sys.argv.index("--log") + 1]
run, ref, cr = Path(a[0]), Path(a[1]), Path(a[2])
L = []
def out(s): L.append(s); print(s, flush=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
ALLOW = {"print/%s__alloy.stl" % u for u in ("WR", "WL", "BR", "BL")} | {"body/%s-truck__alloy.stl" % u for u in ("WR", "WL", "BR", "BL")}
def read(r):
    fa = sorted(str(p.relative_to(r / "stl")) for p in (r / "stl").rglob("*.stl"))
    fb = sorted(str(p.relative_to(ref / "stl")) for p in (ref / "stl").rglob("*.stl"))
    ch = [f for f in fa if f in fb and sha(r / "stl" / f) != sha(ref / "stl" / f)]
    return fa, fb, ch
fa, fb, ch = read(run)
ok = fa == fb and set(ch) <= ALLOW
out("INFO a19_ident.py sha256 %s; RUN %s vs REF %s: %d / %d STLs" % (sha(Path(__file__))[:12], run, ref, len(fa), len(fb)))
out("GATE A19-IDENT %s: STLs differing from run_c994: %d %s (allowed: the 4 main-truck alloy STLs, print + body frame); same file set %s; all others SHA-identical; in-zone removal-only: G-TRANSFER (i)" % (
    "PASS" if ok else "FAIL", len(ch), ch, fa == fb))
fa2, fb2, ch2 = read(cr)
ok2 = fa2 == fb2 and set(ch2) <= ALLOW
out("CONTROL C-A19-IDENT %s: %s vs run_c994: differing %s" % ("fails the gate as required: NEGATIVE CONTROL OK" if not ok2 else "PASSES -> CONTROL BROKEN", cr, ch2))
Path(log).write_text("\n".join(L) + "\n")
