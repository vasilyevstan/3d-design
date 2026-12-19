"""Photo-C registration and unloaded bogie angles. No image is shipped.

Run `python airborne.py [--photo airborne-c.jpg]`. For an assembled model use
check_pose(report, kind, hubs_mm) on the port outboard hub centres in aircraft
coordinates (in display posture, before the whole aircraft's stand transform).
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


DATA = Path(__file__).resolve().parents[1] / "data"
HUB_KEYS = {"wing": "wing_two_axle_centres_px", "body": "body_three_axle_centres_px"}


def check_plan(base, plan):
    sections = json.loads(Path(__file__).with_name("r10_sections.json").read_bytes())
    if sections["pdf_sha256"] != base["airbus_ac"]["sha256"]:
        raise ValueError("Plan and reference use different Airbus drawings")
    nose, cl, scale = sections["frames"]["plan"]
    k = base["model_length_mm"] / base["general_arrangement"]["length"]

    def errors(key, origin, s):
        return {label: (point - origin) * s - metres * k for label, point, metres, _ in plan[key]}

    held = errors("x_holdouts", nose, scale) | errors("y_holdouts", cl, scale)
    if len(held) != 4 or not all(abs(delta) <= .30 for delta in held.values()):
        raise ValueError(f"Plan registration exceeds 0.30 mm: {held}")
    stretch = base["model_length_mm"] / (plan["x_holdouts"][0][1] - nose)
    wrong = errors("x_holdouts", nose, stretch)
    if not all(abs(delta) > .30 for delta in wrong.values()):
        raise ValueError("Stretched plan not rejected")
    trace = base["plan_304"]
    left, nose304, right, tail = trace["bounds_pdf_pt"]
    s304 = base["general_arrangement"]["span"] * k / (right - left)
    bars = s304 * np.array(trace["metric_bars_20m_pdf_pt"]) - 20 * k
    stations = np.array(base["forward_stations_model_mm"]["rows"])
    widths = np.array(trace["sections_mm"])
    if (bars.shape != (2,) or not np.all(abs(bars) <= .30)
            or not np.array_equal(stations[:, 0], widths[:, 0])
            or not np.all(abs(widths[:, 1:].mean(axis=1) - stations[:, 3]) <= .005)):
        raise ValueError("p304 scale bars or external half-breadths do not match the registered plan")
    return dict(holdout_mm=held, stretched_control_mm=wrong,
                p304_bar_errors_mm=bars.tolist(), p304_fill_length_mm=(tail - nose304) * s304,
                arrow_discrepancy_mm=errors("engine_arrow_x", nose, scale))


def projection(p, size):
    """Perspective camera looking from port; homogeneous world mm -> image px."""
    r = Rotation.from_rotvec(p[:3]).as_matrix() @ [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    s, u, v, k = p[3:]
    m = np.column_stack((r * [[s], [s], [k / 1000]], [u, v, 1]))
    m[:, 3] -= m[:, :3] @ [100, 0, 20]
    m[:2] += np.asarray(size)[:, None] / 2 * m[2]
    return m


def project(camera, xyz):
    h = np.asarray(xyz) @ camera[:, :-1].T + camera[:, -1]
    if not np.isfinite(h).all() or np.any(h[..., 2] <= 0):
        raise ValueError("Non-finite point or point behind the camera")
    return h[..., :2] / h[..., 2:]


def unproject(camera, pixels, y):
    # Intersect the viewing ray with the part's own constant-y plane.
    plane = camera[:, [0, 2, 3]]
    plane[:, 2] += camera[:, 1] * y
    return project(np.linalg.inv(plane), pixels)


def fit_camera(photo):
    names, xyz, pixels = zip(*photo["fit"])
    if len(set(names)) < 6 or set(names) & {r[0] for r in photo["holdout"]}:
        raise ValueError("Need six independent airframe landmarks and disjoint holdouts")

    def residual(p):
        return (project(projection(p, photo["size_px"]), xyz) - pixels).ravel()

    fit = least_squares(residual, [.14, .22, .04, 6, 5, 5, .5],
                        bounds=([-.7, -.7, -.4, 4, -60, -60, 0], [.7, .7, .4, 9, 60, 60, 3]))
    if not fit.success or np.linalg.matrix_rank(fit.jac) != len(fit.x):
        raise ValueError(f"Underconstrained camera or failed fit: {fit.message}")
    variance = 2 * fit.cost / (len(fit.fun) - len(fit.x))
    return fit.x, variance * np.linalg.inv(fit.jac.T @ fit.jac), np.sqrt(2 * fit.cost / len(names))


def holdouts(camera, photo):
    errors = {}
    for name, (x, y, z), uv in photo["holdout"]:
        errors[name] = float(np.linalg.norm(unproject(camera, uv, y) - [x, z]))
    if set(errors) != {"M2", "U1"} or not np.isfinite(list(errors.values())).all():
        raise ValueError("Both original holdouts are required")
    return errors


def shaft(crop, centres):
    _, top, _, bottom = crop
    rows = np.arange(top, bottom) + .5
    y = rows - rows.mean()
    x = np.asarray(centres) - np.mean(centres)
    slope = y @ x / (y @ y)
    se = np.linalg.norm(x - y * slope) / np.sqrt((len(y) - 2) * (y @ y))
    return np.array([np.mean(centres), rows.mean()]), slope, se


def measure_strip(image, crop):
    left, top, right, bottom = crop
    g = image[top:bottom, left:right]
    w = g - g.min(axis=1, keepdims=True)
    if np.any(w.sum(axis=1) == 0):
        raise ValueError("Unresolved strut highlight")
    return w @ (np.arange(left, right) + .5) / w.sum(axis=1)


def angles(camera, hubs, centre, slope, hub_y, strut_y):
    xz = unproject(camera, hubs, hub_y)
    shaft_xz = unproject(camera, [centre + [slope, 1], centre - [slope, 1]], strut_y)
    dx, dz = xz[-1] - xz[0]
    sx, sz = shaft_xz[1] - shaft_xz[0]
    if dx <= 0 or sz <= 0:
        raise ValueError("Expected forward-to-aft wheel order and an upward strut")
    beam = np.degrees(np.arctan2(dz, dx))
    lean = np.degrees(np.arctan2(sx, sz))
    return beam, lean, beam + lean


def estimate(base, photo, p, covariance, kind, image):
    fp = base["loaded_footprint"][kind]
    k = base["model_length_mm"] / base["general_arrangement"]["length"]
    strut_y = -k * fp["gear_pair_spacing"] / 2
    spacing = (fp["wheel_centre_spacing"] if kind == "wing"
               else fp["wheel_centre_spacing_front_middle_rear"][0])
    hub_y = strut_y - k * (spacing + fp["nominal_tyre_od_width"][1]) / 2
    obs = base["unloaded_trucks_photo_estimate"]
    hubs = np.asarray(obs[HUB_KEYS[kind]], float)
    strip = photo["struts"][kind]
    centre, slope, se = shaft(strip["crop"], strip["x_px"])

    def measure(q):
        return angles(projection(q[:7], photo["size_px"]), q[7:11].reshape(2, 2),
                      centre, q[-1], hub_y, strut_y)

    # Only the end axles define the beam. The middle B hub is an independent check.
    q = np.r_[p, hubs[[0, -1]].ravel(), slope]
    beam, lean, theta = measure(q)
    delta = np.eye(len(q)) * 1e-5
    grad = np.array([(measure(q + d)[2] - measure(q - d)[2]) / 2e-5 for d in delta])
    var = grad[:7] @ covariance @ grad[:7] + (2 * np.linalg.norm(grad[7:11]))**2 + (se * grad[-1])**2
    result = dict(beam_deg=beam, strut_lean_deg=lean, theta_air_deg=theta, sigma_deg=np.sqrt(var),
                  target_projected_deg=obs[kind + "_projected_degrees"], hub_plane_y_mm=hub_y)
    xz = unproject(projection(p, photo["size_px"]), hubs, hub_y)
    result["axle_span_error_mm"] = np.linalg.norm(xz[-1] - xz[0]) - k * fp["axle_pitch"] * (len(xz) - 1)
    if kind == "body":
        result["middle_hub_error_px"] = np.linalg.norm(hubs[1] - (hubs[0] + hubs[-1]) / 2)
    if image is not None:
        crop = np.array(strip["crop"])
        if not np.allclose(measure_strip(image, crop), strip["x_px"], atol=1e-6, rtol=0):
            raise ValueError(f"{kind} shaft observations do not match the photo")
        shifted = []
        for dx in (-1, 1):
            box = crop + [dx, 0, dx, 0]
            c, m, _ = shaft(box, measure_strip(image, box))
            shifted.append(angles(projection(p, photo["size_px"]), hubs, c, m, hub_y, strut_y)[2])
        result["one_pixel_strip_shift_deg"] = shifted
    return result


def check_pose(report, kind, hubs_mm):
    hubs = np.asarray(hubs_mm, float)
    if hubs.shape != ({"wing": 2, "body": 3}[kind], 3) or np.any(hubs[:, 1] >= 0) or np.any(np.diff(hubs[:, 0]) <= 0):
        raise ValueError(f"Need all {kind} port outboard hub centres, ordered forward to aft")
    uv = project(np.asarray(report["projection"]), hubs)
    du, dv = uv[-1] - uv[0]
    pitch = float(np.degrees(np.arctan2(-dv, du)))
    error = pitch - report[kind]["target_projected_deg"]
    return dict(pixels=uv.tolist(), projected_deg=pitch, error_deg=error, passed=bool(abs(error) <= 3))


def calibrate(path=None):
    ref = json.loads((DATA / "gear_reference.json").read_bytes())
    raw = (DATA / ref["base"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref["base_sha256"]:
        raise ValueError("Re-register the changed base reference")
    base = json.loads(raw)
    photo = ref["photo_c"]
    if photo["source"] != base["unloaded_trucks_photo_estimate"]["source"]:
        raise ValueError("Camera and wheel measurements refer to different photographs")
    image = None
    if path is not None:
        from PIL import Image
        if hashlib.sha256(path.read_bytes()).hexdigest() != photo["sha256"]:
            raise ValueError("Use the original approach image, not a resized preview")
        with Image.open(path) as im:
            image = np.asarray(im.convert("L"), float)
    p, cov, rms = fit_camera(photo)
    camera = projection(p, photo["size_px"])
    held = holdouts(camera, photo)
    if max(held.values()) > .50:
        raise ValueError(f"Photo-C held-out registration exceeds 0.50 mm: {held}")
    moved = camera.copy()
    moved[0] += 8 * camera[2]
    control = holdouts(moved, photo)
    if min(control.values()) <= .50:
        raise ValueError(f"Shifted camera not rejected by both holdouts: {control}")
    report = dict(scope="Reference only; approach, not a verified takeoff position or a model pass.",
                  plan=check_plan(base, ref["airframe"]["page_35"]),
                  photo_sha256=photo["sha256"], fit_count=len(photo["fit"]), rms_px=rms,
                  projection=camera.tolist(), holdout_mm=held, shifted_camera_control_mm=control,
                  uncertainty="Linearized 1 sigma: camera fit covariance, 2 px per hub coordinate, "
                              "shaft regression SE. Crop shift is separate systematic sensitivity.")
    for kind in HUB_KEYS:
        row = estimate(base, photo, p, cov, kind, image)
        report[kind] = row
        fp = base["loaded_footprint"]
        k = base["model_length_mm"] / base["general_arrangement"]["length"]
        x = (fp["nose"]["station"] + fp[kind]["centre_station_from_nose_axle"]) * k
        n = 2 if kind == "wing" else 3
        level = [[x + i * fp[kind]["axle_pitch"] * k, row["hub_plane_y_mm"], 1.880]
                 for i in np.arange(n) - (n - 1) / 2]
        row["level_control"] = check_pose(report, kind, level)
        if row["level_control"]["passed"]:
            raise ValueError(f"Level {kind} bogie not rejected")
        if kind == "body":
            pivot = np.array(level[1])
            old = Rotation.from_euler("y", -17.70, degrees=True).apply(level - pivot) + pivot
            row["old_stop_control"] = check_pose(report, kind, old)
            if row["old_stop_control"]["passed"]:
                raise ValueError("Old wing-derived body stop not rejected")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photo", type=Path)
    data = calibrate(parser.parse_args().photo)
    print("NEGATIVE CONTROL OK stretched plan, displaced camera, level trucks, old body stop", file=sys.stderr)
    print(json.dumps(data, indent=2, allow_nan=False))
