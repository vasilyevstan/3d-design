#!/usr/bin/env python3
"""rearform.py - rear upper region rebuild (ruling R1, fallback 4: boot-lid end and hip, x >= 54).

The boot-lid end and the hip are regenerated from design curves instead of being warped:
  cores sampled from the input body by raycast (deck Zd(x,y), rear face Xf(y,z), vertical side Ys(x,z)),
  a hip flank (ruled plane per x, knee line on the deck -> lamp top outer edge carried forward, 0.3 mm crown),
  exact rolling-ball fillets: lid end roll R_ROLL 2.5, knee R_KNEE 3.0, plan corner R_PC 1.5, lower hip R_LOW 5.0.
  Blended into the input skin: front band x 54 -> X_TR, bottom band above zbord(x) (BAND), below = untouched.
The patch is a regular quad skin split at the lid shut slit (slit rebuilt in the new mesh), mirrored, zipped into
body; seam_core / shut_gap / lid_foot_trim / tub are re-seated to the new skin; old corners keep their exact custom
normals, new corners take the field normal.  Parameters and the Step 174 shut/slit lines: agents/ref/rearform.json.

Chain (Step 176 candidate): Step 175 blend -> rearform.py build -> paint2.py build cand3.
  bl.sh -b IN.blend --python-exit-code 1 -P Antares/scripts/rearform.py -- build OUT.blend
Internal (python3 + numpy + scipy, env RF_PY, default /usr/bin/python3):  rearform.py mesh WD | q WD
Set RF_KEEP=1 to keep the work folder OUT.blend.rfwork.

Full-width painted band below the rear lamps (Step 232 input):
  bl.sh -b IN.blend --python-exit-code 1 -P Antares/scripts/rearform.py -- lamp-band OUT.blend
"""
import hashlib
from pathlib import Path
import sys, os, json, time, subprocess, warnings
import numpy as np
warnings.filterwarnings('ignore')
try:
    import bpy, bmesh
    from mathutils import kdtree, Vector
    from mathutils.bvhtree import BVHTree
    IN_BL = True
except ImportError:
    IN_BL = False
HERE = os.path.dirname(os.path.abspath(__file__))
REFJ = json.load(open(os.path.join(HERE, '..', 'agents', 'ref', 'rearform.json')))
PY = os.environ.get('RF_PY', '/usr/bin/python3')

R_ROLL, R_KNEE, R_PC, R_LOW = 2.5, 3.0, 1.5, 5.0
X_FRONT, X_TR = 54.0, 58.0          # stage-1 front border and the x where the design reaches its targets
Z_SIDE, Z_TOP_LAMP, X_LAMP = 24.5, 27.6, 66.0
STEP232 = '96ad71d8db97a88f3e3a63c83eb06d26917af44157efe45839ee947b82efe4b9'
BAND_FIT = 'dd77263a8f47eb7e682ec3b187b9938870e312d52c99e0ebccf904be89da6db5'


def polyfit2(a, b, f, da, db):
    A = np.stack([a ** i * b ** j for i in range(da + 1) for j in range(db + 1)], 1)
    c, *_ = np.linalg.lstsq(A, f, rcond=None)
    return lambda a_, b_: np.stack([a_ ** i * b_ ** j for i in range(da + 1) for j in range(db + 1)], -1) @ c, \
        float(np.sqrt(np.mean((A @ c - f) ** 2)))


