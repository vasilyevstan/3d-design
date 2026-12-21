"""C26 road reader: every extruding move of a packed P1 as a capsule record, cached to RUN/roads.npz.

Columns: obj, feat, tool, ztop, h, x0, y0, x1, y1, w (E-derived), wtag, line.
E-derived width (rounded-rectangle bead): w = A/h + h(1 - pi/4), A = E * pi*0.875^2 / L.
Aircraft frame: a = R^T (bed - offset) with R, offset from RUN/slice_log.json layout (the 3MF transform).
"""
import json, math, re, sys, zipfile
from pathlib import Path
import numpy as np

FA = math.pi * .875 ** 2
mv = re.compile(r"([XYZEIJ])(-?(?:\d+(?:\.\d*)?|\.\d+))")


def parse(g, names):
    feats, objs = [], [None]
    rows = []
    tool, obj, feat, z, h, w = 0, 0, -1, 0., .2, .42
    x = y = 0.
    for n, ln in enumerate(g.splitlines(), 1):
        c = ln[:1]
        if c == ";":
            if ln.startswith("; Z_HEIGHT:"):
                z = float(ln[11:])
            elif ln.startswith("; LAYER_HEIGHT:"):
                h = float(ln[15:])
            elif ln.startswith("; FEATURE:"):
                f = ln[10:].strip()
                if f not in feats: feats.append(f)
                feat = feats.index(f)
            elif ln.startswith("; LINE_WIDTH:"):
                w = float(ln[13:])
            elif ln.startswith("; start printing object, unique label id:"):
                nm = names.get(int(ln.split(":")[1]))
                if nm not in objs: objs.append(nm)
                obj = objs.index(nm)
            elif ln.startswith("; stop printing object"):
                obj = 0
            continue
        s = ln.strip()
        if len(s) == 2 and s[0] == "T" and s[1] in "0123":
            tool = int(s[1]); continue
        if not ln.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            continue
        a = dict((k, float(v)) for k, v in mv.findall(ln.partition(";")[0]))
        X, Y = a.get("X", x), a.get("Y", y)
        E = a.get("E", 0.)
        if "Z" in a and not ("X" in a or "Y" in a):
            x, y = X, Y; continue
        if E > 0 and ("X" in a or "Y" in a):
            if ln.startswith(("G2 ", "G3 ")) and "I" in a:
                cx, cy = x + a["I"], y + a["J"]
                r = math.hypot(x - cx, y - cy); t = math.atan2(y - cy, x - cx)
                d = 1 if ln.startswith("G3") else -1
                sw = d * ((d * (math.atan2(Y - cy, X - cx) - t)) % math.tau)
                k = max(1, math.ceil(abs(sw) * r / .25)); px, py = x, y
                for i in range(1, k + 1):
                    u = t + sw * i / k; nx, ny = cx + r * math.cos(u), cy + r * math.sin(u)
                    rows.append((obj, feat, tool, z, h, px, py, nx, ny, E / k, w, n)); px, py = nx, ny
            else:
                rows.append((obj, feat, tool, z, h, x, y, X, Y, E, w, n))
        x, y = X, Y
    A = np.array(rows, dtype=float)
    L = np.hypot(A[:, 7] - A[:, 5], A[:, 8] - A[:, 6])
    area = A[:, 9] * FA / np.maximum(L, 1e-6)
    wE = np.where(L > 0.02, area / A[:, 4] + A[:, 4] * (1 - math.pi / 4), A[:, 10])
    wE = np.clip(wE, .05, 2.0)
    return dict(obj=A[:, 0].astype(int), feat=A[:, 1].astype(int), tool=A[:, 2].astype(int), ztop=A[:, 3], h=A[:, 4],
                x0=A[:, 5], y0=A[:, 6], x1=A[:, 7], y1=A[:, 8], E=A[:, 9], w=wE, wtag=A[:, 10], line=A[:, 11].astype(int)), feats, objs


def load(run, gname="P1.3mf"):
    run = Path(run)
    cache = run / "roads.npz"
    src = run / gname
    if cache.exists() and cache.stat().st_mtime > src.stat().st_mtime:
        d = np.load(cache, allow_pickle=True)
        R = {k: d[k] for k in d.files if k not in ("feats", "objs")}
        return R, list(d["feats"]), list(d["objs"])
    with zipfile.ZipFile(src) as z:
        g = z.read("Metadata/plate_1.gcode").decode()
        si = z.read("Metadata/slice_info.config").decode()
    names = {int(a): b for a, b in re.findall(r'identify_id="(\d+)" name="([^"]+)"', si)}
    R, feats, objs = parse(g, names)
    np.savez(cache, feats=np.array(feats, dtype=object), objs=np.array(objs, dtype=object), **R)
    return R, feats, objs


def layout(run):
    return json.loads((Path(run) / "slice_log.json").read_text())["layout"]


@np.errstate(all="ignore")
def to_air(lay, name, P):
    p = lay[name]; R = np.array(p["rot"]); o = np.array(p["offset"])
    return (np.asarray(P) - o) @ R          # rows: R^T (b - o)


@np.errstate(all="ignore")
def to_bed(lay, name, A):
    p = lay[name]; R = np.array(p["rot"]); o = np.array(p["offset"])
    return np.asarray(A) @ R.T + o


def select(R, m):
    return {k: v[m] for k, v in R.items()}


def points(S, step=.01, levels=3, dz=None, bead=True):
    """Dense material samples (bed frame) of capsule records S: along + across each stadium, at `levels` slab heights."""
    out = []
    for i in range(len(S["x0"])):
        x0, y0, x1, y1, r = S["x0"][i], S["y0"][i], S["x1"][i], S["y1"][i], S["w"][i] / 2
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = ((x1 - x0) / L, (y1 - y0) / L) if L > 1e-9 else (1., 0.)
        t = np.arange(-r, L + r + 1e-9, step); s = np.arange(-r, r + 1e-9, step)
        if s[-1] < r - 1e-9: s = np.append(s, r)
        T, Sg = np.meshgrid(t, s, indexing="ij"); T, Sg = T.ravel(), Sg.ravel()
        d = np.where(T < 0, np.hypot(T, Sg), np.where(T > L, np.hypot(T - L, Sg), np.abs(Sg)))
        zt, hh = S["ztop"][i], S["h"][i]
        zs = [zt - hh * (j + .5) / levels for j in range(levels)] if dz is None else dz(zt, hh)
        for zz in zs:
            # rounded-rectangle bead (the E-width model): half-width (w-h)/2 + sqrt((h/2)^2 - u^2) at u from slab mid
            u = zz - (zt - hh / 2)
            rr = max(r - hh / 2, 0) + math.sqrt(max((hh / 2) ** 2 - u * u, 0)) if bead else r
            k = d <= rr + 1e-9
            X = x0 + ux * T[k] - uy * Sg[k]; Y = y0 + uy * T[k] + ux * Sg[k]
            out.append(np.column_stack([X, Y, np.full(X.shape, zz), np.full(X.shape, i)]))
    return np.vstack(out) if out else np.zeros((0, 4))


if __name__ == "__main__":
    for r in sys.argv[1:]:
        R, f, o = load(r)
        print(r, len(R["x0"]), f, o)
