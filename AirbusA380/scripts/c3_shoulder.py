"""Fair the shoulder and the crown on the actual uncut, registered stock."""
import numpy as np
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d

from c3_oml import q
from c3_secants import edges, turns


def cheeks(stock, outlines):
    import shapely as sh
    from scipy.spatial import cKDTree
    from c3_detail import arr, mm

    v, f = arr(stock)
    x, y, z = v.T
    local = (x > 6) & (x < 11) & (abs(y) > 2) & (z > 16.5) & (z < 21.85)
    faces = f[local[f].all(1)]
    e, a, b, _ = edges(faces)
    p = v[local]
    X, _, Z = p.T
    points = sh.points(X, Z)
    distance = np.min([sh.distance(points, pane.exterior)*np.where(sh.contains(pane, points), -1, 1)
                       for pane in map(sh.Polygon, outlines)], axis=0)
    taper = q((X-6.7)/1.)*q((10.45-X)/1.1)*q((Z-17)/.85)*q((21.25-Z)/.8)
    tree = cKDTree(p)
    links = tree.sparse_distance_matrix(tree, .42, output_type="coo_matrix")
    links.data = np.exp(-.5*(links.data/.14)**2)
    links = links.tocsr()

    def smooth(mask):
        result = v.copy()
        for _ in range(2):
            tri = result[faces]
            normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
            total = np.zeros_like(v)
            for j in range(3):
                np.add.at(total, faces[:, j], normal)
            # Weight by incident area so dense glazing vertices don't pull the skin.
            area = np.linalg.norm(total[local], axis=1)
            unit = total[local]/np.maximum(1e-12, area[:, None])
            weights = links.multiply(area).tocsr()
            here = result[local]
            delta = weights@here/np.maximum(np.array(weights.sum(1)), 1e-20)-here
            result[local] += (mask*taper*(delta*unit).sum(1))[:, None]*unit
        return result

    def peak(vertices):
        return abs(turns(vertices, faces, e, a, b)[0]).max()

    control = peak(smooth(distance > 0))
    if control <= 15.36408:
        raise ValueError("hard-pinned cheek control did not crease")
    print("NEGATIVE CONTROL OK hard-pinned glazing", control, flush=True)
    result = smooth(q((distance+.24)/.22))
    shift = np.linalg.norm(result[local]-p, axis=1)
    report = dict(before_deg=peak(v), after_deg=peak(result), hard_pin_deg=control,
                  max_shift_mm=shift.max(), fringe_mm=shift[distance <= 0].max())
    nose = f[(x[f].max(1) < 22) & (z[f].min(1) > 9.5)]
    ee, aa, bb, _ = edges(nose)
    angle = turns(result, nose, ee, aa, bb)[0]
    report["nose_max_deg"] = abs(angle).max()
    if (not np.isfinite(angle).all() or report["after_deg"] > 8 or report["nose_max_deg"] > 15.36408
            or shift.max() > .05 or report["fringe_mm"] > .013 or np.any(shift[distance <= -.24])):
        raise ValueError(("cockpit fairness", report))
    return mm(result, f), report