class Design:
    def __init__(self, rays, shut, P=None):
        P = P or {}
        self.P = dict(R_ROLL=R_ROLL, R_KNEE=R_KNEE, R_PC=R_PC, R_LOW=R_LOW, gK=2.4, zB=26.0, zBl=27.4, CROWN=0.0, XL0=64.5, XL1=66.0, XT0=63.5, X_TR=X_TR)
        self.P.update(P)
        R = np.load(rays); D = R['deck']; F = R['face']; S = R['side']
        dx, dy, dz = R['dx'], R['dy'], R['dz']
        X, Y = np.meshgrid(dx, dy, indexing='ij')
        # deck: the lid and deck inboard of the old knee, ahead of the old end corner (normal z > 0.2 keeps the 20 deg end slope)
        self.shut = np.asarray(shut)
        ysh = np.interp(X, self.shut[:, 0], self.shut[:, 1])
        m = np.isfinite(D[..., 2]) & (D[..., 5] > 0.85) & (X >= 52.5) & (X <= 71.0) & (Y >= -23.6) & (np.abs(Y - ysh) > 0.7)
        m &= D[..., 2] > 30.0
        x0 = 62.0
        for _ in range(3):
            self.zd, self.rms_deck = polyfit2((X[m] - x0) / 10, (Y[m] / 10) ** 2, D[..., 2][m], 5, 4)
            r = np.where(m, D[..., 2] - self.zd((X - x0) / 10, (Y / 10) ** 2), 0)
            m &= np.abs(r) < max(4 * self.rms_deck, 0.04)
        self.deck_res = (X[m], Y[m], D[..., 2][m] - self.zd((X[m] - x0) / 10, (Y[m] / 10) ** 2))
        self._x0 = x0
        Yf, Zf = np.meshgrid(dy, dz, indexing='ij')
        m = np.isfinite(F[..., 0]) & (F[..., 3] > 0.9) & (Zf >= 27.7) & (Zf <= 30.2) & (Yf >= -24.8) & (np.abs(Yf + 19.85) > 0.35)
        self.xf, self.rms_face = polyfit2((Yf[m] / 10) ** 2, Zf[m] - 29, F[..., 0][m], 3, 1)
        Xs, Zs = np.meshgrid(dx, dz, indexing='ij')
        m = np.isfinite(S[..., 1]) & (S[..., 4] < -0.97) & (Zs >= 19.5) & (Zs <= 25.3) & (Xs >= 50) & (Xs <= 65.8)
        self.ys, self.rms_side = polyfit2((Xs[m] - 58) / 10, Zs[m] - 23, S[..., 1][m], 3, 1)
        self.shut = np.asarray(shut)          # (x, y) along the deck shut line, x increasing

    # --- cores (signed: + outside)
    def Zd(self, x, y): return self.zd((x - self._x0) / 10, (y / 10) ** 2)
    def Xf(self, y, z): return self.xf((y / 10) ** 2, z - 29)
    def Ys(self, x, z):
        return self.ys((x - 58) / 10, z - 23) - 0.8 * self.t_lamp(x)

    def t_lamp(self, x):                          # 0 ahead of the lamp, 1 above it: the vertical side leaves the design
        t = np.clip((x - self.P['XT0']) / (66.5 - self.P['XT0']), 0, 1); return t * t * (3 - 2 * t)
    def yshut(self, x): return np.interp(x, self.shut[:, 0], self.shut[:, 1])

    def w_tr(self, x):                        # 0 at the stage-1 front border, 1 from X_TR
        t = np.clip((x - X_FRONT) / (self.P['X_TR'] - X_FRONT), 0, 1); return t * t * (3 - 2 * t)

    def flank_line(self, x):
        """Virtual sharp lines of the flank: top (knee) on the deck, bottom on the side (or the lamp's top outer edge)."""
        yk = self.yshut(x) - self.P['gK']
        zk = self.Zd(x, yk)
        lam = np.clip((x - self.P['XL0']) / (self.P['XL1'] - self.P['XL0']), 0, 1); lam = lam * lam * (3 - 2 * lam)
        zb = (1 - lam) * self.P['zB'] + lam * self.P['zBl']
        yb = (1 - lam) * self.Ys(x, zb) + lam * (-25.45)
        if self.P.get('YBC') is not None:            # one flank plane along the hip: its bottom line is the lamp's top outer edge carried forward
            zb = np.full_like(np.asarray(x, float), self.P['zBl']); yb = np.full_like(zb, self.P['YBC'])
        return yk, zk, yb, zb

    def d_flank(self, p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        yk, zk, yb, zb = self.flank_line(x)
        t = np.stack([yk - yb, zk - zb], -1); t /= np.linalg.norm(t, axis=-1, keepdims=True)
        n = np.stack([-t[..., 1], t[..., 0]], -1)            # outward (towards -y, +z)
        if np.any(n[..., 0] > 0): n = np.where(n[..., :1] > 0, -n, n)
        d = (y - yb) * n[..., 0] + (z - zb) * n[..., 1]
        if self.P['CROWN']:                         # convex crown so the flank's normal turns smoothly (no flat facet)
            L = np.hypot(yk - yb, zk - zb); s = np.clip(((y - yb) * t[..., 0] + (z - zb) * t[..., 1]) / L, -0.5, 1.5)
            d = d - self.P['CROWN'] * 4 * s * (1 - s)
        return d

    # --- exact circular fillet of two signed fields with unit gradients n1, n2 (rolling ball on the tangent planes)
    @staticmethod
    def fillet(a, b, n1, n2, R):
        c = np.clip((n1 * n2).sum(-1), -0.999, 0.999)
        da, db = a + R, b + R
        det = 1 - c * c
        al = (da - c * db) / det; be = (db - c * da) / det
        inz = (al > 0) & (be > 0)
        q = np.sqrt(np.maximum(da * al + db * be, 0)) - R
        return np.where(inz, q, np.maximum(a, b))

    def _grad(self, f, p, e=1e-3):
        g = np.stack([(f(p + e * np.eye(3)[k]) - f(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)], -1)
        return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)

    def f_deck(self, p):
        g = self._gz(p); return (p[..., 2] - self.Zd(p[..., 0], p[..., 1])) * g

    def _gz(self, p, e=1e-3):
        x, y = p[..., 0], p[..., 1]
        zx = (self.Zd(x + e, y) - self.Zd(x - e, y)) / (2 * e); zy = (self.Zd(x, y + e) - self.Zd(x, y - e)) / (2 * e)
        return 1 / np.sqrt(1 + zx * zx + zy * zy)

    def f_face(self, p, e=1e-3):
        y, z = p[..., 1], p[..., 2]
        xy = (self.Xf(y + e, z) - self.Xf(y - e, z)) / (2 * e); xz = (self.Xf(y, z + e) - self.Xf(y, z - e)) / (2 * e)
        return (p[..., 0] - self.Xf(y, z)) / np.sqrt(1 + xy * xy + xz * xz)

    def f_side(self, p, e=1e-3):
        x, z = p[..., 0], p[..., 2]
        yx = (self.Ys(x + e, z) - self.Ys(x - e, z)) / (2 * e); yz = (self.Ys(x, z + e) - self.Ys(x, z - e)) / (2 * e)
        return (self.Ys(x, z) - p[..., 1]) / np.sqrt(1 + yx * yx + yz * yz)

    def field(self, p):
        P = self.P
        A = lambda q: self.fillet(self.f_face(q), self.d_flank(q), self._grad(self.f_face, q), self._grad(self.d_flank, q), P['R_PC'])
        B = lambda q: self.fillet(A(q), self.f_side(q), self._grad(A, q), self._grad(self.f_side, q), P['R_LOW'])
        fd = self.f_deck(p); fb = B(p)
        # radius: roll where the face is the active wall, knee where the flank is
        dfa, dfl = self.f_face(p), self.d_flank(p)
        w = np.clip(0.5 + (dfa - dfl) / 2.0, 0, 1); R = P['R_KNEE'] * (1 - w) + P['R_ROLL'] * w
        return self.fillet(fd, fb, self._grad(self.f_deck, p), self._grad(B, p), R)


class Old:
    """Step 174 outer skin as a signed field from the raycast samples (nearest sample, its normal)."""
    def __init__(self, rays):
        from scipy.spatial import cKDTree
        R = np.load(rays); pts = []
        for k in ('deck', 'face', 'side'):
            A = R[k].reshape(-1, 6); A = A[np.isfinite(A[:, 0])]; pts.append(A)
        A = np.vstack(pts); self.P, self.N = A[:, :3], A[:, 3:]
        self.kd = cKDTree(self.P)

    def f(self, p, k=4):
        d, i = self.kd.query(p.reshape(-1, 3), k=k)
        w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True)
        q = (self.P[i] * w[..., None]).sum(1); n = (self.N[i] * w[..., None]).sum(1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        return ((p.reshape(-1, 3) - q) * n).sum(1).reshape(p.shape[:-1])


class Blend:
    """New design field inside, Step 174 at the pinned borders: w = 1 inside, 0 on a border band."""
    def __init__(self, des, old): self.d, self.o = des, old

    def w(self, p):
        x, z = p[..., 0], p[..., 2]
        wf = self.d.w_tr(x)
        return wf

    def field(self, p):
        w = self.w(p); fn = self.d.field(p)
        if np.all(w >= 1): return fn
        return w * fn + (1 - w) * self.o.f(p)


def grad(f, p, e=2e-3):
    g = np.stack([(f(p + e * np.eye(3)[k]) - f(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)], -1)
    return g


def project(f, p, it=6, mask=None):
    for _ in range(it):
        v = f(p); g = grad(f, p); gg = np.maximum((g * g).sum(-1), 1e-9)
        if mask is not None: g = g * mask
        p = p - (v / gg)[..., None] * g
    return p


def project_plane(f, p, axis, it=8):
    m = np.ones(3); m[axis] = 0
    return project(f, p, it, m)


def resample(P, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)


# ---------- fast path: every field returns (value, unit-ish gradient); fillet gradients analytic
def _ng(fun, p, e=1e-3):
    return np.stack([(fun(p + e * np.eye(3)[k]) - fun(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)], -1)


def _unit(g): return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-12)


def fillet_g(a, ga, b, gb, R):
    n1, n2 = _unit(ga), _unit(gb)
    c = np.clip((n1 * n2).sum(-1), -0.999, 0.999)
    da, db = a + R, b + R
    det = 1 - c * c
    al = (da - c * db) / det; be = (db - c * da) / det
    inz = (al > 0) & (be > 0)
    s = np.sqrt(np.maximum(da * al + db * be, 1e-18))
    q = np.where(inz, s - R, np.maximum(a, b))
    gz = (al[..., None] * n1 + be[..., None] * n2) / s[..., None]
    gm = np.where((a >= b)[..., None], ga, gb)
    return q, np.where(inz[..., None], gz, gm)


def design_fg(d, p):
    P = d.P
    fa = d.f_face(p); ga = _ng(d.f_face, p)
    fl = d.d_flank(p); gl = _ng(d.d_flank, p)
    A, gA = fillet_g(fa, ga, fl, gl, P['R_PC'])
    fs = d.f_side(p); gs = _ng(d.f_side, p)
    B, gB = fillet_g(A, gA, fs, gs, P['R_LOW'] * (1 - 0.8 * d.t_lamp(p[..., 0])))
    fd = d.f_deck(p); gd = _ng(d.f_deck, p)
    w = np.clip(0.5 + (fa - fl) / 2.0, 0, 1); R = P['R_KNEE'] * (1 - w) + P['R_ROLL'] * w
    return fillet_g(fd, gd, B, gB, R)


def old_fg(o, p, k=4):
    sh = p.shape; p = p.reshape(-1, 3)
    dd, i = o.kd.query(p, k=k)
    w = 1 / np.maximum(dd, 1e-4); w /= w.sum(1, keepdims=True)
    q = (o.P[i] * w[..., None]).sum(1); n = _unit((o.N[i] * w[..., None]).sum(1))
    return ((p - q) * n).sum(1).reshape(sh[:-1]), n.reshape(sh)


ZB = dict(ZR0=24.5, ZR1=27.6, XR0=58.0, XR1=66.0, BAND=1.0)
def zbord(x):
    t = np.clip((x - ZB['XR0']) / (ZB['XR1'] - ZB['XR0']), 0, 1); return ZB['ZR0'] + (ZB['ZR1'] - ZB['ZR0']) * t * t * (3 - 2 * t)
def blend_fg(d, o, p):
    t = np.clip((p[..., 2] - zbord(p[..., 0])) / ZB['BAND'], 0, 1)
    w = d.w_tr(p[..., 0]) * t * t * (3 - 2 * t)
    fn, gn = design_fg(d, p)
    if np.all(w >= 1): return fn, gn
    fo, go = old_fg(o, p)
    return w * fn + (1 - w) * fo, w[..., None] * gn + (1 - w[..., None]) * go


def project_g(fg, p, it=6, mask=None):
    for _ in range(it):
        v, g = fg(p)
        if mask is not None: g = g * mask
        gg = np.maximum((g * g).sum(-1), 1e-9)
        p = p - (v / gg)[..., None] * g
    return p


if __name__ == '__main__' and not IN_BL:
    MODE, WD = sys.argv[1], sys.argv[2]
    RAYS = os.path.join(WD, 'rays.npz'); SHUT = np.array(REFJ['shut'])
    if MODE == 'mesh':

        t0 = time.time()
        PAR = dict(REFJ['params'])
        H = PAR.pop('H', 0.2); NIT = PAR.pop('NIT', 300); OUT = os.path.join(WD, 'mesh.npz')
        W_SL, D_SL = PAR.pop('W_SL', 0.23), PAR.pop('D_SL', 0.27)
        for k in ('ZR0', 'XR0', 'XR1', 'BAND'):
            if k in PAR: ZB[k] = PAR.pop(k)
        ZR0, ZR1, XR0, XR1 = ZB['ZR0'], ZB['ZR1'], ZB['XR0'], ZB['XR1']
        des = Design(RAYS, SHUT, PAR); old = Old(RAYS)
        FG = lambda p: blend_fg(des, old, p)
        EX, EY, EZ = np.eye(3)
        def proj(p, mask=None, it=8): return project_g(FG, np.asarray(p, float), it, mask)
        L = lambda C: np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
        # ---- slit centre sheet y = Ysl(x)
        sd = np.array(REFJ['slit_deck']); xs_ = np.r_[sd[sd[:, 0] <= 68, 0], np.arange(69, 75, 0.5)]
        ys_ = np.r_[sd[sd[:, 0] <= 68, 1], np.full(len(np.arange(69, 75, 0.5)), -19.85)]
        csl = np.polyfit(xs_, ys_, 4); Ysl = lambda x: np.polyval(csl, x)
        print('slit fit resid max %.3f' % np.abs(Ysl(xs_) - ys_).max())

        def trace(p0, nplane, hint, stop, step=0.05, nmax=3000):
            p0 = np.asarray(p0, float); m = 1 - np.abs(nplane)
            P = [proj(p0[None], m, 10)[0]]; d = np.asarray(hint, float)
            for _ in range(nmax):
                g = FG(P[-1][None])[1][0]; t = _unit(np.cross(nplane, g))
                if t @ d < 0: t = -t
                q = proj((P[-1] + step * t)[None], m, 6)[0]; d = q - P[-1]; P.append(q)
                if stop(q): break
            return np.array(P)
        def cut_at(C, f):
            v = np.array([f(c) for c in C]); i = np.nonzero(np.sign(v[1:]) != np.sign(v[:-1]))[0][0]
            a = v[i] / (v[i] - v[i + 1]); return np.r_[C[:i + 1], [C[i] + a * (C[i + 1] - C[i])]]
        def lip(off):
            """surface curve on the sheet y = Ysl(x) + off: deck part by vertical projection, then over the roll / down the face in plane y=const"""
            xs = np.arange(X_FRONT, 69.0001, 0.05)
            a = proj(np.stack([xs, Ysl(xs) + off, des.Zd(xs, Ysl(xs) + off)], 1), EZ, 12)
            b = trace(a[-1], EY, EX, lambda q: q[2] < ZR1 - 0.05 and q[0] > 70)
            b = cut_at(b, lambda q: q[2] - ZR1 if q[0] > 70 else 1)
            return np.r_[a, b[1:]]
        lipI, lipO = lip(+W_SL / 2), lip(-W_SL / 2)
        # ---- outer border pieces
        cl = trace([X_FRONT, 0, des.Zd(X_FRONT, 0.0)], EY, EX, lambda q: q[2] < ZR1 - 0.05 and q[0] > 70)
        cl = cut_at(cl, lambda q: q[2] - ZR1 if q[0] > 70 else 1)
        fr = trace([X_FRONT, 0, des.Zd(X_FRONT, 0.0)], EX, -EY, lambda q: q[2] < ZR0 - 0.05 and q[1] < -25)
        fr = cut_at(fr, lambda q: q[2] - ZR0 if q[1] < -25 else 1)
        def split_y(C, y):  # first crossing of y going outward
            return cut_at(C, lambda q: q[1] - y)
        frL = split_y(fr, lipI[0, 1]); frL[-1] = lipI[0]
        i0 = np.argmin(np.abs(fr[:, 1] - lipO[0, 1]) + 10 * (fr[:, 1] > lipO[0, 1] + 0.3)); frH = np.r_[[lipO[0]], fr[i0 + 1:]]
        xs = np.arange(X_FRONT, XR1 + 1e-9, 0.05)
        sb = proj(np.stack([xs, des.Ys(xs, zbord(xs)), zbord(xs)], 1), EY); sb[0] = fr[-1]
        lt = trace(sb[-1], EZ, EX, lambda q: q[1] > 0 and q[0] > 70)
        lt = cut_at(lt, lambda q: q[1] if q[0] > 70 else -1); lt[-1] = cl[-1]
        botA = np.r_[sb, lt[1:]]                            # front-bottom -> centreline, at the outer border
        zone = np.abs(botA[:, 1] - Ysl(botA[:, 0])) < 0.4     # old field carries the slit groove at the border: bridge it
        ok = ~zone & (botA[:, 0] > 68)
        for k in np.nonzero(zone & (botA[:, 0] > 68))[0]:
            botA[k, 0] = np.interp(botA[k, 1], botA[ok, 1], botA[ok, 0])
        lipI[-1, 0] = np.interp(lipI[-1, 1], botA[ok, 1], botA[ok, 0]); lipO[-1, 0] = np.interp(lipO[-1, 1], botA[ok, 1], botA[ok, 0])
        print('bridged %d border pts in the slit zone' % (zone & (botA[:, 0] > 68)).sum())
        jO = np.nonzero(botA[:, 1] > lipO[-1, 1])[0][0]; jI = np.nonzero(botA[:, 1] > lipI[-1, 1])[0][0]
        botH = np.r_[botA[:jO], [lipO[-1]]]; botL = np.r_[[lipI[-1]], botA[jI:]]
        # ---- K and internal curves of the hip (as FIT1)
        def sharp3(x0):
            p = np.array(x0, float)
            for _ in range(30):
                F = np.array([des.f_deck(p[None])[0], des.f_face(p[None])[0], des.d_flank(p[None])[0]])
                J = np.stack([_ng(des.f_deck, p[None])[0], _ng(des.f_face, p[None])[0], _ng(des.d_flank, p[None])[0]])
                p = p - np.linalg.solve(J, F)
            return p
        def sharp2(fa, fb, p, fix):
            p = np.array(p, float); m = np.ones(3); m[fix] = 0
            for _ in range(30):
                F = np.array([fa(p[None])[0], fb(p[None])[0]]); J = np.stack([_ng(fa, p[None])[0] * m, _ng(fb, p[None])[0] * m])
                p = p - np.linalg.lstsq(J, F, rcond=None)[0]
            return p
        S = sharp3([71.0, -22.0, 31.0]); K = proj(S[None], None, 20)[0]
        # Rs: outer-lip point at the middle of the roll (lip tangent 45 deg down)
        tg = np.gradient(lipO, axis=0); ang = np.degrees(np.arctan2(-tg[:, 2], tg[:, 0])); iR = int(np.argmin(np.abs(ang - 45) + 100 * (lipO[:, 0] < 65)))
        Rs = lipO[iR]
        roll = np.linspace(K, Rs, 60); roll = proj(roll, np.array([1, 0, 1]), 20); roll[0], roll[-1] = K, Rs
        xk = np.linspace(S[0], X_FRONT, 400)
        knee = np.array([sharp2(des.f_deck, des.d_flank, [x, S[1], S[2]], 0) for x in xk]); knee = proj(knee, np.array([0, 1, 1]), 20)
        zk = np.linspace(S[2], ZR1 - 0.6, 150)
        pc = np.array([sharp2(des.f_face, des.d_flank, [S[0], S[1], z], 2) for z in zk]); pc = proj(pc, np.array([1, 1, 0]), 20)
        ib = np.argmin(np.linalg.norm(botH[:, :2] - pc[-1, :2], axis=1) + 10 * (botH[:, 0] < 66)); Pb = botH[ib]
        pc = np.r_[pc[pc[:, 2] > ZR1 + 0.3], [Pb]]; pc[0] = K; knee[0] = K
        ik = np.argmin(np.linalg.norm(frH - knee[-1], axis=1)); Kf = frH[ik]; knee[-1] = Kf
        cur = dict(cl=cl, frL=frL, frHd=frH[:ik + 1], frHs=frH[ik:], botHs=botH[:ib + 1], botHf=botH[ib:], botL=botL, lipI=lipI,
                   lipOd=lipO[:iR + 1], lipOf=lipO[iR:], roll=roll, knee=knee, pc=pc)
        for k, v in cur.items(): print('%-6s %6.2f mm  %s -> %s' % (k, L(v), v[0].round(2), v[-1].round(2)))
        # ---- counts
        c = lambda *cs: max(2, int(round(max(L(x) for x in cs) / H)))
        nI = c(cur['lipI'], cur['cl']); nL = c(cur['frL'], cur['botL'])          # lid: along slit / across
        nKd = c(cur['knee'], cur['lipOd'], cur['botHs']); nR = c(cur['roll'], cur['frHd'])
        nP = nF = max(2, int(round(0.5 * (L(cur['pc']) + L(cur['lipOf'])) / H)))
        # lid along-slit count must equal hip's lip count (lipOd + lipOf) for the slit strip: share the lip parameter
        nI = nKd + nF
        print('counts lid %dx%d  hipdeck %dx%d  face %dx%d  side %dx%d' % (nI, nL, nKd, nR, nF, nP, nKd, nP))
        R = lambda C, m: resample(C, m + 1)
        def coons(c0, c1, d0, d1):
            nu, nv = len(c0), len(d0); U = np.linspace(0, 1, nu)[:, None, None]; V = np.linspace(0, 1, nv)[None, :, None]
            return (1 - V) * c0[:, None] + V * c1[:, None] + (1 - U) * d0[None] + U * d1[None] \
                - ((1 - U) * (1 - V) * c0[0] + U * (1 - V) * c0[-1] + (1 - U) * V * c1[0] + U * V * c1[-1])
        # lip nodes: outer lip piecewise (nKd on deck part, nF on face part); inner lip at the same x/z stations (offset across the slit)
        lipOR = np.r_[R(cur['lipOd'], nKd), R(cur['lipOf'], nF)[1:]]
        lipIR = proj(lipOR + [0, W_SL, 0], EY * 0 + np.array([0, 0, 1]), 12)
        for i in range(len(lipIR)):        # on the face part project along x instead of z
            if lipOR[i, 0] > 70.0: lipIR[i] = proj((lipOR[i] + [0, W_SL, 0])[None], EX, 12)[0]
        lipIR[0], lipIR[-1] = lipI[0], lipI[-1]
        tgc = np.gradient(cl, axis=0); angc = np.degrees(np.arctan2(-tgc[:, 2], tgc[:, 0])); ic = int(np.argmin(np.abs(angc - 45) + 100 * (cl[:, 0] < 65)))
        clR = np.r_[R(cl[:ic + 1], nKd), R(cl[ic:], nF)[1:]]; frLR = R(cur['frL'], nL); botLR = R(cur['botL'], nL)
        clR[0] = frLR[0]; clR[-1] = botLR[-1]
        # lid: u along slit (front -> face bottom), v from centreline (0) to inner lip (1)
        G_lid = coons(clR, lipIR, frLR, botLR[::-1])
        # hip deck strip: u along x front->Rs, v from lip (0) to knee (1)
        kneeR = R(cur['knee'][::-1], nKd); rollR = R(cur['roll'][::-1], nR)        # roll from Rs to K
        frHdR = R(cur['frHd'], nR)
        G_hd = coons(lipOR[:nKd + 1], kneeR, frHdR, rollR)
        # hip face strip: u along the lip from Rs down to the bottom, v from lip (0) to the pc/roll (1): sides roll(Rs->K) and botHf reversed (lip->Pb)
        botHfR = R(cur['botHf'][::-1], nR)       # from lipO bottom to Pb
        pcR = R(cur['pc'], nF)                   # K -> Pb
        G_hf = coons(lipOR[nKd:], pcR, rollR, botHfR)
        # side: u along x front->K/pc, v from knee (0) to bottom (1)
        frHsR = R(cur['frHs'], nP); botHsR = R(cur['botHs'], nKd); pcRs = R(cur['pc'], nP)
        G_hs = coons(kneeR, botHsR, frHsR, pcRs)
        print('pc counts face %d side %d  (must be equal for a conforming join)' % (nF, nP))

        pats = [G_lid, G_hd, G_hf, G_hs]; V = []; Q = []; key = {}
        def vid(p):
            k = tuple(np.round(p, 5))
            if k not in key: key[k] = len(V); V.append(np.array(p))
            return key[k]
        idx = []
        for G in pats:
            I = np.array([[vid(G[i, j]) for j in range(G.shape[1])] for i in range(G.shape[0])]); idx.append(I)
            for i in range(G.shape[0] - 1):
                for j in range(G.shape[1] - 1): Q.append((I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]))
        V = np.array(V); Q = np.array(Q)
        def boundary(Q):
            from collections import Counter
            cnt = Counter()
            for q in Q:
                for a in range(4): cnt[tuple(sorted((q[a], q[(a + 1) % 4])))] += 1
            return {e for e, n in cnt.items() if n == 1}
        bnd = boundary(Q); pin = np.zeros(len(V), bool)
        for e in bnd: pin[list(e)] = True
        print('verts %d quads %d boundary verts %d' % (len(V), len(Q), pin.sum()))
        nb = [set() for _ in V]
        for q in Q:
            for a in range(4): nb[q[a]].add(q[(a + 1) % 4]); nb[q[a]].add(q[(a + 3) % 4])
        M = max(len(n) for n in nb)
        NB = np.array([list(n) + [list(n)[0]] * (M - len(n)) for n in nb]); Wt = np.array([[1.0] * len(n) + [0.0] * (M - len(n)) for n in nb])
        fr_ = ~pin; V[fr_] = proj(V[fr_], None, 8)
        for k in range(NIT):
            avg = (V[NB] * Wt[..., None]).sum(1) / Wt.sum(1)[:, None]
            Lp = avg - V; nrm = _unit(FG(V)[1]); Lp -= (Lp * nrm).sum(-1, keepdims=True) * nrm
            V[fr_] += 0.9 * Lp[fr_]
            if k % 4 == 3: V[fr_] = proj(V[fr_], None, 2)
        V[fr_] = proj(V[fr_], None, 10)
        print('relaxed |f| max %.1e  %.0fs' % (np.abs(FG(V)[0]).max(), time.time() - t0))
        # ---- slit strip (lip rows already in V)
        iI = [key[tuple(np.round(p, 5))] for p in lipIR]; iO = [key[tuple(np.round(p, 5))] for p in lipOR]
        nI_ = _unit(FG(V[iI])[1]); nO_ = _unit(FG(V[iO])[1])
        fI = V[iI] - D_SL * nI_; fO = V[iO] - D_SL * nO_
        b0 = len(V); V = np.r_[V, fI, fO]; jI = list(range(b0, b0 + len(iI))); jO = list(range(b0 + len(iI), b0 + 2 * len(iI)))
        SQ = []
        for rows in ((iI, jI), (jI, jO), (jO, iO)):
            a, b = rows
            for k in range(len(a) - 1): SQ.append((a[k], a[k + 1], b[k + 1], b[k]))
        SQ = np.array(SQ); grp = np.r_[np.zeros(len(Q), int), np.ones(len(SQ), int)]
        Q = np.r_[Q, SQ]
        # ---- orient all quads outward (field gradient)
        n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); g = FG(V[Q].mean(1))[1]
        sgn = (n * g).sum(1); 
        # slit walls: outward = into the slit void; use normal of the strip relative to the slit sheet centre instead
        cen = V[Q].mean(1); s_sl = np.where(grp == 1, 0, 1)
        flip = (sgn < 0) & (grp == 0); Q[flip] = Q[flip][:, ::-1]
        print('flipped surface quads %d' % flip.sum())
        # ---- mirror
        nv = len(V); Vm = V * [1, -1, 1]; on = np.abs(V[:, 1]) < 1e-6
        mapm = np.where(on, np.arange(nv), np.arange(nv) + nv)
        V2 = np.r_[V, Vm]; Q2 = np.r_[Q, mapm[Q][:, ::-1]]; grp2 = np.r_[grp, grp]
        used = np.unique(Q2); remap = -np.ones(len(V2), int); remap[used] = np.arange(len(used)); V2 = V2[used]; Q2 = remap[Q2]
        bnd = boundary(Q2)
        # chain the border loop(s)
        from collections import defaultdict
        adj = defaultdict(list)
        for a, b in bnd: adj[a].append(b); adj[b].append(a)
        loops = []; seen = set()
        for s0 in list(adj):
            if s0 in seen: continue
            loop = [s0]; seen.add(s0); prev = None; cur_ = s0
            while True:
                nx = [v for v in adj[cur_] if v != prev and (v not in seen or (v == s0 and len(loop) > 2))]
                if not nx: break
                if nx[0] == s0: break
                prev, cur_ = cur_, nx[0]; loop.append(cur_); seen.add(cur_)
            loops.append(loop)
        print('mesh %d v %d q ; border loops %s ; non-2-valent border verts %d' % (len(V2), len(Q2), [len(l) for l in loops], sum(len(v) != 2 for v in adj.values())))
        np.savez(OUT, V=V2, Q=Q2, grp=grp2, loop=np.array(max(loops, key=len)), P=json.dumps(des.P), H=H, K=K, csl=csl, W_SL=W_SL, D_SL=D_SL, ZB=json.dumps(ZB))
        print('done %.0fs' % (time.time() - t0))

    elif MODE == 'q':
        src, dst = os.path.join(WD, '_qin.npz'), os.path.join(WD, '_qout.npz'); M = np.load(os.path.join(WD, 'mesh.npz'))
        ZB.update(json.loads(str(M['ZB'])))
        des = Design(RAYS, SHUT, json.loads(str(M['P']))); old = Old(RAYS)
        I = np.load(src); out = {}
        for k in I.files:
            p = I[k]; s = np.where(p[:, 1] > 0, -1.0, 1.0); q = p * np.c_[np.ones(len(p)), s, np.ones(len(p))]
            fo, go = old_fg(old, q); fn, gn = blend_fg(des, old, q)
            go[:, 1] *= s; gn[:, 1] *= s
            out[k + '_fo'], out[k + '_go'], out[k + '_fn'], out[k + '_gn'] = fo, go, fn, gn
        np.savez(dst, **out)

    else:
        sys.exit('mode? mesh|q')

