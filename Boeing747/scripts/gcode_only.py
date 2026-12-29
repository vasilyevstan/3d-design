"""Make the print file that Bambu Studio prints without re-slicing.

Usage: gcode_only.py PACKED.gcode.3mf OUT.gcode.3mf   (run on the c33pack.py output)

Studio uses the G-code stored in a 3MF only when the file holds no model objects
(Plater.cpp: partplate_list.load_gcode_files() runs if model.objects.empty()).
With the meshes inside, it re-slices each plate from the project settings: it resets
them to the "0.20mm Standard" system preset (empty different_settings_to_system) and
cannot express the separate 0.16 mm gear recipe of plates 5 and 6.
Like Studio's "Export all sliced file" (SaveStrategy::SkipModel), keep the plates,
G-code, thumbnails, slice info and settings; drop the meshes, instances and assembly.
Every G-code stream stays byte-identical.
"""
import re
import sys
import zipfile

DROP = re.compile(r"3D/Objects/.*|3D/_rels/3dmodel\.model\.rels|Metadata/layer_heights_profile\.txt")


def strip_model(text):
    text, r = re.subn(r"<resources>.*</resources>", "<resources>\n </resources>", text, flags=re.S)
    text, b = re.subn(r"<build\b[^>]*>.*</build>", "<build/>", text, flags=re.S)
    assert r == b == 1 and "<object" not in text and "<item" not in text
    return text


def strip_settings(text):
    for tag in ("object", "model_instance", "assemble"):
        text = re.sub(rf"\n *<{tag}\b[^>]*>.*?</{tag}>", "", text, flags=re.S)
        assert f"<{tag}" not in text
    return text


def main(src, dst):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "x") as zo:
        names = zi.namelist()
        plates = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        for info in zi.infolist():
            if DROP.fullmatch(info.filename):
                continue
            data = zi.read(info.filename)
            if info.filename == "3D/3dmodel.model":
                data = strip_model(data.decode()).encode()
            elif info.filename == "Metadata/model_settings.config":
                data = strip_settings(data.decode()).encode()
                for p in plates:
                    assert f'key="gcode_file" value="{p}"' in data.decode(), p
            zo.writestr(info, data)
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst) as b:
        assert b.testzip() is None
        for p in plates:
            assert a.read(p) == b.read(p) and a.read(p + ".md5") == b.read(p + ".md5"), p
    print(f"{dst}: {len(plates)} plates, G-code byte-identical, no model objects")


if __name__ == "__main__":
    main(*sys.argv[1:])
