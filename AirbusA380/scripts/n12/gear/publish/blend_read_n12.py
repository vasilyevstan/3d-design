"""N12 publish blend reader (headless Blender, read-only: the blend is never saved). Step-0 n12/gear/step0/blend_read.py (G-TAILSTRIKE
blend reader, ruling R7 / chal C05; G-BOGIE-DIR blend part) generalised to any blend of the chain, plus the N12 sweep:
  usage: Blender -b X.blend --factory-startup -P blend_read_n12.py -- OUT.json [--npz hung-bogies-body.npz] [--saxis "LABEL=P;..."]
G-TAILSTRIKE delta = min z_world(external airframe aft of the rearmost main-tyre vertex IN THAT STATE) - min z_world(main tread),
  PASS iff >= +2.00 mm. Body frame = Table scene world (x aft); the Stand pose = Kabsch Table->Stand on fore-white; main tread = every
  '*-bogie-*-charcoal' object; external airframe = every mesh except gear (bogie / leg / N-wheel), stand and spar pins, i.e. every
  exterior object of P1F / P1A / P2 / P3 including the P3 N-doors (all-airframe minimum = cross-check); the aft set is clipped at the
  cut plane (vertices aft of it plus every edge crossing).
Posed: the Stand scene as saved. Final-blend reader of record (amend 2 A2.3, "repose"): the ACTUAL Stand-scene objects taken into the
  body frame by the fore-white Kabsch (exterior airframe and the posed bogies as placed), each hand's posed bogies turned by dh
  (-0.5 / 0 / +0.5 deg of hang) about its screw pivot, everything pitched about the body origin over 111 pitches 9.700..10.250
  (step 0.005) plus the S-AXIS values and the posed pitch; the rear outer-tread cut (max body x of the turned tread meshes) is
  recomputed in every state. Control: the same path at 11.25 deg (must FAIL). Check: the path reproduces the posed state at the
  posed pitch, dh 0. The repose path pre-selects the airframe vertices / edges aft of body x X0 (exact: every state's cut is asserted
  aft of X0).
Sweep (synthetic, information; the Table-scene airframe pitched about the body origin): each hand's Table bogie
  rotated to its blend-measured body hang + dh (dh -0.5 / 0 / +0.5) about its Kabsch screw pivot, at every pitch of SWEEP (the S-AXIS
  values of both CGs and the band ends) and at the posed pitch; with --npz also the deposited hung tyre meshes (hang, hang_m05,
  hang_p05; body frame, throw included) at the same pitches. Control: the measured hangs at 11.25 deg (must FAIL).
G-BOGIE-DIR (blend part): per hand, Kabsch Table->Stand on the hand's alloy bogie meshes: world angle (front-low +), body hang
  (front-down +), screw pivot; level control (bogies posed level through the same path). +10 mm Z shift of the Stand scene: every
  reading must be invariant (PASS invariance), the posed delta and every repose state included."""
import bpy, sys, json, math, time
import mathutils.kdtree
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
NPZ = argv[argv.index("--npz") + 1] if "--npz" in argv else None
GEAR_TAGS = ("bogie", "leg", "N-wheel")
HANDS = ("WR", "WL", "BR", "BL")
MIN_DELTA = 2.00
GRID = [round(9.70 + 0.005 * i, 3) for i in range(111)]
DHS = (-0.5, 0.0, 0.5)
X0 = 195.0
SWEEP = [("band low end", 9.70), ("S-AXIS shipping-wc seat 10.00", 9.859), ("S-AXIS stress seat 10.00", 9.907),
         ("S-AXIS shipping-wc seat 10.06", 9.919), ("S-AXIS stress seat 10.06", 9.967), ("band high end", 10.25)]
