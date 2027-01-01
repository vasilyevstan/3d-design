#!/usr/bin/env python3
"""N15 Amendment 5 (A5.3, A7) G-SOURCE: every G1 3MF object part is the published stl/ file, byte and facet.
For each normal part of each object in the G1 sliced 3MF (model_settings <part> source_file + the component mesh in
3D/Objects/*.model placed by its component and build-item transforms):
  (1) the STL the G1 plate loaded (G1/plates.json path with that source_file name) has SHA-256 == the published stl/ file
      mapped to it in PUBLISH/parts.tsv (staged publish folder; repo is read-only until publish);
  (2) the 3MF part mesh == that published file, facet for facet: the set of placed 3MF triangles (each vertex snapped to the
      nearest welded STL vertex within 0.001 mm, order-free) equals the set of the published STL's non-zero-area triangles, and every placed 3MF vertex is
      within 0.001 mm of a published-STL vertex and vice versa. Bambu drops zero-area facets on import; their count is
      printed (INFO), they add no volume or surface;
  (3) every published gear file is used by exactly one G1 part, and every G1 part maps to one published file.
Controls (must FAIL):
  C-SOURCE-SHIFT0.049        the G1 plate composed by layout_a380.py --shift-g1 0.049 (WR__white copy shifted +0.049 X):
                             its plates.json file no longer has the published SHA-256 (check 1);
  C-SOURCE-SHIFT0.049-3MF    the G1 3MF's WR__white component moved +0.049 X in memory (check 2).
usage: g_source.py LAYOUT PUBLISH_DIR [--stage] [--log F]
  --stage: (re)write PUBLISH_DIR/stl/G1-<unit>-<colour>-<slot>.stl as byte copies of the files G1 loaded, plus parts.tsv."""
import sys, re, json, zipfile, hashlib, shutil, subprocess, argparse
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import gate, ctl, info, LOGF  # noqa: E402

HERE = Path(__file__).resolve().parent
PY = sys.executable
SLOT = dict(white=1, charcoal=2, alloy=3, stock=2)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stage(lay, pub):
    sd = pub / "stl"; sd.mkdir(parents=True, exist_ok=True)
    for f in sd.glob("G1-*.stl"): f.unlink()   # C01: no stale G1 file from an earlier layout stays published
    g1 = zipfile.ZipFile(lay / "G1/G1.gcode.3mf"); gsha = hashlib.sha256(g1.read("Metadata/plate_1.gcode")).hexdigest()
    rows = ["file\tplate\tkit_plate_no\tams_slot\tsource_plate_gcode_sha256\tsha256\tsource"]
    for o in json.loads((lay / "G1/plates.json").read_text())["plates"][0]["objects"]:
        src = Path(o["path"]); u, c = src.stem.split("__")
        dst = sd / ("G1-%s-%s-%d.stl" % (u, c, SLOT[c])); shutil.copyfile(src, dst)
        rows.append("%s\tG1\t5\t%d\t%s\t%s\t%s byte copy (file loaded by the G1 plate, %s)" % (dst.name, SLOT[c], gsha, sha(dst), src.name, src.parent.relative_to(lay.parents[2]).as_posix()))
    (sd / "parts.tsv").write_text("\n".join(rows) + "\n")
    info("staged %d G1 files in %s (G1 plate G-code %s)" % (len(rows) - 1, sd, gsha[:16]))


def published(pub):
    rows = [r.split("\t") for r in (pub / "stl/parts.tsv").read_text().splitlines()[1:] if r.strip()]
    return {r[6].split(" ")[0]: (pub / "stl" / r[0], r[5]) for r in rows if r[1] == "G1"}


def parts3mf(path, moved=None):
    z = zipfile.ZipFile(path)
    top = z.read("3D/3dmodel.model").decode(); ms = z.read("Metadata/model_settings.config").decode()
    items = {m.group(1): np.array([float(x) for x in m.group(2).split()]) for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', top)}
    meshes = {}
    for n in z.namelist():
        if not n.startswith("3D/Objects/"): continue
        x = z.read(n).decode()
        for m in re.finditer(r'<object id="(\d+)"[^>]*>(.*?)</object>', x, re.S):
            V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2)), float)
            F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', m.group(2)), int)
            meshes[("/" + n, m.group(1))] = (V, F)
    out = {}
    for om in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S):
        oid = om.group(1); it = items.get(oid, np.array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], float))
        body = re.search(r'<object id="%s">(.*?)</object>' % oid, ms, re.S).group(1)
        names = dict(re.findall(r'<part id="(\d+)" subtype="normal_part"[^>]*>\s*<metadata key="name" value="[^"]*"/>.*?key="source_file" value="([^"]+)"', body, re.S))
        for cm in re.finditer(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]+)"', om.group(2)):
            V, F = meshes[(cm.group(1), cm.group(2))]
            t = np.array([float(x) for x in cm.group(3).split()])
            Rm = t[:9].reshape(3, 3); W = np.einsum("ij,jk->ik", V, Rm) + t[9:]
            W = np.einsum("ij,jk->ik", W, it[:9].reshape(3, 3)) + it[9:]
            assert np.isfinite(W).all()
            sf = names.get(cm.group(2))
            if moved and sf == moved[0]: W = W + np.asarray(moved[1])
            out[sf] = (W, F)
    return out