def belly(stock):
    from c3_detail import arr, mm, ray, tree

    v, f = arr(stock)
    x, y, z = v.T
    result = v.copy()
    reports = {}
    source = tree(stock, "belly")
    for lo, hi in ((47, 60), (122, 137)):
        xx = np.arange(lo, hi+.01, .125)
        yy = np.arange(0, 8.61, .05)
        grid = np.stack(np.meshgrid(xx, yy, indexing="ij"), axis=-1)
        starts = np.c_[grid.reshape(-1, 2), np.zeros(grid.size//2)]

        def heights(surface):
            return ray(surface, starts, starts+[0, 0, 18])[0][:, 2].reshape(grid.shape[:2])

        def bend(h):
            return abs(np.diff(np.degrees(np.arctan(np.diff(h[::4, 140])/.5)))).max()

        raw = heights(source)
        field = RectBivariateSpline(xx, yy, gaussian_filter1d(raw, .6/.125, axis=0)-raw)
        mask = (x > lo) & (x < hi) & (abs(y) < 8.6) & (z < 12.5)
        X, Y, Z = x[mask], abs(y[mask]), z[mask]
        taper = q((X-lo)/3)*q((hi-X)/3)*q((8.6-Y)/1.5)*q((12.5-Z)/2)
        shift = .049*np.tanh(taper*field.ev(X, Y)/.049)
        result[mask, 2] += shift
        after = heights(tree(mm(result, f), "lower fairing"))
        report = dict(before_deg=bend(raw), after_deg=bend(after), max_shift_mm=abs(shift).max())
        if report["after_deg"] >= report["before_deg"] or report["max_shift_mm"] > .05:
            raise ValueError(("belly at Y7", lo, report))
        reports[str(lo)] = report
    return mm(result, f), reports


def crown(stock):
    from c3_detail import arr, mm, ray, tree

    v, f = arr(stock)
    x, y, z = v.T
    region = (x > 3) & (x < 13) & (abs(y) < 2.6) & (z > 17)
    xs = np.arange(1.5, 16.01, .05)
    ys = np.arange(0, 2.61, .05)
    grid = np.stack(np.meshgrid(xs, ys, indexing="ij"), axis=-1)
    starts = np.c_[grid.reshape(-1, 2), np.full(grid.size//2, 32.)]
    heights = ray(tree(stock, "crown"), starts, starts-[0, 0, 26])[0][:, 2].reshape(grid.shape[:2])
    field = RectBivariateSpline(xs, ys, gaussian_filter1d(heights, .4/.05, axis=0)-heights)
    X, Y, Z = x[region], abs(y[region]), z[region]
    # Keep both sides of the windshield cut fixed, including the centre post.
    free = np.maximum(q((18.84-Z)/.55), q((Z-20.425)/.8))
    taper = q((X-3)/1.15)*q((13-X)/2)*q((2.6-Y)/1.7)*q((Z-17)/.65)
    shift = free*taper*field.ev(X, Y)
    result = v.copy()
    result[region, 2] += shift

    line = np.flatnonzero((abs(y) < .0001) & (x > 2.5) & (x < 15) & (z > 16))
    line = line[x[line].argsort()]
    patch = f[region[f].any(1)]
    e, a, b, _ = edges(patch)

    def measure(points):
        h = np.interp(np.arange(3., 13.01, .5), x[line], points[line, 2])
        bend = np.diff(np.degrees(np.arctan(np.diff(h)/.5)))
        angle, _ = turns(points, patch, e, a, b)
        return dict(peak_half_mm_deg=abs(bend).max(), edge_deg=abs(angle).max())

    before, after = measure(v), measure(result)
    if (before["peak_half_mm_deg"] < 10 or after["peak_half_mm_deg"] > 6 or
            after["edge_deg"] > before["edge_deg"]+.001 or abs(shift).max() > .05):
        raise ValueError(("crown correction", before, after, abs(shift).max()))
    return mm(result, f), dict(before=before, after=after, max_shift_mm=abs(shift).max())


def fair(vertices, faces):
    x, y, z = vertices.T
    patch = (x > 41) & (x < 145) & (y > 0) & (z > 6.9) & (z < 20)
    stations, indices = np.unique(x[patch], return_inverse=True)
    points = vertices[patch]
    heights = np.arange(7.5, 19.01, .025)
    sections = []
    for i in range(len(stations)):
        row = points[indices == i]
        row = row[row[:, 2].argsort()]
        sections.append(np.interp(heights, row[:, 2], row[:, 1]))
    # Use constant physical distances instead of averaging vertices on the
    # variable-pitch meridians. Keep the fairing's maximum width at X106.
    grid = np.arange(41.5, 144., .125)
    raw = CubicSpline(stations, sections)(grid)
    smooth = gaussian_filter(raw, (1.4/.125, 1./.025))
    belt = (heights > 9) & (heights < 11.25)
    equator = raw[:, belt].max(1)-smooth[:, belt].max(1)
    bias = equator*q((grid-52)/10)*q((135-grid)/12)
    delta = smooth-raw + bias[:, None]*np.exp(-((heights-10.25)/2.)**2)
    field = RectBivariateSpline(grid, heights, delta)
    mask = (x > 46) & (x < 141) & (z > 8.6) & (z < 16.35)
    X, Z = x[mask], z[mask]
    taper = q((X-46)/7)*q((141-X)/8)*q((Z-8.6)/2.25)*q((16.35-Z)/2.1)
    result = vertices.copy()
    result[mask, 1] += np.sign(y[mask])*taper*field.ev(X, Z)

    def measures(v):
        samples = []
        for i in range(len(stations)):
            row = v[patch][indices == i]
            row = row[row[:, 2].argsort()]
            samples.append(np.interp(heights, row[:, 2], row[:, 1]))
        samples = np.array(samples)
        pitch = np.degrees(np.arctan((samples[:, 20:]-samples[:, :-20])/.5))
        use = (heights[20:-20] >= 11.5) & (heights[20:-20] <= 14.5)
        bend = abs(pitch[:, 20:]-pitch[:, :-20])[:, use].max(1)
        local = faces[mask[faces].all(1)]
        e, a, b, _ = edges(local)
        angle, _ = turns(v, local, e, a, b)
        return dict(shoulder_max_deg=bend.max(), edge_max_deg=abs(angle).max(),
                    stations_deg={str(s): bend[abs(stations-s).argmin()] for s in (56,75,93,115,128)},
                    width_x106_mm=2*np.interp(106., stations, samples[:, belt].max(1)))

    before, after = measures(vertices), measures(result)
    if (before["shoulder_max_deg"] <= 12 or after["shoulder_max_deg"] > 12 or
            after["edge_max_deg"] > 6 or abs(after["width_x106_mm"]-23.10) > .01):
        raise ValueError(("fairing curvature or width", before, after))
    return result, dict(before=before, after=after, max_shift_mm=abs(vertices-result).max())