def lamp_band_loft(p, fit):
    from scipy.interpolate import CubicSpline

    pairs, rail, section = (fit[k] for k in ('pairs', 'rail', 'section'))
    if (pairs.shape != (519, 2) or rail.shape != (36,) or section.shape != (384, 2)
            or pairs.dtype.kind not in 'iu' or rail.dtype.kind not in 'iu'
            or min(pairs.min(), rail.min()) < 0 or max(pairs.max(), rail.max()) >= len(p)
            or np.unique(pairs).size != 1033 or not np.isfinite(section).all()):
        raise ValueError('Invalid lamp band stations')
    left, right = pairs.T
    mirror = np.array([1., -1., 1.])
    source = p[np.r_[left, rail]].astype(np.float32)
    if (hashlib.sha256(source.tobytes()).hexdigest() != '4bbd590794d8b140b209e25c34c4ddf03dce2a6e150d1da4ffde0d94ad0105da'
            or not np.array_equal(p[left] * mirror, p[right])):
        raise ValueError('Unexpected lamp band or upper rail')

    def fade(a, b, x):
        u = np.clip((x - a) / (b - a), 0., 1.)
        return u * u * (3. - 2. * u)

    # Radius and height at the original diagonal stations, including the folded ledge.
    q = p.copy()
    corner = left[p[left, 1] < -17.]
    radius, height = section.T
    old = (p[corner, 0] - 71. - p[corner, 1] - 14.) / np.sqrt(2.)
    q[corner, :2] += ((radius - old) / np.sqrt(2.))[:, None] * [1., -1.]
    q[corner, 2] = height

    # Mirror the fixed top rail through the centre before fitting, so its slope
    # vanishes there. Blend the last four millimetres into the corner sections.
    guide = p[np.r_[rail[:0:-1], rail]]
    knots = np.r_[p[rail[:0:-1], 1], -p[rail, 1]]
    centre = left[p[left, 1] > -21.]
    y, z = -p[centre, 1], p[centre, 2]
    x, high = CubicSpline(knots, guide[:, [0, 2]])(y).T
    low = 17.521 - .065 * fade(13., 18.5, y) + .085 * fade(19., 21., y)
    h = np.where(z < 17.84, low, z)
    t = (high - h) / (high - low)
    wall = x + (high - h) * (.09 + .01 * fade(11., 17., y)) + .016 * t * (1. - t)
    end = fade(15.55, 17.08, y) * fade(18.08, 17.17, y)
    wall += end * (x - .038 * np.tanh(np.maximum(high - h, 0.) / .45) - wall)
    q[centre] += (np.c_[wall, -y, h] - q[centre]) * fade(21., 17., y[:, None])
    q[left] = q[left].astype(np.float32)
    q[right] = q[left] * mirror

    x, y, z = p[left].T
    travel = np.linalg.norm(q[left] - p[left], axis=1)
    if (not np.all((travel > 0) & (travel <= .71)) or np.any(z < 17.44) or np.any(y <= -27.)
            or np.any(q[left, 2] < 17.44) or np.any(q[left[z <= 19.12], 2] > 19.12)):
        raise ValueError('Lamp band crossed the foot, side or travel limit')
    lip = left[z > 19.12]
    a, b, c = p[lip].T
    dx, dy, dz = (q[lip] - p[lip]).T
    if (len(lip) != 21 or not np.all((a > 66.) & (b >= -26.20) & (b <= -25.50) & (c < 19.46))
            or not np.all((dx < 0) & (dy > 0) & (dz == 0) & (abs(dx + dy) < .000006))
            or travel[z > 19.12].max() > .14):
        raise ValueError('Invalid upper ledge trim')
    return q


