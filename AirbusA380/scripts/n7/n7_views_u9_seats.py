"""N7 u9 views: record the seat offsets applied to the as-seated unit copy (VIEWS_DIR/seats-used.json; read by the compose,
verify and diff scripts).
usage: python3 n7_views_u9_seats.py seats SEATS_JSON SOURCE_KIND UNITS_SRC UNITS_LABEL OUT_JSON
       python3 n7_views_u9_seats.py units SEATED_UNITS_DIR SOURCE_KIND UNITS_SRC UNITS_LABEL OUT_JSON   (reads a6_seated_dz)
Placement = absolute_offset (seats.json 'stand' keys, what n7_a6_seated.py applies, A9 s2 / C03); deviation_from_design is
recorded for comparison only. Exit 1 if 'stand' and 'absolute_offset' disagree."""
import hashlib
import json
import sys
from pathlib import Path

mode, src, kind, usrc, ulab, out = sys.argv[1:7]
src = Path(src)
U = ("N", "WR", "WL", "BR", "BL")
if mode == "seats":
    SJ = json.loads(src.read_text())
    st = {u: float(SJ["stand"][u]) for u in U}
    ab = SJ.get("absolute_offset")
    if ab and any(abs(float(ab["%s-stand" % u])-st[u]) > 1e-9 for u in U):
        raise SystemExit("seats.json: 'stand' != 'absolute_offset' %s %s" % (st, ab))
    rec = dict(source=str(src), source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(), source_kind=kind,
               applied_key="stand = absolute_offset (as-seated = CAD + dz along body z, applied once; A9 s2, C03)",
               applied_dz=st, absolute_offset=ab, deviation_from_design=SJ.get("deviation_from_design"),
               design_datum=SJ.get("design_datum"), note=SJ.get("note"))
else:
    UJ = json.loads((src/"units.json").read_text())
    st = {u: float(UJ["%s-stand" % u].get("a6_seated_dz", 0.0)) for u in U}
    rec = dict(source=str(src/"units.json"), source_kind=kind, applied_key="a6_seated_dz (units.json of the seated copy)",
               applied_dz=st, deviation_from_design=None)
rec.update(units_src=usrc, units_label=ulab)
Path(out).parent.mkdir(parents=True, exist_ok=True)
Path(out).write_text(json.dumps(rec, indent=1))
print("SEATS", out, st, kind)
