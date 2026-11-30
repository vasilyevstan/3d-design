"""Stand under the boat's weight: voxel finite elements of the whole stand (base, neck, fork head), half model (y >= 0,
symmetry), resting on a rigid table with ONE-SIDED contact (the base may lift off).  The boat is a RIGID body (heave +
pitch) carrying its weight at G, resting on the actual pad cells (where the stand top meets the hull bottom) through
stiff compression-only contact springs (pads that would have to pull on the hull are released).  Pitch = the rigid
boat's rotation.  Both contact sets are iterated to convergence (the run fails if they do not converge).

Elements: 8-node bricks with Wilson incompatible modes (QM6), condensed: accurate in bending with 3 layers through
the 1.4 mm base.  Print model: shell (3 walls / skins, 1.05 mm, conservative) solid PLA, core 15 % infill at 5 % of
the stiffness.  E = 2300 MPa (conservative for printed PLA), nu 0.33.

Usage: python3 review20/stand_fe.py <Stand.stl> <hull_dir with Lower_*.stl> <out.json> [option ...]
Options (voxel edits for design studies): base_t=<mm>  spine=<height_mm>,<half_width_mm>,<x_end>  rigid_table_glue
Options (run): h=<voxel mm> (default 0.467; 1.4 for studies)  case=<substring|...>  core_e=<core/solid stiffness>
  tilt=<deg nose-up> pivot=x,y,z (for a stand built with STAND_PRETILT; rotates the hull STLs)  only_first
  damp=<quantile> (release only the worst-pulling pads per step)  ftol=<force residual> (stop when balanced)
"""
import sys, json, math, struct, time
import numpy as np, scipy.sparse as sp, pyamg

STL, HULL, OUTJ = sys.argv[1:4]
OPTS = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[4:])
H_ = float(OPTS.get("h", 1.4/3))
E, NU, CORE_E, SHELL = 2300.0, 0.33, float(OPTS.get("core_e", 0.05)), 1.05
RHO = 1.24e-3                                  # g/mm3 solid PLA
G_ACC = 9.81e-3                                # N per g
CASES = {"full lead, display sail": (67.95, -3.58), "full lead, paper sail": (63.92, -3.68), "no lead": (52.08, -2.46)}
_sj = __import__("os").path.join(__import__("os").path.dirname(STL), "stand.json")
if __import__("os").path.exists(_sj):                       # the generator's load cases (furler, full cup in v7p)
    CASES = {k: (c["boat_mass_g"], c["G"][0]) for k, c in json.load(open(_sj))["stability"]["cases"].items()}
if "case" in OPTS:
    CASES = {k: v for k, v in CASES.items() if any(t in k for t in OPTS["case"].split("|"))}


