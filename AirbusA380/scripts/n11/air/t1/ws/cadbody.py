"""evvis helper: the staged CAD of both 3MFs (wskin7 cad(): normal parts, item x component transforms) in the body frame (wskin7 to_body).
usage: cadbody.py P1A|P2 CAND.3mf x N10.3mf x LABEL OUT.npz   (argument layout as wskin7)"""
import sys, numpy as np
src = open(__file__.replace("cadbody.py", "wskin7.py")).read()
a = src[:src.index("# ---------------- G-code outer walls")]
b = src[src.index("# ---------------- body frames"):src.index('if "--dump" in A:')]
OUTF = sys.argv.pop()
G = {"__name__": "cb"}; exec(compile(a + b, "wskin7_parts", "exec"), G)
def tb(parts):
    T = []
    for _, W, F in parts:
        V = G["to_body"](W); T.append(V[F])
    return np.concatenate(T)
np.savez_compressed(OUTF, TC=tb(G["PC"]).astype(np.float32), TR=tb(G["PR"]).astype(np.float32)); print("wrote", OUTF)
