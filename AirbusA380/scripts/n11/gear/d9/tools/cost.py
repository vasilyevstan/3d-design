"""per-plate slice cost and G-code sha of a round against the r9e reference: python tools/cost.py PROD [REF]"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfg  # noqa: E402

KIT = {1: "G1W = kit P5", 2: "G1A = kit P6", 3: "C1 (controls)"}


def plates(prod):
    r = json.loads((Path(prod) / "result.json").read_text())
    z = zipfile.ZipFile(Path(prod) / "sliced.3mf")
    out = {}
    for p in r["sliced_plates"]:
        i = p["id"]
        g = sum(f["total_used_g"] for f in p["filaments"])
        raw = z.read("Metadata/plate_%d.gcode" % i)
        sha = hashlib.sha256(raw).hexdigest()
        hdr = raw[:20000].decode(errors="replace")
        tt = re.search(r"total estimated time: ((?:\d+d )?(?:\d+h )?(?:\d+m )?\d+s)", hdr).group(1)
        sec = sum(int(v) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for v, u in re.findall(r"(\d+)([dhms])", tt))
        wg = sum(float(x) for x in re.search(r"total filament weight \[g\] : ([\d.,]+)", hdr).group(1).split(","))
        out[i] = dict(s=sec, g=wg, changes=p.get("filament_change_times"), sha=sha, tools=[f["id"] for f in p["filaments"]], g_result=g)
    return out


def main():
    prod = sys.argv[1]
    ref = sys.argv[2] if len(sys.argv) > 2 else cfg.get("ref.prod")
    a, b = plates(prod), plates(ref)
    rows = []
    for i in sorted(set(a) | set(b)):
        x, y = a.get(i), b.get(i)
        if x and y:
            rows.append("plate %d (%s): %.3f h / %.2f g / %s changes (r9e %.3f h / %.2f g / %s changes; delta %+.3f h / %+.2f g / %+d) "
                        "sha %s (r9e %s)%s" % (i, KIT.get(i, "?"), x["s"] / 3600, x["g"], x["changes"], y["s"] / 3600, y["g"], y["changes"],
                                               (x["s"] - y["s"]) / 3600, x["g"] - y["g"], (x["changes"] or 0) - (y["changes"] or 0),
                                               x["sha"][:12], y["sha"][:12], " SAME" if x["sha"] == y["sha"] else ""))
        else:
            rows.append("plate %d: only in %s" % (i, "round" if x else "ref"))
    print("\n".join(rows))
    tot = lambda d, k: sum(v[k] for v in d.values())
    print("gear total: %.3f h / %.2f g (r9e %.3f h / %.2f g; delta %+.3f h / %+.2f g)" % (
        tot(a, "s") / 3600, tot(a, "g"), tot(b, "s") / 3600, tot(b, "g"), (tot(a, "s") - tot(b, "s")) / 3600, tot(a, "g") - tot(b, "g")))
    return a, b


if __name__ == "__main__":
    main()