def lamp_band_edges(q, faces, moved):
    from lidfinish import area_vectors, unit

    # Only classify edges shared by exactly two triangles. The lamp pocket
    # also contains coincident returns; those retain their original splits.
    links = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edges, group, count = np.unique(links, axis=0, return_inverse=True, return_counts=True)
    ends = np.cumsum(count)[count == 2]
    a, b = np.argsort(group.ravel())[np.c_[ends - 2, ends - 1]].T // 3
    edge = edges[count == 2]
    normals = unit(area_vectors(q, faces))
    cosine = np.sum(normals[a] * normals[b], axis=1)
    x, y, z = q[edge].mean(1).T
    station = (71. - x + abs(y) - 14.) / np.sqrt(2.)
    dz = np.ptp(q[edge, 2], axis=1)
    both = moved[edge].all(1)
    wall = both & (z > 17.645) & (z < 18.972) & (station < 14.15)
    foot = both & (z > 17.43) & (z < 17.75) & (dz < .15)
    end = (station > 4.25) & (station < 5.75) & (dz < .08)
    top = (z > 19.025) & (z < 19.16) & (station < 2.95)
    touched = moved[faces].any(1)
    rim = top & ~moved[edge].any(1) & (touched[a] | touched[b]) & (cosine < np.cos(np.radians(30.)))
    fold = foot & (cosine < np.cos(np.radians(np.where(end, 12., 26.))))
    return edge[wall & (cosine > np.cos(np.radians(23.)))], edge[fold | rim]


