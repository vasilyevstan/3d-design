"""Run5 W only. load(four_run4): all owners and routes in handed DOWN FS mm.

The original axial dog still purchases the cam. A second toe on the same axial
slider meets a strike on the translating fork. It has its own two-sided keyed
guide; neither the spring nor a coincident foreign part is a load return.
"""
import copy
import importlib.util
import os
import sys
from functools import lru_cache
from pathlib import Path

import manifold3d as md
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-OptionA-Correction.jt2deM")
FOUR = ROOT / "run4"
OUT = ROOT / "run5/W"
M85 = ROOT / "compound4/W"
TAG = "W5-folded-guide-opposed-shoe"
STATIC = ("rail", "post", "core", "guide", "passive-seat", "down-stop", "up-stop")
OMIT = ("", "dog", "down-stop", "up-stop", "passive-seat", "down-all",
        "cross-toe", "cross-guide", "fork-anvil")
PINS = {
    FOUR/"W/selected.json": "18966e49a5534a7d4569e9737ca580aae113d362cdcb0f81834e99db0f4c8bb1",
    FOUR/"W/adapter.py": "85a563159ee950d92760ea519824e9243d9bfbcc42651c03de5a3b29a4f796aa",
    FOUR/"W/native.py": "25e74f80ac5938517310985b6027af9de8a1407f504b56ff563e99673e0f1fa4",
}


def filemod(path, name):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


o = filemod(FOUR/"replay/option_a_four.py", "_wb5_four_source")
for path, digest in PINS.items():
    if o.sha(path) != digest:
        raise ValueError(f"run4 W source mismatch: {path}")


def axial_source():
    # Native generator only. Never import an ambient 'adapter' or 'load' module.
    sys.path.insert(0, str(M85))
    try:
        import axial
        return axial
    finally:
        sys.path.remove(str(M85))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def box(lo, hi):
    return md.Manifold.cube(np.subtract(hi, lo)).translate(lo)


def block(c, half):
    return box(np.subtract(c, half), np.add(c, half))


def skin(a, b):
    return o.vol(a-b) + o.vol(b-a)


def components(a):
    return sorted((o.vol(x) for x in a.decompose() if o.vol(x) > 1e-7), reverse=True)


