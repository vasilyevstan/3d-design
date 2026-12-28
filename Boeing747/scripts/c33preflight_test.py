"""Run the production preflight unchanged, injecting one same-hash fault at its input."""
from pathlib import Path
import sys
from unittest.mock import patch

import c33pack as pack


def run(root,air,case):
    load=pack.j
    target=root/"p5/travel.json"
    marker=[]
    def read(p):
        data=load(p)
        if p==target and case!="clean":
            before=load(p)
            unit=data["units"]["body_3"]
            if case=="eye":
                obj,key=unit["level"],"loaded_eye_ground"
                assert abs(obj[key]-.84)<1.e-6
                obj[key]=.740
            elif case=="angle":
                assert "-0.16,0.00,1" not in pack.travel.governing(unit)
                obj,key=unit["-0.16,0.00,1"],"angle"
                assert abs(obj[key]-10.02532959)<1.e-6
                obj[key]+=.50
            else:
                raise ValueError(case)
            assert before["units"]!=data["units"]
            assert all(data[k]==before[k] for k in data if k!="units")
            pack.travel.bound(p.parent,data)
            marker.append(obj[key])
        return data
    with patch.object(pack,"j",read):
        try:
            pack.preflight(root,air,root/"kit2",root/"proof")
        except ValueError as e:
            if marker and str(e)=="C09: preflight travel differs from live replay: p5":
                print(f"CONTROL C09 preflight {case} {marker[0]:.8f} unchanged hashes: NEGATIVE CONTROL OK ({e})")
                return
            raise
    assert case=="clean",f"C09 accepted {case}"
    print("C09 preflight clean PASS: live P5 + PJ-T32")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
