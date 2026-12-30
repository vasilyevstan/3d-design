"""Installed-mm support masks shared by slice_c31 and the C34 archived-CAD replay."""
import math

import numpy as np

import c30geo as G
import c31geo as C


def stand(geo):
    for key in ("stand31", "stand30"):
        if key not in geo:
            continue
        s = geo[key]
        a = math.radians(-s["pitch_deg"])
        R = ((math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a)))
        hx, hy = s["socket_half"]
        d = s["lead"] + .3
        sock = G.box(-hx-d, hx+d, -hy-d, hy+d, s["socket_q"][0], s["socket_q"][2]+.3)
        return sock.transform(tuple(row + (x,) for row, x in zip(R, s["pivot"]))), key
    raise ValueError("C34 requires stand31 or stand30")


def pair(x0, x1, a, b, z0, z1):
    return [G.box(x0, x1, -b, -a, z0, z1), G.box(x0, x1, a, b, z0, z1)]


def windows(zb):
    return pair(128.50, 252., 20., 67., zb-1., 33.60)


def wing_inpart(name, fv):
    """L2: the key walls, not the lower shoulder cutter in open air."""
    u = C.unit_info(name)
    seat = u["Z0"] + u["H"]
    hole = C.socket_cut(name)[0].trim_by_plane((0,0,1),seat)
    b = np.array(hole.bounding_box())
    # Confirm both ends of all four vertical edges in the installed STL.
    points = fv[np.all((fv>=b[:3]-.002)&(fv<=b[3:]+.002),axis=1)]
    corners = np.array([[x,y,z] for x in b[::3] for y in b[1::3] for z in b[2::3]])
    assert np.max(np.min(np.linalg.norm(points[:,None]-corners,axis=2),axis=0))<=.002
    assert abs(points[:,2].min()-seat)<=.002
    return hole


def wing_registered(name, box):
    y = (-37.015,-33.215) if name=="Gear_L_Wing" else (33.215,37.015)
    expected = (195.606,y[0],18.846,201.195,y[1],23.105)
    return np.max(np.abs(np.asarray(box)-expected))<=.002


MAINS = ("Gear_L_Wing","Gear_R_Wing")


def pad_box(bounds, extra, bottom, top):
    x0,y0,_,x1,y1,_ = bounds
    return G.box(x0-extra,x1+extra,y0-extra,y1+extra,bottom,top)


def ring_gate(rings,inpart):
    """Check the deposit masks in installed XY, independently of vertex ordering."""
    from scipy.spatial import cKDTree
    def vertices(m):
        return np.array(m.to_mesh64().vert_properties)[:,:3]
    left,right = map(vertices,rings)
    right = right*[1,-1,1]
    mirror = max(cKDTree(a).query(b)[0].max() for a,b in ((left,right),(right,left)))
    good,stats = mirror<=.002,[]
    for name,ring in zip(MAINS,rings,strict=True):
        b = inpart[name]
        assert wing_registered(name,b)
        solid = pad_box(b,0,b[2],b[5])
        overlap = abs((solid ^ ring).volume())
        area = ring.volume()/2.30
        # Section the actual hole: an outer-only solid cannot supply a gap.
        loops = list(ring.slice(19.5).to_polygons())
        gaps = np.zeros(4)
        if len(loops)==2:
            inner = min(map(np.asarray,loops),key=lambda xy:np.prod(np.ptp(xy,axis=0)))
            gaps = np.maximum(0,np.r_[b[:2]-inner.min(0),inner.max(0)-b[3:5]])
        good &= bool(overlap==0. and min(gaps)>=.498 and abs(area-61.6)<=.05)
        stats.append((float(overlap),gaps.round(6).tolist(),round(area,5)))
    return bool(good),stats,float(mirror)


def padring(inpart):
    outs = [pad_box(inpart[n],2.50,18.20,20.50) for n in MAINS]
    rings = [outer-pad_box(inpart[n],.50,18.20,20.50) for n,outer in zip(MAINS,outs)]
    ok,stats,mirror = ring_gate(rings,inpart)
    full,a,_ = ring_gate(outs,inpart)
    shifted,b,_ = ring_gate([q.translate((.60,0,0)) for q in rings],inpart)
    assert ok and not full and not shifted, (stats,mirror,a,b)
    assert all(row[0]>0 for row in a) and all(min(row[1])==0 for row in b)
    print(f"GATE G-RING PASS overlap, four gaps, area {stats} mirror {mirror:.9g}; "
          f"NEGATIVE CONTROL OK full overlap {a[0][0]:.6f}; +.60 X gap {min(b[0][1]):.3f}")
    return rings


def fore(fv, zb, key_extension, socket, opened, inpart=None):
    """Cut only the original broad block. Keep the key exception and all local exclusions."""
    x0, x1 = fv[:, 0].min()-1, fv[:, 0].max()+1
    ym = np.abs(fv[:, 1]).max()+1
    slab = G.box(x0, x1, -ym, ym, zb, fv[:, 2].max()+1)
    slab -= G.box(G.X_CUT+.2, G.X_CUT+19+key_extension, G.KEY_Y-.7, G.KEY_Y+.7,
                  zb-1, G.KEY_Z-G.KEY_H/2+.35)
    if opened:
        assert abs(ym-67.) < 1e-4 and abs(zb-17.66575) < 1e-7
        for window in windows(zb):
            slab -= window
    blk, sockets = [slab], {}
    for name in G.UNITS:
        b = C.socket_cut(name)[0].bounding_box()
        sockets[name] = [round(float(t), 4) for t in b]
        if opened and inpart is not None and name.endswith("_Wing"):
            b = wing_inpart(name,fv).bounding_box()
        blk.append(G.box(b[0]-.3, b[3]+.3, b[1]-.3, b[4]+.3, b[2]-.65, b[5]+.05))
        if opened and inpart is not None and name.endswith("_Wing"):
            bounds = list(blk[-1].bounding_box())
            assert wing_registered(name,bounds)
            assert not wing_registered(name,blk[-1].translate((.02,0,0)).bounding_box())
            inpart[name] = bounds
            print("GATE L2 wing_socket_inpart",name,"PASS",bounds,"NEGATIVE CONTROL OK +.02 X")
    if opened and inpart is not None:
        assert set(inpart)=={"Gear_L_Wing","Gear_R_Wing"}
    blk.extend([socket, G.box(-G.S, 10*G.S, -15*G.S, 15*G.S, 0., 40*G.S)])
    if opened:
        blk.extend(pair(177., 197.20, 55.20, 67., 27., 32.30))
    return G.union(blk), sockets
