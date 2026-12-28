"""AM1 before slicing: host alignment and C32-datum regression, NOT deposit certification."""
import json
import os
import sys
from pathlib import Path
import numpy as np
import trimesh
from c33audit import check,lines,sha
from c33root import S,TABLE


def test(kit,build):
    os.environ.update(C31_K="1.25",C31_BASE_GEO=str(kit/"geometry.json"),C32_WING="1")
    import c31hostfit as H
    import c31stance as C
    import c32a
    from c32base import load
    from c32base import BASE
    old=BASE
    ref=json.loads((old/"data/geometry.json").read_text())
    prev=H.host_bodies(build/"am11/installed")[0]
    hosts,g=H.host_bodies(kit)
    assert ref["stand31"]==g["stand31"]
    # Replay the C32 shoulder gate only on SHA-identical bodies.
    for h in "LR":
        name=f"Gear_{h}_Body_1_Porcelain.stl"
        assert sha(kit/"stl"/name)==sha(build/"am11/installed/stl"/name)==sha(old/"stl"/name)
    c32a.envelope(build/"run4-negative",build/"b0",build/"am11/p5",build/"installed1",check)
    stand=load(kit/"stl"/ref["parts"]["Stand"][0]["stl"])
    gap=[]
    clashes=[]
    caps={}
    pts={}
    flats=[]
    travel=[]
    def tyres(key):
        rows,_=C.split_black(C.load_unit(kit,key)[0])
        flats.extend(m.bounds[0,2]-TABLE for m in rows)
        return sorted(rows,key=lambda t:t.centroid[1])
    def host_leg(folder,key):
        # G-B4 and c32a.fit use Mesh on both operands. A Mesh64 leg
        # against a Mesh host is a different (mixed precision) test.
        m=H.load(folder/"stl"/g["parts"][key][0]["stl"])
        return H.kern(m.vertices,m.faces)
    for h,m in zip("LR",tyres("Gear_Nose"),strict=True):
        pts["N"+h]=m.bounds.mean(0)[:2]
    for key,rec in ref["c32_gear"].items():
        leg,t,y=[load(kit/"stl"/row["stl"]) for row in g["parts"][key]]
        wheel=t+y
        pose=wheel.transform(np.array(rec["stand_matrix"]))
        for part in (wheel,pose,leg):
            gap.append(stand.min_gap(part,5.))
            clashes.append(abs((part^stand).volume()))
        if key=="Gear_L_Body":
            fault=stand.min_gap(wheel.translate((0,.50,0)),5.)
        mixed=H.measure(key,leg,hosts)
        actual=host_leg(kit,key)
        v=H.measure(key,actual,hosts)
        seated=lambda q:(max(q["static"],q["insert"])<5e-7 and q["seat_plane_ok"] and
                         abs(q["contact"]/8.3983-1)<=.01)
        bad=H.measure(key,actual,hosts,dz=3.20)
        check("G-B4 "+key,seated(v),seated(bad),
              f"static {v['static']:.9f}, insertion {v['insert']:.9f}, seat area {v['contact']:.7f}, "
              f"plane {v['seat_plane_ok']}, wall air {v['wall_air']:.9f}, +3.2 static {bad['static']:.5f}; "
              f"mixed 64/32 insertion {mixed['insert']:.9f}")
        k=key[7]+key[5]
        u=H.C.unit_info(key)
        ts=tyres(key)
        assert len(ts)==4
        pts[k]=(u["X"],np.mean([q.bounds.mean(0)[1] for q in ts]))
        z=H.seat_z(key)-TABLE
        old_leg=load(old/"stl"/g["parts"][key][0]["stl"])
        dz=leg.bounding_box()[-1]-old_leg.bounding_box()[-1]
        caps[k]=z-(rec["level"]["loaded_limit"]+dz)
        if key.endswith("_Wing"):
            travel.append(rec["level"]["down"]-rec["level"]["up"])
            high=H.measure(key,host_leg(old,key),hosts)
            low=H.measure(key,actual,prev)
            check("G-B6 "+key,abs(caps[k]-.245333759375)<=.005 and v["wall_air"]<5e-7,
                  seated(high) or seated(low),
                  f"Δleg {dz:.7f}, nominal float {caps[k]:.7f}; stock leg in new host "
                  f"{high['static']:.6f} mm³, new leg in old contact {low['contact']:.6f} mm²")
        else:
            oldwall=H.measure(key,host_leg(old,key),prev)["wall_air"]
            lines.append(f"INFO inherited {key} .45 recess air C32 {oldwall:.9f} F1b {v['wall_air']:.9f}")
            assert v["wall_air"]==oldwall
    check("G-B7 stand",min(gap)>=3.84 and max(clashes)<5e-7,fault>=3.84,
          f"unchanged C32 poses; gap ≥{min(gap):.8f}, clash {max(clashes):.8f}; L body inward .50 {fault:.6f}")
    def stance(d):
        kap=dict(caps,WL=caps["WL"]+d,WR=caps["WR"]+d)
        return C.summary(C.table(pts,kap,min(travel),.05,210.36,pts["BR"][1],pts["WR"][1],C.wing_tip_y(kit)))
    live=stance(0.)
    wrong=[stance(d)["fails"] for d in (-3.2,3.2)]
    check("G-B5 stance",len(flats)==18 and max(map(abs,flats))<=.005 and live["fails"]==0
          and live["pitch_max"]<=.05 and live["tip_max"]<=4.,min(wrong)==0,
          f"C32 loaded limit translated by measured seat shift, flat max {max(map(abs,flats)):.9f}, "
          f"{live}; old/new, new/old fails out of 32 {wrong}")
    (kit/"fit.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in r for r in lines if not r.startswith("INFO inherited "))


if __name__=="__main__":
    test(*(Path(p).resolve() for p in sys.argv[1:]))
