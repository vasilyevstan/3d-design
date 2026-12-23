"""kit-23b = kit-23 with Metadata/model_settings.config restored from kit-21 (only plater_name fields differed; P1 name kept as kit-21 per instruction). Every other member byte-copied with its ZipInfo; P1 G-code untouched."""
import sys, zipfile
K21, K23, OUT = sys.argv[1:4]
a, b = zipfile.ZipFile(K21), zipfile.ZipFile(K23)
with zipfile.ZipFile(OUT, "w") as o:
    for zi in b.infolist():
        data = a.read(zi.filename) if zi.filename == "Metadata/model_settings.config" else b.read(zi.filename)
        o.writestr(zi, data, compress_type=zi.compress_type)
print("wrote", OUT)