def stl(p):
    raw = open(p, "rb").read(); n = struct.unpack("<I", raw[80:84])[0]
    return np.frombuffer(raw[84:84+50*n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(n, 3, 3).astype(float)


T = stl(STL)
ZBED = T[:, :, 2].min()
x0 = T[:, :, 0].min()-H_; nx = int(math.ceil((T[:, :, 0].max()-x0)/H_))+2
ny = int(math.ceil(T[:, :, 1].max()/H_))+2
nz = int(math.ceil((T[:, :, 2].max()-ZBED)/H_))+2
xc = x0+(np.arange(nx)+0.5)*H_; yc = (np.arange(ny)+0.5)*H_; zc = ZBED+(np.arange(nz)+0.5)*H_


def voxelize(T):
    hits = [[[] for _ in range(ny)] for _ in range(nx)]
    for t in T:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
        d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(d) < 1e-14: continue
        i0 = max(0, int((min(ax, bx, cx)-x0)/H_)-1); i1 = min(nx-1, int((max(ax, bx, cx)-x0)/H_)+1)
        j0 = max(0, int(min(ay, by, cy)/H_)-1); j1 = min(ny-1, int(max(ay, by, cy)/H_)+1)
        if max(ay, by, cy) < 0: continue
        X, Y = np.meshgrid(xc[i0:i1+1], yc[j0:j1+1], indexing="ij")
        l1 = ((by-cy)*(X-cx)+(cx-bx)*(Y-cy))/d; l2 = ((cy-ay)*(X-cx)+(ax-cx)*(Y-cy))/d; l3 = 1-l1-l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        for i, j in zip(*np.nonzero(m)):
            hits[i0+i][j0+j].append(l1[i, j]*az+l2[i, j]*bz+l3[i, j]*cz)
    V = np.zeros((nx, ny, nz), bool)
    for i in range(nx):
        for j in range(ny):
            z = sorted(hits[i][j])
            if len(z) % 2: z = z[:-1]
            for a, b in zip(z[0::2], z[1::2]):
                V[i, j, (zc > a) & (zc < b)] = True
    return V


t0 = time.time()
V = voxelize(T)
print("voxels", int(V.sum()), "half volume cm3 %.2f" % (V.sum()*H_**3/1000), "%.0fs" % (time.time()-t0))
base_layers = int(round(1.4/H_))
base_cols = V[:, :, 0]
if "base_t" in OPTS:                                          # thicken the base plate (top raised)
    k = int(round(float(OPTS["base_t"])/H_))
    for kk in range(base_layers, k):
        V[:, :, kk] |= base_cols & V[:, :, base_layers-1]
if "spine" in OPTS:                                           # centreline rib on the base, neck root forward
    hgt, hw, xe = map(float, OPTS["spine"].split(","))
    neck_front = xc[np.nonzero(V[:, 0, base_layers+int(4.5/H_)])[0].max()]
    for i in range(nx):
        if neck_front-6 <= xc[i] <= xe:
            f = 1.0 if xc[i] < xe-15 else max(0.0, (xe-xc[i])/15)  # taper the last 15 mm to nothing
            for j in range(ny):
                if yc[j] <= hw and base_cols[i, j]:
                    V[i, j, base_layers:base_layers+int(round(f*hgt/H_))] = True
# shell vs core (distance to the outside, chessboard erosion, in voxels)
k_sh = int(round(SHELL/H_))
core = V.copy()
for _ in range(k_sh):
    c = core.copy()
    c[1:] &= core[:-1]; c[:-1] &= core[1:]
    c[:, 1:] &= core[:, :-1]; c[:, :-1] &= core[:, 1:]
    c[:, 0] &= core[:, 1]                                     # y=0 is the symmetry plane: not an outside face
    c[:, -1] = False
    c[:, :, 1:] &= core[:, :, :-1]; c[:, :, :-1] &= core[:, :, 1:]
    c[0] = c[-1] = False; c[:, :, 0] = c[:, :, -1] = False
    core = c
el = np.argwhere(V); ne = len(el)
Ee = np.where(core[V], CORE_E*E, E)
dens = np.where(core[V], (1.0 if CORE_E >= 1 else 0.15)*RHO, RHO)

# nodes
nid = -np.ones((nx+1, ny+1, nz+1), np.int64)
corner = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])
cn = (el[:, None, :]+corner[None]).reshape(-1, 3)
u_, inv = np.unique(cn[:, 0]*((ny+1)*(nz+1))+cn[:, 1]*(nz+1)+cn[:, 2], return_inverse=True)
conn = inv.reshape(ne, 8); nn = len(u_)
NI = np.stack([u_//((ny+1)*(nz+1)), (u_//(nz+1)) % (ny+1), u_ % (nz+1)], 1)
NX = np.stack([x0+NI[:, 0]*H_, NI[:, 1]*H_, ZBED+NI[:, 2]*H_], 1)
print("elements", ne, "nodes", nn)


def ke_qm6(h, nu):
    D = np.array([[1-nu, nu, nu, 0, 0, 0], [nu, 1-nu, nu, 0, 0, 0], [nu, nu, 1-nu, 0, 0, 0],
                  [0, 0, 0, (1-2*nu)/2, 0, 0], [0, 0, 0, 0, (1-2*nu)/2, 0], [0, 0, 0, 0, 0, (1-2*nu)/2]])/((1+nu)*(1-2*nu))
    s = np.array([-1, 1, 1, -1, -1, 1, 1, -1]); t = np.array([-1, -1, 1, 1, -1, -1, 1, 1]); r = np.array([-1, -1, -1, -1, 1, 1, 1, 1])
    g = 1/math.sqrt(3); K = np.zeros((33, 33)); J = h/2
    for a in (-g, g):
        for b in (-g, g):
            for c in (-g, g):
                dN = np.stack([s*(1+t*b)*(1+r*c), t*(1+s*a)*(1+r*c), r*(1+s*a)*(1+t*b)], 1)/8/J  # 8x3
                dM = np.array([[-2*a, 0, 0], [0, -2*b, 0], [0, 0, -2*c]])/J                       # bubbles
                G = np.vstack([dN, dM])                                                            # 11x3
                B = np.zeros((6, 33))
                for k in range(11):
                    B[0, 3*k] = G[k, 0]; B[1, 3*k+1] = G[k, 1]; B[2, 3*k+2] = G[k, 2]
                    B[3, 3*k] = G[k, 1]; B[3, 3*k+1] = G[k, 0]
                    B[4, 3*k+1] = G[k, 2]; B[4, 3*k+2] = G[k, 1]
                    B[5, 3*k] = G[k, 2]; B[5, 3*k+2] = G[k, 0]
                K += B.T@D@B*J**3
    Kuu, Kua, Kaa = K[:24, :24], K[:24, 24:], K[24:, 24:]
    Kc = Kuu-Kua@np.linalg.solve(Kaa, Kua.T)
    # centre-point strain operator for stresses (bubbles are zero-mean there; use the condensed displacement field)
    dN0 = np.stack([s, t, r], 1)/8/J
    B0 = np.zeros((6, 24))
    for k in range(8):
        B0[0, 3*k] = dN0[k, 0]; B0[1, 3*k+1] = dN0[k, 1]; B0[2, 3*k+2] = dN0[k, 2]
        B0[3, 3*k] = dN0[k, 1]; B0[3, 3*k+1] = dN0[k, 0]; B0[4, 3*k+1] = dN0[k, 2]; B0[4, 3*k+2] = dN0[k, 1]
        B0[5, 3*k] = dN0[k, 2]; B0[5, 3*k+2] = dN0[k, 0]
    return Kc, B0, D


Ke, B0, D1 = ke_qm6(H_, NU)
dof = (conn[:, :, None]*3+np.arange(3)).reshape(ne, 24)
rows = np.repeat(dof, 24, 1).ravel(); cols = np.tile(dof, (1, 24)).ravel()
K = sp.csr_matrix((np.outer(Ee, Ke.ravel()).ravel(), (rows, cols)), shape=(3*nn, 3*nn))
del rows, cols

# pads: top-exposed voxels whose top face is within one voxel of the hull bottom
HT = np.concatenate([stl(f"{HULL}/{n}.stl") for n in ("Lower_blue", "Lower_white", "Lower_ink")])
if "tilt" in OPTS:                                            # the stand was built for the boat pitched nose-up (deg, about pivot)
    _th = math.radians(float(OPTS["tilt"])); _pv = np.array([float(v) for v in OPTS.get("pivot", "-3.69,0,-3.6").split(",")])
    _d = HT-_pv
    HT = _pv+np.stack([_d[..., 0]*math.cos(_th)-_d[..., 2]*math.sin(_th), _d[..., 1],
                       _d[..., 0]*math.sin(_th)+_d[..., 2]*math.cos(_th)], -1)


def hull_low(x, y):
    a, b, c = HT[:, 0], HT[:, 1], HT[:, 2]
    d = (b[:, 1]-c[:, 1])*(a[:, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(a[:, 1]-c[:, 1])
    ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1.0)
    l1 = ((b[:, 1]-c[:, 1])*(x-c[:, 0])+(c[:, 0]-b[:, 0])*(y-c[:, 1]))/d
    l2 = ((c[:, 1]-a[:, 1])*(x-c[:, 0])+(a[:, 0]-c[:, 0])*(y-c[:, 1]))/d
    m = ok & (l1 >= 0) & (l2 >= 0) & (1-l1-l2 >= 0)
    z = l1[m]*a[m, 2]+l2[m]*b[m, 2]+(1-l1[m]-l2[m])*c[m, 2]
    z = z[(z > -14) & (z < -4)]
    return z.min() if len(z) else None


top = V & ~np.concatenate([V[:, :, 1:], np.zeros((nx, ny, 1), bool)], 2)
pads = []
for i, j, k in np.argwhere(top & (zc[None, None, :] > -20)):
    hz = hull_low(xc[i], yc[j])
    if hz is not None and abs(ZBED+(k+1)*H_-hz) <= H_:
        pads.append((i, j, k))
pads = np.array(pads)
print("pad voxels", len(pads), "x %.1f..%.1f" % (xc[pads[:, 0]].min(), xc[pads[:, 0]].max()))
pad_nodes = {}
for i, j, k in pads:
    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
        n = nid_ = None
        key = (i+di)*((ny+1)*(nz+1))+(j+dj)*(nz+1)+(k+1)
        idx = np.searchsorted(u_, key)
        pad_nodes[idx] = pad_nodes.get(idx, 0)+0.25*H_*H_*(0.5 if j+dj == 0 else 1.0)
PN = np.array(list(pad_nodes)); PA = np.array([pad_nodes[n] for n in PN])
bot = np.nonzero(NI[:, 2] == 0)[0]
sym = np.nonzero(NI[:, 1] == 0)[0]
xfix = bot[np.argmin(np.abs(NX[bot, 0]-NX[bot, 0].mean())+NX[bot, 1])]


K_PAD = 50.0*E/H_                                            # N/mm3: contact stiffness per pad area (stiff vs the stand)
PX = NX[PN, 0]


def self_weight():
    f = np.zeros(3*nn)
    w_el = dens*H_**3*G_ACC
    np.add.at(f, 3*conn.ravel()+2, -np.repeat(w_el/8, 8))
    return f


B6 = np.zeros((3*nn, 6))                                      # rigid-body modes for AMG
for k in range(3): B6[k::3, k] = 1
B6[0::3, 3] = -NX[:, 1]; B6[1::3, 3] = NX[:, 0]
B6[1::3, 4] = -NX[:, 2]; B6[2::3, 4] = NX[:, 1]
B6[0::3, 5] = NX[:, 2]; B6[2::3, 5] = -NX[:, 0]


def solve(f0, contact, pact, W, gx):
    """Stand + rigid boat (c0 heave, c1 pitch slope: hull bottom moves by c0 + c1*x) on pad springs `pact`.
    Schur complement on the two boat freedoms; the stand part is solved with AMG-preconditioned CG."""
    fixed = np.zeros(3*nn, bool)
    fixed[3*sym+1] = True; fixed[3*xfix] = True
    fixed[3*contact+2] = True
    if "rigid_table_glue" in OPTS:
        fixed[3*bot+2] = True
    kn = K_PAD*PA[pact]; dn = 3*PN[pact]+2; xn = PX[pact]
    Ks = (K+sp.csr_matrix((kn, (dn, dn)), shape=K.shape)).tocsr()
    fr = np.nonzero(~fixed)[0]; pos = -np.ones(3*nn, np.int64); pos[fr] = np.arange(len(fr))
    Kf = Ks[fr][:, fr].tocsr()
    ml = pyamg.smoothed_aggregation_solver(Kf, B=B6[fr], max_coarse=500)
    C = np.zeros((3*nn, 2)); np.add.at(C[:, 0], dn, kn); np.add.at(C[:, 1], dn, kn*xn)   # spring pull of a unit boat motion
    nit = []
    def sol(b):
        r = []; x = ml.solve(b[fr], tol=1e-9, accel="cg", residuals=r, maxiter=1500); nit.append(len(r)); return x
    S0, S1, Sf = sol(C[:, 0]), sol(C[:, 1]), sol(f0)
    Kbb = np.array([[kn.sum(), (kn*xn).sum()], [(kn*xn).sum(), (kn*xn*xn).sum()]])
    CtS = np.array([[C[fr, 0]@S0, C[fr, 0]@S1], [C[fr, 1]@S0, C[fr, 1]@S1]])
    fb = np.array([-W, -W*gx])
    c = np.linalg.solve(Kbb-CtS, fb+np.array([C[fr, 0]@Sf, C[fr, 1]@Sf]))
    u = np.zeros(3*nn); u[fr] = Sf+c[0]*S0+c[1]*S1
    gap = c[0]+c[1]*xn-u[dn]                                   # boat surface minus pad node: < 0 = pressing
    q = -K_PAD*gap                                             # contact pressure, N/mm2 (positive = compression)
    return u, c, q, max(nit)


def run(mg, gx):
    W = mg*G_ACC/2                                            # half model
    f0 = self_weight()
    contact = bot.copy(); pact = np.arange(len(PN)); it = 0; hist = []; force_conv = None
    rtol = 1e-7*W                                             # N per node
    while True:
        it += 1; t1 = time.time()
        u, c, q, nit = solve(f0, contact, pact, W, gx)
        r = (K@u-f0)[3*bot+2]                                 # reaction from the table on every bottom node
        padf = np.zeros(3*nn); np.add.at(padf, 3*PN[pact]+2, -q*PA[pact]); r = r-padf[3*bot+2]
        incontact = np.isin(bot, contact)
        pull = incontact & (r < -rtol)                        # table would have to pull: release
        pen = ~incontact & (u[3*bot+2] < -1e-5)               # released node goes through the table: restore
        pp = q < -1e-9                                        # pad would have to pull on the hull: release
        uz_all = u[3*PN+2]; gap_all = c[0]+c[1]*PX-uz_all
        padin = np.zeros(len(PN), bool); padin[pact] = True
        ppen = ~padin & (gap_all < -1e-5)                     # released pad cell touches the hull again: restore
        hist.append(round(-math.degrees(math.atan(c[1])), 4))
        # force residual of the contact conditions: table/pad pull that would be needed, as a share of the boat weight
        resid = (float(-r[pull].sum())+float(-(q[pp]*PA[pact][pp]).sum()))/W
        print("  iter %d cg %d table release %d restore %d | pads release %d restore %d | pitch %.4f deg | pull %.4f W %.1fs" % (
            it, nit, int(pull.sum()), int(pen.sum()), int(pp.sum()), int(ppen.sum()), hist[-1], resid, time.time()-t1), flush=True)
        done = not (pull.any() or pen.any() or pp.any() or ppen.any())
        if "ftol" in OPTS and not done and resid < float(OPTS["ftol"]) and not pen.any() and not ppen.any():
            done = True; force_conv = resid                   # remaining pulls are below ftol x W (brick nodal-reaction noise)
        if done or "rigid_table_glue" in OPTS and not (pp.any() or ppen.any()):
            break
        if it >= 400:
            raise RuntimeError("contact did not converge in 400 iterations; pitch history %s" % hist[-8:])
        if "damp" in OPTS:                                    # release only the worst-pulling share per step (stops active-set cycling)
            fr_ = float(OPTS["damp"])
            if pull.sum() > 4:
                lim = np.quantile(r[pull], fr_); pull = pull & (r <= lim)
            if pp.sum() > 4:
                pp = pp & (q <= np.quantile(q[pp], fr_))
        contact = bot[(incontact & ~pull) | pen]
        keep = padin.copy(); keep[pact[pp]] = False; keep |= ppen; pact = np.nonzero(keep)[0]
    qa = q*1e3
    c1, c0 = c[1], c[0]
    lift = u[3*bot+2]; lifted = bot[lift > 1e-3]
    eps = np.einsum("ij,ej->ei", B0, u[dof])
    sig = np.einsum("ij,ej->ei", D1, eps)*Ee[:, None]
    ez = el[:, 2]; neck = (zc[ez] > ZBED+1.4+1.0) & (zc[ez] < -16.0)
    szz = np.where(core[V], 0, sig[:, 2])                    # shell only (core is 5 % stiff)
    vm = np.sqrt(0.5*((sig[:, 0]-sig[:, 1])**2+(sig[:, 1]-sig[:, 2])**2+(sig[:, 2]-sig[:, 0])**2)+3*(sig[:, 3:]**2).sum(1))
    k_n = np.argmax(np.where(neck, szz, -1e9)); k_vm = np.argmax(vm)
    px = PX[pact]; uz = u[3*PN[pact]+2]
    return {"boat_g": mg, "G_x": gx, "pad_pressure_kPa_range": [round(float(qa.min()), 2), round(float(qa.max()), 2)],
            "pads_loaded_x_range": [round(float(px.min()), 1), round(float(px.max()), 1)],
            "pads_loaded_fraction": round(len(pact)/len(PN), 3), "contact_iterations": it, "converged": True if force_conv is None else "force residual %.4f W (ftol)" % force_conv,
            "boat_pitch_bow_down_deg": round(-math.degrees(math.atan(c1)), 3),
            "boat_drop_at_G_mm": round(-(c0+c1*gx), 3),
            "pad_uz_mm": {"aft_end": round(float(uz[px.argmin()]), 3), "fore_end": round(float(uz[px.argmax()]), 3)},
            "base_lift_max_mm": round(float(lift.max()), 3),
            "base_lifted_x_range": [round(float(NX[lifted, 0].min()), 1), round(float(NX[lifted, 0].max()), 1)] if len(lifted) else None,
            "table_contact_x_range": [round(float(NX[contact, 0].min()), 1), round(float(NX[contact, 0].max()), 1)],
            "neck_max_layer_tension_MPa": round(float(szz[k_n]), 3),
            "at": [round(float(xc[el[k_n, 0]]), 1), round(float(zc[el[k_n, 2]]), 1)],
            "max_von_mises_MPa": round(float(vm[k_vm]), 3),
            "vm_at": [round(float(xc[el[k_vm, 0]]), 1), round(float(yc[el[k_vm, 1]]), 1), round(float(zc[el[k_vm, 2]]), 1)]}


out = {"model": __doc__.split("\n\n")[1].replace("\n", " "), "h_mm": H_, "options": OPTS, "E_MPa": E, "nu": NU,
       "core_stiffness": CORE_E, "shell_mm": SHELL, "elements_half": ne,
       "stand_mass_g_model": round(2*float(dens.sum())*H_**3, 2), "cases": {}}
for name, (mg, gx) in CASES.items():
    if "only_first" in OPTS and out["cases"]: break
    if "case" not in OPTS and "only_first" not in OPTS and name.startswith(("sailing", "no lead")): continue
    t0 = time.time(); out["cases"][name] = run(mg, gx); print(name, out["cases"][name], "%.0fs" % (time.time()-t0))
json.dump(out, open(OUTJ, "w"), indent=1)
