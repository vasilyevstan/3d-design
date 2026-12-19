"""§18.13j B: captive carriage tracks, slotted wrists and a variable pitch cam.

Coupon Python, -B wb7_carriage.py NEW_DIR CLOSURE_DIR one|two|manual.
Solids in aircraft FS / +|WS| / WL mm. The path is a toolmaker's centreline;
it does not decide which raw commands are admitted. No slicing or W overlay.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, MultiPoint
from shapely.ops import unary_union

from wb6_index import (I, J, X, Y, Z, MIR, ROOT, INPUT, FP, AXLES, md, tr, rot, tf,
                       xyz, vv, bounds, bits, vol, common, distance, union, hull, sha,
                       read, put, archive, source_mesh, block, web, loft, orig, load)
from option_a_pair import frame
from wb5_body import spec, bt

WB = ROOT / "run6/integrated1"
NEUTRAL = ROOT / "run6/J2-neutral4"
WSTUDY = ROOT / "w-stationary.72pxxC/handoff5/diagnostic.json"
WB_SHA = "56a98f65e54f4b404dc2dbceadcd0548d064e6d2baaf3561c0b09424592b97a6"
W_SHA = "aab33539e91582a08810f433c83941bc13ef09f3ad19cc1331ccfe6249179fa5"
VARIANTS = ("one", "two", "manual")
S = np.array([.60, 0., .80])
V = np.cross(-Y, S)
ARM = 2.75*X - .92*Y + 3.85*Z
U = (ARM - ARM[1]*Y) / np.linalg.norm(ARM - ARM[1]*Y)
N = np.cross(-Y, U)
RAD, TANG, DEPTH = .49, .36, 1.14
P = J + ARM
CT = np.array([0., .10, .24, .375, .4375, .50, .625, .75, .835, .925, 1.])
DOCK = .925
MT = np.array([0., .375, .78, DOCK, 1.])
CAPTURE = .25  # design target, NOT observed capture or c_fail


@lru_cache(None)
def source():
    assert sha(WB/"issued.json") == WB_SHA and sha(WSTUDY) == W_SHA
    j = read(WB/"issued.json")
    assert read(WSTUDY)["inputs"]["source"] == [str(WB/"issued.json"), WB_SHA]
    return j


def original_move(h, c):
    return frame(source()["routes"]["B"+h], float(c), "truck")[:3, 3].copy()


@lru_cache(None)
def stations(h, kind):
    x, y = (3.60, -.95) if kind == "one" else (3.50, -.90)
    end = original_move(h, 1.)
    dock = end + 1.38*Y
    if kind == "manual":
        return MT, np.array([original_move(h, 0.), [x,y,0.], [x,y,6.63], dock, end])
    assert kind in VARIANTS[:2]
    return CT, np.array([original_move(h, 0.), [.80,-.08,.25], [2.05,-.38,.80],
                         [x-.32,y+.12,1.42], [x,y,1.95], [x,y,3.10],
                         [x,y,4.76], [x,y,6.26], [x+.06,-1.05,7.25], dock, end])


@lru_cache(None)
def curve(h, kind):
    t, d = stations(h, kind)
    return PchipInterpolator(t, d, axis=0)


def move(h, c, kind):
    if not 0 <= c <= 1:
        raise ValueError(c)
    if c == 0 or c == 1:  # no interpolation or rounding of endpoint bytes
        return original_move(h, c)
    t, d = stations(h, kind)
    if kind == "manual":
        return np.array([np.interp(c,t,d[:,i]) for i in range(3)])
    return curve(h, kind)(c)


def tooth_angle(c):
    return float(np.interp(c, [0., .12, .25, .375, .76, DOCK, 1.],
                          [1.5, 3., 6., 10., 10., 4., 0.]))


def toolband(c):
    m = tooth_angle(c)
    k = np.interp(c, [.055, CAPTURE], [0.,1.])
    return (1-k)*-3.68 + k*(m-.44), (1-k)*18.77 + k*(m+.44)


def pose(h, kind, c, p):
    return tr(move(h,c,kind)) @ rot(J,-Y,p)


def basis_box(c, a, b, d, dims):
    M = tr(c); M[:3,:3] = np.column_stack((a,b,d))
    return tf(block([0.,0.,0.], dims), M)


def along(m, shifts):
    """Unions exact sweeps of a convex die on each *linear* tool segment."""
    at = [m.translate(x) for x in shifts]
    return union(hull(a,b) for a,b in zip(at,at[1:]))


def connect(a, m, size=.83):
    """Return a positive rib to a measured point on the correct owner."""
    v = vv(m)
    b = v[np.argmin(np.linalg.norm(v-a,axis=1))]
    rib = web([(a,[size]*3), (b,[size*1.24]*3)])
    if common(rib,m) < .008:
        raise ValueError(("insufficient purchase", a,b,common(rib,m)))
    return rib


def wrist(h, kind, old):
    # Machine a slot through each actual carried eye for the prescribed relative
    # motion of the ORIGINAL captive rocker shanks. Separate shank and stepped
    # head cutters; neither a wheel nor a silhouette is a milling tool.
    r = source()["routes"]["B"+h]; ax = np.array(r["axis"])
    j = spec(h)[2]; shaft = j["config"]["shaft"]; off = j["offset"]
    cs = np.unique(np.r_[np.linspace(0,1,73), stations(h,kind)[0]])
    offsets = np.array([original_move(h,c)-move(h,c,kind) for c in cs])
    tools, rims, details = [], [], {}
    for key in ("B1","B2"):
        p = np.array(r[key])
        def disc(rad, lo, hi):
            return bt.disc(p, ax, lo, hi, rad)
        body = along(disc(shaft+1.00, off+.49, off+2.28), offsets)
        bore = along(disc(shaft+.16, off-.25, off+3.45),offsets)
        head = along(disc(shaft+.36+.16, off+2.30, off+3.48),offsets)
        # The rocker ALSO has a proximal thrust shoulder and a departing arm.
        # A stock-shaped relief is necessary; a shaft cylinder alone hits the
        # original shoulder. Take finite, closed local hub/arm sections, not a
        # hull of the entire rocker. Keep a positive clearance on exposed faces.
        n = "drive" if key=="B1" else "slave"
        rocker = stock(h,n)
        crops = [rocker ^ disc(5.15, lo, hi) for lo,hi in
                 [(off-4.8,off+.83),(off+.83,off+2.35),(off+2.35,off+3.45)]]
        mills = []
        for crop in crops:
            if vol(crop)<1e-8:continue
            convex = crop.hull().minkowski_sum(block([0.,0.,0.],[.31]*3))
            samples = [tf(convex,tr(-move(h,c,kind))@frame(r,c,n)) for c in cs]
            mills.append(union(hull(a,b) for a,b in zip(samples,samples[1:])))
        heel = union(mills)
        tool = bore + head + heel
        rims.append(body)
        tools.append(tool)
        details[key] = dict(new_rim_bond_to_old_mm3=common(body-tool,old),
                            thin_head_or_no_ligament_not_qualified=True,
                            tool_mm3=vol(tool),cut_from_old_mm3=common(tool,old))
    actual = (old + union(rims)) - union(tools)
    return actual, dict(wrist_cutter=union(tools),wrist_rims=union(rims)), details


def rails(h, kind, yoke, support):
    # Three congruent captured T tracks. Three noncollinear centres on ONE
    # rigid carriage. Head cannot exit through the narrower positive throat;
    # each track has two finite closed ends, including the manual dog-leg.
    # Rockers and mounts are not artificially translated along the new spline.
    t, d = stations(h, kind)
    cs = t if kind == "manual" else np.unique(np.r_[np.linspace(0,1,81),t])
    shifts = np.array([move(h,c,kind) for c in cs])
    centers = np.array([[95.40,4.72,12.10],[111.95,5.60,13.10],[99.25,4.18,15.35]])
    heads, toes, stock, tools, welds = [], [], [], [], []
    details = []
    for i, p in enumerate(centers):
        half = np.array([.73,.46,.73]); neck = .52
        head = block(p,2*half)
        stem = block(p+1.37*Y,[neck,2.98,neck])
        root = p+2.70*Y
        v = vv(yoke)
        beyond = v[v[:,1]>=root[1]]
        anchor=beyond[np.argmin(np.linalg.norm(beyond-root,axis=1))]
        arm=web([(root,[.74]*3),(anchor,[.94]*3)])
        toe = head + stem + arm
        solid = along(block(p,2*(half+[.16+.68,.16+.68,.16+.68])),shifts)
        bore = along(block(p,2*(half+.155)),shifts)
        mouth = along(block(p+1.33*Y,[neck+.31,2.72,neck+.31]),shifts)
        tool = bore + mouth + along(arm.hull().minkowski_sum(block([0.,0.,0.],[.31]*3)),shifts)
        # Backside connection: not across the mouth or the head.
        root = p+shifts[len(shifts)//2] - 1.10*Y
        w = connect(root, support)
        heads.append(head); toes.append(toe); stock.append(solid); tools.append(tool); welds.append(w)
        details.append(dict(center=p,head_width=1.46,throat_width=neck+.31,
                            head_neck_bond_mm3=common(head,stem),carriage_bond_mm3=common(toe,yoke),
                            base_bond_mm3=common(w,support),web_to_flange_mm3=common(w,solid-tool)))
    # The cutters may machine new guide backing in the common operation, but
    # must not erase the existing frame, hinges, seats, host or outer surface.
    track = union(stock+welds)-union(tools)
    capture = union(heads)
    added = union(toes)
    return yoke+added, support+track, dict(stage_track=track,stage_heads=capture,stage_pins=added,
                    stage_tool=union(tools)), details


def shoe():
    head = basis_box(P,U,Y,N,[2*RAD,DEPTH,2*TANG])
    # Aft cheek, same footprint as the working WB6 bond but on the INBOARD
    # side. No spoke crosses a tyre and no old outboard runner remains.
    stem = web([(J+[1.64,-1.87,-.81],[.80,.66,.69]),
                (J+[2.49,-1.80,.18],[.77,.68,.69]),
                (P-.53*U-.28*Y,[.67,.66,.72]),(P,[.63,.65,.60])])
    return head, stem


def cam(h, kind, support):
    sample = np.unique(np.r_[np.linspace(0,1,209), stations(h,kind)[0],
                             .055, .12, CAPTURE, .375,.76,.9])
    pts = np.array([P+i*RAD*U+j*TANG*N for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    tabs, centres = [], []
    for c in sample[sample<=DOCK]:
        l, r = toolband(c)
        qs = np.linspace(l,r,max(2,math.ceil((r-l)/1.20)+1))
        p = np.vstack([xyz(pts,pose(h,kind,c,q)) for q in qs])
        tabs.append(MultiPoint(np.column_stack((p@S,p@V))).convex_hull)
        centres.append(xyz(P,pose(h,kind,c,tooth_angle(c))))
    env = unary_union([a.union(b).convex_hull for a,b in zip(tabs,tabs[1:])])
    centres=np.array(centres); station=centres@S
    if min(np.diff(station)) <= 0:
        raise ValueError("ambiguous longitudinal cam stations")
    s0 = tabs[0].bounds[2]+.16
    ss = np.r_[np.arange(s0,env.bounds[2]-.002,.043),env.bounds[2]-.002]
    heads, ribs, rec, terminal = {}, [], {}, {}
    moving,_ = shoe()
    cs = sample[sample>=.78]
    # Local terminal end stock is relieved against the ACTUAL registered shoe
    # at both angular tool limits. Never pass a swept tyre to a Boolean.
    slots = [md.Manifold.batch_hull([tf(moving,pose(h,kind,c,p)) for p in
                    (tooth_angle(c)-1.0,tooth_angle(c),tooth_angle(c)+1.0)]) for c in cs]
    terminal_cut=union(hull(a,b) for a,b in zip(slots,slots[1:]))
    for sg, name in ((-1,"low"),(1,"high")):
        rings=[]
        for s in ss:
            hit=env.intersection(LineString([(s,-130),(s,130)]))
            e=hit.bounds[3 if sg>0 else 1]+sg*.0012
            y=np.interp(s,station,centres[:,1])
            rings.append([S*s+Y*(y+a)+V*(e+sg*v) for a,v in
                          [(-.52,0),(.52,0),(.52,.86),(-.52,.86)]])
        wall=loft(rings)-terminal_cut
        # Positive flat opposed pads (two different terminal takeup angles).
        pad=basis_box(P+sg*(TANG+.41)*N,U,Y,N,[2*RAD,1.04,.82])
        # Slide IN AXIALLY after reaching the final height and pitch. The
        # earlier cut finishes 1.38 mm outboard; a full planar bearing is
        # available on each side in the inboard half of the new dock.
        land=tf(pad,pose(h,kind,1.,sg*.61))
        jaw=wall+land
        # Anchor well away from the contact plane, on the outside of the wall.
        # If both lobes are not joined, connect the terminal one separately.
        ribs1=[connect((np.array(rings[i][2])+rings[i][3])*.5, support,.83)
               for i in (len(rings)//3,len(rings)*4//5)]
        toe=xyz(P+sg*(TANG+.70)*N,pose(h,kind,1.,sg*.61))
        # Short outer gallery from the terminal cheek to the corresponding
        # guide wall; machine the approach from this new backing, not the seat.
        ends=np.reshape(np.asarray(rings[-22:]),(-1,3))
        other=ends[np.argmin(np.linalg.norm(ends-toe,axis=1))]
        ribs1 += [web([(toe,[.70]*3),(other,[.78]*3)])-terminal_cut,
                  connect(toe,support,.76)-terminal_cut]
        heads[name]=jaw
        ribs.extend(ribs1)
        terminal[name]=land
        rec[name]=dict(terminal_tool_contact_deg=sg*.61,terminal_land_mm3=vol(land),
                       land_to_wall_mm3=common(land,wall),purchases_mm3=[common(support,z) for z in ribs1])
    webs=union(ribs)
    return support+heads["low"]+heads["high"]+webs, dict(index_low=heads["low"],index_high=heads["high"],
                     seat_low=terminal["low"],seat_high=terminal["high"],cam_web=webs),rec


def hidden_pocket(h, host):
    """Blind milling at the two measured pilot horn bites. No wheel tool.
    Never cut the upper/lower native band or a detached host island."""
    from wb6_relief import d
    cutters = block([107.67,3.30,15.43],[1.60,2.86,4.70])+block([108.14,3.85,18.16],[1.55,2.57,1.53])
    m=host-cutters; removed=host^cutters
    air=d.air(h)
    # Entire cutter enlarged by 0.75 in all directions is inside the real
    # native exterior. Stronger than checking height at a single skin point.
    reserve=cutters.minkowski_sum(block([0.,0.,0.],[1.50]*3))
    assert vol(reserve-air)<1.e-7 and len(bits(m))==len(bits(host))==3
    return m,removed,dict(positive_removed_mm3=vol(removed),enlarged_tool_outside_native_mm3=vol(reserve-air))


def stock(h,n):
    j=source(); row=j["rows"]["B"+h+":"+n]
    return tf(source_mesh(*j["assets"][row["n"]]),MIR[h]@row["T"])


def issue(dest, closure, kind):
    dest=Path(dest).resolve(); closure=Path(closure).resolve()
    if kind not in VARIANTS or dest.exists():raise ValueError((dest,kind))
    dest.mkdir(parents=True,exist_ok=False)
    clmap=closure/"closure-only-owners.json";cl=read(clmap)["two" if kind=="manual" else kind]
    sections={}; owners={}; masks={}
    for h in "RL":
        local=load(NEUTRAL,h)
        native=orig(h,"truck")
        # Verify each replacement against the WB6 owner, do not just revert
        # to an unrelated lower or erase a native ground-stop flank.
        wbtruck=stock(h,"truck"); removed=wbtruck-native
        assert vol(native-wbtruck)<1e-6 and vol(removed-local["runner"])<1e-6
        old=stock(h,"yoke"); support=source_mesh(*cl[h]["shared-support"])
        y,tools,wr=wrist(h,kind,old)
        y,ss,stage,sr=rails(h,kind,y,support)
        ss,cams,cr=cam(h,kind,ss)
        head,stem=shoe(); truck=native+head+stem
        assert common(stem,native)>.03 and common(stem,head)>.04
        host,removed_hidden,pc=hidden_pocket(h,source_mesh(*cl[h]["host"]))
        own=dict(truck=truck,yoke=y,host=host,**{"shared-support":ss})
        gauges=dict(stopdog=local["stopdog"],stoppad=local["stoppad"],index_head=head,
                    index_stem=stem,old_runner_removed=removed,interior_removed=removed_hidden,**tools,**stage,**cams)
        desth=dest/h
        owners[h]=dict(cl[h]); masks[h]={}
        for n,m in own.items():
            sz=bits(m)
            if len(sz)!=(3 if n=="host" else 1):raise ValueError((h,n,"loose stock; do not issue",sz))
            owners[h][n]=archive(desth/(n+".npz"),m)
        for n,m in gauges.items():
            masks[h][n]=archive(desth/"gauges"/(n+".npz"),m)
        assert max(vol(gauges[n]-own[parent]) for n,parent in [
            ("stopdog","truck"),("stoppad","yoke"),("index_head","truck"),
            ("index_high","shared-support"),("index_low","shared-support"),
            ("stage_heads","yoke"),("stage_track","shared-support")])<1e-6
        endpoint=[]
        for c in (0.,1.):
            A=frame(source()["routes"]["B"+h],c,"truck")
            T=tr(move(h,c,kind))
            assert T.tobytes()==A.tobytes()
            endpoint.append(dict(c=c,translation=T[:3,3],identical_matrix_bytes=True))
        sections[h]=dict(wrist=wr,tracks=sr,index=cr,ends=endpoint,pocket=pc,shoe_bond_mm3=common(stem,native),
                         old_shoe_removed_mm3=vol(removed),J=J,axles=AXLES,
                         installed_owner_volumes={n:bits(m) for n,m in own.items()})
        print("ISSUE",kind,h,"one body each (opened host retains 3 original islands)",[(n,round(vol(m),4)) for n,m in own.items()],
              "unchanged endpoint bytes, physical wrist slots, captive tracks & variable jaws",flush=True)
    put(dest/"issue.json",dict(WB6=[str(WB/"issued.json"),WB_SHA],W_diagnostic_only=[str(WSTUDY),W_SHA],
            closure=[str(clmap),sha(clmap)],kind=kind,owners=owners,gauges=masks,construction=sections,
            stations={h:stations(h,kind) for h in "RL"},cam_tool_only=[(c,*toolband(c)) for c in CT],
            nominal_capture=CAPTURE,raw_input_deg=INPUT,Wi_g=86,clamp=False,units="canonical +|WS|, mm",
            use="diagnostic nominal carriage centreline, never an exclusion or an installed load receipt",
            generator_sha=sha(Path(__file__)),slice=False))


if __name__=="__main__":
    issue(*sys.argv[1:])
