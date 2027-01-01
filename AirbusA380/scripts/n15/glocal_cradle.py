"""G-LOCAL-N (cradle build, A13.1/A15.5 step 1): the aircraft mesh of the P1F project is unchanged by belly_cradle().
Reads SRC (p1f/m-padp/fore.3mf) and DST (cradle project). PASS iff
  - every <object> of SRC's object_1.model is byte-identical in DST (triangles removed 0 / added 0 on the aircraft),
  - Metadata/project_settings.config is byte-identical,
  - every SRC <object>/<part> block in model_settings.config is byte-identical in DST,
  - every new DST object is a Belly-cradle-<n> part (no other addition).
Usage: glocal_cradle.py SRC.3mf DST.3mf [--plant-aircraft]   (--plant: flips one vertex digit of the first SRC object in DST: must FAIL)"""
import sys, re, zipfile, hashlib
def objs(txt):
    return {m.group(1): m.group(0) for m in re.finditer(r'<object id="(\d+)".*?</object>', txt, re.S)}
def blocks(txt):
    return {m.group(1): m.group(0) for m in re.finditer(r'<object id="(\d+)">.*?</object>', txt, re.S)}
a = sys.argv[1:]; src, dst = a[0], a[1]; plant = "--plant-aircraft" in a
zs, zd = zipfile.ZipFile(src), zipfile.ZipFile(dst)
os_ = objs(zs.read("3D/Objects/object_1.model").decode()); od = objs(zd.read("3D/Objects/object_1.model").decode())
if plant:
    k = sorted(os_, key=int)[0]; t = od[k]; i = t.index('<vertex x="') + 11
    od[k] = t[:i] + ("1" if t[i] != "1" else "2") + t[i + 1:]
rem = [k for k in os_ if k not in od]; chg = [k for k in os_ if k in od and od[k] != os_[k]]; add = [k for k in od if k not in os_]
ntri = lambda t: t.count("<triangle ")
tri_rem = sum(ntri(os_[k]) for k in rem + chg); tri_add = sum(ntri(od[k]) for k in chg)
ps = zs.read("Metadata/project_settings.config") == zd.read("Metadata/project_settings.config")
MS, MD = zs.read("Metadata/model_settings.config").decode(), zd.read("Metadata/model_settings.config").decode()
parts = lambda t: {m.group(1): m.group(0) for m in re.finditer(r'<part id="(\d+)".*?</part>', t, re.S)}
strip = lambda t: re.sub(r'<part id="\d+".*?</part>\s*', '', t, flags=re.S)
ps_, pd_ = parts(MS), parts(MD)
msc = [k for k in ps_ if pd_.get(k) != ps_[k]] + (["non-part lines"] if strip(MS) != strip(MD) else [])   # SRC part blocks + every non-part line
newnames = [re.search(r'key="name" value="([^"]+)"', pd_[k]).group(1) for k in pd_ if k not in ps_]
other_new = [n for n in newnames if not re.fullmatch(r"Belly-cradle-\d+", n)]
ok = not rem and not chg and ps and not msc and not other_new
print("G-LOCAL-N %s: SRC %s objects %d (%s), DST objects %d; aircraft objects removed %d / changed %d (triangles removed %d / added %d); "
      "project_settings identical %s; SRC model_settings part blocks / non-part lines changed %d; new objects %s %s; non-cradle new part names %s"
      % ("PASS" if ok else "FAIL", src, len(os_), hashlib.sha256(zs.read("3D/Objects/object_1.model")).hexdigest()[:8], len(od), len(rem), len(chg),
         tri_rem, tri_add, ps, len(msc), add, newnames, other_new))
if plant: print("CONTROL C-GLOCAL-VERTEX:", "fails the gate as required: NEGATIVE CONTROL OK" if not ok else "PASSES -> CONTROL BROKEN")
