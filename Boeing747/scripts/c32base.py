"""C32 Part A: copy the 6118e3d hosts; never deform the wing or its sockets."""
import json
import os
from pathlib import Path
import shutil
import sys

import manifold3d as mf
import numpy as np
import trimesh

BASE = Path(os.environ.get("C32_BASE", Path(__file__).resolve().parents[1])).resolve()
TABLE = -1.429040625


def load(path):
    mesh = trimesh.load(path)
    body = mf.Manifold(mf.Mesh64(np.asarray(mesh.vertices), np.asarray(mesh.faces, dtype=np.uint64)))
    assert body.status() == mf.Error.NoError
    return body


def build(out):
    dst = Path(out)
    geo = json.loads((BASE / "data/geometry.json").read_text())
    assert "c32_profile" not in geo, "Set C32_BASE to the archived 6118e3d Boeing747 directory"
    assert os.environ.get("C32_WING", "0") == "0", "The C32 kit uses the original hosts"
    dst.mkdir(parents=True, exist_ok=False)
    shutil.copytree(BASE / "stl", dst / "stl")
    shutil.copyfile(BASE / "data/stand31.json", dst / "stand31.json")
    # Retain the inactive provenance fields in the qualified geometry record.
    geo.update(c32_wing=False, c32_profile="REC", c32_knots=[
        [25., -3.65, .045], [30., -3.40, .055], [34.375, -3.24, .09],
        [40., -2.55, .13], [50., -1.25, .115], [60., -.30, .065], [66., 0., 0.]])
    (dst / "geometry.json").write_text(json.dumps(geo, indent=1))


if __name__ == "__main__":
    build(sys.argv[1])
