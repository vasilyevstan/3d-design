#!/usr/bin/env python3
"""N14 integration slice (amend3 Q1.1): n10_g1_slice.slice_round with a per-object seam setting injected into the assembled 3MF
after the extruder fix. SEAM = {"WL-tube": "back", "WR-tube": "front", "P0-WR-tube": "front"} by default (mirrored; each W tube's seam
>= 90 deg from its thin-side witness ray, which points -Y print for WL and +Y print for WR). usage: n14_slice_int.py OUT"""
import json, os, re, sys, zipfile, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import n10_g1_slice as S1

SEAM = json.loads(os.environ.get("N14_SEAM", '{}'))
OBJSET = json.loads(os.environ.get("N14_OBJSET", '{}'))   # amend5: per-object settings {object: {key: value}} (BL tube only)   # optional object seam_position (screen showed "back" did not move the WL thin-side loop seam)
# seam paint: per object the thin-side witness azimuth (print deg about the bore axis); triangles within +-90 deg of it are seam
# blockers, within +-45 deg of the opposite side enforcers (Bambu TriangleSelector codes: "8" blocker, "4" enforcer)
PAINT = json.loads(os.environ.get("N14_SEAM_PAINT", '{"WL-tube": -118.0, "WR-tube": 118.0, "P0-WR-tube": 118.0}'))
AXIS_BODY = {"WL-tube": (167.875, -31.14), "WR-tube": (167.875, 31.14), "P0-WR-tube": (167.875, 31.14),
             "BL-tube": (184.875, -13.06), "BR-tube": (184.875, 13.06), "P0-BR-tube": (184.875, 13.06)}
_fix = S1.fix_extruders


def fix_and_seam(out):
    _fix(out)
    src = out / "assembled.3mf"
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    log = []
    for k, (info, data) in enumerate(items):
        if info.filename != "Metadata/model_settings.config":
            continue
        txt = data.decode()

        def obj(m):
            body = m.group(0)
            sfs = re.findall(r'key="source_file" value="([^"]+)"', body)
            for nm, kv in OBJSET.items():
                if len(sfs) == 1 and Path(sfs[0]).name.startswith(nm + "__"):
                    head = body.split("<part ", 1)[0]
                    add = "".join('\n    <metadata key="%s" value="%s"/>' % (k, v) for k, v in kv.items())
                    head2 = re.sub(r'(<metadata key="name" value="[^"]*"/>)', lambda mm: mm.group(1) + add, head, count=1)
                    log.append("object %s %s: settings %s" % (m.group(1), Path(sfs[0]).name, kv))
                    return head2 + body[len(head):]
            for nm, pos in SEAM.items():
                if len(sfs) == 1 and Path(sfs[0]).name.startswith(nm + "__"):
                    head = body.split("<part ", 1)[0]
                    head2 = re.sub(r'(<metadata key="name" value="[^"]*"/>)', r'\g<1>\n    <metadata key="seam_position" value="%s"/>' % pos,
                                   head, count=1)
                    log.append("object %s %s: seam_position %s" % (m.group(1), Path(sfs[0]).name, pos))
                    return head2 + body[len(head):]
            return body
        txt = re.sub(r'<object id="(\d+)">.*?</object>', obj, txt, flags=re.S)
        items[k] = (info, txt.encode())
    # seam paint on the mesh of each painted object
    import numpy as np
    parts = {q["name"]: q for q in json.loads((out / "parts.json").read_text())["parts"]}
    cfg = dict(items)[next(i for i, _ in items if i.filename == "Metadata/model_settings.config")].decode() if False else \
        [d for i, d in items if i.filename == "Metadata/model_settings.config"][0].decode()
    top = [d for i, d in items if i.filename == "3D/3dmodel.model"][0].decode()
    for nm, w in PAINT.items():
        q = parts[nm]
        Mi = np.linalg.inv(np.array(q["print_to_body"]))
        ax = (Mi @ np.array([AXIS_BODY[nm][0], AXIS_BODY[nm][1], 0, 1.0]))[:2]
        oid = [m.group(1) for m in re.finditer(r'<object id="(\d+)">(.*?)</object>', cfg, re.S)
               if re.search(r'key="source_file" value="%s__' % re.escape(nm), m.group(2))]
        assert len(oid) == 1, (nm, oid)
        m = re.search(r'<object id="%s"[^>]*>\s*<components>\s*<component p:path="([^"]+)"[^>]*transform="([^"]+)"' % oid[0], top)
        path, tr = m.group(1).lstrip("/"), np.array([float(x) for x in m.group(2).split()])
        k = [j for j, (i, _) in enumerate(items) if i.filename == path][0]
        txt = items[k][1].decode()
        V = np.array([[float(a) for a in t] for t in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', txt)])
        V = V @ tr[:9].reshape(3, 3) + tr[9:12]
        nb = ne = 0

        def tri(mm):
            nonlocal nb, ne
            ids = [int(mm.group(j)) for j in (1, 2, 3)]
            cxy = V[ids, :2].mean(0) - ax
            if np.hypot(*cxy) < 0.05:
                return mm.group(0)
            d = abs((np.degrees(np.arctan2(cxy[1], cxy[0])) - w + 180) % 360 - 180)
            if d <= 90:
                nb += 1
                return mm.group(0)[:-2] + ' paint_seam="8"/>'
            if d >= 135:
                ne += 1
                return mm.group(0)[:-2] + ' paint_seam="4"/>'
            return mm.group(0)
        txt = re.sub(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"\s*/>', tri, txt)
        items[k] = (items[k][0], txt.encode())
        log.append("paint %s (object %s, %s): witness %.1f deg, axis print (%.3f, %.3f): blockers %d enforcers %d"
                   % (nm, oid[0], path, w, ax[0], ax[1], nb, ne))
    tmp = out / "assembled.seam.3mf"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in items:
            z.writestr(info, data)
    tmp.replace(src)
    (out / "seam-inject.log").write_text("\n".join(log) + "\n")
    print("  seam inject: %d objects" % len(log), flush=True)
    if sum(1 for x in log if x.startswith("paint ")) != sum(1 for q in json.loads((out / "parts.json").read_text())["parts"] if q["name"] in PAINT):
        raise SystemExit("seam paint count mismatch")


S1.fix_extruders = fix_and_seam
if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    had = subprocess.run(["defaults", "read", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"], capture_output=True).returncode == 0
    subprocess.run(["defaults", "write", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState", "-bool", "YES"])
    try:
        S1.slice_round(out)
    finally:
        if not had:
            subprocess.run(["defaults", "delete", "com.bambulab.bambu-studio", "ApplePersistenceIgnoreState"])
    import hashlib
    with zipfile.ZipFile(out / "sliced.3mf") as f:
        for nm in sorted(n for n in f.namelist() if n.endswith(".gcode")):
            raw = f.read(nm)
            print(nm, S1.plate_stats(raw), hashlib.sha256(raw).hexdigest()[:16])