class Flank:
    def __init__(self, four):
        self.src = four.ap["W"]  # capture now; no recursion if customer replaces ap['W']
        if self.src.variant() != "split-inboard-fore":
            raise ValueError("load(four_run4) requires the issued run4 W adapter")
        self.tag=TAG; self.d=self.src.d.copy(); self.q=self.src.q; self.old=self.src.old
        self.r = r = self.src.route("R")
        u = unit(r["axis"])
        x = unit(np.cross(u, np.subtract(r["B1"], r["A1"])))
        self.H = o.tr(r["A1"]); self.H[:3, :3] = np.column_stack((x, np.cross(u, x), u))
        self.U = np.linalg.inv(self.H)
        self.act = o.read(M85/"selections/W-M85/article.json")["actuator"]
        c = copy.deepcopy(o.read(M85/"selections/W-M85/article.json")["config"])
        self.ax = axial_source().article(c)
        self.D = o.tr(self.src.offset("R")) @ self.ax.C
        self.devlocal = np.linalg.inv(self.D) @ self.H
        self.stroke = np.linalg.norm(self.act["stroke_vector"])
        assert np.allclose(self.stroke*u, self.act["stroke_vector"])
        # Fold the old 11.2 mm leaf about its unchanged free end. Its width,
        # thickness, root clamp and axial withdrawal law are unchanged.
        # The clamp points along +hub instead of consuming the old B return lane.
        ang = np.deg2rad(55.)
        c["axial_leaf"] = (self.devlocal[:3,:3] @ [np.cos(ang),np.sin(ang),0.])[:2].tolist()
        # Short button, beside the original bar, on the hub side of the fork.
        target = o.xyz([-6.15, 2.45, self.ax.h+.38+self.stroke], self.devlocal)
        c["button_xy"] = target[:2].tolist(); c["button_dz"] = target[2]-self.ax.h
        c["toolaxis"] = self.devlocal[:3,:3] @ unit([0., 1., 1.60])
        self.fold = axial_source().article(c)
        # x increases in the initial crank direction; z is the withdrawal axis.
        # Start from measured top of the original crown, not a free-space pad.
        leg = o.tf(self.src.lower_and_eyes()["leg"], self.U)
        self.y = -14.10
        self.x0 = -5.35
        root = [-6.0, -13.0]
        top = max(hit.position[2] for hit in leg.ray_cast([*root, -3.], [*root, 24.]))
        self.lug_top = top + self.ax.c["ro"]
        self.width = 2 * self.ax.c["ri"]
        self.bite = self.stroke - .34  # positive axial clearing travel
        self.side = self.ax.c["ro"]
        self.gz = self.lug_top + .25
        self.gt = self.gz + 2*self.ax.c["ro"]
        self.start = [*root, top-.48]

    def local(self, q): return o.tf(q, self.U)
    def world(self, q): return o.tf(q, self.H)
    def hand(self, q, h):
        if h not in ("R","L"): raise ValueError("hand")
        return o.tf(q, o.MIR[h]) if h == "L" else q
    def variant(self): return TAG
    def offset(self, h): return self.src.offset(h)
    def postop(self,h): return self.src.postop(h)
    def lower_and_eyes(self):
        return dict(self.src.lower_and_eyes(), yoke=self.parts("R")["yoke"], strike=self.stock()["strike"])
    def route(self, h):
        r = self.src.route(h)
        r.update(variant=TAG, component_source="run4 split-inboard-fore; four-bar unchanged")
        return r
    @staticmethod
    def frac(g):
        g = float(g)
        if not 0 <= g <= 1: raise ValueError("release fraction")
        return g

    @lru_cache(None)
    def local_stock(self):
        x, y, z = self.x0, self.y, self.lug_top
        w, d, b = self.width, self.side, self.bite
        loaf = box([x-d,y-w/2,z-b-.32], [x,y+w/2,z])
        foot = block(self.start, [.69,.66,.55])
        lug = o.hull(foot, loaf)
        # Two cheeks run parallel to withdrawal, above the entire strike. The
        # terminal foot is on the old rail, NOT on the removable passive pad.
        lo, hi = self.gz, self.gt
        a = box([x-d*.75,y-w/2-.16,lo], [x,y+w/2+.16,hi])
        c = box([x+d,y-w/2-.16,lo], [x+d+d*.75,y+w/2+.16,hi])
        rear = box([x-d*.75,y-w/2-.94,lo], [x+d+d*.75,y-w/2-.04,hi])
        rim = box([x+d+.08,y-.55,lo+.18], [x+d+d*.75,y+w/2+.14,hi-.22])
        # Full cross-section at the receiving end and positive penetration of
        # the untouched handed key rail. No separately installed pin or glue.
        end = block([-2.90,-11.55,11.44],[.71,.56,.63])
        jaw = o.union((a,c,rear,o.hull(rim,end)))
        # Do not back the new guide on the old removable passive buttress.
        relief = self.local(self.src.features("R")["passive-seat"]).minkowski_sum(
            md.Manifold.cube([.30]*3, True))
        jaw -= relief
        # Complementary stationary land behind the strike. It opens for the
        # entire positive stroke (x = radius*sin(theta), theta in [0,93.91]).
        # Return ABOVE the strike into the existing keyed rear cheek. This is
        # not a second dog, nor permission to load the buried old cam land.
        back=x-d
        anvil=box([back-d,y-w/2,z-b], [back,y+w/2,lo+d])
        anvil+=box([back-d,y-w/2,lo+.05], [x-.40*d,y+w/2,lo+d])
        # Independent advancing toe, with moving arm anchored back to the
        # original selector heel. Opposed cross guide reaction is NOT friction.
        toe = box([x,y-w/2,z-b], [x+d,y+w/2,hi+.85])
        heel = o.xyz(self.fold.free, self.U @ self.D)
        linkpath = [heel+[0.,0.,.16], heel+[0.,0.,.94], [-5.62,-2.85,7.15], [-5.96,-8.40,hi+.56],
                    [x+d*.5,y+.40,hi+.56]]
        pts = [block(c0, [.49,.49,.43]) for c0 in linkpath]
        arm = o.union(o.hull(l,h) for l,h in zip(pts,pts[1:]))
        wr = {"strike":lug,"cross-toe":toe,"cross-arm":arm,"cross-guide":jaw,
              "cross-rear":a,"cross-front":c,"cross-rail-foot":end,"fork-anvil":anvil}
        return wr

    @lru_cache(None)
    def stock(self):
        return {k:self.world(v) for k,v in self.local_stock().items()}

    @lru_cache(None)
    def slave(self):
        # Only the carried pad causes the UP collision. In the slave frame
        # it revolves about B2. Enclose its occupied path over the final
        # part of the stroke, plus the issued .150 mm raw running requirement.
        src = self.src.parts("R")["slave"]
        pad = self.src.features("R")["carried-seat"]
        p = self.r["B2"]; u = self.r["axis"]; ang = self.r["angle"]
        ts = np.linspace(.80, 1., 13)
        poses = [o.tf(pad, o.rot(p,u,-ang*t)) for t in ts]
        rho = np.linalg.norm(np.cross(o.vv(pad)-p,u),axis=1).max()
        sag = rho*(1.-np.cos(np.deg2rad(ang*(ts[1]-ts[0]))*.5))
        margin = .15 + sag + o.FP
        # Minkowski with a circumscribing cube guarantees at least the spherical offset.
        apron = md.Manifold.cube([2*margin]*3, True)
        # Union of convex segment sweeps, not a single filling hull across the arc.
        tool = o.union(o.hull(a,b).minkowski_sum(apron) for a,b in zip(poses,poses[1:]))
        return src-tool, tool

    @lru_cache(None)
    def foundation(self):
        # All original pressure faces, foundation and bore from the issued
        # mesh. Crop ONLY beyond the native foundation's end. Add the new
        # riser/return on the correct side. No large union reintroducing a bore.
        f = self.src.features("R")["guide"]
        a = self.fold; cutoff = a.xf-.316
        keep = o.tf(o.tf(f,np.linalg.inv(self.D)).trim_by_plane([-1.,0.,0.],-cutoff),self.D)
        k = a.k; root = a.free + a.L*k; low = a.w0+.50
        foot = np.array([a.xf-.54,-1.28,low]); base = root.copy(); base[2] = low
        ax = axial_source()
        raw = ax.unite(ax.tube2(foot,base,[.55,.59,.53]),
                       ax.tube2(base,root+.24*k,[.53,.61,.41]),
                       ax.tf(ax.box([-.45,-.68,a.L-.10],[.49,.68,a.L+.60]),a.G))
        # Overlap the original plate at its foot. No old outboard spring remaining.
        return o.tf(raw,self.D)+keep

    @lru_cache(maxsize=100)
    def features(self, h, g=0.):
        g = self.frac(g); f = self.src.features(h,g).copy()
        ax = self.fold; dv = g*np.array(self.act["stroke_vector"])
        inhand = lambda q:self.hand(q,h)
        s = self.stock()
        f.update({k:inhand(q.translate(dv) if k in ("cross-toe","cross-arm") else q)
                  for k,q in s.items()})
        f["guide-base"] = inhand(self.foundation())
        f["guide"] = f["guide-base"]+f["cross-guide"]
        f["cam-hard-land"] = f["down-stop"]
        f["down-stop"] += f["fork-anvil"]
        f["cam-dog"] = f["dog"]
        f["dog"] += f["cross-toe"]
        f["selector"] = inhand(o.tf(ax.selector,self.D).translate(dv)) + f["cross-arm"]
        f["button"] = inhand(o.tf(ax.button,self.D).translate(dv))
        f["flexure"] = inhand(o.tf(ax.flex(g),self.D))
        f["tool"] = self.tool(h,g)
        return f

    @lru_cache(maxsize=100)
    def mount(self, h, g=0., omit=""):
        if omit not in OMIT: raise ValueError("unknown physical omission "+omit)
        f = self.features(h,self.frac(g))
        names = [k for k in ("guide-base","post","core","rail","passive-seat","cam-hard-land","up-stop",
                             "selector","flexure","cam-dog","cross-guide","cross-toe","fork-anvil")
                 if k!=omit and not (omit=="dog" and k in ("cam-dog","cross-toe"))
                 and not (omit in ("down-stop","down-all") and k in ("cam-hard-land","fork-anvil"))
                 and not (omit=="cross-guide" and k=="fork-anvil")
                 and not (omit=="down-all" and k=="passive-seat")]
        # Two long, precisely touching guide planes. Union in their native
        # orthonormal frame BEFORE issuing tilted FS triangles. The equivalent
        # world-frame Boolean fails an actual raw-triangle import control.
        t=o.MIR[h]@self.H; inv=np.linalg.inv(t);native=self.local_stock()
        def part(n):
            if n in ("cross-guide","fork-anvil"): return native[n]
            if n=="cross-toe":return native[n].translate([0.,0.,g*self.stroke])
            if n in ("rail","post"):return o.tf(f[n],inv)
            return self.local(self.features("R",g)[n])
        return o.tf(o.union(part(k) for k in names),t)

    @lru_cache(None)
    def parts(self,h):
        p = self.src.parts(h)
        return dict(p, mount=self.mount(h,0.), slave=self.hand(self.slave()[0],h),
                    yoke=p["yoke"]+self.hand(self.stock()["strike"],h))

    def tool_path(self,h,g=0.):
        g = self.frac(g); M = o.MIR[h][:3,:3]; a = self.fold
        t = M @ o.xyz(a.target,self.D); axis = M @ (self.D[:3,:3]@a.toolaxis)
        dv = M @ np.asarray(self.act["stroke_vector"])
        return dict(start=t-45.*axis,end=t+g*(dv@axis)*axis,axis=axis,radius=.50,
                    stroke_vector=dv,push_face=t+g*dv)

    def tool(self,h,g=0.,radius=.50):
        q = self.tool_path(h,g); n = q["axis"]
        e = np.eye(3)[np.argmin(abs(n))]; e=unit(e-n*(n@e))
        return md.Manifold.cylinder(np.linalg.norm(q["end"]-q["start"]),radius,radius,96).transform(
            np.column_stack([e,np.cross(n,e),n,q["start"]]))


def load(four_run4):
    return Flank(four_run4)


def source():
    os.environ.setdefault("A380_W_SELECTION","W-M85")
    return o.Four(FOUR)
