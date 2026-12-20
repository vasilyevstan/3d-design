"""C28 FINAL item 4: release check for the opt-in EXPERIMENTAL gear proof (P4 run29). No geometry or slice change.
usage: python release28.py RUN [BASELINE_ALL_PLATES, default Boeing747/Boeing747.gcode.3mf]   (also called by stage28.py; exits 1 on failure)

The authorisation is bound to the RAW PLATE G-CODE hash (Metadata/plate_1.gcode inside the P4 .gcode.3mf, = plate_4.gcode in the
kit all-plates file), SHA-256 0bf04937803a3b10...d3dc. It is NOT the .gcode.3mf container hash (43fa0d89...c361, run29).
Checks: kit P4 = proof P4 = authorised hash; P1-P3 plate G-code = C27; the G-R4 residual list and H4-U = E1-E3 exactly; E4 body bar.
The gates themselves stay FAILED in gates28.log; this check only proves the released plate is the one the lead authorised.
Controls that must FAIL: an 8th L_Wing run; a run outside x 90.20-90.60; any nose S/M run; a 0.0026 mm2 speck."""
import copy, hashlib, json, re, sys, zipfile
from pathlib import Path

AUTH = "0bf04937803a3b108ebf4b4b1979780db945d7da1b263f688b90795f6facd3dc"   # raw plate G-code SHA-256 (lead FINAL)
E1_MAX = {"Gear_L_Wing": 7, "Gear_R_Wing": 5}
E1_OH, E1_L, E1_X, E1_Z = .46, .70, (90.20, 90.60), (1.32, 1.48, 1.64)
NICK_Z, NICK_OH, NICK_L = 3.24, .075, .050
# Ruling ambiguity, disclosed: E1's counts (L 7 / R 5) include one Z1.32 inner-wall nick per wing at x 89.753 (.075/.065) that E1's
# location text does not name. Authorised ONLY as these exact measured run29 lines; any other run outside x 90.20-90.60 fails.
E1_NAMED = {("Gear_L_Wing", 26194, 1.32, 89.753, .075, .065), ("Gear_R_Wing", 25713, 1.32, 89.753, .075, .065)}
E2 = {"Gear_R_Body": [(26546, .285, .28)]}
E3_SPOT, E3_MAX, H4U_CAP = ("Nose#1", 1.0), .0025, .0015
E4_AB4F, E4_GBY = 1.382, 2.150
ROW = re.compile(r"\[(S|M|C)\] line(\d+) Z([\d.]+) x([\d.-]+) z([\d.-]+) oh([\d.]+) L([\d.]+) ([^;]*)")
gsha = lambda b: hashlib.sha256(b).hexdigest()


def plate(p, n):
    return gsha(zipfile.ZipFile(p).read(f"Metadata/plate_{n}.gcode"))


def residuals(log):
    res = {}
    for l in Path(log).read_text(errors="replace").splitlines():
        if l.startswith("G-R4c [proof] Gear_"):
            u = l.split()[2].rstrip(":")
            res[u] = [dict(cls=c, line=int(ln), Z=float(Z), x=float(x), z=float(z), oh=float(oh), L=float(L))
                      for c, ln, Z, x, z, oh, L, why in ROW.findall(l) if "G-R4c" not in why]   # G-R4c / -lip: counted apart
    return res


def check(res, h4u, geo):
    bad = []
    for u in ("Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"):
        sm = [r for r in res.get(u, []) if r["cls"] in "SM"]
        cc = [r for r in res.get(u, []) if r["cls"] == "C"]
        if u in E1_MAX:
            if len(sm) > E1_MAX[u]:
                bad.append(f"{u} S/M {len(sm)} > {E1_MAX[u]}")
            for r in sm:
                win = abs(r["Z"] - NICK_Z) > .01 and any(abs(r["Z"] - z) < .01 for z in E1_Z) and r["oh"] <= E1_OH \
                    and r["L"] <= E1_L and E1_X[0] <= r["x"] <= E1_X[1]
                nick = abs(r["Z"] - NICK_Z) < .01 and r["oh"] <= NICK_OH and r["L"] <= NICK_L
                named = (u, r["line"], r["Z"], r["x"], r["oh"], r["L"]) in E1_NAMED
                if not (win or nick or named):
                    bad.append(f"{u} S/M line{r['line']} Z{r['Z']} x{r['x']} oh{r['oh']} L{r['L']} outside E1")
        elif sm:
            bad.append(f"{u} S/M {len(sm)} (E1: 0)")
        got = sorted((r["line"], r["oh"], r["L"]) for r in cc)
        if got != sorted(E2.get(u, [])):
            bad.append(f"{u} C residual {got} != E2 {E2.get(u, [])}")
    over = {k: v for k, v in h4u.items() if v[0] > H4U_CAP + 1e-9}
    if list(over) != [E3_SPOT[0]] or abs(over[E3_SPOT[0]][1] - E3_SPOT[1]) > .01 or over[E3_SPOT[0]][0] > E3_MAX + 1e-9:
        if over:
            bad.append(f"H4-U over 0.0015 {over} != E3 one spot {E3_SPOT} <= {E3_MAX}")
    for u in ("Gear_L_Body", "Gear_R_Body"):
        if abs(geo["ab4f"][u] - E4_AB4F) > .001 or abs(geo["gby"][u] - E4_GBY) > .001:
            bad.append(f"{u} AB4f {geo['ab4f'][u]} / G-BY {geo['gby'][u]} != E4 {E4_AB4F}/{E4_GBY}")
    return bad


