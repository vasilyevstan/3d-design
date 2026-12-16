"""Fail-closed check of a review.sh packet (called by review.sh; can be re-run on an existing packet).

  python3 packet_check.py <packet-dir> <blend> [sha256 of the blend when the review started]

FAIL when:
- zebra, glance, no-glass, lamp (the lamp re-read), nose (G-face / G-crown) or topology did not exit 0, or viewscmp
  exited other than 0 when it is recorded in rc.txt;
- the face targets are provisional or list pending keys;
- views exited other than 0, or 1 with a failing row not listed under "views" in ref/inherited_fails.json (or with no
  failing row listed in its report); viewscmp.json is missing or not PASS, its candidate rows differ from this packet's
  views/report.json, or a listed views row is missing or larger (p95 or max) than in its base packet;
- face (G-edge / G-lamp) exited other than 0 or 1; its failing list differs from its measured checks that fail; rc 0
  with failing rows or rc 1 without; its report names another blend; a failing row is not a lead deferral
  ("deferrals" / "face" in ref/inherited_fails.json); a deferred row is missing, repeated, not finite or above its max;
- an expected image or report is missing, empty or does not decode (four photo pairs, owner and palette renders for every
  ref/cameras/owner-*.json, two no-glass pairs, the G-edge image, zebra and glossy renders for every zebra camera);
- the blend changed during the run, or the topology export was not made from this blend;
- guard.json has a duplicated key, or its `wiper_scope` is not "pre", "excluded" or "active" (c4 Item 0, lead-fixes C2;
  c6 Item 0); under "pre" an object named like a headlamp wiper exists; under "excluded" an object named like a headlamp
  wiper or a badge exists; under "active" the wiper objects are not exactly `R/L headlamp wiper` +
  `R/L headlamp wiper arm`, guard.json's regress list for a side names other objects (ruling-i4c §3), or the G-wiper
  stage did not exit 0, its receipt names another blend, ran without its controls, or has fewer than 14 controls or one
  that did not fail;
- the face report's targets payload differs from ref/face_targets.json (canonical JSON sha256);
- with ref/guard.json frozen (c3 final ruling Item 5): the face report was not run with this guard (sha256), dropped
  rows, or lacks the guard rows (each protected ID exactly once, the missing-rows sentinel exactly once at 0 and PASS, no
  other guard row); viewscmp's base report is not the
  guard's base views report (sha256); the lamp optics binding fails (c3 Item 1, lamp.py::optics_check).
Writes packet.json (blend sha256, git HEAD, exit codes, fails) into the packet.

  python3 packet_check.py <packet-dir> <blend> --controls
checks the packet (it must PASS), then runs the c4 Item 0 negative controls on mutated copies (each must FAIL on its own
row) and the executed lens L photo-u no-worse-than rule at -0.00780 (must FAIL); exit 0 only if all hold.
"""
import glob, hashlib, json, math, os, re, subprocess, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from viewscmp import rows as view_rows  # noqa: E402

ANT = HERE.parent.parent
SENTINEL = "guard: base rows missing or repeated in this report"
WIPERS = sorted(f"{s_} headlamp wiper{a_}" for s_ in "LR" for a_ in ("", " arm"))


