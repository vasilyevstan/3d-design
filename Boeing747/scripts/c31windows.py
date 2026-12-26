"""C31c. Gate *surfaces*, not feature names. Run in Python (STL, packed
CAD + deposits), or after opening the saved file in background Blender.

python c31windows.py KIT C28_GEOMETRY C31B_KIT OUT.json [PACK SLICE_JSON]
Blender -b FILE.blend --python-exit-code 1 -P c31windows.py -- KIT C28_GEOMETRY C31B_KIT OUT.json
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

S = 1.766575 * 1.25
PALETTE = ("Porcelain", "Evergreen", "Alloy", "Blue black")
COLORS = ["F3F1E9", "267156", "A6ACB0", "243542"]
GROUPS = ("Fuselage_Fore", "Fuselage_Aft")
BLEND = "--" in sys.argv
PITCH = .005
MID = round(1.4/PITCH)
OFFSETS = np.arange(-MID, MID+1)*PITCH


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sites(ref, geo):
    assert sha(ref) == "42ec04e928b8a0794dd749a6e2bd40bcf6cd6051ec27867164543985a7299a48"
    old = json.loads(ref.read_text())
    assert geo["scale"] == S and geo["x_cut"] == 119.5*S and geo["colors"] == COLORS
    rows = []
    for side in "LR":
        for kind in ("windows", "door_windows"):
            orig, live = old[kind][side], geo[kind][side]
            assert [p[0] for p in live] == [p[0] for p in orig]
            for p, q in zip(live, orig):
                x, y, z, _, ny, nz = p
                assert abs(z - q[2]) < .001 or (x in (156.1, 159.12) and 0 < z - q[2] < .7)
                assert np.sign(ny) == (-1 if side == "L" else 1) and abs(np.hypot(ny,nz)-1) < .001
                rows.append((f"{side}:{kind}:{x}", 1 if x < 119.5 else 2,
                             np.array([x,y,z])*S, np.array([0,ny,nz])))
    assert len(rows) == 163
    return rows


def stls(kit):
    import trimesh
    geo = json.loads((kit/"geometry.json").read_text())
    for group in GROUPS:
        for p in geo["parts"][group]:
            m = trimesh.load(kit/"stl"/p["stl"])
            assert p["stl"].endswith("_"+PALETTE[p["slot"]-1]+".stl")
            yield p["slot"], m.triangles


def saved(scene):
    import bpy
    layer = scene.view_layers[0]
    with bpy.context.temp_override(scene=scene, view_layer=layer):
        layer.update()
        objs = [o for o in scene.objects if o.name.removeprefix("Table ").startswith(GROUPS) and o.type == 'MESH']
        for group in GROUPS:
            assert any(o.name.removeprefix("Table ").startswith(group) for o in objs), (scene.name, group)
        inv = objs[0].matrix_world.inverted()
        for o in objs:
            assert not o.hide_render and not o.hide_viewport and not o.hide_get(view_layer=layer)
            me = o.data
            assert len(me.materials) == 1
            mat = me.materials[0]
            slot = PALETTE.index(mat.name)+1
            rgb = np.array(list(bytes.fromhex(COLORS[slot-1])))/255
            assert np.allclose(mat.diffuse_color[:3], ((rgb+.055)/1.055)**2.4, atol=.0001)
            M = np.array(inv @ o.matrix_world)
            co = np.empty(len(me.vertices)*3, np.float32)
            me.vertices.foreach_get("co", co)
            v = co.reshape(-1,3) @ M[:3,:3].T + M[:3,3]
            f = np.empty(len(me.loop_triangles)*3, np.int32)
            me.loop_triangles.foreach_get("vertices", f)
            yield slot, v[f.reshape(-1,3)]


def packed(pack, layout):
    import c31m3f as X
    with zipfile.ZipFile(pack) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        ps = json.loads(z.read("Metadata/project_settings.config"))
        assert [c.lstrip("#").upper()[:6] for c in ps["filament_colour"]] == COLORS
        for k, name in enumerate(GROUPS, 1):
            o, = X.plate_objects(pack, k)
            assert o["name"] == name
            L = layout[name]
            parts = cfg.find("object[@id='%s']" % o["oid"])
            for c in o["comps"]:
                if c["subtype"] != "normal_part":
                    continue
                e = parts.find("part[@id='%s']" % c["cid"])
                slot = int(X.meta(e,"extruder") or X.meta(parts,"extruder"))
                v,f = X.read_part(z,c["path"],c["cid"])
                a = (X.to_bed(v,c["T"],o["T"],o["org"])-L["offset"]) @ np.array(L["rot"])
                yield slot,a[f]


def rays(tri, slot, centre, normal):
    """Barycentric ray hits along the C28 frame normal, from outside in.
    Sample the face, both sides of its rim and the adjoining stripe."""
    tangent = np.array([0,-normal[2],normal[1]])*np.sign(normal[1])
    t = (tri-centre) @ np.stack(([1,0,0], tangent, normal),axis=1)
    a,b,c = t.transpose(1,0,2)
    u,v = b-a,c-a
    d = u[:,0]*v[:,1]-u[:,1]*v[:,0]
    d[abs(d)<1e-12] = np.nan
    hits = []
    for x,z in ((0,0),(-.31,0),(.31,0),(0,.45),(0,-.45),(-.54,0),(.54,0),(0,.65),(0,-.65)):
        dx,dz = x*S-a[:,0],z*S-a[:,1]
        i,j = (dx*v[:,1]-dz*v[:,0])/d, (u[:,0]*dz-u[:,1]*dx)/d
        m = (i>=-1e-7)&(j>=-1e-7)&(i+j<=1+1e-7)
        depth = a[:,2]+i*u[:,2]+j*v[:,2]
        idx = np.where(m & (depth > -3))[0]
        hits.append(sorted(((float(depth[h]), int(slot[h])) for h in idx), reverse=True))
    return hits


def surface(rows, meshes):
    parts = list(meshes)
    tri = np.concatenate([t for s,t in parts])
    slots = np.concatenate([np.full(len(t),s) for s,t in parts])
    lo,hi = tri.min(axis=1),tri.max(axis=1)
    result = {}
    for label, plate, p, n in rows:
        sel = (lo[:,0]<p[0]+1.5)&(hi[:,0]>p[0]-1.5)&(lo[:,2]<p[2]+4)&(hi[:,2]>p[2]-4)
        result[label] = rays(tri[sel],slots[sel],p,n)
    return result


def inspect(hits):
    bad, depths = [], []
    for label, h in hits.items():
        face = [line[0][1] if line else None for line in h]
        alloy = [d for d,s in h[0] if s==3]
        depth = max(alloy)-min(alloy) if alloy else 0.
        backing = [d for d,s in h[0] if s==4]
        if (face != [3]*5+[4]*4 or abs(h[0][0][0])>.10 or abs(depth-.8*S)>.10
                or not backing or abs(max(backing)-min(alloy))>.01):
            bad.append((label,face,round(depth,4),h[0][:3]))
        depths.append(depth)
    return bad,depths


def check(rows, meshes, label, control=False):
    h = surface(rows, meshes)
    bad,d = inspect(h)
    if control:
        assert len(bad)==163
        print("NEGATIVE CONTROL OK blank C31b",label,len(bad))
        return
    assert not bad,(label,len(bad),bad[:5])
    print(f"GATE WINDOW {label} PASS 163/163 face + four edges + four dark gaps; depth {min(d):.4f}..{max(d):.4f} mm")
    key = "R:door_windows:115.3"
    for desc,idx in (("missing",0),("shifted",1),("joined",5)):
        row = list(h[key])
        row[idx] = [(.0,3 if idx==5 else 4)]
        assert len(inspect({**h,key:row})[0]) == 1
        print(f"NEGATIVE CONTROL OK {label} {desc} {key}")
    return {name:round(depth,5) for name,depth in zip(h,d)}


def profiles(seg, x):
    """Signed-y intervals of E-width capsules on transverse rays x.
    Extremes come from an end circle or one of the two tangent segments."""
    a,b,c,d,r,tool = seg.T
    dx,dy = c-a,d-b
    length = np.maximum(np.hypot(dx,dy),1e-12)
    left,right = np.minimum(a,c), np.maximum(a,c)
    ys = []
    for u,v in ((a,b),(c,d)):
        h = r**2-(x[:,None]-u)**2
        rad = np.where(h>=0,np.sqrt(h.clip(min=0)),np.nan)
        ys.extend([v-rad,v+rad])
    for sign in [-1,1]:
        xx = x[:,None]+sign*r*dy/length
        y = b+(xx-a)*dy/np.where(abs(dx)>1e-10,dx,np.nan)+sign*r*dx/length
        ys.append(np.where((xx>=left)&(xx<=right),y,np.nan))
    high,low = np.fmax.reduce(ys),np.fmin.reduce(ys)
    best = np.argmax(np.nan_to_num(high,nan=-np.inf),axis=1)
    top = high[np.arange(len(x)),best]
    return np.where(np.isfinite(top),tool[best],0),top,low,high


def layers(pack,k,L):
    import c30paths as P
    R = P.load(pack,k)
    m = (R["E"]>0)&(R["feat"]>=0)&~P.feat_mask(R,P.SKIP_TEST)
    if any(R["names"].values()):
        oid, = [j for j,name in R["names"].items() if name==GROUPS[k-1]]
        m &= R["obj"]==oid
    off, rot = np.array(L["offset"]), np.array(L["rot"])
    lift = (R["ztop"]-R["h"])[m].min()
    z = R["ztop"]-R["h"]/2-lift-off[2]
    m &= ((z>34)&(z<40)) | ((k==1)&(z>50)&(z<54))
    def xy(j):
        return (np.column_stack((R["x"+j][m],R["y"+j][m]))-off[:2]) @ rot[:2,:2]
    seg = np.column_stack((xy("0"),xy("1"),R["w"][m]/2,R["tool"][m]+1))
    return [(float(h),seg[z[m]==h]) for h in np.unique(z[m])]


def pane_section(chords, p, n, upper=False):
    """Sample at .005 mm resolution. The first visible material must be the
    intended slot. Count only that slot's material, never internal air."""
    side = np.sign(n[1])
    data = []
    for z,seg in chords:
        if abs(z-p[2])>1.60:
            continue
        a,b,c,d,r,t = seg.T
        use = (np.minimum(a,c)-r < p[0]+1.5)&(np.maximum(a,c)+r > p[0]-1.5)&(np.maximum(side*b,side*d)>abs(p[1])-5)
        if not use.any():
            continue
        local = seg[use].copy()
        local[:,[1,3]] *= side
        slots,top,lo,hi = profiles(local, OFFSETS+p[0])
        # Continuous alloy column from the exposed surface, with a maximum
        # 0.03 mm numerical/road junction gap; do not count another colour.
        front = top[MID]
        tail = front
        want = 4 if upper else 3
        for end,start in sorted(((h,l) for h,l,s in zip(hi[MID],lo[MID],local[:,5])
                                 if s==want and np.isfinite(h)),reverse=True):
            if end>=tail-.03:
                tail = min(tail,start)
        data.append((z,slots,front,(front-tail)*abs(n[1])))
    return data


