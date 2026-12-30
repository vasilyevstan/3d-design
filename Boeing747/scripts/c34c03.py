"""C34 L3 G-C03: score the unchanged M1 sweep + exact replay and live deletion.
Usage: c34c03.py B3_DIR M1_SOURCE. Does not invoke a slicer.
"""
import csv
import json
from pathlib import Path
import sys
import zipfile

import c34slice as S
import c30paths as P


def read(p):
    return json.loads(p.read_text())


def screen(base, source):
    sys.path.insert(0,str(source))
    from exact import positive_negative_control
    manifest = read(S.ROOT/"data/pack_manifest.json")
    lines,rows,fail = [],[],[]

    def scan(path,plate,label,sha):
        for file in ("sweep.py","exact.py","scan_input.py","raster.cpp"):
            assert (path/file).read_bytes()==(source/file).read_bytes()
        with zipfile.ZipFile(path/"print.3mf") as z:
            assert S.sha(z.read(f"Metadata/plate_{plate}.gcode"))==sha
        sweep = read(path/f"sweep-p{plate}-0.140.json")
        key = lambda q:(q["region"],q["z"])
        exact = read(path/f"exact-p{plate}-0.140.json")["rows"] if plate!=4 else []
        assert {key(r) for r in sweep if r["deep_span"]>=3.}=={key(r) for r in exact}
        hits = {key(r):[a for a in r["exact"] if a["fail"]] for r in exact}
        data = {}
        for r in sweep:
            name,z = key(r)
            a = hits.get(key(r),[])
            assert all(t["deep"]>=4. and not t["bridge"] for t in a)
            worst = max(a,key=lambda q:q["deep"],default={})
            row = dict(variant=label,plate=plate,region=name,z=z,area=round(r["area"],5),
                       deep_area=round(r["risk"]["1.5"],5),max_dist=r["dist"],
                       raster_deep=r["deep_span"],fail_count=len(a),exact_failed_deep=worst.get("deep",0.),
                       free_run=worst.get("run",0.),source_lines=worst.get("lines",[]),sha256=sha)
            rows.append(row)
            assert key(r) not in data
            data[key(r)] = row
        return data

    def old(k):
        return scan(source if k==4 else base/f"c33-p{k}",k,"C33",manifest["plates"][str(k)]["sha256"])

    def trial(k,deleted=False):
        w = base/f"p{k}"
        path = w/("deleted" if deleted else "m1")
        return scan(path,k,"B3-minus-L" if deleted else "B3",read(w/"cost.json")["sha256"])

    def count(d,region):
        rr = [q for (r,z),q in d.items() if r==region]
        assert rr
        return sum(q["fail_count"]>0 for q in rr)

    def gate(what,passed,msg):
        if not passed:
            fail.append(what)
        lines.append(f'GATE G-C03 {what} {"PASS" if passed else "FAIL"}: {msg}')

    a,b,bed = old(1),old(3),old(4)
    left = trial(1,True)
    f1 = "eadeee64d6f26651aca0a2735ef811244e08048d5e6860acedb9cc970890a81b"
    p1 = [a,scan(base/"f1-fail",1,"F1",f1),
          scan(base/"b2-fail",1,"B2","305e7c6ffc0b9a4783b27025cbf05bac7c208bd7f03d06eef6d038a787f3533d"),
          trial(1)]
    p3 = [b,trial(3)]
    assert not count(bed,"Stand") and bed["Stand",.20]["area"]>34000
    assert all(count(d,"white belly control")==0 for d in p1)
    assert count(left,"inner-wing L") and not count(left,"inner-wing R")
    ctrl = positive_negative_control()
    assert ctrl["anchored"]["bridge"] and not ctrl["anchored"]["fail"] and ctrl["deleted_anchor"]["fail"]
    lines.append(f'CONTROL G-C03 PASS P4 bed {bed["Stand",.20]["area"]:.2f} mm²; white belly 0; '
                 f'bridge {ctrl["anchored"]["run"]:.2f}; NEGATIVE CONTROL OK -end {ctrl["deleted_anchor"]["deep"]:.2f}')
    for side in "LR":
        region = "inner-wing "+side
        seat = "Wing_"+side+" panel"
        u = a[region,9.62]
        v = b[seat,1.88]
        i="LR".index(side)
        f = p1[1][region,9.86]["exact_failed_deep"]
        e = p1[2][region,9.86]["exact_failed_deep"]
        assert round(u["exact_failed_deep"],3)==(23.971,23.623)[i] and v["exact_failed_deep"]>5 and v["free_run"]>8
        assert round(f,3)==(6.854,11.406)[i] and round(e,3)==(4.189,0.)[i]
        lines.append(f'NEGATIVE CONTROL OK C33 {side}: P1 Z9.62 deep {u["exact_failed_deep"]:.6f}; '
                     f'P3 Z1.88 free {v["free_run"]:.6f} deep {v["exact_failed_deep"]:.6f}; '
                     f'P1 Z9.86 F1 {f:.6f} B2 {e:.6f}')
        for name,sets in ((region,p1),(seat,p3)):
            totals = [count(d,name) for d in sets]
            variants = "C33/F1/B2/B3" if sets is p1 else "C33/B3"
            gate(name,totals[-1]==0,f"{variants} failed courses {totals}")
    lines.append('NEGATIVE CONTROL OK delete B3 left support: '
                 f'{count(left,"inner-wing L")} left / 0 right; Z9.62 deep {left["inner-wing L",9.62]["exact_failed_deep"]:.6f}')
    others = [f"Wing_{s} tongue" for s in "LR"]+[f"Engine_{s}_{p}" for s in "LR" for p in ("In","Out")]
    counts = [count(p3[-1],r) for r in others]
    gate("B3 tongues + engines",not any(counts),str(counts))
    for z in (1.22,3.14):
        k = ("other fore belly/body",z)
        def no_growth(q):
            return all(q[m]<=a[k][m]+.010 for m in ("exact_failed_deep","deep_area"))
        assert no_growth(a[k])
        for m in ("exact_failed_deep","deep_area"):
            assert not no_growth({**a[k],m:a[k][m]+.10})
        gate(f"lip Z{z} <= C33 + .010",no_growth(p1[-1][k]),"C33/F1/B2/B3 deep mm & mm² "+
             " / ".join(f'{q[k]["exact_failed_deep"]:.9f} {q[k]["deep_area"]:.4f}' for q in p1)+
             "; NEGATIVE CONTROL OK +.10 length or area")
    extra = [k for k,q in p1[-1].items() if q["fail_count"] and k not in
             (("other fore belly/body",1.22),("other fore belly/body",3.14))]
    gate("B3 P1 outside lips",not extra,str(extra))
    with (base/"C03.csv").open("w",newline="") as f:
        file = csv.DictWriter(f,fieldnames=list(rows[0]))
        file.writeheader()
        file.writerows(rows)
    (base/"C03.txt").write_text("\n".join(lines)+"\n")
    print(*lines,sep="\n")
    return not fail


if __name__=="__main__":
    sys.exit(not screen(*[Path(p).resolve() for p in sys.argv[1:]]))
