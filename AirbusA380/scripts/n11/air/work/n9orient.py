import zipfile, re, numpy as np, json
z = zipfile.ZipFile("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-P2S.3mf")
D = np.load("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz")
top = z.read("3D/3dmodel.model").decode()
def mat(s):
    a = np.array(s.split(), float); return a[:9].reshape(3, 3), a[9:]   # 3MF: row-vector convention: p' = p@M + t
items = {o: mat(t) for o, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top)}
objs = re.findall(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S)
ms = z.read("Metadata/model_settings.config").decode()
names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"', ms))
pnames = {}
for oid, b in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
    pnames[oid] = re.findall(r'<part id="(\d+)" subtype="\w+">\s*<metadata key="name" value="([^"]*)"', b)
res = {}
for oid, comps in objs:
    nm = names.get(oid)
    if nm in (None, "Fuselage"): continue
    for path, cid, tr in re.findall(r'p:path="([^"]*)" objectid="(\d+)"[^>]*transform="([^"]*)"', comps):
        sub = z.read(path.lstrip("/")).decode()
        mm = re.search(r'<object id="%s"[^>]*>.*?<vertices>(.*?)</vertices>.*?<triangles>(.*?)</triangles>' % cid, sub, re.S)
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', mm[1]), float)
        T = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', mm[2]), int)
        Mc, tc = mat(tr); Mi, ti = items[oid]
        W = (V@Mc+tc)@Mi+ti        # bed coords
        tri = W[T]
        res.setdefault(nm, []).append(tri)
for nm, L in res.items():
    tri = np.concatenate(L); b = tri.reshape(-1, 3)
    print(nm, len(tri), np.round(b.max(0)-b.min(0), 3), "npz key?", [k for k in D.files if k.startswith(nm)][:4])
np.savez("work/n9bed.npz", **{k: np.concatenate(v) for k, v in res.items()})