def connected_width(slots, want, back):
    hit = np.flatnonzero(slots==want)
    if not len(hit) or hit[-1]-hit[0]+1 != len(hit):
        return 0.
    left,right = hit[0],hit[-1]
    if OFFSETS[left] > -.5 or OFFSETS[right] < .5:
        return 0.
    # Only a bead junction at either outer edge may interrupt the dark rim.
    for rim in (slots[:left][::-1], slots[right+1:]):
        other = np.flatnonzero(rim!=back)
        if len(other) and (other[-1]+1)*PITCH > .03:
            return 0.
    return (right-left)*PITCH


def deposited(data,p,n,upper=False):
    want,back = (4,1) if upper else (3,4)
    core = [(z,s,y,d) for z,s,y,d in data if s[MID]==want]
    if len(core)<7:
        return False,dict(courses=len(core))
    middle = [(z,s,y,d) for z,s,y,d in core if abs(z-p[2])<=.48]
    if not middle:
        return False,dict(centre="missing")
    # Dark on both flanks on EVERY visible course. Test central exposure
    # and the two bounding dark courses separately from the width.
    zs = [v[0] for v in core]
    flank = all(np.all(s[(abs(OFFSETS)>=1.2)&(abs(OFFSETS)<=1.3)]==back) for _,s,_,_ in core)
    # Rounded ends may be narrower, but must not split into separate islands.
    continuous = upper or all(np.all((np.diff(np.flatnonzero(s==want))-1)*PITCH <= .03)
                              for _,s,_,_ in core)
    face = all(np.all(s[abs(OFFSETS)<=.5]==want) for _,s,_,_ in middle)
    rim = [z for z,s,y,d in data if s[MID]==back]
    low,high = min(zs),max(zs)
    centre = (low+high)/2
    depth = min(d for _,s,y,d in middle)
    skin = max(abs((y-abs(p[1]))*abs(n[1])+(z-p[2])*n[2]) for z,s,y,d in middle)
    width = min(connected_width(s,want,back) for z,s,y,d in middle)
    det = dict(courses=len(core),flanks=flank,face=face,continuous=continuous,
               width=round(float(width),3),dz=round(centre-p[2],4),
               depth=round(float(depth),4),skin=round(float(skin),4),
               rim=bool(rim and min(rim)<low and max(rim)>high))
    ok = (flank and continuous and face and det["rim"] and np.diff(zs).max()<=.241 and abs(centre-p[2])<=.24
          and width>=1.2 and depth>=.8 and skin<=.35)
    return bool(ok),det


