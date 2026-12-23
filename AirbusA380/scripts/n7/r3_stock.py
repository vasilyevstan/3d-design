#!/usr/bin/env python3
"""Read-only BLG flange stock probe; one JSON object on stdout."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/scripts"))
import numpy as np
import shapely as sh
from scipy import ndimage
import n7_u10_insert as m


def plate_bytes(path, plate):
    if not zipfile.is_zipfile(path):
        return path.read_bytes()
    with zipfile.ZipFile(path) as archive:
        return archive.read(f"Metadata/plate_{plate}.gcode")


def parse(raw, zmax=None):
    lines = raw.decode().splitlines(True)
    if zmax is not None:
        for i, line in enumerate(lines):
            if line.startswith("; Z_HEIGHT:") and float(line.split(":")[1]) > zmax:
                lines = lines[:i]
                break
    return m.C.parse_gcode(lines)[0]


def intervals(stock, xy, low, high):
    """Intersect body-Z rays with the actual bead polygons in each layer slab."""
    origin = xy @ stock.R[:, :2].T + stock.t
    v = stock.R[:, 2]
    d = v[:2] @ v[:2]
    if v[2] <= 0:
        raise ValueError("stock frame must have positive print Z per body Z")
    runs = [[] for _ in xy]
    for i, poly in sorted(stock.poly.items()):
        prev = stock.z[i-1] if i else 0
        a = np.maximum(low, (prev-origin[:, 2])/v[2])
        b = np.minimum(high, (stock.z[i]-origin[:, 2])/v[2])
        ix = np.flatnonzero(b-a > 1e-8)
        if not len(ix):
            continue
        if d < 1e-16:
            for j in ix[sh.contains_xy(poly, *origin[ix, :2].T)]:
                runs[j].append((a[j], b[j]))
            continue
        p = origin[ix, :2]
        ends = np.stack((p+a[ix, None]*v[:2], p+b[ix, None]*v[:2]), axis=1)
        lines = sh.linestrings(ends)
        crossing = sh.intersects(poly, lines)
        ix = ix[crossing]
        clipped = sh.intersection(lines[crossing], poly)
        parts, owners = sh.get_parts(clipped, return_index=True)
        # A tangent point has no stock thickness. Unpack mixed collections as well.
        mixed = sh.get_type_id(parts) == 7
        if mixed.any():
            more, idx = sh.get_parts(parts[mixed], return_index=True)
            owners = np.r_[owners[~mixed], owners[mixed][idx]]
            parts = np.r_[parts[~mixed], more]
        linear = sh.get_type_id(parts) == 1
        seg, js = parts[linear], ix[owners[linear]]
        if len(seg):
            za = ((sh.get_coordinates(sh.get_point(seg, 0))-origin[js, :2]) @ v[:2])/d
            zb = ((sh.get_coordinates(sh.get_point(seg, -1))-origin[js, :2]) @ v[:2])/d
            for j, z0, z1 in zip(js, np.minimum(za, zb), np.maximum(za, zb)):
                if z1-z0 > 1e-8:
                    runs[j].append((z0, z1))
    for j, ray in enumerate(runs):
        merged = []
        for a, b in sorted(ray):
            if merged and a <= merged[-1][1]+1e-7:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        runs[j] = merged
    return runs


class Probe:
    def __init__(self, a, unit, packed, host, translation, air):
        u = a.units
        j = json.loads((u/"units.json").read_text())[unit]
        self.off = json.loads(a.seats.read_text())["absolute_offset"][unit]
        g = m.gj_sides(a.gjoint_log, unit)
        self.shift = np.round(np.array([g["xp"]-g["xm"], g["yp"]-g["ym"]])/0.02)*0.01
        hinge = j["u9_hinge"]
        self.y_hinge = hinge["hinge"]
        self.slope = np.tan(np.deg2rad(hinge["beta"]))
        self.zu = j["flange_under_body_z"]+self.off+hinge["flange_dz"]
        self.zf = j["seat_face_body_z"]+self.off+hinge["flange_dz"]
        self.poly = m.GT.footprint(m.GT.tris(m.GT.mload(u/"u9members"/f"{unit}-seat.npz", self.off)))
        self.domain = self.poly.buffer(a.outer_band)
        self.outer = a.outer_band > 0
        self.window_depth = a.window_depth
        lo = np.r_[np.array(self.domain.bounds[:2])-0.1, self.zu-1.1]
        hi = np.r_[np.array(self.domain.bounds[2:])+0.1, self.zf+2.6]
        if a.full:
            lo, hi = lo-[.15,.15,.4], hi+[.15,.15,1.5]
        delta = np.r_[self.shift, 0.]
        self.air = m.UA9.crop(air-delta, lo, hi)
        self.white_cad = m.UA9.crop(m.GT.tris(m.GT.mload(u/"parts"/f"{unit}-white.npz", self.off)), lo, hi)
        self.box = lo, hi
        self.white = self.stock(packed, getattr(a, "source_units", None) or u, a.layout, unit)
        self.host = m.GJ.Stock(host, m.C.AZ, translation, lo+delta, hi+delta)

    def stock(self, packed, units, layout, unit):
        pm = np.array(json.loads((units/"units.json").read_text())[unit]["print_M"])
        offset = json.loads(layout.read_text())[unit]["offset"]
        t = pm[:3, 3]+offset-pm[:3, 2]*self.off
        return m.StockT(packed, pm[:3, :3], t, *self.box, tools=(0,))

    def measure(self, xy):
        in_poly = sh.covers(self.poly, sh.points(xy))
        in_domain = sh.covers(self.domain, sh.points(xy))
        bend = self.slope*np.maximum(np.abs(xy[:, 1])-self.y_hinge, 0.)
        zu, zf = self.zu+bend, self.zf+bend
        bottom = zu-self.window_depth
        skin = np.full(len(xy), np.nan)
        valid = np.zeros(len(xy), bool)
        white_cad = m.UA9.hits(self.white_cad, xy)
        for i, hits in enumerate(m.UA9.hits(self.air, xy)):
            skin[i] = next((z for z, _ in hits if z >= zu[i]-.30), np.nan)
            if not in_domain[i]:
                continue
            if not in_poly[i]:
                valid[i] = self.outer
                continue
            w = white_cad[i]
            depth = sum(-s for z, s in w if z < zu[i]-.02)
            valid[i] = (depth <= 0 and any(z >= zu[i]-.02 and s < 0 for z, s in w)
                        and not any(z > zf[i]+.05 for z, _ in w)
                        and np.isfinite(skin[i]) and skin[i]-zf[i] <= 1.0)
        ix = np.flatnonzero(valid)
        result = np.full(len(xy), np.nan)
        white_bottom, host_bottom = result.copy(), result.copy()
        missing, sat = np.zeros(len(xy), bool), np.zeros(len(xy), bool)
        if not len(ix):
            return result, white_bottom, host_bottom, missing, sat, valid
        wl = intervals(self.white, xy[ix], bottom[ix], zf[ix]+1.05)
        hhi = np.where(np.isfinite(skin[ix]), skin[ix]+.5, zf[ix]+1.5)
        hl = intervals(self.host, xy[ix]+self.shift, bottom[ix], hhi)
        for i, w, h in zip(ix, wl, hl):
            # Keep disjoint lower runs. Reject upper runs that are not in the seat window.
            eligible = [(lo, hi) for lo, hi in w if abs(hi-zf[i]) <= 1.0 and lo <= zf[i]+.05]
            if not eligible:
                continue
            lo, _ = eligible[0]
            white_bottom[i] = lo
            sat[i] = lo <= bottom[i]+1e-7
            if sat[i]:
                # This is an unresolved lower interval, not a measured flange bottom.
                continue
            hb = next((max(lo, a) for a, b in h if b > lo+1e-8), None)
            if hb is None:
                missing[i] = True
            else:
                host_bottom[i] = hb
                result[i] = hb-lo
        return result, white_bottom, host_bottom, missing, sat, valid


def witness(xy, values, bottoms, tops, mask):
    ix = np.flatnonzero(mask & np.isfinite(values))
    if not len(ix):
        return None
    j = ix[np.argmax(values[ix])]
    return dict(xy=xy[j].tolist(), r3=float(values[j]),
                white_bottom=float(bottoms[j]), host_bottom=float(tops[j]))


def scan(a, p, unit):
    # Include the exact C01/C05 replay pins as an independent phase.
    pin = np.array([147.65928, 9.3345] if unit.startswith("BR") else [147.797, -9.344])
    xmin, ymin, xmax, ymax = p.domain.bounds
    step = a.xy_step
    rad = .025
    span = np.arange(-int(np.ceil(rad/step)), int(np.ceil(rad/step))+1)*step
    dx, dy = np.meshgrid(span, span)
    disc = dx**2+dy**2 <= rad**2+1e-12
    rows = []
    for phase in (pin % step, (pin+step/2) % step):
        xs = np.arange(np.floor(xmin/step)*step+phase[0], xmax+step, step)
        ys = np.arange(np.floor(ymin/step)*step+phase[1], ymax+step, step)
        x, y = np.meshgrid(xs, ys)
        xy = np.c_[x.ravel(), y.ravel()]
        val, w, h, missing, sat, valid = p.measure(xy)
        over = np.isfinite(val) & (val > a.cap)
        stable = ndimage.binary_erosion(over.reshape(x.shape), structure=disc).ravel() if a.a12 else over.copy()
        # Check the disc on an independent, finer lattice for each surviving sampled centre.
        if a.a12 and stable.any():
            pitch = step/2
            v = np.arange(-int(np.ceil(rad/pitch)), int(np.ceil(rad/pitch))+1)*pitch
            gx, gy = np.meshgrid(v, v)
            offsets = np.c_[gx.ravel(), gy.ravel()]
            offsets = offsets[np.sum(offsets**2, axis=1) <= rad**2+1e-12]
            for batch in np.array_split(np.flatnonzero(stable), max(1, (int(stable.sum())+63)//64)):
                more = p.measure((xy[batch, None, :]+offsets).reshape(-1, 2))[0].reshape(len(batch), -1)
                stable[batch] = np.all(more > a.cap, axis=1)
        # Measure transverse over-cap run through the strongest rejected witness.
        rejected = witness(xy, val, w, h, over & ~stable)
        width = None
        if rejected:
            center = np.array(rejected["xy"])
            off = np.arange(-100, 101)*.0005
            across = (p.measure(center+np.c_[np.zeros(len(off)), off])[0] > a.cap)
            breaks = np.flatnonzero(~across)
            left = max((i for i in breaks if i < 100), default=-1)
            right = min((i for i in breaks if i > 100), default=len(off))
            width = (right-left-1)*.0005
        rows.append(dict(phase=phase.tolist(), valid_columns=int(valid.sum()),
                         paired_columns=int(np.isfinite(val).sum()), host_missing=int(missing.sum()),
                         window_bottom_crossings=int(sat.sum()), raw_over_cap=int(over.sum()),
                         counted_over_cap=int(stable.sum()), raw_max=witness(xy, val, w, h, valid),
                         counted_max=witness(xy, val, w, h, stable),
                         strongest_filtered=rejected, its_y_run_width=width))
    test = pin[None, :]+np.array([[0, 0], [0, -.001], [0, .001]])
    v, w, h, _, _, _ = p.measure(test)
    replay = witness(test, v, w, h, np.arange(3) == 0)
    if replay:
        # C01/C05 sampled, rather than intersected, the same layers in body Z.
        pitch = .0005
        wb, hb = np.ceil(np.array([w[0], h[0]])/pitch-1e-9)*pitch
        replay["r3_original_z_sampling_mm"] = round(float(hb-wb), 5)
    return dict(shift_xy=p.shift.tolist(), absolute_offset_z=p.off,
                c01_c05_replay=replay,
                replay_neighbours=[None if not np.isfinite(n) else float(n) for n in v[1:]], phases=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("p4", type=Path, help="packed kit 3MF, one-plate 3MF, or extracted G-code")
    ap.add_argument("--plate", type=int, default=4, help="P4 member number in archive; use 1 for single plate")
    ap.add_argument("--host", type=Path, required=True, help="packed airframe kit containing P1")
    ap.add_argument("--host-registration", type=Path, default=m.GJ.P1F,
                    help="source P1 3MF with named Fuselage build item, byte-identical P1 G-code (default: frozen k13)")
    for name in ("units", "layout", "seats", "gjoint-log"):
        ap.add_argument("--"+name, type=Path, required=True)
    ap.add_argument("--expect-p4", help="expected P4 SHA256 prefix")
    ap.add_argument("--xy-step", type=float, default=.005)
    ap.add_argument("--cap", type=float, default=.600)
    ap.add_argument("--outer-band", type=float)
    ap.add_argument("--window-depth", type=float,
                    help="search below CAD flange underside (mm); default C01/C05 local lip band, use 1 for deep diagnostics")
    ap.add_argument("--a12", action="store_true", help="require an over-cap 0.025 mm radius disc on sampled XY")
    ap.add_argument("--full", action="store_true", help="run full A12 domain and interval attribution")
    ap.add_argument("--full-controls", action="store_true", help="run 0.40 and 0.80 mm frozen patch drops")
    ap.add_argument("--historical-p4", type=Path, help="kit-19 archive for control C3 using frozen u11b solids")
    ap.add_argument("--old-disc-audit", action="store_true", help="replay and reclassify the prior broad probe's candidate discs")
    ap.add_argument("--source-units", type=Path, help="alternate P4 print transform, not alternate CAD masks")
    ap.add_argument("--output", type=Path, help="optionally save the same JSON printed to stdout")
    ap.add_argument("--summary", action="store_true", help="print a brief result when using --output")
    a = ap.parse_args()
    if not a.full and (a.full_controls or a.historical_p4 or a.source_units or a.old_disc_audit):
        ap.error("controls require --full")
    if a.summary and not a.output:
        ap.error("--summary requires --output")
    if a.full:
        if a.outer_band not in (None,.30) or a.window_depth not in (None,1.) or a.cap != .600:
            ap.error("A14 --full requires outer band exactly 0.30 mm, depth exactly 1.00 mm, cap exactly 0.600 mm")
        a.outer_band, a.window_depth, a.a12 = .30, 1., True
    else:
        a.outer_band = 0. if a.outer_band is None else a.outer_band
        a.window_depth = .22 if a.window_depth is None else a.window_depth
    if not 0 < a.xy_step <= .005 or not 0 <= a.outer_band <= .30 or not 0 < a.window_depth <= 1:
        ap.error("require 0 < --xy-step <= .005, 0 <= --outer-band <= .30, and 0 < --window-depth <= 1")
    raw = plate_bytes(a.p4, a.plate)
    sha = hashlib.sha256(raw).hexdigest()
    if a.expect_p4 and not sha.startswith(a.expect_p4.lower()):
        ap.error(f"P4 SHA256 mismatch: {sha}")
    host_raw = plate_bytes(a.host, 1)
    if plate_bytes(a.host_registration, 1) != host_raw:
        ap.error("packed P1 bytes differ from the supplied source registration")
    with zipfile.ZipFile(a.host_registration) as z:
        _, _, ob = m.groups(z)
        translation = m.tx(ob["Fuselage"][2].get("transform"))[:3, 3]
    gear, host = parse(raw), parse(host_raw, 22)
    historic = None
    if a.historical_p4:
        his = plate_bytes(a.historical_p4, 4)
        if not hashlib.sha256(his).hexdigest().startswith("4da44efcd4"):
            ap.error("C3 requires the exact packed kit-19 P4 bytes (4da44efcd4…)")
        historic = parse(his)
    air = m.UA9.air_tris()
    result = dict(p4_sha256=sha, p1_sha256=hashlib.sha256(host_raw).hexdigest(),
                  cap_mm=a.cap, xy_step_mm=a.xy_step, outer_band_mm=a.outer_band, window_depth_mm=a.window_depth,
                  a12_radius_mm=.025 if a.a12 else None, units={})
    if a.full:
        result["mode"] = "A14 R3-S v3"
        result["script_sha256"] = {name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                   for name in ("r3_stock.py","r3_full.py","solid_ray.cpp")}
        result["input_sha256"] = {name:hashlib.sha256(f.read_bytes()).hexdigest()
                                  for name,f in (("layout",a.layout),("seats",a.seats),("gjoint",a.gjoint_log))}
        if historic is not None:
            result["historical_p4_sha256"] = hashlib.sha256(his).hexdigest()
    for unit in ("BR-stand", "BL-stand"):
        print(f"Scanning {unit} on P4 {sha[:8]}", file=sys.stderr, flush=True)
        p = Probe(a, unit, gear, host, translation, air)
        if a.full:
            from r3_full import Full, scan_full
            if abs(p.off+.075)>1e-8:
                ap.error("A14 --full requires as-seated datum −0.075 mm")
            historical = None
            if historic is not None:
                root = Path(__file__).resolve().parents[1]/"u9"
                historical = p.stock(historic, root/"units",
                    root/"kit19/p4gates/p4-u9-reopened/layout.json", unit)
            result["units"][unit] = scan_full(a, Full(a, p, unit, intervals), unit, historical)
        else:
            result["units"][unit] = scan(a, p, unit)
    if a.full:
        result["stock_verdict"] = ("PASS" if all(u["verdict"]=="PASS" for u in result["units"].values()) else "FAIL")
        if a.full_controls:
            result["stock_and_C1_to_C4_verdict"] = ("PASS" if all(
                u["stock_and_C1_to_C4_verdict"]=="PASS" for u in result["units"].values()) else "FAIL")
            result["C5"] = "run the same command with --outer-band 0 --window-depth .22; require exit 2"
    text = json.dumps(result, indent=2, allow_nan=False)
    if a.output:
        a.output.parent.mkdir(exist_ok=True, parents=True)
        a.output.write_text(text + "\n")
    print(f"Saved {a.output}" if a.summary else text)


if __name__ == "__main__":
    main()