def nodup(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError(f"duplicated keys {dup[:3]}")
    return dict(pairs)


if "--controls" in sys.argv:
    import packet_controls
    sys.exit(packet_controls.run([a for a in sys.argv[1:] if a != "--controls"]))
out, blend = sys.argv[1], str(Path(sys.argv[2]).resolve())
sha = hashlib.sha256(open(blend, "rb").read()).hexdigest()
sha0 = sys.argv[3] if len(sys.argv) > 3 else sha
ref, ant = str(ANT / "agents/ref"), str(ANT)
views = "photo-front photo-side photo-rear-left photo-rear-right".split()
rc = dict(l.split() for l in open(f"{out}/rc.txt") if l.strip())
fails = []


def load(rel):
    p = f"{out}/{rel}"
    return json.load(open(p)) if os.path.exists(p) else None


for k in ("zebra", "glance", "noglass", "lamp", "nose", "topology"):
    if rc.get(k) != "0":
        fails.append(f"{k} exited {rc.get(k)}")
if "viewscmp" in rc and rc["viewscmp"] != "0":
    fails.append(f"viewscmp exited {rc['viewscmp']}")
inh = json.load(open(f"{ref}/inherited_fails.json"))
inherited = inh["views"]
deferred = {d["row"]: d for d in inh.get("deferrals", {}).get("face", [])}

# views: inherited rows only, and none of them worse than in the previous candidate's packet
vr = load("views/report.json")
if rc.get("views") == "1" and vr is not None:
    failing = vr.get("failing") or []
    new = sorted(set(failing) - set(inherited))
    if new or not failing:
        fails.append(f"views: failing rows not in inherited_fails.json: {new or 'none listed'}")
elif rc.get("views") != "0":
    fails.append(f"views exited {rc.get('views')}")
vc = load("viewscmp.json")
if vc is None:
    fails.append("viewscmp.json missing (run review.sh with the previous candidate's packet)")
elif vr is not None:
    if vc.get("result") != "PASS":
        fails.append(f"viewscmp result {vc.get('result')}")
    vrows = {r["row"]: r for r in vc.get("rows", [])}
    mine = {k: [round(v[0], 4), round(v[1], 4), v[2]] for k, v in view_rows(vr).items()}
    if set(mine) != set(vrows) or any(vrows[k].get("cand") != v for k, v in mine.items()):
        fails.append("viewscmp.json candidate rows differ from this packet's views/report.json")
    for k in inherited:
        r = vrows.get(k)
        b, c = (r or {}).get("base"), (r or {}).get("cand")
        if not b or not c or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in b[:2] + c[:2]):
            fails.append(f"viewscmp: inherited row {k} missing or not finite")
        elif c[0] > b[0] or c[1] > b[1]:
            fails.append(f"viewscmp: inherited row {k} larger than in the base ({b[:2]} -> {c[:2]})")

# face: measured, consistent, this blend, only lead deferrals and none of them worse
fr = load("face/report.json")
if rc.get("face") not in ("0", "1"):
    fails.append(f"face exited {rc.get('face')}")
elif fr is not None:
    failing = fr.get("failing") or []
    checks = fr.get("checks") or []
    bad = sorted(r["check"] for r in checks if r.get("pass") is False)
    if sorted(f.split(": ", 1)[-1] for f in failing) != bad or any(not f.startswith(("G-edge: ", "G-lamp: ")) for f in failing):
        fails.append("face: failing list differs from the measured checks that fail")
    if (rc["face"] == "0") != (not failing) or fr.get("result") != ("PASS" if not failing else "FAIL"):
        fails.append(f"face: rc {rc['face']} / result {fr.get('result')} disagree with {len(failing)} failing rows")
    if (fr.get("provenance") or {}).get("blend_sha256") != sha:
        fails.append("face report not made from this blend")
    undeferred = sorted(set(failing) - set(deferred))
    if undeferred:
        fails.append(f"face: failing rows not deferred: {undeferred}")
    for row, d in deferred.items():
        hit = [r for r in checks if r.get("check") == row.split(": ", 1)[-1]]
        v = hit[0].get("value") if len(hit) == 1 else None
        if len(hit) != 1:
            fails.append(f"face: deferred row {row} found {len(hit)} times")
        elif not isinstance(v, (int, float)) or not math.isfinite(v):
            fails.append(f"face: deferred row {row} value {v} not finite")
        elif abs(v) > d["max"]:
            fails.append(f"face: deferred row {row} {v:.4f} above its max {d['max']}")
ft = json.load(open(f"{ref}/face_targets.json")) if os.path.exists(f"{ref}/face_targets.json") else {"provisional": True}
canon = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
bind = {"targets_sha256": canon(ft)}
if fr is not None and canon(fr.get("targets")) != bind["targets_sha256"]:
    fails.append("face: report targets differ from ref/face_targets.json")