def paths(pack,layout,rows,blank=False):
    res,bad = {},[]
    for k,name in enumerate(GROUPS,1):
        chords = layers(pack,k,layout[name])
        for key,plate,p,n in rows:
            if plate!=k:
                continue
            data = pane_section(chords,p,n)
            ok,res[key] = deposited(data,p,n)
            if not ok:
                bad.append(key)
            if not blank and key=="L:windows:118.8":
                for label, mutate in (("suppressed",lambda s:np.where(s==3,4,s)),
                                      ("wrong slot",lambda s:np.where(s==3,1,s)),
                                      ("merged",lambda s:np.where(OFFSETS>=0,3,s)),
                                      ("off centre",lambda s:np.roll(s,round(1/PITCH)))):
                    assert not deposited([(z,mutate(s),y,d) for z,s,y,d in data],p,n)[0]
                    print("NEGATIVE CONTROL OK packed seam pane",label,key)
            if not blank and key in ("L:windows:20.88","L:windows:118.8"):
                assert ok, (key,res[key])
                fronts = {z:y for z,s,y,d in data if s[MID]==3}
                for label,selected,dx in (("all",fronts,.671), ("bottom",{min(fronts)},.43),
                                          ("top",{max(fronts)},.43)):
                    x = p[0]+dx
                    split = [(z,np.vstack([a,[x,-fronts[z]+.07,x,-fronts[z]-.15,.12,4.]])
                              if z in selected else a) for z,a in chords]
                    accepted,detail = deposited(pane_section(split,p,n),p,n)
                    assert not accepted and not detail["continuous"]
                    print("NEGATIVE CONTROL OK split pane (0.24 mm dark bead)",label,key)
                thin = data.copy()
                i = next(i for i,(z,s,y,d) in enumerate(data) if s[MID]==3 and abs(z-p[2])<=.48)
                thin[i] = (*data[i][:3],.12)
                assert not deposited(thin,p,n)[0]
                print("NEGATIVE CONTROL OK one 0.12 mm deep course",key)
        if k==1 and not blank:
            for x in (68.8965,78.3915,87.8875):
                for sign in (-1,1):
                    key = f"upper:{sign}:{x}"
                    # Upper cheek is inclined: |y| drops .155 per .24 mm
                    # course at mid-light (C31b), unlike the main barrel.
                    p = np.array([x,sign*14.425,51.9925])
                    n = np.array([0,sign,.155/.24])/np.hypot(1,.155/.24)
                    ok,res[key] = deposited(pane_section(chords,p,n,True),p,n,True)
                    if not ok:
                        bad.append(key)
    if blank:
        assert len(bad)==163
        print("NEGATIVE CONTROL OK blank C31b packed paths",len(bad))
    else:
        assert not bad,(len(bad),[(key,res[key]) for key in bad[:6]])
        print("GATE WINDOW packed deposits PASS 163/163 + 6 upper, min courses",
              min(v["courses"] for v in res.values()),"min width/depth",
              min(v["width"] for v in res.values()),min(v["depth"] for v in res.values()))
    return res


def main():
    args = sys.argv[sys.argv.index("--")+1:] if BLEND else sys.argv[1:]
    kit, ref, old, dest = map(Path,args[:4])
    geo = json.loads((kit/"geometry.json").read_text())
    rows = sites(ref,geo)
    result = {}
    if BLEND:
        import bpy
        for scene in ("Stand","Table"):
            result[scene] = check(rows,saved(bpy.data.scenes[scene]),scene)
    else:
        result["stl"] = check(rows,stls(kit),"STL")
        check(rows,stls(old),"STL",True)
        if len(args)>4:
            pack,sj = map(Path,args[4:])
            layout = json.loads(sj.read_text())["layout"]
            result["3mf"] = check(rows,packed(pack,layout),"packed CAD")
            result["pack_sha256"] = sha(pack)
            result["deposits"] = paths(pack,layout,rows)
            paths(old/"Boeing747.gcode.3mf",json.loads((old/"data/slice_c31.json").read_text())["layout"],rows,True)
    dest.write_text(json.dumps(result,indent=1))


if __name__=="__main__":
    main()