def lamp_band(obj, fit):
    from backlight import arr, check_surface, studio_mask, update_paint

    m = obj.data
    if (obj.name != 'body' or not obj.matrix_world.is_identity or not m.has_custom_normals
            or m.materials[0].name != 'Matte'):
        raise ValueError('Unexpected painted body')
    p = arr(m, 'vertices', 'co', len(m.vertices), k=3)
    faces = arr(m, 'loop_triangles', 'vertices', len(m.loop_triangles), np.int32, 3)
    material = arr(m, 'loop_triangles', 'material_index', len(faces), np.int32)
    q = lamp_band_loft(p, fit)
    moved = check_surface(p, q, faces)
    touched = moved[faces].any(1)
    if moved.sum() != 1033 or touched.sum() != 2474 or material[touched].any():
        raise ValueError('Unexpected lamp band footprint')
    fan = moved.copy()
    fan[faces[touched]] = True
    smooth, split = lamp_band_edges(q, faces[fan[faces].sum(1) >= 2], moved)
    edges = arr(m, 'edges', 'vertices', len(m.edges), np.int32, 2)
    sharp = arr(m, 'edges', 'use_edge_sharp', len(edges), bool)

    def keys(e):
        return e.min(1).astype(np.int64) * len(p) + e.max(1)

    key = keys(edges)
    soften = sharp & np.isin(key, keys(smooth))
    crease = ~sharp & np.isin(key, keys(split))
    if soften.sum() != 208 or crease.sum() != 220 or not fan[split].all():
        raise ValueError('Unexpected lamp return folds')
    sharp[soften] = False
    sharp[crease] = True

    # Use the rebuilt geometry's normals, not the previous ledge's custom field.
    loops = arr(m, 'loops', 'vertex_index', len(m.loops), np.int32)
    enc = arr(m.attributes['custom_normal'], 'data', 'value', len(loops), np.int16, 2)
    reset = moved.copy()
    reset[split] = True
    enc[reset[loops]] = 0
    m.vertices.foreach_set('co', q.astype(np.float32).ravel())
    m.edges.foreach_set('use_edge_sharp', sharp)
    m.attributes['custom_normal'].data.foreach_set('value', enc.ravel())
    m.update()
    bpy.context.view_layer.update()
    if not np.array_equal(faces, arr(m, 'loop_triangles', 'vertices', len(faces), np.int32, 3)):
        raise ValueError('Lamp band triangulation changed')
    starts = arr(m, 'polygons', 'loop_start', len(m.polygons), np.int32)
    sizes = arr(m, 'polygons', 'loop_total', len(m.polygons), np.int32)
    update_paint(obj, studio_mask(), np.repeat(np.logical_or.reduceat(fan[loops], starts), sizes))
    bpy.context.view_layer.update()
    print('Lamp band', moved.sum(), 'vertices,', touched.sum(), 'triangles, peak mm',
          np.linalg.norm(q[moved] - p[moved], axis=1).max())


