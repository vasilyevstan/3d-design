"""dispute7 §4 (owner-scoped): object-level hash regression c6 -> cand, every changed object classified against the c7 write set."""
import json, re, sys
WRITE = [  # (dispute7 §4 entry, regex on object name)
    ("rigid rear wheel set (wheels, carrier, web, liner, tub, pivot)",
     r"^[LR] rear (tyre|rim lip|perforated wheel face|wheel nuts|lug floors|brake disc|disc hat|axle carrier|wheelhouse web|inner arch liner|wheel tub|wheel well|wheel • pivot)$"),
    ("door skin and card", r"^[LR] rear door (skin|card)$"),
    ("quarter sliver", r"^[LR] quarter sliver$"),
    ("rear quarter (B1 excised annuli)", r"^[LR] rear quarter$"),
    ("arch flange and roll", r"^[LR] rear (arch flange|rolled arch lip)$"),
    ("rear-door strip and chrome ends", r"^[LR] rear door (rubbing strip|strip chrome)$"),
    ("bumper parts (pre-warp x 53.15-58)", r"^(Rear bumper cover|Rear bumper rubber moulding|Rear bumper rubbing strip|Rear groove web(\.\d+)?)$"),
    ("rocker end cap", r"^[LR] rocker$"),
    ("cabin-floor end", r"^Cabin floor$"),
    ("floor-pan front edge", r"^Rear floor pan$"),
]
KEYS = ("transform", "materials", "visibility", "modifiers", "mesh", "material", "tris")
base, cand = (json.load(open(p))["hashes"] for p in sys.argv[1:3])
rows, out = [], []
for n in sorted(set(base) | set(cand)):
    b, c = base.get(n), cand.get(n)
    diff = ["added"] if b is None else ["removed"] if c is None else [k for k in KEYS if b.get(k) != c.get(k)]
    if diff:
        cls = next((w for w, rx in WRITE if re.search(rx, n)), None)
        rows.append({"object": n, "differs": diff, "write_set": cls}); out += [] if cls else [n]
print(json.dumps({"n_base": len(base), "n_cand": len(cand), "changed": rows, "outside_write_set": out}, indent=1))
