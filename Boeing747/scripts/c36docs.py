"""Verify the installed C36 kit against the selected paths, measurements and owner instructions."""
import json
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import c31pack as pack
from c33docs import MODEL, brand, data, flat, gate, hashes, links, sha
from c35docs import fit_result, claims, cell
from c35kit import CFG, RELS, SEQ, stripped
from c36kit import (BASE_ID, BASE_JOB, FIGURES, HELD, LIMITS, OMITTED, ORDER, PINS, PROOF,
                    QUANTITIES, accepted)

PRINT = "c3fa3b81c20d51dacbea51e5fe2cda0cfd0dbbfe55748e955c2d0e8d2aae94a4"
MED = ("On P1 inspect the rear keel X239–263, both fairing cheeks, chin and white transition apron. "
       "On P2 inspect the first skin just aft of the seam, under the aft belly and tailcone, "
       "and around the exhaust. Inspect the four wing tab heels on PW-R, the four fan faces on PE, "
       "the main-truck undersides on PJ-T32 and both external belly faces on PJ-S31. "
       "Send a photo of any loose strands, ridges or removal scars.")
HOLD = "Wait for the owner's photos of all three proofs before starting P1, P2, PW-L or PE."
CONE = "tailcone underside X ≥ 360 (bed Z19.46–35.30), especially S2 at X367.5–376.1 near Z23."


def previous(path):
    return subprocess.check_output(["git","--no-pager","show",BASE_ID+":Boeing747/"+path],
                                   cwd=MODEL).decode()


def inventory(src,log):
    files = src["files"]
    expected = {"Boeing747.gcode.3mf","Boeing747.blend",*("views/"+f for f in FIGURES),
                *("data/"+k+".json" for k in ("geometry","sha256","pack_manifest","c36-ledger","c36-gates"))}
    assert set(files)==expected and src["base"]==BASE_ID and src["base_pack_sha256"]==BASE_JOB
    live = {n:sha(MODEL/n) for n in expected}
    gate("files",live==files,[{**live,k:"fault"}==files for k in files])
    cam = src["cameras"]
    gate("matched P2",cam["C35-P2"]==cam["C36-P2"],
         [cam["C35-P2"]==dict(cam["C36-P2"],width=300)])
    old = json.loads(previous("data/sha256.json"))["installed"]
    inventory = data("sha256")
    fixed = {k:v for k,v in old.items() if k!="Fuselage_Aft_1_Alloy.stl"}
    pins = inventory["installed"]
    assert len(fixed)==86 and inventory["frozen"]==fixed
    assert set(pins)-set(old)=={"Tail_R_1_Alloy.stl","Tail_L_1_Alloy.stl"}
    assert {k:v for k,v in old.items() if pins.get(k)==v}==fixed
    actual = hashes(MODEL/"stl")
    gate("STLs",len(actual)==src["stl_count"]==89 and actual==pins,
         [{**actual,n:"fault"}==pins for n in pins])
    def complete(groups):
        return (accepted({k:v for k,v in groups.items() if k!="pack"})
                and len(groups.get("pack",{}).get("lines",[]))==3
                and all(" PASS / NEGATIVE CONTROL OK:" in s for s in groups["pack"]["lines"]))
    bad = {k:dict(v,lines=["FAIL"]+v["lines"][1:]) for k,v in log.items()}
    gate("evidence",complete(log),[complete({**log,k:bad[k]}) for k in log]+
         [complete({j:r for j,r in log.items() if j!=k}) for k in log])


