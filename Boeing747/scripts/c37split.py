"""C37 L10a. Split the archived fore triangles in installed mm, not the loft."""
import json
import os
from pathlib import Path
import shutil
import sys

import numpy as np
import shapely as sh
from c35wing import BASE, M, box, mesh, sha, union, FORE
from c36tail import solid, read_mesh, write_mesh

# A recipe-only replay after installation must still use the published C36
# solids, streams and coordinate frames, never the installed comparison kit.
BASE = Path(os.environ.get("C37_BASE", BASE)).resolve()
os.environ.update(C31_K="1.25",C31_BASE_GEO=str(BASE/"data/geometry.json"))
import c31stand as stand
import c31geo as gear

Z = 27.160
X = 263.882140625
UP,LOW = "Fore_Upper","Fore_Lower"
HALF = {"P1U":UP,"P1L":LOW}
SRC = BASE/"Boeing747.gcode.3mf"
JOB = "c3fa3b81c20d51dacbea51e5fe2cda0cfd0dbbfe55748e955c2d0e8d2aae94a4"
POCKET = (212.400,213.578,215.554,2.40,27.96)


def read(p):
    return json.loads(p.read_text())


def dump(p,d):
    def scalar(v):
        if isinstance(v,Path):
            return str(v)
        return v.tolist()
    p.write_text(json.dumps(d,indent=1,default=scalar,allow_nan=False)+"\n")


def source():
    g = read(BASE/"data/geometry.json")
    assert g["x_cut"]==X and sha(SRC)==JOB
    return g


def poly(section):
    rings = [sh.LineString(np.vstack((p,p[:1]))) for p in section.to_polygons()]
    return sh.build_area(sh.union_all(rings))


def yz(body,x):
    return poly(body.transform(np.c_[np.roll(np.eye(3),-1,axis=0),np.zeros(3)]).slice(float(x)))


def body(folder,rows):
    return union([solid(read_mesh(folder/p["stl"])) for p in rows])


def stand_pocket(taper=True):
    a,b,c,y,h = POCKET
    return M.hull_points([(x,v,u) for u,l in ((Z,a if taper else b),(h,b))
                          for x in (l,c) for v in (-y,y)])


def recolour_sliver(part):
    # Remain a separate mesh in the same green volume group as Fore_19.
    # Do not grow the sub-nozzle window or re-loft the fairing contact.
    return dict(stl="Fore_Upper_5_Evergreen.stl",feature="Fairing crest (Fore_19)",
                slot=2,volume_mm3=part.volume())


def pocket_green(out):
    # The published colours are solids, not a coat. Fore_22 accounts
    # for only the first .001091 mm of the pocket; continue through 19.
    g = read(out/"geometry.json")
    record = g["c37"]
    pins = read(out/"sha256.json")
    row, = [r for r in g["parts"][UP] if r["feature"]=="Lower green band"]
    name = row["stl"]
    old = out/"stl"/name
    assert pins["frozen"].pop(name)==sha(old)
    m = solid(read_mesh(old))
    for k,mask in (("removed",stand_pocket()),("vertical",stand_pocket(False))):
        record[k] += (m^mask).volume()
    record["relief"] = record["removed"]-record["vertical"]
    assert abs(record["removed"]-8.483)<.02
    green = m-stand_pocket()
    write_mesh(old,mesh(green))
    row["volume_mm3"] = green.volume()
    pins["installed"][name] = sha(old)
    dump(out/"geometry.json",g)
    dump(out/"sha256.json",pins)
    print(record,flush=True)


def split_fore(out):
    g = source()
    pins = read(BASE/"data/sha256.json")["installed"]
    assert len(pins)==89 and all(sha(BASE/"stl"/n)==v for n,v in pins.items())
    parts = g["parts"]
    fore = parts.pop(FORE)
    split = [r for r in fore if r["stl"].split("_")[2] in ("5","22")]
    assert len(split)==2
    frozen = {n:v for n,v in pins.items() if n not in {r["stl"] for r in split}}
    dest = out/"stl"
    dest.mkdir(exist_ok=True)
    assert all(str(p.relative_to(dest)) in frozen and sha(p)==frozen[str(p.relative_to(dest))]
               for p in dest.rglob("*.stl"))
    for n in frozen:
        (dest/n).parent.mkdir(exist_ok=True)
        shutil.copyfile(BASE/"stl"/n,dest/n)
    cut = stand_pocket()
    upper,lower = [],[]
    for r in fore:
        if r not in split:
            upper.append(r)
            continue
        m = solid(read_mesh(BASE/"stl"/r["stl"]))
        up,lo = m.split_by_plane((0.,0.,1.),Z)
        lower.append(lo)
        if r["feature"]=="Shell":
            removed = (up^cut).volume()
            pocket = (up^stand_pocket(False)).volume()
            up = up-cut
            row = dict(r,stl="Fore_Upper_22_Porcelain.stl",volume_mm3=up.volume())
        else:
            row = recolour_sliver(up)
            crest = up.volume()
        write_mesh(dest/row["stl"],mesh(up))
        upper.append(row)
    belly = union(lower)
    name = "Fore_Lower_1_Porcelain.stl"
    write_mesh(dest/name,mesh(belly))
    parts[UP] = upper
    parts[LOW] = [dict(stl=name,slot=1,feature="Belly, tenons and lower J1",volume_mm3=belly.volume())]
    for j in g["joints"]:
        for key in ("host","tenon_on"):
            if j.get(key)==FORE:
                j[key]=LOW
    g["c37"]=dict(base="e847d32",archive=JOB,split=Z,pocket=POCKET,removed=removed,
                  vertical=pocket,relief=removed-pocket,crest=crest,halves=HALF,
                  male="both",adhesive_stop=258.88)
    dump(out/"geometry.json",g)
    installed = {str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob("*.stl"))}
    assert all(installed[n]==v for n,v in frozen.items())
    dump(out/"sha256.json",dict(installed=installed,frozen=frozen))
    pocket_green(out)


if __name__=="__main__":
    split_fore(Path(sys.argv[1]).resolve())