def check(lay_plates, g1_3mf, pub, moved=None, verbose=True):
    P = published(pub); bad = []
    loaded = {Path(o["path"]).name.replace("shift_", ""): Path(o["path"]) for o in json.loads(Path(lay_plates).read_text())["plates"][0]["objects"]}
    parts = parts3mf(g1_3mf, moved)
    if set(parts) != set(P): bad.append(("map", sorted(set(parts) ^ set(P))))
    rows = []
    for sf in sorted(parts):
        if sf not in P or sf not in loaded: bad.append((sf, "no published/loaded file")); continue
        pf, psha = P[sf]
        s_load = sha(loaded[sf]); s_pub = sha(pf)
        ok1 = s_load == s_pub == psha
        m = trimesh.load(pf, process=False, force="mesh")
        W, F = parts[sf]
        Vp = np.asarray(m.vertices)
        d1 = cKDTree(Vp).query(W)[0].max(); d2 = cKDTree(W).query(Vp)[0].max()
        nz = m.area_faces > 1e-12
        U, inv = np.unique(Vp, axis=0, return_inverse=True)            # STL vertices welded by exact equality
        dq, iq = cKDTree(U).query(W)                                     # each placed 3MF vertex -> nearest STL vertex
        iq = np.where(dq <= 1e-3, iq, -1 - np.arange(len(W)))
        key = lambda T: {tuple(sorted(t)) for t in T.tolist()}
        tp = key(inv.reshape(-1)[np.asarray(m.faces)][nz]); t3 = key(iq[F])
        ok2 = tp == t3 and len(F) == int(nz.sum()) and max(d1, d2) <= 1e-3
        if not ok1: bad.append((sf, "sha loaded %s published %s tsv %s" % (s_load[:12], s_pub[:12], psha[:12])))
        if not ok2: bad.append((sf, "mesh facets %d/%d nonzero, %d/%d triangles unmatched, vertex distance %.4f/%.4f" % (
            len(F), int(nz.sum()), len(t3 - tp), len(tp - t3), d1, d2)))
        rows.append("  %-18s -> %-26s sha %s %s; 3MF facets %d == STL non-zero %d (zero-area dropped %d); unmatched %d/%d; max vertex distance %.6f / %.6f" % (
            sf, pf.name, s_pub[:16], "==" if ok1 else "DIFF", len(F), int(nz.sum()), int((~nz).sum()), len(t3 - tp), len(tp - t3), d1, d2))
    if verbose:
        for r in rows: info(r)
    return bad, len(parts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("publish"); ap.add_argument("--stage", action="store_true")
    ap.add_argument("--run"); ap.add_argument("--log")
    a = ap.parse_args(); lay = Path(a.layout).resolve(); pub = Path(a.publish).resolve()
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    if a.stage: stage(lay, pub)
    g1 = lay / "G1/G1.gcode.3mf"
    info("G1 3MF %s sha %s; published dir %s (parts.tsv sha %s)" % (g1, sha(g1)[:16], pub / "stl", sha(pub / "stl/parts.tsv")[:16]))
    bad, n = check(lay / "G1/plates.json", g1, pub)
    gate("G-SOURCE", not bad, "%d G1 3MF parts: each part's loaded STL SHA-256 == the published stl/ file, facets equal, vertices within 0.001; one-to-one %s" % (n, bad[:4]))
    # control 1: G1 composed from a shifted STL (layout_a380 --shift-g1)
    sd = lay / "ctl/g1shift"
    r = subprocess.run([PY, str(HERE / "layout_a380.py"), a.run or json.loads((lay / "layout.json").read_text())["run"], str(sd), "--shift-g1", "0.049"], capture_output=True, text=True)
    if r.returncode: info("C-SOURCE-SHIFT0.049 construction failed: %s" % r.stderr[-400:])
    b1, _ = check(sd / "G1/plates.json", g1, pub, verbose=False)
    ctl("C-SOURCE-SHIFT0.049", not b1, "G1 plate composed from WR__white shifted +0.049 X: %s" % b1[:2])
    b2, _ = check(lay / "G1/plates.json", g1, pub, moved=("WR__white.stl", (0.049, 0, 0)), verbose=False)
    ctl("C-SOURCE-SHIFT0.049-3MF", not b2, "G1 3MF WR__white component +0.049 X (in memory): %s" % b2[:2])