def streams(src,ledger,log):
    job, = MODEL.glob("*.gcode.3mf")
    blend, = MODEL.glob("*.blend")
    meta = data("pack_manifest")
    old = json.loads(previous("data/pack_manifest.json"))
    assert meta["pack"]==job.name and meta["gates_ok"] and not meta["controls_broken"]
    assert meta["pack_sha256"]==src["pack_sha256"]==src["files"][job.name]==PRINT
    assert meta["blend_sha256"]==src["blend_sha256"]==src["files"][blend.name]
    assert meta["physical"]==src["physical"]==ledger["physical"]=="NOT PASS"
    assert meta["selection"]=="L8b" and old["pack_sha256"]==BASE_JOB
    assert src["gear"]==data("c35-manifest")["gear"]
    assert tuple(src["plate_order"])==ORDER==tuple(ledger["plates"])
    assert src["kit_indices"]==list(range(1,9)) and src["proof_indices"]==[9,10,11]
    assert src["frozen_streams"]==HELD
    with ZipFile(job) as z:
        assert stripped(job) and z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        cfg = ET.fromstring(z.read(CFG))
        labels = [{m.get("key"):m.get("value") for m in p.findall("metadata")} for p in cfg.findall("plate")]
        assert [(p["plater_id"],p["plater_name"],p["gcode_file"]) for p in labels]==[
            (str(i),n,f"Metadata/plate_{i}.gcode") for i,n in enumerate(ORDER,1)]
        assert all(v in z.namelist() for p in labels for k,v in p.items() if k.endswith("_file"))
        assert set(json.loads(z.read(SEQ)))=={f"plate_{i}" for i in range(1,len(ORDER)+1)}
        assert [r.get("Target") for r in ET.fromstring(z.read(RELS))]==["/"+p["gcode_file"] for p in labels]
    live = pack.read_plates(job)
    rows = pack.manifest_of(live)
    pins = {**PINS, **{n:old["plates"][str(k)]["sha256"] for n,k in HELD.items()}}
    assert len(live)==11 and set(pins)==set(ORDER)
    assert pins["P1"]=="90694a13aeb1b762f60f9b21582921fb073a0a38a0abe639d6b698206fd64a72"
    for i,n in enumerate(ORDER,1):
        r,h = ledger["plates"][n],live[i]["h"]
        rows[i].update(name=n,changes=h["changes"])
        assert live[i]["md5_ok"] and r["index"]==i and r["source_index"]==HELD.get(n,1)
        assert r["grams_by_used_slot"]==h["slots"] and r["sha256"]==pins[n]
        assert all(r[k]==h[k] for k in ("layers","max_z","seconds","grams","changes","sha256"))
        assert r["seeded"]==rows[i]["seeded"]
        if n in PINS:
            assert log[n]["stream"]==pins[n] and r["recipe"]["plate"]==n
    record = {int(k):v for k,v in meta["plates"].items()}
    gate("streams",rows==record,[{**rows,i:{**v,"sha256":"fault"}}==record for i,v in rows.items()])
    for name,count in (("kit",8),("all_plates",len(ORDER))):
        total = {k:round(sum(rows[i][k] for i in range(1,count+1)),2) for k in QUANTITIES}
        gate(name,total==meta[name]==ledger[name],[{**total,k:total[k]+1}==meta[name] for k in total])
    prior = json.loads(previous("data/c35-ledger.json"))
    limits = {**{n:prior["caps_seconds_grams_seeded"][n] for n in HELD},
              **{k:list(v) for k,v in LIMITS.items() if k not in OMITTED}}
    assert limits==ledger["caps_seconds_grams_seeded"]
    for n,cap in limits.items():
        p = ledger[n] if n=="kit" else ledger["plates"][n]
        assert all(v is None or p[k]<=v for k,v in zip(("seconds","grams","seeded"),cap,strict=True))


