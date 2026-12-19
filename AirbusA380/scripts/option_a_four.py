"""Option A: one diagnostic four-main article. Use the coupon Python, -B.

python -B option_a_four.py OUT issue|motion|locks|fixed|visible
Input selections and run3 are immutable; outputs are exclusive. No slicer.
W owners and axes are handed; B owners are handed but B axes are canonical.
Use the native source transform on every unchanged lower and each actual door.
"""
import os
import sys
from functools import lru_cache
from pathlib import Path

HOME = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-OptionA-Correction.jt2deM")
OLD = HOME / "run3"
SEL = HOME / "run4"
SRC = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-OptionA-WB.FvDCNL/run1")
sys.dont_write_bytecode = True
from option_a_pair import (Kit, md, np, I, FP, MIR, tr, rot, frame, xyz, tf, vv, bounds, vol,
                           union, hull, common, distance, witness, interval, read, put, sha,
                           source_mesh, pure_module, archive)

PINS = {
    OLD / "issued.json": "89fd690becb7060756426e9bf6ba5f144b60c62d53a5302693980305dc1b1292",
    SEL / "W/adapter.py": "85a563159ee950d92760ea519824e9243d9bfbcc42651c03de5a3b29a4f796aa",
    SEL / "W/native.py": "25e74f80ac5938517310985b6027af9de8a1407f504b56ff563e99673e0f1fa4",
    SEL / "W/selected.json": "18966e49a5534a7d4569e9737ca580aae113d362cdcb0f81834e99db0f4c8bb1",
    SEL / "B/adapter.py": "cc1501911617029fc5ca8a526cb969a4e7547a8e906f19cba04d7e4062558458",
    SEL / "B/selected.json": "181fc4bede6964f0689a24e0060d94cbd4c5f1639946698f9d6efd0727f2a44b",
    SEL / "doors/scene.json": "795bd49336b151075ce91f4e019f53d2f60030a9a3b9963ae16584e9f1c1738c",
}


def verify_map(sources):
    for path, digest in sources.items():
        if sha(path) != digest:
            raise ValueError(f"source digest mismatch: {path}")


def delta(a, b):
    """a relative to b. Symmetric difference, not subtraction of signed volumes."""
    return {"added": vol(a-b), "removed": vol(b-a), "signed": vol(a)-vol(b)}


def bits(m):
    if m.status() != md.Error.NoError:
        raise ValueError(m.status())
    return sorted((vol(c) for c in m.decompose() if vol(c) > 1e-8), reverse=True)