if os.path.exists(f"{ref}/guard.json"):
    gj = json.load(open(f"{ref}/guard.json"))
    try:
        json.load(open(f"{ref}/guard.json"), object_pairs_hook=nodup)
    except ValueError as e:
        fails.append(f"guard.json: {e}")
    bind.update(guard_sha256=hashlib.sha256(open(f"{ref}/guard.json", "rb").read()).hexdigest(), guard_base=gj["base"])
    fg = (fr or {}).get("guard") or {}
    if fg.get("sha256") != bind["guard_sha256"]:
        fails.append(f"face: not run with ref/guard.json (guard {str(fg.get('sha256'))[:12]})")
    if (fr or {}).get("dropped_rows"):
        fails.append(f"face: rows dropped {fr['dropped_rows']}")
    grows = [str(r.get("check", "")) for r in (fr or {}).get("checks") or [] if str(r.get("check", "")).startswith("guard")]
    if len(grows) != len(gj["face"]["protected"]) + 1:
        fails.append(f"face: {len(grows)} guard rows, {len(gj['face']['protected']) + 1} expected")
    sent = [r for r in (fr or {}).get("checks") or [] if r.get("check") == SENTINEL]
    if len(sent) != 1 or sent[0].get("value") != 0 or sent[0].get("pass") is not True:
        fails.append(f"face: guard sentinel row found {len(sent)} times" + (f", value {sent[0].get('value')}, pass "
                                                                            f"{sent[0].get('pass')}" if sent else ""))
    once = {i: sum(c.startswith(f"guard {i}: ") for c in grows) for i in gj["face"]["protected"]}
    if any(n != 1 for n in once.values()):
        fails.append(f"face: guard IDs not exactly once: {[(i, n) for i, n in once.items() if n != 1][:3]}")
    if (vc or {}).get("base_sha256") != gj["base_views_report_sha256"]:
        fails.append(f"viewscmp base is not the guard base {gj['base']} views report")
    import lamp as LR  # c3 Item 1: the frozen lamp optics (payload, receipt, inputs, re-trace, refit, support rule)
    fails += LR.optics_check(ft)
    if isinstance(ft.get("lamp_optics"), dict) and isinstance(ft.get("lamp_optics_receipt"), dict):
        bind.update(lamp_optics_sha256=LR.F.canon(ft["lamp_optics"]), lamp_optics_receipt_sha256=ft["lamp_optics_receipt"]["sha256"])
if fr is not None and fr["targets"].get("provisional"):
    fails.append("face targets are provisional")
if ft.get("provisional") or ft.get("pending"):
    fails.append(f"ref/face_targets.json is not final (provisional {ft.get('provisional')}, pending {ft.get('pending')})")

# expected reports and images: present, non-empty, decodable
owners = sorted(os.path.basename(p)[:-5] for p in glob.glob(f"{ref}/cameras/owner-*.json"))
zr = load("zebra/report.json") or {}
zcams = zr.get("cameras") or []
if not set(views) <= set(zcams):
    fails.append(f"zebra cameras {zcams} lack photo views {sorted(set(views) - set(zcams))}")
images = (["face/face_photo-front.png"] + [f"glance/pair_{v}.jpg" for v in views]
          + [f"glance/{k}_{o}.png" for o in owners for k in ("owner", "palette")]
          + [f"noglass/pair_photo-{v}.jpg" for v in ("front", "side")]
          + [f"zebra/stamped/{k}_{c}.png" for c in sorted(set(views) | set(zcams)) for k in ("zebra", "glossy")])
need = ["views/report.json", "viewscmp.json", "zebra/report.json", "glance/report.json", "noglass/report.json",
        "lamp/lamp_read.json", "lamp/report.json", "face/report.json", "nose/report.json", "topology/topology.json",
        "topology/manifest.json"] + images
missing = [n for n in need if not os.path.exists(f"{out}/{n}")]
if missing:
    fails.append(f"missing {len(missing)} expected outputs, e.g. {missing[:4]}")
broken = []
for n in images:
    p = f"{out}/{n}"
    if os.path.exists(p):
        try:
            if os.path.getsize(p) == 0:
                raise ValueError("empty")
            with Image.open(p) as im:
                im.verify()
        except Exception:
            broken.append(n)
if broken:
    fails.append(f"{len(broken)} images empty or not decodable, e.g. {broken[:4]}")
if sha != sha0:
    fails.append("the blend changed during the review")