def costs(doc,d,review=False):
    cells = [list(map(str.strip,l.strip("|").split("|"))) for l in doc.splitlines()
             if l.startswith("| ") and l.count("|")== (4 if review else 10)]
    names = [*d["plates"],"Kit","All eleven"]
    if review:
        names = [n for n in names if n not in HELD or n=="P1"]
        cells = [r for r in cells if r[0] in names or r[0] in OMITTED]
    else:
        cells = cells[2:]
        if tuple(r[0] for r in cells[:len(PROOF)])!=PROOF:
            return False
    if sorted(r[0] for r in cells)!=sorted(names):
        return False
    for n,*values in cells:
        r = d["kit"] if n=="Kit" else d["all_plates"] if n=="All eleven" else d["plates"][n]
        elapsed,grams,counts = pack.L.hms(r["seconds"]),f'{r["grams"]:.2f}',f'{r["changes"]} / {r["seeded"]}'
        pin = "`"+r.get("sha256",PRINT)+"`"
        if review:
            if values!=[f"{elapsed} / {grams} / {counts}","Plates 1–8 of the archive below" if n=="Kit" else pin]:
                return False
        else:
            if n in d["plates"] and not values[0].startswith(f'Plate {r["index"]}:'):
                return False
            cap = "Kit and proofs capped separately"
            if n!="All eleven":
                t,g,s = d["caps_seconds_grams_seeded"]["kit" if n=="Kit" else n]
                stamp = pack.L.hms(t) if t%60 else pack.L.hms(t)[:-3]
                cap = f"{stamp} / {g if g is not None else '—'} / {s}"
            if values[2:]!=[elapsed,grams+" g",counts,cap,"NOT PASS",pin]:
                return False
    return True


def selection(d,log):
    """Bind the C08 claims to this archive, not the rejected twelve-plate kit."""
    prior = json.loads(previous("data/c35-ledger.json"))
    pb = log["PB-C36"]
    recipe = d["plates"]["PB-C36"]["recipe"]
    assert recipe["trial"]=="corrected" and not recipe["layout"]["strips"]
    assert recipe["layout"]["settings"]==prior["plates"]["P1"]["recipe"]["settings"]
    assert len(recipe["profile"])==8 and "pad" not in recipe["layout"]
    assert set(d["omitted"])==set(OMITTED)
    omitted = d["omitted"]["PC-T"]
    pc = omitted["gates"]
    assert pc["stream"]==omitted["cost"]["sha256"]==OMITTED["PC-T"]
    assert omitted["inspection"]=="P2" and pc["projection"]>=300
    assert {s.split(" FAIL ")[0] for s in pc["lines"] if " FAIL " in s}=={
        "GATE G3 PC-T grid","GATE G3 PC-T S2 grid"}
    def correct(packed,belly,cone):
        return ("PC-T" not in packed and "PB-C36" in packed and
                belly["retained"] and belly["actual"]==belly["expected"] and
                len(belly["actual"])==belly["common"]==46 and belly["actual"][-1]==5.04 and
                cone["retained"] and len(cone["actual"])==101 and len(cone["expected"])==100 and
                len(set(cone["expected"])&set(cone["actual"]))==cone["common"]==3 and
                23.06 in cone["expected"] and 23.06 not in cone["actual"] and 23.02 in cone["actual"])
    b,c = pb["grid"],pc["grid"]
    gate("L8b occupied heights / exclusion",correct(ORDER,b,c),[
        correct((*ORDER,"PC-T"),b,c), correct(ORDER,dict(b,retained=False),c),
        correct(ORDER,dict(b,actual=b["actual"][1:]),c),correct(ORDER,b,dict(c,actual=c["expected"]))])
    layout = d["plates"]["P2"]["recipe"]["layout"]
    assert layout["settings"]=={"support_interface_spacing":"0"}
    assert layout["effective_support"]["support_interface_top_layers"]=="2"
    assert [v["key"] for v in layout["strips"]]==["S1","S2"] and "pad" not in layout
    assert len(layout["strips"][0]["terraces"])==13
    assert len(log["seam"]["grid"])==412
    v = log["P2"]
    record = v["comparison"]
    rows = v["inspection"]["intervals"]
    def clean(intervals):
        return (len(intervals)==record["intervals"]==186 and
                all(not x["new"] and not x["grew"] and
                    (x["open_rays"]==0 or (x["length"]<=5 if x["old"] is None
                     else x["length"]-x["old"]<=.05)) for x in intervals))
    assert record["queries"]==548 and not record["new"] and not record["growth"]
    assert len(record["negative"])==4 and min(record["negative"])>5.
    assert record["maximum"]==max((x for x in rows if x["delta"] is not None and x["open_rays"]!=0),
                                 key=lambda x:x["delta"])
    gate("L8 intervals",clean(rows),[clean(rows[1:]),
         clean([dict(rows[0],old=None,length=8.,open_rays=9),*rows[1:]]),
         clean([dict(rows[0],length=rows[0]["old"]+.2,open_rays=9),*rows[1:]])])


