"""amend1 M4: score the old owner camera (critic owner_n14_cam.json) and the A6 refit (owner_n14_cam_a6.json) on the SAME 12 airframe
points (the 10 A6 fit points + 2 held-out; picks declared in refit_a6.py before the fit). Lower RMS = board primary, other secondary.
Never fit to the gear. Writes cam_m4.json next to the A6 camera. usage: n14_cam_m4.py OLD_CAM A6_CAM OUT_JSON"""
import json, sys, hashlib, numpy as np
old_f, a6_f, out_f = sys.argv[1:4]
A6 = json.load(open(a6_f)); OLD = json.load(open(old_f))
L = json.load(open("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/critic/n12_audit.json"))["scenes"]["Stand"]["landmarks_world"]
PICK = A6["picks"]; KEYS = list(A6["points"]) + list(A6["held_out"])
assert len(KEYS) == 12 and all(k in L for k in KEYS) and not any("hub" in k for k in KEYS)


def proj(cam, P):
    M = np.array(cam["cam_world_matrix"]); Rw, C = M[:3, :3], M[:3, 3]; f = cam["f_px"]
    pc = (np.asarray(P) - C) @ Rw
    return np.c_[cam["cx"] + f * pc[:, 0] / -pc[:, 2], cam["cy"] - f * pc[:, 1] / -pc[:, 2]]


res = {}
for lab, cam, fn in (("old", OLD, old_f), ("a6", A6, a6_f)):
    e = np.linalg.norm(proj(cam, [L[k] for k in KEYS]) - np.array([PICK[k] for k in KEYS]), axis=1)
    res[lab] = dict(file=fn, sha256=hashlib.sha256(open(fn, "rb").read()).hexdigest(), rms_px=float(np.sqrt((e ** 2).mean())),
                    max_px=float(e.max()), per_point=dict(zip(KEYS, e.round(2).tolist())))
    print("M4 camera %-3s on the same 12 airframe points: RMS %.2f px (max %.2f) sha %s" % (lab, res[lab]["rms_px"], e.max(),
                                                                                      res[lab]["sha256"][:8]))
prim = min(res, key=lambda k: res[k]["rms_px"]); sec = "old" if prim == "a6" else "a6"
print("M4 board primary camera: %s (RMS %.2f px); secondary: %s (RMS %.2f px)" % (prim, res[prim]["rms_px"], sec, res[sec]["rms_px"]))
json.dump(dict(points=KEYS, picks={k: PICK[k] for k in KEYS}, cams=res, primary=prim, secondary=sec), open(out_f, "w"), indent=1)
