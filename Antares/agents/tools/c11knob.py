"""c11 knob gate (part of R1's gate; dispute-c11 ruling item 3): first hits above the bumper strip's end at the tail corner, in the
rear-left zoom (the far corner, +y) and in photo-side (the near corner, -y), may only be owned by the rear bumper cover, rubber
moulding or rubbing strip. The ruling gates the rear-left zoom; photo-side is reported alongside. The pixel box is the projection of the corner volume x 68..75.1, |y| 22..28.6, z 16.9..18.5 on the
corner's side, every pixel centre; a hit counts when it lies above the strip's top (z > 17.22) and at or below the cover's top
(z <= 18.30, below the cover top 18.36: hits above it are the lid shut line, not a knob).
  python3 c11knob.py job <job.json>                 writes the worker job (c9gates_w.py)
  python3 c11knob.py reduce <out-prefix> [variant]  prints the owners and the gate line"""
import json, sys, re
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS)); import compare as cmp  # noqa: E402
CAMS = TOOLS.parent / "ref" / "cameras"
ZONES = {"rear-left": ("photo-rear-left.json", 1), "side": ("photo-side.json", -1)}
OWN = r"^Rear bumper (cover|rubber moulding|rubbing strip)$"
Z0, Z1 = 17.22, 18.30


def box(cam, sg):
    c = json.loads((CAMS / cam).read_text())
    P = np.array([[x, sg * y, z] for x in (68, 75.1) for y in (22, 28.6) for z in (16.9, 18.5)])
    uv = cmp.project(c, P)[0]; u0, v0 = np.floor(uv.min(0)).astype(int); u1, v1 = np.ceil(uv.max(0)).astype(int)
    return [[u + .5, v + .5] for u in range(u0, u1 + 1) for v in range(v0, v1 + 1)]


if sys.argv[1] == "job":
    T = [{"key": k, "kind": "points", "camera": str(CAMS / cam), "uv": box(cam, sg)} for k, (cam, sg) in ZONES.items()]
    Path(sys.argv[2]).write_text(json.dumps({"variants": [{"name": "base", "tasks": T}]}))
else:
    pre = sys.argv[2]; var = sys.argv[3] if len(sys.argv) > 3 else "base"
    A = np.load(pre + ".npz"); R = json.loads(Path(pre + ".json").read_text()); nm = ["-"] + R["names_all"]; bad = 0
    for k, (cam, sg) in ZONES.items():
        ids, P = A[f"{var}|{k}|ids"], A[f"{var}|{k}|P"]; uv = np.array(box(cam, sg)); own = {}
        for i, p, q in zip(ids, P, uv):
            if i and Z0 < p[2] <= Z1 and p[1] * sg > 0:
                own.setdefault(nm[i], []).append((q[0], q[1], *p))
        for n, l in sorted(own.items(), key=lambda t: -len(t[1])):
            l = np.array(l); ok = bool(re.search(OWN, n)); bad += 0 if ok or k != "rear-left" else len(l)
            print(f"KNOB {k:9s} {n:30s} {len(l):5d} px  u {l[:, 0].min():.0f}..{l[:, 0].max():.0f} v {l[:, 1].min():.0f}..{l[:, 1].max():.0f}"
                  f"  x {l[:, 2].min():.2f}..{l[:, 2].max():.2f} |y| {abs(l[:, 3]).min():.2f}..{abs(l[:, 3]).max():.2f} z {l[:, 4].min():.2f}..{l[:, 4].max():.2f}"
                  f"{'' if ok else '  <- NOT cover/rubber/strip' + ('' if k == 'rear-left' else ' (photo-side: reported, not gated)')}")
    print(f"KNOBRESULT {var} {'PASS' if bad == 0 else 'FAIL'} ({bad} rear-left px of other owners)")