if "--saxis" in argv:
    # the stand's own S-AXIS values: "shipping-wc 161.797 seat 10.00=9.859;..." (final_run_n12.sh parses its GATE S-AXIS line)
    SA = [s.split("=") for s in argv[argv.index("--saxis") + 1].split(";") if "=" in s]
    SWEEP = [SWEEP[0]] + [("S-AXIS " + k.strip(), float(v)) for k, v in SA] + [SWEEP[-1]]
LINES = []


def say(s):
    LINES.append(s)
    print(s, flush=True)


def read(scene):
    scene.view_layers[0].update()
    dg = scene.view_layers[0].depsgraph
    out = {}
    for o in scene.objects:
        if o.type != 'MESH':
            continue
        ev = bool(len(o.modifiers)) or (o.data.shape_keys is not None)
        src = o.evaluated_get(dg) if ev else o
        me = src.to_mesh() if ev else o.data
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        ed = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
        M = np.array(src.matrix_world)
        out[o.name.split(" [")[0]] = dict(w=co @ M[:3, :3].T + M[:3, 3], e=ed, evaluated=ev)
        if ev:
            src.to_mesh_clear()
    return out


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    U, S_, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R, cb - R @ ca


def roty(P, phi_deg, xp, zp):
    c, s = math.cos(math.radians(phi_deg)), math.sin(math.radians(phi_deg))
    Q = P.copy()
    x, z = P[:, 0] - xp, P[:, 2] - zp
    Q[:, 0] = xp + x * c + z * s
    Q[:, 2] = zp - x * s + z * c
    return Q


def pitch_world(P, th_deg):
    """body (x aft, z up) -> world after a nose-up pitch th: aft points go down"""
    c, s = math.cos(math.radians(th_deg)), math.sin(math.radians(th_deg))
    Q = P.copy()
    Q[:, 0] = P[:, 0] * c + P[:, 2] * s
    Q[:, 2] = P[:, 2] * c - P[:, 0] * s
    return Q


def classify(names):
    air = [k for k in names if not any(g in k for g in GEAR_TAGS) and not k.lower().startswith("stand") and "spar" not in k.lower()]
    allair = [k for k in names if not any(g in k for g in GEAR_TAGS) and not k.lower().startswith("stand")]
    tread = [k for k in names if "bogie" in k and "charcoal" in k]
    return air, allair, tread


def delta(air, tread_w, tread_b):
    xcut = float(tread_b[:, 0].max())
    g = float(tread_w[:, 2].min())
    best = (np.inf, None, None)
    for nm, W, Bd, E in air:
        m = Bd[:, 0] >= xcut
        if m.any():
            i = int(np.argmin(np.where(m, W[:, 2], np.inf)))
            if W[i, 2] < best[0]:
                best = (float(W[i, 2]), nm, Bd[i].tolist())
        xa, xb = Bd[E[:, 0], 0], Bd[E[:, 1], 0]
        cr = (xa - xcut) * (xb - xcut) < 0
        if cr.any():
            ea, eb = E[cr, 0], E[cr, 1]
            tt = ((xcut - xa[cr]) / (xb[cr] - xa[cr]))[:, None]
            Pw = W[ea] + tt * (W[eb] - W[ea])
            j = int(np.argmin(Pw[:, 2]))
            if Pw[j, 2] < best[0]:
                Pb = Bd[ea] + tt * (Bd[eb] - Bd[ea])
                best = (float(Pw[j, 2]), nm + " (clipped edge)", Pb[j].tolist())
    return dict(delta=best[0] - g, zmin_aft=best[0], zmin_tread=g, xcut=xcut, witness_obj=best[1], witness_body=best[2])


def allmin(air, tread_w):
    z = min(float(W[:, 2].min()) for _, W, _, _ in air)
    return z - float(tread_w[:, 2].min())


def hand_keys(names, gh):
    return sorted(k for k in names if k.startswith(gh + "-bogie-"))


