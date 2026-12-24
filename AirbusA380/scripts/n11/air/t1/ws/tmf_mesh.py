import zipfile, re, numpy as np
def read_objs(f, part="3D/Objects/object_1.model"):
    s = zipfile.ZipFile(f).read(part).decode()
    out = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>.*?<vertices>(.*?)</vertices>.*?<triangles>(.*?)</triangles>', s, re.S):
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2)), float)
        out[m.group(1)] = (V, m.span(2), m.span(3))
    return s, out
