"""FINAL-K K-5 fb1 enforcer geometry probe (read-only): inboard core zone at dilation 1.0 minus (mortise footprints + 0.30), per
wing, on the P3 bed; areas against the pylon-root footprint.  usage: c31kfb1geo.py OUT_WITH_input_brim --meshes=KIT"""
import json

import shapely as sh

import c31p3brim as B

z1 = B.cad_diff_zone(B.OUT / "input_brim.3mf", B.ARCH_C31D / "input_brim.3mf", 1.0)
mort = B.mortise_footprints()
pyr = B.pylon_root_footprints()
enf = B.kfb1_enforcer_polys(z1, mort)
out = {}
for w in B.WINGS:
    e = enf[w]
    out[w] = dict(zone1_components=[dict(bounds=[round(v, 2) for v in c.bounds], area=round(c.area, 2)) for c in B._comps(z1[w])],
                  enforcer_area=round(e.area, 3), enforcer_bounds=[round(v, 2) for v in e.bounds],
                  pyroot_area=round(pyr[w].area, 3), enforcer_in_pyroot=round(e.intersection(pyr[w]).area, 3),
                  enforcer_out_pyroot=round(e.difference(pyr[w]).area, 3),
                  mortise_in=[round(v, 2) for v in dict(mort[w])[f"Engine_{w[-1]}_In"].bounds],
                  enf_to_mortise_in=round(float(e.distance(dict(mort[w])[f"Engine_{w[-1]}_In"])), 3))
print(json.dumps(out, indent=1))