class Four(Kit):
    def __init__(self, out):
        verify_map(PINS)
        # Never pass the new W/B adapters recursively to one another.
        self.parent = Kit(SRC, HOME / "compound4", OLD)
        self.src, self.work, self.out = SRC, self.parent.work, Path(out).resolve()
        if self.out in (SRC, OLD) or OLD in self.out.parents or SRC in self.out.parents:
            raise ValueError("output must not be a source directory")
        for n in ("saved", "oldR", "oldparts", "schedules", "frozen", "hosts"):
            setattr(self, n, getattr(self.parent, n))
        self.ap = {u: pure_module(SEL/u/"adapter.py", f"selected_four_{u}").load(self.parent) for u in "WB"}
        self.specs = {u: read(SEL/u/"selected.json") for u in "WB"}
        self.P = {g: self.ap[g[0]].parts(g[1]) for g in self.parent.P}
        self.R = {g: self.ap[g[0]].route(g[1]) for g in self.P}
        self.labels = self.parent.labels[:]
        self.doors = {"door"+z["hand"]+":"+z["name"]: z for z in read(SEL/"doors/scene.json")["assets"]}
        assert self.doors.keys() == self.parent.doors.keys()
        assert all(self.P[g].keys() == self.parent.P[g].keys() for g in self.P)
        self.assets, self.rows = {}, {}
        if (self.out/"issued.json").exists():
            j = read(self.out/"issued.json")
            verify_map(j["dependencies"])
            self.assets, self.rows = j["assets"], j["rows"]
            assert set(self.rows) == set(self.labels)

    def selected_file(self, u, z):
        return [str((SEL/u/z[0]).resolve()), z[1]]

    def issue(self):
        self.out.mkdir(parents=True, exist_ok=True)
        assert not self.rows
        deps = {str(k): v for k,v in PINS.items()}
        for q in (OLD/"SHA256SUMS", SRC/"SHA256SUMS", OLD/"inspection/reopened.json",
                  OLD/"inspection/A380-five-unit-OptionA-correction-HOLD.blend", OLD/"pitch-witness.json",
                  SRC/"seated-interface.json", SEL/"W/HANDOFF.json", SEL/"B/HANDOFF.json", SEL/"doors/AUDIT.json"):
            deps[str(q)] = sha(q)
        deps.update(read(OLD/"issued.json")["dependencies"])
        ref = read(OLD/"issued.json")
        receipt, changed, lower = {}, {}, {}
        for lab in self.labels:
            g,n = lab.split(":"); u,h = g
            data = self.specs[u]["hands"][h]
            old = self.parent.part(lab, 0.)
            if n in ("drive","slave","yoke","mount"):
                name = lab+" | mated DOWN FS"
                a = self.selected_file(u, data["parts"][n]); T = I
                is_new = True
            else:
                # Byte-for-byte original STL, with its native local placement.
                e = ref["rows"][lab]; name = e["n"]; T = np.array(e["T"])
                a = ref["assets"][name]; is_new = False
            self.assets[name] = a; self.rows[lab] = dict(n=name, T=T)
            actual = tf(source_mesh(*a), T); expect = self.P[g][n]
            d = delta(actual, expect)
            assert d["added"]+d["removed"] < .00004, (lab, d)
            c = bits(actual)
            assert len(c) == 1, (lab,c)
            change = delta(actual, old)
            receipt[lab] = dict(sha256=a[1], changed=is_new, components_mm3=c, transfer_mm3=d, vs_run3_mm3=change)
            if is_new:
                assert min(change["added"], change["removed"]) > .01, (lab,change)
                changed[lab] = change
            else:
                assert max(change["added"], change["removed"]) < .00004
                err = max(np.max(abs(xyz(vv(actual), self.motion_matrix(lab, t))-xyz(vv(actual), self.parent.motion_matrix(lab,t)))) for t in (0.,1.))
                assert err < .00001
                lower[lab] = dict(source=a, T=T, max_endpoint_vertex_delta_mm=err)
            if n == "mount":
                key = "1/" if u=="W" else "1.00000000/"
                a = self.selected_file(u, data["mounts" if u=="W" else "states"][key])
                rr = source_mesh(*a); fixture = self.ap[u].mount(h,1.)
                assert len(bits(rr)) == 1 and vol(rr-fixture)+vol(fixture-rr) < .00004
                self.assets[g+" released"] = a; self.rows[lab]["released"] = dict(n=g+" released", T=I)
        for lab,z in self.doors.items():
            self.assets["B-"+z["id"]] = a = [z["path"],z["sha256"]]
            assert len(bits(source_mesh(*a))) == 1
            T = self.door_matrix(lab,0.,1.)
            new = tf(source_mesh(*a),T)
            changed[lab] = delta(new,self.parent.door(lab,0.,1.))
            assert min(changed[lab]["added"],changed[lab]["removed"])>.01
        assert (len(self.rows),len(changed),len(lower)) == (36,22,20)
        verify_map(deps)
        put(self.out/"issued.json",dict(status="single four-main CAD issue for integration diagnostics; HOLD",
            rows=self.rows,assets=self.assets,routes=self.R,receipt=receipt,dependencies=deps,retained_lower=lower,
            differences_from_run3_mm3=changed,frozen_A=self.frozen,
            nose="not issued or modified; source CAD registered by digest",coordinates_approved=False))
        print("ISSUED WR/BR/WL/BL; 16 changed main owners + 6 closure owners; 20 EXACT lower STL rows; 4 released roots. "
              "NEGATIVE CONTROL OK old owner substitution loses physical stock in each of 22 changed positions.", flush=True)

    @lru_cache(None)
    def cover(self,g):
        """All independent release positions. Rotate B's actual flex vector into its new FS."""
        u,h = g; a = self.ap[u]; f,e = a.features(h,0.),a.features(h,1.)
        if u == "W":
            j = read(self.work/"W/selection.json")["actuator"]; dv = MIR[h][:3,:3] @ j["stroke_vector"]
            root = MIR[h][:3,:3] @ j["free"] + a.offset(h)
            thickness = np.max(abs((vv(f["flexure"])-root)@(dv/np.linalg.norm(dv))))
            guard = thickness*1.5*np.linalg.norm(dv)/j["length"]+.0002
            leaf = hull(f["flexure"],f["flexure"].translate(dv)).minkowski_sum(md.Manifold.cube([2*guard]*3,True))
            q = [f[n] for n in ("core","guide","post","rail","passive-seat","down-stop","up-stop")]
            q += [leaf,hull(f["selector"],e["selector"]),hull(f["dog"],e["dog"])]
        else:
            j = read(self.work/"B/selected.json")["hands"][h]["flex"]
            dv = np.asarray(self.specs["B"]["hands"][h]["ground_FS"])[:3,:3]@j["stroke_vec"]
            q = [f[n] for n in ("base","down-stop","up-stop")]
            q += [hull(f["leaf"],f["leaf"].translate(dv)),hull(f["carrier"],e["carrier"]),hull(f["dog"],e["dog"])]
        # Protect also the native->whole-state Boolean seam at the actual interfaces.
        return union(q).minkowski_sum(md.Manifold.cube([.008]*3,True))


if __name__ == "__main__":
    from option_a_installed import locks, fixed
    from option_a_evidence import visible, mass
    args=sys.argv[1:]; k=Four(args[0])
    {"issue":k.issue,"motion":k.motion,"locks":lambda:locks(k),"fixed":lambda:fixed(k),
     "visible":lambda:visible(k),"tip":lambda:mass(k),"targets":k.targets}[args[1]]()