def stand_state(T, S):
    R, t = kabsch(T["fore-white"]["w"], S["fore-white"]["w"])
    res = dict(resid_fore=float(np.abs(T["fore-white"]["w"] @ R.T + t - S["fore-white"]["w"]).max()),
               resid_aft=float(np.abs(T["aft-white"]["w"] @ R.T + t - S["aft-white"]["w"]).max()))
    assert T["fore-white"]["w"][:, 0].mean() < T["aft-white"]["w"][:, 0].mean(), "body x must increase aft"
    ax = R @ np.array([1.0, 0, 0]); ay = R @ np.array([0, 1.0, 0])
    res["pitch"] = math.degrees(math.asin(-ax[2]))
    res["roll"] = math.degrees(math.asin(ay[2]))
    body = lambda W: (W - t) @ R
    air, allair, tread = classify(S.keys())
    A = [(k, S[k]["w"], body(S[k]["w"]), S[k]["e"]) for k in air]
    AA = [(k, S[k]["w"], body(S[k]["w"]), S[k]["e"]) for k in allair]
    tw = np.concatenate([S[k]["w"] for k in tread]); tb = body(tw)
    res["n_tread_objects"] = len(tread)
    res["n_air_objects"] = len(air)
    res["tail"] = delta(A, tw, tb)
    res["tail"]["allair_min_minus_tread"] = allmin(AA, tw)
    res["tail"]["allair_aft_delta"] = delta(AA, tw, tb)["delta"]
    hands = {}
    for gh in HANDS:
        ks = hand_keys(S.keys(), gh)
        ka = [k for k in ks if "alloy" in k]
        PT = np.concatenate([T[k]["w"] for k in ka]); PS = np.concatenate([S[k]["w"] for k in ka])
        Rb, tb_ = kabsch(PT, PS)
        rb = float(np.abs(PT @ Rb.T + tb_ - PS).max())
        kc = [k for k in ks if "charcoal" in k]
        CT = np.concatenate([T[k]["w"] for k in kc]) @ Rb.T + tb_
        CS = np.concatenate([S[k]["w"] for k in kc])
        kd = mathutils.kdtree.KDTree(len(CS))
        for i, p in enumerate(CS):
            kd.insert(p, i)
        kd.balance()
        tyre_set = max(kd.find(p)[2] for p in CT[:: max(1, len(CT) // 4000)])
        a = Rb @ np.array([1.0, 0, 0])
        world = math.degrees(math.asin(a[2]))
        Rr = R.T @ Rb; tr = R.T @ (tb_ - t)
        phi = math.degrees(math.atan2(Rr[0, 2], Rr[0, 0]))
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        M2 = np.array([[1 - c, -s], [s, 1 - c]])
        xp, zp = np.linalg.solve(M2, np.array([tr[0], tr[2]]))
        hands[gh] = dict(objects=ka, kabsch_resid=rb, tyre_set_nn_max=tyre_set, world=world, body_hang=-phi, phi=phi,
                         xp=float(xp), zp=float(zp), world_check=-phi - res["pitch"])
    res["hands"] = hands
    return res, R, t


def synth(T, hangs, piv, th):
    air, allair, tread = classify(T.keys())
    A = [(k, pitch_world(T[k]["w"], th), T[k]["w"], T[k]["e"]) for k in air]
    tb = []
    for gh in HANDS:
        for k in hand_keys(T.keys(), gh):
            if "charcoal" in k:
                tb.append(roty(T[k]["w"], -hangs[gh], piv[gh]["xp"], piv[gh]["zp"]))
    tb = np.concatenate(tb)
    return delta(A, pitch_world(tb, th), tb)


def synth_npz(T, Z, key, th):
    air, allair, tread = classify(T.keys())
    A = [(k, pitch_world(T[k]["w"], th), T[k]["w"], T[k]["e"]) for k in air]
    tb = np.concatenate([Z["%s_%s_tyre_%s" % (gh, ab, key)] for gh in HANDS for ab in "AB"]).astype(float)
    return delta(A, pitch_world(tb, th), tb)


def stand_body(S, R, t):
    """the actual Stand scene in the body frame (W - t) @ R: the exterior airframe objects reduced to the vertices aft of X0 plus both
    ends of every edge reaching aft of X0 (exact for any cut aft of X0), and each hand's posed tread meshes"""
    air, allair, tread = classify(S.keys())
    A = []
    for k in air:
        B = (S[k]["w"] - t) @ R; E = S[k]["e"]
        ke = np.maximum(B[E[:, 0], 0], B[E[:, 1], 0]) >= X0 if len(E) else np.zeros(0, bool)
        keep = B[:, 0] >= X0
        keep[E[ke].ravel()] = True
        if keep.any():
            idx = np.full(len(B), -1); idx[keep] = np.arange(int(keep.sum()))
            A.append((k, B[keep], idx[E[ke]].reshape(-1, 2)))
    TB = {gh: np.concatenate([(S[k]["w"] - t) @ R for k in hand_keys(S.keys(), gh) if "charcoal" in k]) for gh in HANDS}
    return A, TB, air


def repose(A, TB, piv, th, dh):
    tb = np.concatenate([roty(TB[gh], -dh, piv[gh]["xp"], piv[gh]["zp"]) for gh in HANDS])
    d = delta([(k, pitch_world(B, th), B, E) for k, B, E in A], pitch_world(tb, th), tb)
    assert d["xcut"] >= X0 + 0.1, ("cut not aft of the pre-selection plane", d["xcut"], X0)
    return d


def repose_grid(A, TB, piv, pitches):
    out = []
    for lab, th in pitches:
        for dh in DHS:
            d = repose(A, TB, piv, th, dh)
            out.append(dict(label=lab, pitch=th, dh=dh, delta=d["delta"], xcut=d["xcut"], zmin_tread=d["zmin_tread"], zmin_aft=d["zmin_aft"],
                            witness=d["witness_obj"], witness_body=d["witness_body"]))
    return out


def main():
    t0 = time.time()
    blend = bpy.data.filepath
    T = read(bpy.data.scenes["Table"]); S = read(bpy.data.scenes["Stand"])
    res = dict(blend=blend, evaluated_objects=sorted(k for k in S if S[k]["evaluated"]))
    st, R, t = stand_state(T, S)
    res["stand"] = st
    piv = {gh: dict(xp=st["hands"][gh]["xp"], zp=st["hands"][gh]["zp"]) for gh in HANDS}
    tl = st["tail"]
    say("READ blend %s: Stand pitch %.6f roll %.4f deg (Kabsch fore %.1e aft %.1e); %d tread objects, %d external airframe objects"
        % (blend, st["pitch"], st["roll"], st["resid_fore"], st["resid_aft"], st["n_tread_objects"], st["n_air_objects"]))
    say("READ G-TAILSTRIKE posed delta %+.3f mm: lowest tread z %.4f, aft airframe z %.4f at body (%.3f, %.3f, %.3f) [%s], cut body X %.3f; "
        "all-airframe minimum %+.3f, all-airframe aft %+.3f (cross-checks)"
        % (tl["delta"], tl["zmin_tread"], tl["zmin_aft"], *tl["witness_body"], tl["witness_obj"], tl["xcut"], tl["allair_min_minus_tread"],
           tl["allair_aft_delta"]))
    for gh in HANDS:
        h = st["hands"][gh]
        say("READ G-BOGIE-DIR blend %s world %+.3f deg (front-low +), body hang %+.3f deg (world+pitch %+.3f), pivot x %.3f z %.3f, "
            "alloy Kabsch %.1e, tyre set nn max %.1e"
            % (gh, h["world"], h["body_hang"], h["world"] + st["pitch"], h["xp"], h["zp"], h["kabsch_resid"], h["tyre_set_nn_max"]))
    hang = {gh: st["hands"][gh]["body_hang"] for gh in HANDS}
    PITCHES = [("grid", p) for p in GRID] + [(lab, p) for lab, p in SWEEP if round(p, 3) not in GRID] + [("posed", st["pitch"])]
    A, TB, airS = stand_body(S, R, t)
    rp = repose_grid(A, TB, piv, PITCHES)
    lo = min(rp, key=lambda r: r["delta"])
    p0 = [r for r in rp if r["label"] == "posed" and r["dh"] == 0.0][0]
    cr = [min(r["xcut"] for r in rp), max(r["xcut"] for r in rp)]
    res["repose"] = dict(states=rp, n=len(rp), n_pitches=len(PITCHES), pitch_range=[min(p for _, p in PITCHES), max(p for _, p in PITCHES)],
                         n_air=len(airS), air=sorted(airS), air_aft_of_x0=[k for k, _, _ in A], x0=X0, min=lo, posed_dh0=p0, cut_range=cr)
    say("READ G-TAILSTRIKE repose (A2.3 final-blend reader): actual Stand scene, %d exterior airframe objects (%d reach aft of body X %.1f: %s), "
        "posed bogies as placed turned about the screw pivots; %d pitches %.3f..%.3f x dh %s = %d states; per-state rear outer-tread cut X %.5f..%.5f"
        % (len(airS), len(A), X0, ", ".join(k for k, _, _ in A), len(PITCHES), res["repose"]["pitch_range"][0], res["repose"]["pitch_range"][1],
           "/".join("%+.1f" % d for d in DHS), len(rp), cr[0], cr[1]))
    say("READ G-TAILSTRIKE repose min %+.5f at pitch %.3f (%s) dh %+.1f: %s at body (%.5f, %.5f, %.5f), cut X %.5f, tread z %.5f, aft z %.5f"
        % (lo["delta"], lo["pitch"], lo["label"], lo["dh"], lo["witness"], *lo["witness_body"], lo["xcut"], lo["zmin_tread"], lo["zmin_aft"]))
    say("READ G-TAILSTRIKE repose at the posed pitch %.4f dh 0: %+.5f vs posed %+.5f (diff %+.2e)" % (st["pitch"], p0["delta"], tl["delta"], p0["delta"] - tl["delta"]))
    for dh in DHS:
        rr = [r for r in rp if r["dh"] == dh]
        m = min(rr, key=lambda r: r["delta"])
        say("REPOSE dh %+.1f: %d states, min %+.5f at pitch %.3f [%s] cut X %.5f; %s"
            % (dh, len(rr), m["delta"], m["pitch"], m["witness"], m["xcut"],
               ", ".join("%s %.3f %+.5f" % (r["label"], r["pitch"], r["delta"]) for r in rr if r["label"] != "grid" or r["pitch"] in (9.7, 10.25))))
    c1125 = []
    for dh in DHS:
        d = repose(A, TB, piv, 11.25, dh)
        c1125.append(dict(dh=dh, delta=d["delta"], xcut=d["xcut"], witness=d["witness_obj"], witness_body=d["witness_body"]))
    res["repose"]["ctl_1125"] = c1125
    say("READ G-TAILSTRIKE repose control at pitch 11.25: %s" % ", ".join("dh %+.1f %+.5f [%s] cut X %.5f" % (c["dh"], c["delta"], c["witness"], c["xcut"]) for c in c1125))
    xs = synth(T, hang, piv, st["pitch"])
    res["synth_posed"] = xs
    say("CHECK synthetic path at the posed pitch %.4f: %+.4f vs posed %+.4f (diff %.4f)" % (st["pitch"], xs["delta"], tl["delta"], xs["delta"] - tl["delta"]))
    sw = []
    Z = np.load(NPZ) if NPZ else None
    for lab, th in SWEEP + [("posed", st["pitch"])]:
        for dh in (-0.5, 0.0, 0.5):
            d = synth(T, {gh: hang[gh] + dh for gh in HANDS}, piv, th)
            sw.append(dict(src="blend hangs", label=lab, pitch=th, dh=dh, delta=d["delta"], witness=d["witness_obj"], xcut=d["xcut"]))
        if Z is not None:
            for key, dh in (("hang_m05", -0.5), ("hang", 0.0), ("hang_p05", 0.5)):
                d = synth_npz(T, Z, key, th)
                sw.append(dict(src="handoff npz " + key, label=lab, pitch=th, dh=dh, delta=d["delta"], witness=d["witness_obj"], xcut=d["xcut"]))
    res["sweep"] = sw
    for r in sw:
        say("SWEEP %-22s pitch %.3f (%s) dh %+.1f: delta %+.3f [%s] cut X %.3f" % (r["src"], r["pitch"], r["label"], r["dh"], r["delta"], r["witness"], r["xcut"]))
    c = synth(T, hang, piv, 11.25)
    res["ctl_1125"] = c
    say("READ G-TAILSTRIKE control: the measured hangs at pitch 11.25: delta %+.3f [%s] cut X %.3f" % (c["delta"], c["witness_obj"], c["xcut"]))
    lvl = {}
    for gh in HANDS:
        ks = [k for k in hand_keys(S.keys(), gh) if "alloy" in k]
        PT = np.concatenate([T[k]["w"] for k in ks])
        PB = roty(PT, -st["pitch"], piv[gh]["xp"], piv[gh]["zp"])
        PS = PB @ R.T + t
        Rb, _ = kabsch(PT, PS)
        lvl[gh] = math.degrees(math.asin((Rb @ np.array([1.0, 0, 0]))[2]))
    res["level_world"] = lvl
    say("READ G-BOGIE-DIR level control (hang = pitch %.3f): world %s" % (st["pitch"], ", ".join("%s %+.3f" % (k, v) for k, v in lvl.items())))
    sc = bpy.data.scenes["Stand"]
    moved = 0
    for o in sc.objects:
        if o.parent is None:
            o.location.z += 10.0; moved += 1
    S2 = read(sc)
    st2, R2, t2 = stand_state(T, S2)
    d2 = st2["tail"]["delta"] - tl["delta"]
    A2, TB2, _ = stand_body(S2, R2, t2)
    piv2 = {gh: dict(xp=st2["hands"][gh]["xp"], zp=st2["hands"][gh]["zp"]) for gh in HANDS}
    rp2 = repose_grid(A2, TB2, piv2, PITCHES)
    rch = max(abs(a["delta"] - b["delta"]) for a, b in zip(rp, rp2))
    res["ctl_c"] = dict(moved=moved, delta=st2["tail"]["delta"], change=d2,
                        world_change={gh: st2["hands"][gh]["world"] - st["hands"][gh]["world"] for gh in HANDS},
                        hang_change={gh: st2["hands"][gh]["body_hang"] - st["hands"][gh]["body_hang"] for gh in HANDS},
                        pitch_change=st2["pitch"] - st["pitch"],
                        repose_max_change=rch, repose_min=min(r["delta"] for r in rp2),
                        repose_min_change=min(r["delta"] for r in rp2) - lo["delta"])
    say("READ +10.000 mm Z on %d Stand objects: delta %+.4f (change %+.6f), pitch change %+.2e, bogie world change max %.2e deg; "
        "repose %d states max change %.2e, min %+.5f (change %+.2e)"
        % (moved, st2["tail"]["delta"], d2, res["ctl_c"]["pitch_change"], max(abs(v) for v in res["ctl_c"]["world_change"].values()),
           len(rp2), rch, res["ctl_c"]["repose_min"], res["ctl_c"]["repose_min_change"]))
    res["lines"] = LINES
    res["seconds"] = time.time() - t0
    json.dump(res, open(OUT, "w"), indent=1)
    print("WROTE", OUT)


main()
