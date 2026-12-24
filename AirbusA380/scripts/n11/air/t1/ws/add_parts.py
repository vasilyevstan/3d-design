"""s1b: s1 (N10 staging + swapped meshes) plus the N11 support-blocker parts 6,7 (Blocker-TAIL, Blocker-SHROUD) copied from the
candidate staging, mesh shifted into the N10 local frame. The ONLY non-mesh difference vs N10 is these two support_blocker parts."""
import sys, zipfile, re, numpy as np
base, cand, out = sys.argv[1:4]; ids = sys.argv[4].split(","); sh = np.array([float(x) for x in sys.argv[5].split(",")])
ZA, ZB = zipfile.ZipFile(base), zipfile.ZipFile(cand)
om = ZA.read("3D/Objects/object_1.model").decode(); omb = ZB.read("3D/Objects/object_1.model").decode()
mm = ZA.read("3D/3dmodel.model").decode(); mmb = ZB.read("3D/3dmodel.model").decode()
ms = ZA.read("Metadata/model_settings.config").decode(); msb = ZB.read("Metadata/model_settings.config").decode()
for oid in ids:
    ob = re.search(r'  <object id="%s".*?</object>\n' % oid, omb, re.S).group(0)
    ob = re.sub(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', lambda m: 'x="%.6f" y="%.6f" z="%.6f"' % tuple(np.array(m.groups(), float) + sh), ob)
    om = om.replace(" </resources>", ob + " </resources>", 1)
    comp = re.search(r'\s*<component p:path="/3D/Objects/object_1.model" objectid="%s"[^>]*/>' % oid, mmb).group(0)
    mm = mm.replace("\n   </components>", comp + "\n   </components>", 1)
    part = re.search(r'\s*<part id="%s" subtype="support_blocker">.*?</part>' % oid, msb, re.S).group(0)
    last = [m.end() for m in re.finditer(r"</part>", ms)][-1] if False else None
    h, sep, t = ms.rpartition("</part>"); assert sep; ms = h + sep + part + t
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as Z:
    for i in ZA.infolist():
        n = i.filename; d = {"3D/Objects/object_1.model": om, "3D/3dmodel.model": mm, "Metadata/model_settings.config": ms}.get(n)
        Z.writestr(i, d.encode() if d is not None else ZA.read(n))
print("wrote", out)
