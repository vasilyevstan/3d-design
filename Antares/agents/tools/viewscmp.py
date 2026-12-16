"""Compare the views rows of a candidate packet with the previous candidate's packet (review.sh stage "viewscmp").

  python3 viewscmp.py <base views/report.json> <candidate views/report.json> <out viewscmp.json>

Every compared row (p95_mm and max_mm; both sides of two-sided rows) is listed. A row listed in
ref/inherited_fails.json "views" passes only when neither number is larger than in the base (c2 validation, lead C02);
another row passes when it passes, or failed in the base and is no more than 0.01 mm worse. A row present in only one
packet fails, and so does a failing row not listed as inherited. A row in ref/inherited_fails.json "views_rebase" whose base
equals its from_p95_mm / from_max_mm exactly is compared with that entry's p95_mm / max_mm (a lead's one-row rebase to the
measured candidate blend_sha256, c5 D-c) instead. rc 0 PASS, 1 FAIL. base_sha256 records the base report
(packet_check binds it to ref/guard.json base_views_report_sha256 when a guard is frozen).
"""
import hashlib
import json
import sys
from pathlib import Path

INH_FILE = Path(__file__).resolve().parent.parent / "ref/inherited_fails.json"


def rows(r):
    o = {}
    for cam, c in r["cameras"].items():
        for n, l in c.get("lines", {}).items():
            if l.get("compared"):
                o[f"{cam}/{n}"] = (l.get("p95_mm"), l.get("max_mm"), l.get("pass"))
        for n, ex in (c.get("excess") or {}).items():
            if isinstance(ex, dict) and ex.get("p95_mm") is not None:
                o[f"{cam}/{n} EXCESS"] = (ex["p95_mm"], ex["max_mm"], ex.get("pass"))
    return o


def compare(base, cand, inh, rebase=None):
    B, C = rows(base), rows(cand)
    res, ok = [], True
    for k in sorted(set(B) | set(C)):
        b, c = B.get(k), C.get(k)
        if b is None or c is None:
            res.append({"row": k, "base": b, "cand": c, "pass": False, "why": "row missing"}); ok = False; continue
        rb = (rebase or {}).get(k)
        if rb and (b[0], b[1]) == (rb["from_p95_mm"], rb["from_max_mm"]):
            b = (rb["p95_mm"], rb["max_mm"], b[2])
        else:
            rb = None
        worse = max(c[0] - b[0], c[1] - b[1])
        p = worse <= 0 if k in inh else (c[2] or (not b[2] and worse <= 0.01))
        res.append({"row": k, "base": [round(b[0], 4), round(b[1], 4), b[2]], "cand": [round(c[0], 4), round(c[1], 4), c[2]],
                    "worse_mm": round(worse, 4), "inherited": k in inh, "pass": bool(p),
                    **({"rebased_to": rb["blend_sha256"]} if rb else {})})
        ok &= bool(p)
    new = sorted(set(cand["failing"]) - set(inh))
    return {"rows": res, "new_failing": new, "fixed": sorted(set(base["failing"]) - set(cand["failing"])),
            "result": "PASS" if ok and not new else "FAIL"}


if __name__ == "__main__":
    bp, cp, out = sys.argv[1:4]
    inh = json.load(open(INH_FILE))
    rep = compare(json.load(open(bp)), json.load(open(cp)), inh["views"], inh.get("views_rebase"))
    rep.update(base_report=str(Path(bp).resolve()), cand_report=str(Path(cp).resolve()),
               base_sha256=hashlib.sha256(Path(bp).read_bytes()).hexdigest())
    json.dump(rep, open(out, "w"), indent=1)
    for r in rep["rows"]:
        print(("PASS " if r["pass"] else "FAIL ") + r["row"], r.get("base"), r.get("cand"), r.get("worse_mm"),
              "INH" if r.get("inherited") else "")
    print("new failing", rep["new_failing"], "RESULT", rep["result"])
    sys.exit(0 if rep["result"] == "PASS" else 1)
