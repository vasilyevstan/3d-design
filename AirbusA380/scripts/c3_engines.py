"""GP7270 print backing (lead ruling R2): the frozen engine parts with two hidden additions.

    c3_engines.py SOURCE_DIR DEST

The engines print inlet-down. The core-cowl ring (alloy, slot 3) used to start 4.8 mm above the
fan disc (charcoal, slot 2), and the spinner tip started in the open inlet, so both deposited
in air. Slot 1 (white, already on those layers) gains a tube at the core-cowl radius, from inside the fan top up under the
ring; the real core splitter sits just behind the fan. The fan and ring trim the tube, so colours
do not overlap. The spinner tip ends in a flat on a white (slot 1) snip-off pin from the bed.
"""
import json
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

ENGINES = ("InL", "OutL", "InR", "OutR")
# Ruling R2 with its fallback 1: a Ø0.5/0.3 pin deposits only on some layers and a charcoal pin adds
# 26 colour changes, so the spinner tip ends in a Ø0.6 flat on a Ø0.8 white (nacelle slot, present on
# every layer below the tip) snip-off pin.
WALL, PIN_D, FLAT_D, TUBE_TOP = .50, .80, .60, 9.0


def load(path):
    t = trimesh.load(path)
    return md.Manifold(md.Mesh64(t.vertices.astype(float), t.faces.astype(np.uint64)))


def save(m, path):
    mesh = m.to_mesh64()
    trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)).export(path)


def core_ring(alloy, z=9.0):
    """The central core-cowl ring of the alloy part at height z: centre and outer radius."""
    rings = [c for c in alloy.slice(z).decompose() if c.area() > 1.]
    x, y, X, Y = min(rings, key=lambda c: c.area()).bounds()
    return np.array([(x+X)/2, (y+Y)/2]), (X-x+Y-y)/4


def build(src, dst):
    dst.mkdir(parents=True, exist_ok=False)
    report = {}
    for name in ENGINES:
        f = {s: src/f"GP7270-{name}-{s}.stl" for s in (1, 2, 3)}
        white, fan, alloy = (load(f[s]) for s in (1, 2, 3))
        c, r = core_ring(alloy)
        fan_top = fan.bounding_box()[5]
        # White like the nacelle (present on these layers, so no extra colour changes); it is hidden
        # behind the fan and ends under the alloy ring's first deposited layer.
        tube = (md.Manifold.cylinder(TUBE_TOP-(fan_top-.20), r, r, 96) - md.Manifold.cylinder(TUBE_TOP, r-WALL, r-WALL, 96).translate((0, 0, -.5))
                ).translate((c[0], c[1], fan_top-.20)) - fan - alloy
        # Spinner tip: the lowest fan vertex inside the core radius; flatten it where it reaches FLAT_D.
        v = np.asarray(fan.to_mesh64().vert_properties)[:, :3]
        tip = v[np.argmin(np.where(np.linalg.norm(v[:, :2]-c, axis=1) < r, v[:, 2], np.inf))]
        flat = next(z for z in np.arange(tip[2], tip[2]+1., .01) if fan.slice(z).area() >= np.pi*FLAT_D**2/4)
        flat = round(float(flat), 3)
        pin = md.Manifold.cylinder(flat, PIN_D/2, PIN_D/2, 48).translate((tip[0], tip[1], 0))
        new_fan = fan.trim_by_plane((0, 0, 1), flat)
        new_alloy, new_white = alloy, white + pin + tube
        clash = dict(tube_vs_white=(tube ^ white).volume(), tube_vs_fan=(tube ^ fan).volume(), tube_vs_alloy=(tube ^ alloy).volume(),
                     pin_vs_white=(pin ^ white).volume(), pin_vs_fan=(pin ^ new_fan).volume(), pin_vs_alloy=(pin ^ alloy).volume())
        bodies = dict(alloy=len(new_alloy.decompose()), fan=len(new_fan.decompose()), white=len(new_white.decompose()))
        if (max(clash.values()) > 1e-6 or bodies["fan"] != 1 or bodies["white"] != len(white.decompose())+2):
            raise ValueError((name, clash, bodies))
        save(new_white, dst/f[1].name)
        save(new_fan, dst/f[2].name)
        save(new_alloy, dst/f[3].name)
        report[name] = dict(core_centre=c.round(4).tolist(), core_radius=round(r, 4), fan_top=fan_top,
                            tube=dict(slot=1, z=[fan_top-.20, TUBE_TOP], wall=WALL), tube_mm3=round(tube.volume(), 4), tip=tip.round(4).tolist(),
                            spinner_flat=dict(z=flat, d=FLAT_D, removed_mm3=round(fan.volume()-new_fan.volume(), 5)),
                            pin=dict(d=PIN_D, slot=1, z=[0., flat], contact_mm2=round(new_fan.slice(flat+.001).area(), 4)),
                            clash_mm3=clash, bodies=bodies)
        print(name, "core r", round(r, 3), "fan top", round(fan_top, 3), "tip", tip.round(3).tolist(), "flat", flat,
              "tube", round(tube.volume(), 3), "mm3", bodies, flush=True)
    (dst/"engines.json").write_text(json.dumps(dict(source=str(src), report=report), indent=1))


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
