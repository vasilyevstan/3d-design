"""Rebuild P0 (N10 proof plate) from the shipped d9 gear parts with the N10 P0 layout, slice once with the kit preset.

Layout: RR/n10/air/g3/p0r9d/plates.json (need_arrange false, parts placed by their print-frame STL coordinates; the d9
layout is pinned to n10/gear/g1/r9/d), object paths swapped from n10/gear/g1/r9/d/prod/stl to n11/gear/d9/prod/stl.
Preset: machine/process/f1-f3 json of p0r9d (byte-identical to n11/gear/d9/prod). Slicer: copy of n10_g1_slice.py.
usage: p0_rebuild.py OUTDIR
"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RR = Path('/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012')
sys.path.insert(0, str(RR / 'n11/gear/src'))
sys.path.insert(0, str(HERE))
import n10_g1_slice as sl  # noqa: E402

N10P0 = RR / 'n10/air/g3/p0r9d'
OLD = str(RR / 'n10/gear/g1/r9/d/prod/stl')
NEW = str(RR / 'n11/gear/d9/prod/stl')
sl.PROFILE = N10P0


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    pl = json.loads((N10P0 / 'plates.json').read_text())
    for o in pl['plates'][0]['objects']:
        assert o['path'].startswith(OLD), o['path']
        o['path'] = NEW + o['path'][len(OLD):]
        assert Path(o['path']).exists(), o['path']
    (out / 'plates.json').write_text(json.dumps(pl, indent=1))
    had = subprocess.run(['defaults', 'read', 'com.bambulab.bambu-studio', 'ApplePersistenceIgnoreState'],
                         capture_output=True).returncode == 0
    subprocess.run(['defaults', 'write', 'com.bambulab.bambu-studio', 'ApplePersistenceIgnoreState', '-bool', 'YES'])
    try:
        sl.slice_round(out)
    finally:
        if not had:
            subprocess.run(['defaults', 'delete', 'com.bambulab.bambu-studio', 'ApplePersistenceIgnoreState'])
        print('pref restored (had=%s)' % had)
    with zipfile.ZipFile(out / 'sliced.3mf') as f:
        raw = f.read('Metadata/plate_1.gcode')
    res = dict(sliced=str(out / 'sliced.3mf'), sliced_sha=hashlib.sha256((out / 'sliced.3mf').read_bytes()).hexdigest(),
               plate_gcode_sha=hashlib.sha256(raw).hexdigest(), stats=sl.plate_stats(raw),
               objects=[o['path'] for o in pl['plates'][0]['objects']])
    (out / 'rebuild.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
