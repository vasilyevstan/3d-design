"""World-space 3MF reader: object ID + full composed 3x4 transform (build item x component), part names from model_settings."""
import zipfile, re, numpy as np, hashlib
def M34(s):
    a = np.array(s.split(), float); M = np.eye(4); M[:3, :3] = a[:9].reshape(3, 3).T; M[:3, 3] = a[9:]; return M   # 3MF row-vector convention
def parse_mesh(txt):
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', txt), float)
    T = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', txt), int); return V, T
def world(path, mutate=None):
    z = zipfile.ZipFile(path); top = z.read("3D/3dmodel.model").decode()
    ms = z.read("Metadata/model_settings.config").decode()
    names = {}; parts = {}
    for oid, body in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
        names[oid] = re.search(r'key="name" value="([^"]*)"', body).group(1)
        parts[oid] = [(pid, re.search(r'key="name" value="([^"]*)"', pb).group(1)) for pid, pb in re.findall(r'<part id="(\d+)"[^>]*>(.*?)</part>', body, re.S)]
    files = {}
    def objs(fp):
        if fp not in files:
            t = z.read(fp.lstrip("/")).decode() if fp else top
            files[fp] = {oid: b for oid, b in re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', t, re.S)}
        return files[fp]
    out = {}
    for oid, tr in re.findall(r'<item objectid="(\d+)"[^>]*?transform="([^"]*)"', top):
        Mi = M34(tr)
        if mutate: Mi = mutate(oid, Mi)
        body = objs(None)[oid]; comps = re.findall(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]*)"', body)
        pl = parts.get(oid, [])
        for k, (fp, cid, ctr) in enumerate(comps):
            M = Mi @ M34(ctr); V, T = parse_mesh(objs(fp)[cid])
            W = V @ M[:3, :3].T + M[:3, 3]
            nm = pl[k][1] if k < len(pl) and len(comps) > 1 else names.get(oid, oid)
            out[nm] = dict(item=oid, comp=cid, M=M, V=W, T=T)
    return out
def wsha(o): return hashlib.sha256(np.ascontiguousarray(o["V"], np.float64).tobytes() + np.ascontiguousarray(o["T"], np.int64).tobytes()).hexdigest()[:16]
