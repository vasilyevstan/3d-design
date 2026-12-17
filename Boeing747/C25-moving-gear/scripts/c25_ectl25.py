"""§25.14d control: E roads (object <leg>~E, model and support) of two slices must be identical (rounded .0005); prints the diff.
usage: c25_ectl25.py A_DIR B_DIR [--expect-diff]"""
import sys, collections
from pathlib import Path
A, B = sys.argv[1], sys.argv[2]
__file__ = str(Path(__file__).resolve().with_name("c25_leg25.py")); sys.argv = [sys.argv[0], A]
exec(open(__file__).read().split('if __name__ == "__main__":')[0])
def eroads(d, obj="~E"):
    LINE_OBJ.clear(); globals()["D"] = Path(d).resolve(); _, r = load_roads(Path(d))
    return collections.Counter((round(z, 3), q[1], round(q[2], 3), *[round(c / .0005) for c in q[3:7]]) for (j, z, s), rr in r.items() for q in rr if str(LINE_OBJ.get(q[0])).endswith(obj))
for obj in ("~E", "L"):
    if obj == "L":
        f = lambda d: (lambda a, e: a - e)(eroads(d, ""), eroads(d))
        a, b = f(A), f(B)
    else: a, b = eroads(A), eroads(B)
    d = (a - b) + (b - a)
    print(f"{'E' if obj == '~E' else 'L'} roads A {sum(a.values())} B {sum(b.values())} differing {sum(d.values())}")
