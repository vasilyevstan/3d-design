"""A2 diagnostic: deposited peg-fit witnesses that leave the 0.15-0.25 band, per witness, for N6 s9, D8 run4 and D5 run5.
usage: n7_stand_pegdiag.py OUT.json"""
import sys, json
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import n7_stand as N
from n7_stand import S, K

ST = N.R/"n7/r1/stand"
g = S.build_geometry(N.BODY, N.GEAR)
bed1 = N.p1_bed(g); bl = N.plate_layers(N.P1/"sliced.3mf", 30*K+1.)
host = S.StockK(S.beads_rows(bl, -1, 25*K), bed1)
runs = {"N6 s9": (N.S9/"sliced.3mf", np.eye(4), np.asarray(json.loads((N.S7/"g14.json").read_text())["offset"])),
        "D8 run4": (ST/"run4/sliced.3mf", np.asarray(json.loads((ST/"run4/d8.json").read_text())["Q"]),
                    np.asarray(json.loads((ST/"run4/g-stand.json").read_text())["offset"])),
        "D5 run5": (ST/"run5/sliced.3mf", np.asarray(json.loads((ST/"run5/d5.json").read_text())["Q"]),
                    np.asarray(json.loads((ST/"run5/g-stand.json").read_text())["offset"]))}
res = {}
for k, (p, Q, off) in runs.items():
    r = N.peg_fit(N.plate_layers(p), off, Q, g, host)
    res[k] = r
    print(k, N.fit_summary(r), flush=True)


def lu(r, i):
    io = r["rows"][i]["io"]
    return (io[1]["gap"], io[0]["gap"]) if len(io) == 2 else (None, None)


bad = sorted({i for r in res.values() for i, a in enumerate(r["rows"]) if len(a["io"]) == 2 and (a["io"][1]["gap"] < .15 or a["io"][0]["gap"] > .25)})
out = []
for i in bad:
    row = res["D5 run5"]["rows"][i]; z = row["origin"][2]
    vals = {k: lu(r, i) for k, r in res.items()}
    out.append(dict(i=i, z_head=z, dz_shoulder=z-g["shoulder"], origin=row["origin"], direction=row["direction"], lower_upper=vals))
    print("witness %d z %.3f (shoulder +%.2f) origin %s dir %s: %s" % (i, z, z-g["shoulder"], np.round(row["origin"], 3).tolist(), np.round(row["direction"], 3).tolist(),
          "; ".join("%s [%.3f, %.3f]" % (k, *v) for k, v in vals.items())), flush=True)
pair = [(lu(res["D5 run5"], i), lu(res["N6 s9"], i)) for i in range(len(res["D5 run5"]["rows"]))]
d = np.array([(a[0]-b[0], a[1]-b[1]) for a, b in pair if a[0] is not None and b[0] is not None])
print("D5 - N6 per witness: lower mean %+.4f min %+.4f max %+.4f; upper mean %+.4f min %+.4f max %+.4f (n %d)"
      % (d[:, 0].mean(), d[:, 0].min(), d[:, 0].max(), d[:, 1].mean(), d[:, 1].min(), d[:, 1].max(), len(d)))
Path(sys.argv[1]).write_text(json.dumps(dict(summary={k: N.fit_summary(r) for k, r in res.items()}, out_of_band=out), indent=1))
