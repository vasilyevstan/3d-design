"""AM39–41 and C09b: travel provenance, full replay and physical fault slices."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shapely as sh

import upright_paths as P
import upright_travel as T


def read(p):
    return json.loads(p.read_text())


def band(a):
    return 9.05<=a<=10.95


def agrees(data,measured):
    return all(abs(data[k]["angle"]-v["angle"])<=T.PARAMS["tolerance"] for k,v in measured.items())


def same_payload(cached,live):
    """Only the individual contact angles get AM41's .002° comparison tolerance.
    Require the remaining results, including level, both cut stops and the
    point witness, to reproduce exactly with the pinned solver and inputs.
    """
    if cached.keys()!=live.keys():
        return False
    for name,row in live.items():
        recorded=cached[name].copy()
        for key,*_ in T.combos():
            if key not in recorded or not agrees(recorded,{key:row[key]}):
                return False
            recorded[key]={**recorded[key],"angle":row[key]["angle"]}
        if recorded!=row:
            return False
    return True


def payload_gate(root,record,live,gate):
    cached=T.bound(root,record)
    matches=same_payload(cached,live)
    if not matches:
        raise ValueError("C09b: cached travel payload does not match full live replay")
    # Preserve the hashes. Exercise each fault in isolation as well as
    # the challenger's combined edit, through the production predicate.
    hand=live["body_3"]
    assert "-0.16,0.00,1" not in T.governing(hand)
    faults=[(("level","loaded_eye_ground"),.20),(("-0.16,0.00,1","angle"),.10),(("control1",),.50),
            (("level","loaded_eye_ground"),-.10),(("-0.16,0.00,1","angle"),.50)]
    def accepts(edits):
        changed=deepcopy(record)
        for path,delta in edits:
            obj=changed["units"]["body_3"]
            for key in path[:-1]:
                obj=obj[key]
            obj[path[-1]]+=delta
        return same_payload(T.bound(root,changed),live)
    results=[accepts([f]) for f in faults]+[accepts(faults[:3])]
    eye=hand["level"]["loaded_eye_ground"]
    non_governing=hand["-0.16,0.00,1"]["angle"]
    deletion=hand["control1"]
    gate("C09b full replay",matches,any(results),
         "36 body + 36 wing climb/down samples + 24 rays at ≤ .002°; level, seat and stop removals live; "
         f"same hashes: eye {eye:.2f}→{eye+.20:.2f}, angle {non_governing:.5f}→{non_governing+.10:.5f}, "
         f"deletion {deletion:.5f}→{deletion+.50:.5f}; "
         f"eye −.10, non-governing angle +.50; accepted individually then first three together {results}")
    if any(results):
        raise ValueError("C09b: same-provenance mutation accepted")


def stance_gate(root,record,rows,gate):
    """A prior result may corroborate the fresh LP, never replace it."""
    def matches(result):
        T.bound(root,result)
        return len(rows)==32 and result.get("stance")==rows
    path=root/"c32a.json"
    if path.exists() and not matches(read(path)):
        raise ValueError("C09b: cached stance differs from live 32-case sweep")
    changed=deepcopy(record)
    changed["stance"][0]["fails"]=[] if rows[0]["fails"] else ["flipped"]
    accepted=matches(changed)
    gate("C09b stance",matches(record),accepted,"32 live LP rows; flip row 0 with unchanged hashes")
    if accepted:
        raise ValueError("C09b: flipped stance row accepted")


def mismatch(folder,record,key):
    try:
        T.bound(folder,record)
    except ValueError as e:
        return str(e)=="AM41 mismatch: "+key
    return False


def validate(root,meta,r,gate):
    record=read(root/"travel.json")
    cached=T.bound(root,record)
    if hashlib.sha256(r["gcode"].encode()).hexdigest()!=record["stream_sha256"]:
        raise ValueError("AM41: decoded roads are not from the bound stream")
    # No cached measurement supplies a certification input. Reject stale
    # sidecars even when their contents are about to be regenerated.
    original=Path(os.environ["C32_AONLY"])/root.name
    caches=("travel.json","deposition.json","roadcheck.json","c32a.json")
    for filename in caches:
        if (root/filename).exists():
            T.bound(root,read(root/filename))
    old_caches=[read(original/f) for f in caches]
    gate("AM44 provenance",all(mismatch(root,q,"stream_sha256") for q in old_caches),
         mismatch(root,record,"stream_sha256"),"e30eed55 stale: "+", ".join(caches)+"; metrics remeasured")
    travel=T.solve(meta,r)
    payload_gate(root,record,travel,gate)
    for name,row in travel.items():
        keys=T.governing(row)
        fresh={k:row[k] for k,*_ in T.combos()}
        stored=cached[name]
        altered={**stored,"0.00,0.07,1":{"angle":stored["0.00,0.07,1"]["angle"]+.01}}
        err=max(abs(stored[k]["angle"]-v["angle"]) for k,v in fresh.items())
        checks=row["convergence"]
        assert set(checks)==keys
        drift=max(abs(checks[k]["first"]-row[k]["angle"]) for k in keys)
        for sign,label in ((1,"climb"),(-1,"level_stop")):
            values=[row[k]["angle"] for k,v,u,s,g in T.combos() if s==sign and not g]
            assert len(values)==9 and row[label]==[min(values),max(values)]
            assert row["stand"+str(sign)]==row[f"ray0.00/{sign}"]
        witness=row["witness"]
        assert not witness["contact"] and abs(witness["theta"]-row["climb"][0]+.01)<1e-9
        witness_key=f'{witness["dv"]:.2f},{witness["du"]:.2f},1'
        assert witness["pitch"]==.001 and witness["threshold"]==0. and row[witness_key]["angle"]==row["climb"][0]
        assert all(abs(x["angle"]-x["clear"])<=.0001 for x in fresh.values())
        if name=="body_3":
            assert witness_key=="0.00,0.07,1"
        gate(name+" AM40/41 solve",agrees(stored,fresh) and drift<=.002,agrees(altered,fresh),
             f"{len(fresh)} live contacts, {len(keys)} governing, Δ {err:.8f}; 56/.004→64/.004 {drift:.8f}; "
             f".001 point at {witness['theta']:.8f} clear; +.01 stale angle")
        assert agrees(stored,fresh) and drift<=.002
    # Faults (a) and (b) use precisely the same independently sliced
    # archive: both its manifest and its extracted stream must be valid.
    deleted=root.parent/"blade"/root.name
    dm,dr=P.read(deleted)
    drec=read(deleted/"travel.json")
    bad=T.bound(deleted,drec)["body_3"]
    assert dm["cost"]["sha256"]==drec["stream_sha256"]
    assert meta["cost"]["sha256"]==record["stream_sha256"]
    assert dm["objects"]["body_3"]["variant"]["delete_post"]
    badfresh=T.replay(dr,"body_3",dm["objects"]["body_3"],{"0.00,0.00,1"},64,.004)
    assert agrees(bad,badfresh)
    over=badfresh["0.00,0.00,1"]["angle"]
    gate("AM41(a) stream",mismatch(deleted,record,"stream_sha256"),
         mismatch(deleted,drec,"stream_sha256"),f"{record['stream_sha256']} vs sliced deletion {drec['stream_sha256']}")
    gate("AM41(b) blade",band(travel["body_3"]["0.00,0.00,1"]["angle"]) and over>10.95,
         band(over),f"freshly sliced blade deletion, fresh travel and live solve {over:.8f} > 10.95")
    stale=read(root/"legacy-travel.json")
    assert stale["params"]["caps"]==6 and stale["params"]["step"]==.04
    gate("AM41(c) params",mismatch(root,stale,"params_sha"),mismatch(root,record,"params_sha"),
         f"old 6/.04 {stale['params_sha']} vs current {record['params_sha']}")
    oldmeta,oldr=P.read(original)
    old=read(original/"travel.json")
    parser_fault={**record,"parser_blob_sha":{**record["parser_blob_sha"],"c32a.py":"0"*40}}
    gate("AM41(d) stale",mismatch(root,old,"stream_sha256") and mismatch(root,parser_fault,"parser_blob_sha"),
         mismatch(root,record,"stream_sha256"),f"e30eed55 travel and changed parser rejected; {record['parser_blob_sha']}")
    # Delta zero is the actual archived slice. Check both a full strip
    # solve and the precise challenger point witness on that real deposit.
    p=oldmeta["objects"]["body_3"]
    (l,t),_,_,_=P.sections(oldr,"body_3",p,caps=64)
    cz=p["hp"]+p["pz"]
    pair=T.combine(l,t,cz,0,.004)
    early=T.sweep(pair,.07,cache={})["angle"]
    pin,rest=T.combine(l,t,cz,0,.001,True,8.998)
    drop=T.limits(pin,8.998,.07)[1]
    hit=T.collision(rest[:,abs(rest[8]+.054)<1e-9],8.998,drop,.07)
    gate("AM39 e30eed55 / δ=0",hit is not None and early<9.05,band(early),
         f"{early:.8f}; point 8.998 drop {drop:.9f} area {hit['area']:.12g}, v {hit['rect'][8]:.4f}")
    # C05's 1.21609 mm³ is the 13-course volume in the original six-cap
    # definition. Solve on the refined sections after the same cut.
    q=sh.box(1.5,-.9,3.,.9)
    (_,coarse),_,_,_=P.sections(oldr,"body_3",p)
    vol=sum(a.intersection(q).area*.16 for z,a in coarse.items() if z>5.32)
    removed={z:a.difference(q) if z>5.32 else a for z,a in t.items()}
    angle=T.sweep(T.combine(l,removed,cz,0,.004),cache={})["angle"]
    def blade_volume(data,info):
        (_,truck),_,_,_=P.sections(data,"body_3",info["objects"]["body_3"])
        return sum(a.intersection(q).area*.16 for z,a in truck.items() if z>5.32)
    assert abs(blade_volume(r,meta)-vol)<1e-7 and blade_volume(dr,dm)==0.
    gate("AM39 post deletion",round(vol,5)==1.21609 and angle>10.95,band(angle),
         f"{vol:.8f} mm³; centred-play hanging angle {angle:.8f}, local .50 beyond checked separately")
    return travel
