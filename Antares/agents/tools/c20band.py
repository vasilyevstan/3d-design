"""c20 I1 G1: median black band (bonnet lip -> lens top, finished mm) at photo-front from a c19slot.py json.
Two medians per region, both gated: the c19 read (columns u1660-2260 every 50 px, u = 10 mod 50; it reproduces c18's
recorded 0.82 / 0.50 / 0.39) and every lens column. Regions by design |y|: inner 9.6-10.6, headlamp 13-21, indicator 22-27.2.
Limits: inner <= 0.75 and headlamp <= 0.55 (indicator reported). Photo medians (c19 read): 0.22 / 0.11 / 0.61.
  python3 c20band.py <slot.json> [...]"""
import json, sys, statistics as st
REG = {"inner": (9.6, 10.6), "headlamp": (13, 21), "indicator": (22, 27.2)}; LIM = {"inner": .75, "headlamp": .55}
PHOTO = {"inner": .22, "headlamp": .11, "indicator": .61}
for f in sys.argv[1:]:
    C = [c for c in json.load(open(f))["photo-front"]["cols"] if c.get("band_mm") is not None and c.get("y_design") is not None]
    res = {}; ok = True
    for r, (lo, hi) in REG.items():
        a = [c["band_mm"] for c in C if lo <= abs(c["y_design"]) <= hi]
        b = [c["band_mm"] for c in C if lo <= abs(c["y_design"]) <= hi and 1660 <= c["u"] <= 2260 and c["u"] % 50 == 10]
        m50, ma = (st.median(b) if b else None), (st.median(a) if a else None)
        if r in LIM: ok &= m50 is not None and ma is not None and m50 <= LIM[r] and ma <= LIM[r]
        res[r] = (m50, ma)
    print("C20BAND %s: " % f + "; ".join("%s c19-read %.3f (n50) all-cols %.3f [photo %.2f%s]" % (r, v[0], v[1], PHOTO[r], ", limit %.2f" % LIM[r] if r in LIM else "") for r, v in res.items()) + " -> " + ("PASS" if ok else "FAIL"))