def build_lamp_band(out):
    src = Path(bpy.data.filepath)
    out = Path(out).resolve()
    if out.suffix != '.blend' or out.exists() or hashlib.sha256(src.read_bytes()).hexdigest() != STEP232:
        raise ValueError('Use the Step 232 study and a new .blend output')
    path = Path(HERE).parent / 'agents/ref/lamp-band.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest() != BAND_FIT:
        raise ValueError('Unexpected lamp band sections')
    sys.path[:0] = [HERE, os.environ['ANTARES_BPYLIB']]
    with np.load(path) as fit:
        lamp_band(bpy.data.objects['body'], fit)
    if bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True) != {'FINISHED'}:
        raise RuntimeError('Could not save the lamp band study')


argv = sys.argv[sys.argv.index('--') + 1:] if IN_BL and __name__ == '__main__' else []
if argv[:1] == ['lamp-band']:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    build_lamp_band(argv[1])
elif IN_BL and __name__ == '__main__':
    assert argv[0] == 'build', 'usage: -- build OUT.blend'
    OUT = os.path.abspath(argv[1]); WD = OUT + '.rfwork'; os.makedirs(WD, exist_ok=True)
    RAYS = os.path.join(WD, 'rays.npz')
    o=bpy.data.objects['body']; me=o.data
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)
    M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]
    fl=np.empty(len(me.polygons),dtype=np.int32); me.polygons.foreach_get('loop_total',fl)
    fi=np.empty(len(me.loops),dtype=np.int32); me.loops.foreach_get('vertex_index',fi)
    off=np.r_[0,np.cumsum(fl)]; c=np.add.reduceat(v[fi],off[:-1])/fl[:,None]
    sel=np.flatnonzero((c[:,0]>40)&(c[:,2]>15)&(c[:,1]<1))
    polys=[fi[off[i]:off[i+1]].tolist() for i in sel]
    used=np.unique(np.concatenate(polys)); rm=np.full(len(v),-1); rm[used]=np.arange(len(used))
    bvh=BVHTree.FromPolygons([Vector(p) for p in v[used]],[[int(rm[k]) for k in p] for p in polys])
    def cast(O,D):
        H=np.full((len(O),6),np.nan)
        d=Vector(D)
        for i,p in enumerate(O):
            h=bvh.ray_cast(Vector(p),d,100.0)
            if h[0] is not None: H[i,:3]=h[0]; H[i,3:]=h[1]
        return H
    g=np.mgrid
    X,Y=np.meshgrid(np.arange(44,74.01,0.1),np.arange(-28,0.01,0.1),indexing='ij'); O=np.c_[X.ravel(),Y.ravel(),np.full(X.size,50)]
    deck=cast(O,(0,0,-1)).reshape(X.shape+(6,))
    Y2,Z2=np.meshgrid(np.arange(-28,0.01,0.1),np.arange(16,35.01,0.1),indexing='ij'); O=np.c_[np.full(Y2.size,85),Y2.ravel(),Z2.ravel()]
    face=cast(O,(-1,0,0)).reshape(Y2.shape+(6,))
    X3,Z3=np.meshgrid(np.arange(44,74.01,0.1),np.arange(16,35.01,0.1),indexing='ij'); O=np.c_[X3.ravel(),np.full(X3.size,-40),Z3.ravel()]
    side=cast(O,(0,1,0)).reshape(X3.shape+(6,))
    np.savez(RAYS,deck=deck,face=face,side=side,dx=np.arange(44,74.01,0.1),dy=np.arange(-28,0.01,0.1),dz=np.arange(16,35.01,0.1))
    print('ok',np.isfinite(deck[...,0]).sum(),np.isfinite(face[...,0]).sum(),np.isfinite(side[...,0]).sum())

    subprocess.run([PY, __file__, 'mesh', WD], check=True)
    t0 = time.time()
    MESH = os.path.join(WD, 'mesh.npz'); M = np.load(MESH); ZB = json.loads(str(M['ZB'])); csl = M['csl']
    def zbord(x):
        t = np.clip((x - ZB['XR0']) / (ZB['XR1'] - ZB['XR0']), 0, 1); return ZB['ZR0'] + (ZB['ZR1'] - ZB['ZR0']) * t * t * (3 - 2 * t)
    Ysl = lambda x: np.polyval(csl, np.minimum(x, 69.0)) if True else 0
    def get(me, dom, key, n, w):
        a = np.zeros(n * w, np.float32 if key not in ('material_index', 'vertex_index', 'loop_start', 'loop_total') else np.int32); getattr(me, dom).foreach_get(key, a); return a.reshape(n, w) if w > 1 else a
    def query(d):
        np.savez(os.path.join(WD, '_qin.npz'), **d); subprocess.run([PY, __file__, 'q', WD], check=True)
        return dict(np.load(os.path.join(WD, '_qout.npz')))
    ob = bpy.data.objects['body']; me = ob.data
    NV, NF = len(me.vertices), len(me.polygons)
    co = get(me, 'vertices', 'co', NV, 3).astype(float); fc = get(me, 'polygons', 'center', NF, 3).astype(float)
    fn_ = get(me, 'polygons', 'normal', NF, 3).astype(float); fm = get(me, 'polygons', 'material_index', NF, 1)
    box = (fc[:, 0] > 53.5) & (fc[:, 2] > 23.0); bi = np.nonzero(box)[0]
    others = {k: bpy.data.objects[k] for k in ('seam_core', 'shut_gap', 'tub', 'lid_foot_trim')}
    oco = {k: get(o.data, 'vertices', 'co', len(o.data.vertices), 3).astype(float) for k, o in others.items()}
    obox = {k: np.nonzero((c[:, 0] > 53.5) & (c[:, 2] > 23.0))[0] for k, c in oco.items()}
    vb = np.nonzero((co[:, 0] > 53.5) & (co[:, 2] > 23.0))[0]
    qd = dict(fc=fc[bi], bv=co[vb], pv=M['V'], **{k: oco[k][obox[k]] for k in oco})
    Qr = query(qd); print('query %.0fs' % (time.time() - t0))
    c = fc[bi]; ya = np.abs(c[:, 1])
    foot = (c[:, 0] > 54.0) & (c[:, 2] > zbord(c[:, 0]))
    go = Qr['fc_go']; outer = (np.abs(Qr['fc_fo']) < 0.08) & ((fn_[bi] * go).sum(1) > 0.3)
    slit = (np.abs(ya - np.abs(Ysl(c[:, 0]))) < 0.22) & (Qr['fc_fo'] > -0.45) & (Qr['fc_fo'] < 0.05)
    dele = bi[foot & (Qr['fc_fo'] > -0.5) & (Qr['fc_fo'] < 0.3)]
    print('delete faces %d (outer %d slit %d); left in footprint near skin: %d' % (len(dele), (foot & outer).sum(), (foot & slit & ~outer).sum(), (foot & ~outer & ~slit & (Qr['fc_fo'] > -0.3)).sum()))
    # transfer sources: deleted faces' corners
    ls = get(me, 'polygons', 'loop_start', NF, 1); lt = get(me, 'polygons', 'loop_total', NF, 1)
    lv = get(me, 'loops', 'vertex_index', len(me.loops), 1)
    uvs = {u.name: get(u, 'data', 'uv', len(me.loops), 2) for u in me.uv_layers}
    src_l = np.concatenate([np.arange(ls[f], ls[f] + lt[f]) for f in dele]); src_f = np.repeat(dele, lt[dele])
    kd = kdtree.KDTree(len(src_l))
    for i, l in enumerate(src_l): kd.insert(co[lv[l]], i)
    kd.balance()
    kdf = kdtree.KDTree(len(dele))
    for i, f in enumerate(dele): kdf.insert(fc[f], i)
    kdf.balance()
    # ---- bmesh edit
    NL0 = len(me.loops); cn0 = get(me, 'corner_normals', 'vector', NL0, 3).astype(float)
    bm = bmesh.new(); bm.from_mesh(me); lay = bm.verts.layers.int.new('rf_new'); lov = bm.verts.layers.int.new('rf_ov'); lof = bm.faces.layers.int.new('rf_of')
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    for v_ in bm.verts: v_[lov] = v_.index + 1
    for f_ in bm.faces: f_[lof] = f_.index + 1
    print('bm %.0fs' % (time.time() - t0))
    cand = set(int(i) for i in dele)
    seed = int(dele[np.argmin(np.linalg.norm(fc[dele] - [63.0, -5.0, 33.5], axis=1))])
    keep = {seed}; st = [seed]
    while st:
        f = bm.faces[st.pop()]
        for e in f.edges:
            for g in e.link_faces:
                if g.index in cand and g.index not in keep: keep.add(g.index); st.append(g.index)
    print('flood: %d of %d candidates connected to the skin' % (len(keep), len(cand)))
    dele = np.array(sorted(keep))
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dele], context='FACES')
    src_l = np.concatenate([np.arange(ls[f], ls[f] + lt[f]) for f in dele]); src_f = np.repeat(dele, lt[dele])
    kd = kdtree.KDTree(len(src_l))
    for i, l in enumerate(src_l): kd.insert(co[lv[l]], i)
    kd.balance()
    kdf = kdtree.KDTree(len(dele))
    for i, f in enumerate(dele): kdf.insert(fc[f], i)
    kdf.balance()
    bm.verts.ensure_lookup_table()
    bnd = [e for e in bm.edges if e.is_boundary and e.verts[0].co.x > 53.5 and e.verts[0].co.z > 23]
    adj = {}
    for e in bnd:
        a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loops = []; seen = set()
    for s0 in list(adj):
        if s0 in seen: continue
        L_ = [s0]; seen.add(s0); prev = None; cur = s0
        while True:
            nx = [v for v in adj[cur] if v is not prev and v not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; L_.append(cur); seen.add(cur)
        loops.append(L_)
    loops.sort(key=len, reverse=True)
    for L_ in loops[:8]:
        P_ = np.array([v.co for v in L_]); print('  loop', len(L_), P_.min(0).round(2), P_.max(0).round(2))
    print('hole loop sizes', [len(l) for l in loops[:6]], 'branchy verts', sum(len(v) != 2 for v in adj.values()))
    A = loops[0]
    V, Qm, grp, loopB = M['V'], M['Q'], M['grp'], list(M['loop'])
    nv0 = [bm.verts.new(Vector(p)) for p in V]
    for k_, v_ in enumerate(nv0): v_[lay] = k_ + 1
    fl = bmesh.ops.contextual_create if False else None
    newf = []
    for q, g in zip(Qm, grp):
        try: newf.append((bm.faces.new([nv0[i] for i in q]), g))
        except ValueError: print('dup face', q)
    Bv = [nv0[i] for i in loopB]
    PA = np.array([v.co for v in A]); PB = np.array([v.co for v in Bv])
    def cum(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]
    i0 = int(np.argmin(np.linalg.norm(PA - PB[0], axis=1))); A = A[i0:] + A[:i0]; PA = np.roll(PA, -i0, 0)
    def param_on(P, Q):          # param of each P point projected on closed polyline Q (arc length)
        cq = cum(Q); Q2 = np.r_[Q, Q[:1]]; S = Q2[:-1]; D = Q2[1:] - S; L2 = (D * D).sum(1)
        out = np.zeros(len(P))
        for k, p in enumerate(P):
            t = np.clip(((p - S) * D).sum(1) / np.maximum(L2, 1e-12), 0, 1); d = np.linalg.norm(S + t[:, None] * D - p, axis=1)
            m = np.argmin(d); out[k] = cq[m] + t[m] * np.sqrt(L2[m])
        return out, cq[-1]
    sa, LB = param_on(PA, PB)
    if np.median(np.diff(np.unwrap(sa / LB * 2 * np.pi))) < 0:
        A = [A[0]] + A[1:][::-1]; PA = np.r_[PA[:1], PA[1:][::-1]]; sa, LB = param_on(PA, PB)
    u = np.unwrap(sa / LB * 2 * np.pi) / (2 * np.pi) * LB; u -= u[0]; u = np.maximum.accumulate(u)
    sb_ = cum(PB)[:-1]
    nA, nB = len(A), len(Bv); i = j = 0; zf = []; dmax = 0; nbad = 0
    while i < nA or j < nB:
        a0, a1, b0, b1 = A[i % nA], A[(i + 1) % nA], Bv[j % nB], Bv[(j + 1) % nB]
        ua = u[i + 1] if i + 1 < nA else LB; ub = sb_[j + 1] if j + 1 < nB else LB
        if j >= nB or (i < nA and ua <= ub): tri = (a0, a1, b0); i += 1
        else: tri = (a0, b1, b0); j += 1
        dmax = max(dmax, max((tri[k].co - tri[(k + 1) % 3].co).length for k in range(3)))
        try: zf.append(bm.faces.new(tri))
        except ValueError: nbad += 1
    print('zipper dup %d' % nbad)
    print('zipper tris %d, longest edge %.3f' % (len(zf), dmax))
    # orient: all new faces outward by the old neighbourhood (field gradient queried via nearest deleted face normal)
    bm.faces.ensure_lookup_table(); bm.normal_update()
    nflip = 0
    for f, g in newf + [(f, 0) for f in zf]:
        k, idx, _ = kdf.find(f.calc_center_median())
        if g == 0 and f.normal.dot(Vector(fn_[dele[idx]])) < 0: f.normal_flip(); nflip += 1
    print('flipped %d new faces to old outward' % nflip)
    # slit strip faces: orient consistently with neighbours
    bmesh.ops.recalc_face_normals(bm, faces=[f for f, g in newf if g == 1])
    # material + uv
    uvl = {n: bm.loops.layers.uv[n] for n in uvs}
    slitf = set(f for f, g in newf if g == 1); zset = set(zf)
    for f in [f for f, _ in newf] + zf:
        k, idx, _ = kdf.find(f.calc_center_median()); mo = int(fm[dele[idx]]); f.material_index = 1 if (f in slitf or (f in zset and mo == 1)) else (mo if mo in (0, 2) else 0); f.smooth = True
        for l in f.loops:
            k, il, _ = kd.find(l.vert.co)
            for n in uvs: l[uvl[n]].uv = uvs[n][src_l[il]]
    bm.to_mesh(me); me.update(); bm.free()
    # shading: new patch corners take the design field's normal; every other corner keeps its normal (quarternormals' included)
    cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    tag = np.zeros(len(me.vertices), np.int32); me.attributes['rf_new'].data.foreach_get('value', tag)
    lv2 = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv2)
    gn = Qr['pv_gn']; gn = gn / np.linalg.norm(gn, axis=1, keepdims=True)
    sel = tag[lv2] > 0; cn[sel] = gn[tag[lv2[sel]] - 1]
    # old corners: restore Step 175's exact corner normals (the custom-normal encoding shifts when a vertex gains new faces)
    ov = np.zeros(len(me.vertices), np.int32); me.attributes['rf_ov'].data.foreach_get('value', ov); ov -= 1
    of = np.zeros(len(me.polygons), np.int32); me.attributes['rf_of'].data.foreach_get('value', of); of -= 1
    ls2 = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls2); lt2 = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt2)
    lf2 = np.repeat(np.arange(len(ls2)), lt2); lf0 = np.repeat(np.arange(NF), lt)
    k0 = lf0.astype(np.int64) * NV + lv; o0 = np.argsort(k0); k0s = k0[o0]
    olv, olf = ov[lv2], of[lf2]
    m1 = (olv >= 0) & (olf >= 0); kk = olf[m1].astype(np.int64) * NV + olv[m1]; pos = np.searchsorted(k0s, kk)
    assert np.all(k0s[pos] == kk); cn[m1] = cn0[o0[pos]]
    alive = np.ones(NF, bool); alive[dele] = False; la = alive[lf0]
    vs = np.zeros((NV, 3)); np.add.at(vs, lv[la], cn0[la])
    m2 = (olv >= 0) & (olf < 0); vz = vs[olv[m2]]; cn[m2] = vz / np.maximum(np.linalg.norm(vz, axis=1, keepdims=True), 1e-9)
    print('corner normals: %d old corners restored, %d zipper corners at old verts from the vertex mean' % (m1.sum(), m2.sum()))
    me.attributes.remove(me.attributes['rf_ov']); me.attributes.remove(me.attributes['rf_of'])
    me.normals_split_custom_set(cn.tolist()); me.attributes.remove(me.attributes['rf_new']); me.update()
    print('custom normals: %d new-patch corners set from the field' % sel.sum())
    print('mesh written %.0fs  NV %d NF %d' % (time.time() - t0, len(me.vertices), len(me.polygons)))
    # ---- re-seat trims and push inner walls / tub
    def mv(cpts, fo, fnn, gn, mask):
        n = gn / np.linalg.norm(gn, axis=1, keepdims=True); d = np.where(mask, fo - fnn, 0); return cpts + d[:, None] * n, np.abs(d).max()
    for k in ('seam_core', 'shut_gap', 'lid_foot_trim'):
        o = others[k]; c2 = oco[k].copy(); ii = obox[k]
        new, dm = mv(c2[ii], Qr[k + '_fo'], Qr[k + '_fn'], Qr[k + '_gn'], np.ones(len(ii), bool)); c2[ii] = new
        o.data.vertices.foreach_set('co', c2.astype(np.float32).ravel()); o.data.update(); print('reseat %s max %.3f' % (k, dm))
    o = others['tub']; c2 = oco['tub'].copy(); ii = obox['tub']; fnn = Qr['tub_fn']; gn = Qr['tub_gn']
    need = fnn > -0.5; n = gn / np.linalg.norm(gn, axis=1, keepdims=True)
    print('tub verts within 0.5 of new skin: %d (before: %d)' % (need.sum(), (Qr['tub_fo'] > -0.5).sum()))
    c2[ii[need]] -= ((fnn[need] + 0.5)[:, None] * n[need]); o.data.vertices.foreach_set('co', c2.astype(np.float32).ravel()); o.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print('saved', OUT, '%.0fs' % (time.time() - t0))

    if not os.environ.get('RF_KEEP'):
        import shutil; shutil.rmtree(WD, ignore_errors=True)