def owner_claims(text,review,log):
    """Check the same instructions across both documents, including appended contradictions."""
    pt = list(log["PT"]["results"].values())
    contact = min(x["contact"] for x in pt)*100
    stance = min(x["part"] for x in pt)
    assert contact>=90 and stance>=2 and min(x["total"] for x in pt)>=2
    p = log["P2"]
    info = p["inspection"]
    area = sum(v["stock"] for v in info["contact"]["S1"]["courses"].values())
    assert area>0
    s1,s2 = (p["strips"][k] for k in ("S1","S2"))
    assert all(abs(s["air"]-.24)<1.e-6 and s["skin"]["whole_air"]==0 for s in (s1,s2))
    assert all(d["zero_air_native_mm"]==d["zero_air_stock_mm"]==0 for d in info["contact"].values())
    air = f'{s2["air"]:.2f} mm nominal air'
    native = (f'Native support touches {info["contact"]["S2"]["zero_air_native_mm"]:.2f} mm '
              f'of the {s2["skin"]["axis_len"]:.2f} mm S2 path at zero gap.')
    metrics = (f"Sliced brim touches ≥ {contact:.2f}% of each outer root perimeter. "
               f"Static margin ≥ +{stance:.3f} mm even excluding brim mass.")
    spans = []
    for z in (9.62,15.14,22.82):
        length = max(r["length"] for r in info["intervals"] if r["z"]==z)
        spans.append(f"Z{z} ({length:.2f} mm)")
    st = f"{spans[0]}, {spans[1]} and {spans[2]}"
    pb = log["PB-C36"]
    assert pb["keel"]["skin_hit"]==pb["axis"] and pb["keel"]["backed"]==0
    curve = f'{pb["axis"]:.2f} mm of the {info["keel_length"]:.2f} mm P1 path'
    assert info["rear"]["whole_bead_air"]==0
    rear = f'{info["rear"]["axis_air_direct"]:.2f} mm'
    shared = (HOLD,MED,CONE,air,native,st,curve,rear)
    assembly = ("**Slide the groove onto the rib** straight toward the sloping face. "
                "The ends are closed: do not slide along the rib.")
    # Presence alone is insufficient: instructions can contradict a valid paragraph.
    forbidden = re.compile(
        r"\bwithout (?:the |any )?(?:proof |owner['’]s )?photos?\b|"
        r"\b(?:P1|P2|PW-L|PE)\b[^.!?]{0,45}\b(?:launch(?:ed)?|print(?:ed)?|start(?:ed)?) (?:now|immediately)\b|"
        r"\b(?:launch|print|start) (?:P1|P2|PW-L|PE) (?:now|immediately|first|before (?:the |any )?proofs?)\b|"
        r"\b(?:insert|add|fit|use|slide|install|glue|print|needs?|requires?) (?:a |the )?(?:loose|separate) (?:key|spar|rib)\b|"
        r"\bscar[- ]free\b|\b(?:without scars|will not scar|cannot scar|never scars|no risk of scars)\b|"
        r"\b(?:guarantees?|guaranteed)\b[^.]{0,70}\b(?:removal|adhesion|stability|stable|finish)\b|"
        r"\b(?:print|start|run) PC-T\b|\b(?:0\.90|\.90) mm (?:nominal )?(?:air|stock gap)\b",re.I)
    def valid(a,b):
        a,b = flat(a),flat(b)
        return (not forbidden.search(a+" "+b) and all(k in a and k in b for k in shared)
                and metrics in b and assembly in a and "No loose key." in a
                and "integral chordwise V-rib" in b and "**No PC-T plate.**" in a
                and "Exclude PC-T and inspect P2 itself." in b
                and f"{area:.3f} mm² summed over courses" in b
                and "Check for scars when removing both strips." in a
                and "Check the first skin around X177–197" in a and "not the actual interface footprint" in a)
    a,b = flat(text),flat(review)
    for name,bad in (("body without photos","P2 may be launched now, without proof photos."),
                     ("loose key","Insert a loose key into the stabilizer."),
                     ("scar promise","We guarantee scar-free removal.")):
        gate("C08 "+name,valid(a,b),[valid(a+" "+bad,b),valid(a,b+" "+bad)])
    gate("C08 false PT contact / stance",valid(a,b),[
        valid(a,b.replace(f"{contact:.2f}%","10.00%")),
        valid(a,b.replace(f"+{stance:.3f}","+0.269"))])
    for label,old,new in (("C08 MED inspection list",MED,""),("C08 0.90 mm air",air,"0.90 mm nominal air"),
                          ("L8b P2 inspection",CONE,""),("L8b local gap",native,""),
                          ("L8b crop",curve,"whole keel"),("L8 reversion",rear,"24.34 mm"),
                          ("L8 residuals",st,"no remaining spans")):
        gate(label,valid(a,b),[valid(a.replace(old,new),b),valid(a,b.replace(old,new))])