if os.path.exists(f"{out}/topology/manifest.json") and json.load(open(f"{out}/topology/manifest.json"))["blend_sha256"] != sha:
    fails.append("topology export not made from this blend")
# c4 Item 0 (lead-fixes C2): an explicit wiper scope. ruling-i4c §3: a headlamp wiper is two objects, the blade
# (`<s> headlamp wiper`, in the face groups) and the arm with its pivot (`<s> headlamp wiper arm`, outside them); the
# guard's regress list names both; the G-wiper receipt is bound to this blend and ran its controls.
if os.path.exists(f"{out}/topology/manifest.json") and os.path.exists(f"{ref}/guard.json"):
    objs = set(json.load(open(f"{out}/topology/manifest.json"))["objects"])
    gj = json.load(open(f"{ref}/guard.json"))
    ws = bind["wiper_scope"] = gj.get("wiper_scope")
    wl = sorted(n for n in objs if re.search(r"(?i)headlamp.*wiper|wiper.*headlamp", n))   # not the windscreen wipers
    if ws == "pre":
        if wl:
            fails.append(f"wiper_scope pre: wiper objects present {wl[:4]}")
    elif ws == "excluded":   # c6 Item 0: the owner's trim sheet excludes headlamp wipers and badges
        bl = sorted(n for n in objs if re.search(r"(?i)badge", n))
        if wl:
            fails.append(f"wiper_scope excluded: headlamp wiper objects present {wl[:4]}")
        if bl:
            fails.append(f"wiper_scope excluded: badge objects present {bl[:4]}")
    elif ws == "active":
        if wl != WIPERS:
            fails.append(f"wiper_scope active: wiper objects {wl}, need exactly {WIPERS}")
        for s_ in "RL":
            pair = [f"{s_} headlamp wiper", f"{s_} headlamp wiper arm"]
            if gj["regress"]["objects"].get(f"wiper {s_}") != pair:
                fails.append(f"guard.json regress wiper {s_} lists {gj['regress']['objects'].get(f'wiper {s_}')}, need {pair}")
        wj = load("wiper/wiper.json") or {}
        pv, ctl = wj.get("provenance") or {}, wj.get("controls") or {}
        if rc.get("wiper") != "0":
            fails.append(f"wiper exited {rc.get('wiper')}")
        if pv.get("blend_sha256") != sha:
            fails.append(f"wiper receipt not made from this blend ({str(pv.get('blend_sha256'))[:12]})")
        if pv.get("controls") is not True or pv.get("result") != "PASS":
            fails.append(f"wiper receipt controls {pv.get('controls')}, result {pv.get('result')}")
        if len(ctl) < 14 or not all(c.get("failed") is True for c in ctl.values()):
            fails.append(f"wiper receipt: {len(ctl)} controls, {sum(c.get('failed') is True for c in ctl.values())} failed (need >= 14, all)")
        bind["wiper_receipt_sha256"] = (hashlib.sha256(open(f"{out}/wiper/wiper.json", "rb").read()).hexdigest()
                                        if os.path.exists(f"{out}/wiper/wiper.json") else None)
    else:
        fails.append(f"guard.json wiper_scope {ws!r}, need 'pre', 'excluded' or 'active'")
head = subprocess.run(["git", "-C", ant, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(["git", "-C", ant, "status", "--porcelain", "--", "."], capture_output=True, text=True).stdout.splitlines()
json.dump({"blend": blend, "blend_sha256": sha, "git_head": head, "dirty_paths": len(dirty), "rc": rc,
           "inherited_views_fails": inherited, "face_deferrals": list(deferred), "viewscmp": (vc or {}).get("result"),
           "images_checked": len(images), "owner_views": owners, "bindings": bind, "fails": fails},
          open(f"{out}/packet.json", "w"), indent=1)
for f in fails:
    print("PACKET FAIL", f)
print("PACKET", "PASS" if not fails else "FAIL", f"(blend sha256 {sha[:12]}, views rc {rc.get('views')}, face rc "
      f"{rc.get('face')}, {len(inherited)} inherited rows, {len(deferred)} deferrals, {len(images)} images)")
sys.exit(1 if fails else 0)