def main(run, c27, kit=None, proof=None):
    run = Path(run)
    kit = Path(kit or run / "Boeing747-C28-all-plates.gcode.3mf")
    proof = Path(proof or run / "proof" / "Boeing747-C28-P4-gear.gcode.3mf")
    out, ok = [], True
    pk, pp = plate(kit, 4), plate(proof, 1)
    id_ok = pk == pp == AUTH
    out.append(f"REL-1 P4 raw plate G-code (authorised hash = plate G-code, not the .gcode.3mf): kit plate_4 {pk[:12]} proof "
               f"plate_1 {pp[:12]} authorised {AUTH[:8]}…{AUTH[-4:]} -> {'pass' if id_ok else 'FAIL'}; "
               f"proof .gcode.3mf container {gsha(proof.read_bytes())[:12]} (not the authorised hash)")
    p13 = [(plate(kit, n), plate(c27, n)) for n in (1, 2, 3)]
    p_ok = all(a == b for a, b in p13)
    out.append("REL-2 P1-P3 = C27: " + ", ".join(f"P{n + 1} {a[:12]}{'==' if a == b else '!='}{b[:12]}" for n, (a, b) in enumerate(p13))
               + f" -> {'pass' if p_ok else 'FAIL'}")
    res = residuals(run / "gear28_proof.log")
    rep = json.loads((run / "gear27_proof.json").read_text())["report"]
    h4u = {k: tuple(v) for k, v in rep["H4U"].items()}
    g = json.loads((run / "geometry.json").read_text())
    geo = dict(ab4f=g["gear"]["_c28"]["ab4f"], gby=g["d3"]["gby"])
    bad = check(res, h4u, geo)
    n = {u[5:]: sum(r["cls"] in "SM" for r in v) for u, v in res.items()}
    out.append(f"REL-3 residuals = E1-E4: S/M {n}, C {{R_Body: {[(r['line'], r['oh'], r['L']) for r in res.get('Gear_R_Body', []) if r['cls'] == 'C']}}}, "
               f"H4-U max {max(v[0] for v in h4u.values()):.5f} at {max(h4u, key=lambda k: h4u[k][0])}, body AB4f "
               f"{geo['ab4f']['Gear_L_Body']}/{geo['ab4f']['Gear_R_Body']} G-BY {geo['gby']['Gear_L_Body']} -> "
               + ("pass" if not bad else "FAIL: " + "; ".join(bad)))
    # controls (each must FAIL the release check)
    ctl = {}
    r8 = copy.deepcopy(res); w = next(r for r in r8["Gear_L_Wing"] if r["cls"] in "SM" and r["Z"] < 2)
    r8["Gear_L_Wing"].append(dict(w, line=w["line"] + 1)); ctl["8th L_Wing run"] = check(r8, h4u, geo)
    rx = copy.deepcopy(res); w = next(r for r in rx["Gear_R_Wing"] if r["cls"] in "SM" and 90.2 <= r["x"] <= 90.6)
    w["x"] = 90.65; ctl["R_Wing run at x 90.65"] = check(rx, h4u, geo)
    rn = copy.deepcopy(res); rn.setdefault("Gear_Nose", []).append(dict(cls="S", line=1, Z=1.16, x=21.9, z=2.8, oh=.21, L=.18))
    ctl["nose S run .21/.18"] = check(rn, h4u, geo)
    rq = copy.deepcopy(res); w = next(r for r in rq["Gear_L_Wing"] if r["line"] == 26194); w["oh"] = .076
    ctl["named x89.753 nick grown to .076"] = check(rq, h4u, geo)
    hs = dict(h4u); hs["Nose#1"] = (.0026, hs["Nose#1"][1]); ctl["nose speck 0.0026"] = check(res, hs, geo)
    hs2 = dict(h4u); hs2["L_Wing#0"] = (.0020, 1.0); ctl["second speck L_Wing#0 0.0020"] = check(res, hs2, geo)
    ctl["P4 container hash as plate hash"] = [] if gsha(proof.read_bytes()) == AUTH else ["container != authorised plate hash"]
    c_ok = all(ctl.values())
    out.append("REL controls: " + "; ".join(f"{k} -> {'fails' if v else 'PASS (control broken)'}" for k, v in ctl.items()))
    if c_ok:
        out.append("NEGATIVE CONTROL OK: release check fails on an 8th L_Wing run, a run outside x 90.20-90.60, a nose S/M run, "
                   "a 0.0026 speck, a second speck and the container hash")
    ok = id_ok and p_ok and not bad and c_ok
    out.append(f"RELEASE28 {'PASS' if ok else 'FAIL'} (authorised raw plate G-code {AUTH[:8]}…{AUTH[-4:]}; any re-slice voids it)")
    return ok, out


if __name__ == "__main__":
    c27 = sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "Boeing747.gcode.3mf"
    ok, out = main(sys.argv[1], c27)
    print("\n".join(out))
    sys.exit(0 if ok else 1)