def mutations(text,review,d,log):
    def check(name,doc,valid,old,new):
        bad = doc.replace(old,new,1)
        assert bad!=doc,name
        gate(name,valid(doc),[valid(bad)])
    plates = d["plates"]
    assert tuple(d["proof_order"])==PROOF and d["after_photos"]==["P1","P2","PW-L","PE"]
    def mention(n):
        p = plates[n]
        h,m = divmod((p["seconds"]+30)//60,60)
        return f'{n} ({"plate " if n=="PW-R" else ""}{p["index"]}, {h}:{m:02})'
    a,b,c = map(mention,PROOF)
    lead = f'**Print {a.replace(" ("," first (")}, then {b} and {c}.**'
    hold = "**"+HOLD+"**"
    def order(doc):
        steps = re.findall(r"^\d+\. \*\*([A-Z0-9-]+) ",doc.partition("## Plates")[0],re.M)
        return (doc.split("\n\n")[1].splitlines()[:2]==[lead,hold] and tuple(steps)==PROOF
                and not re.search(r"\b(?:start|print) (?:P1|P2|PW-L|PE) (?:first|before (?:any|either|the|photos))",doc,re.I))
    check("V2 P1 before photos",text,order,"A clean preview","Start P1 before either photo. A clean preview")
    check("reversed proofs",text,order,b+" and "+c,c+" and "+b)
    check("P2 released early",text,order,hold,"Start P2 before the photos.")
    def honest(doc):
        return ("measured gap of 0.222 mm and cannot be credited for stability" in flat(doc)
                and not re.search(r"\b(?:guarantees?|guaranteed)\b[^.]*\b(?:stability|stable)\b",doc,re.I))
    check("V2 zero-gap guarantee",review,honest,"measured gap of 0.222 mm",
          "zero gap and guarantees a stable wing")
    roof = "≥0.38571 mm roof spare"
    assert roof in fit_result(data("c35-gates"))
    check("V2 roof 9.38571",review,lambda t:roof in t,roof,"≥9.38571 mm roof spare")
    recipe = "Root down, 0.16 mm after 0.20 first; 10 mm brim, trees at four tab starts, lamp tower"
    check("V2 40 mm brim",text,lambda t:all(cell(t,k,3,recipe) for k in ("PW-R","PW-L")),
          "10 mm brim, trees","40 mm brim, trees")
    check("PT brim",text,lambda t:"8 mm outer brim, zero gap" in t,"8 mm outer brim","12 mm outer brim")
    check("PB-C36 +1 hour",text,lambda t:costs(t,d),"0:37:24","1:37:24")
    check("omitted PC-T claimed",text,lambda t:costs(t,d),"| PB-C36 |","| PC-T |")
    check("P2 stale stream",text,lambda t:costs(t,d),PINS["P2"],"b04585c0")
    check("tail assembly",text,lambda t:"Slide the groove onto the rib" in t,
          "Slide the groove onto the rib","Insert a loose key")
    for doc,name,review_mode in ((text,"README",False),(review,"REVIEW",True)):
        gate(name+" costs / caps / SHA",costs(doc,d,review_mode),
             [costs(doc.replace(val,"?"),d,review_mode) for val in
              [*PINS.values(),plates["P1"]["sha256"],PRINT,"884 / 890",f'{d["kit"]["grams"]:.2f}']])
    def physical(s):
        return ("Physical status: NOT PASS" in s and not re.search(r"physical (?:status: )?PASS",s,re.I))
    gate("physical",physical(text) and physical(review),[physical(text+" Physical PASS"),physical("Physical status: PASS")])
    joint = data("geometry")["c36"]["hands"]
    assert joint==log["tail"]["results"]["rib"]
    assert all(min(v["wall"]+v["mouth"])>=.90 and min(v["stand_off"])>=.50 for v in joint.values())
    inv = log["seam"]["inventory"]
    assert inv["n"]==inv["n_exp"]==816 and inv["ok"]
    band = f'{inv["min"]:.4f}–{inv["max"]:.4f} mm'
    check("J1 fit",review,lambda t:band in t,band,"0.0606 mm")
    owner_claims(text,review,log)
    common = [BASE_ID[:7],"data/c36-gates.json","data/c36-ledger.json","data/c36-manifest.json",
              "data/pack_manifest.json",band,*("views/"+n for n in FIGURES),
              f'{log["controls"]["values"]["keel"]:.2f} mm', "X177–197", "Z1.04"]
    claims("README",text,common+["1:160 kit (C36)","Do not re-slice","**eleven plates**",
           *[f'{n}: {plates[n]["layers"]} layers' for n in PROOF],
           "At about 40, 80 and 120 mm","During the top 30 mm","brim lifts off cleanly",
           "Two failures = STOP","X176–218","thin film of glue","down and inboard at 45°",
           "C03 T6","C03 T7","T6-N","T-Q","K-6","print PJ-T32 (plate 10)","print plate 11",
           "Print P1 before P2.", "no keel cap","46/46 occupied heights through Z5.04",
           "<path-to-venv>/bin/python -B Boeing747/scripts/c36docs.py"])
    p = log["P2"]
    diff = p["comparison"]
    claims("REVIEW",review,common+["A1",*["L7"+x+":" for x in ("","a","b","c","d")],
           *["L8"+x+":" for x in ("","a","b")],*[f"G{i} " for i in range(1,8)],
           "PW-R → PT → PB-C36.**", "816/816","0.097266 mm","3.008 mm² off-axis",
           "PC-T matched only 3/100", "5.29/24.28 mm","0.30 mm air", "1.46 mm wholly open",
           f'{diff["queries"]} exact queries, {diff["intervals"]} intervals',
           f'Maximum growth {diff["maximum"]["delta"]:+.6f} mm',
           f'{p["width"]["old"]:.6f} → {p["width"]["current"]:.6f} mm',
           f'S1 at Z9.38: {p["strips"]["S1"]["before"]["whole_air"]:.2f} → 0 mm',
           f'S2 at Z23.06: {p["strips"]["S2"]["before"]["whole_air"]:.2f} → 0 mm',
           f'Median native pitch {p["regions"]["Aft belly"]["interface_pitch"][2]:.3f} mm',
           *(f"{v:.4f}" for v in diff["negative"])])


def main():
    src,d,log = map(data,("c36-manifest","c36-ledger","c36-gates"))
    inventory(src,log)
    streams(src,d,log)
    selection(d,log)
    text = (MODEL/"README.md").read_text()
    current,sep,past = (MODEL/"REVIEW.md").read_text().partition("## Candidate 35 — ")
    old = previous("REVIEW.md")
    assert sep and current.count("## Candidate 36 — ")==1
    gate("review history",old.endswith(sep+past),[old.endswith(sep+past+"edit")])
    mutations(text,current,d,log)
    gate("links",links(text,current),[links(text+" [broken](missing.3mf)",current)])
    gate("brand",brand(text,current),[brand("Evergreen "+text,current)])
    print(f"C36 DOCS PASS: {PRINT}; 89 STLs, 11 plates; physical NOT PASS")


if __name__=="__main__":
    main()
