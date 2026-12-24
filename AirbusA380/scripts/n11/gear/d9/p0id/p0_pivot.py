"""P0 rebuilt from d9: re-read the pivot gates (G-FIT, G-CAP, G-R, G-STOP, G-FREE, with their controls) on the NEW P0
deposits, and prove per-layer deposit identity of the six P0 pivot parts against the shipped d9 G1A deposits.

The reader is the d9 chain's n10_g1_gates.py (g1/r9/n11/srcp), run --only WR,BR on a composite round: d9/prod
parts.json + deposits, with the six P0 parts' layers/mass replaced by those read from p0d9/sliced.3mf plate_1
(the controls' coupons stay the C1 deposits, as in the d9 chain).
usage: p0_pivot.py
"""
import hashlib
import json
import os
import pickle
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import shapely as sh

RR = Path('/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012')
G = RR / 'n11/gear'
HERE = G / 'p0id'
sys.path.insert(0, str(G / 'src'))
sys.path.insert(0, str(HERE))
import n10_g1_slice as SL  # noqa: E402

D9 = G / 'd9/prod'
NAMES = ['WR-bogie-A', 'WR-bogie-B', 'WR-leg-lower', 'BR-bogie-A', 'BR-bogie-B', 'BR-leg-lower']
READER = G / 'g1/r9/n11/srcp/n10_g1_gates.py'
PY = sys.executable


def main():
    parts = json.loads((D9 / 'parts.json').read_text())['parts']
    boxes = {}
    for r in parts:
        if r['name'] in NAMES:
            boxes[r['name']] = (SL.np.array(r['bbox'][0][:2]) - 0.8, SL.np.array(r['bbox'][1][:2]) + 0.8)
    assert sorted(boxes) == sorted(NAMES), boxes.keys()
    with zipfile.ZipFile(HERE / 'p0d9/sliced.3mf') as f:
        raw = f.read('Metadata/plate_1.gcode')
    sha = hashlib.sha256(raw).hexdigest()
    layers, mass = SL.read_plate(raw, boxes)
    D = pickle.loads((D9 / 'deposits.pkl').read_bytes())
    ref = D['G1A']
    out = []
    worst = 0.0
    for n in NAMES:
        a, b = layers.get(n, {}), ref['layers'].get(n, {})
        keys = sorted(set(a) | set(b))
        miss = [k for k in keys if k not in a or k not in b]
        sd = [float(sh.area(sh.symmetric_difference(a[k], b[k]))) for k in keys if k in a and k in b]
        tot = sum(float(sh.area(b[k])) for k in b)
        m_a = {t: round(v[0], 4) for t, v in mass.get(n, {}).items()}
        m_b = {t: round(v[0], 4) for t, v in ref['mass'].get(n, {}).items()}
        worst = max(worst, max(sd) if sd else 0.0)
        out.append('DEPOSIT-ID %s layers %d/%d missing %d, max per-layer sym-diff %.6f mm2, sum %.6f of %.1f mm2; vol/tool P0 %s d9-G1A %s'
                   % (n, len(a), len(b), len(miss), max(sd) if sd else -1, sum(sd), tot, m_a, m_b))
        print(out[-1], flush=True)
    rd = HERE / 'p0d9-gates'
    rd.mkdir(exist_ok=True)
    shutil.copy(D9 / 'parts.json', rd / 'parts.json')
    D2 = dict(D)
    D2['P0'] = dict(sha=sha, stats=SL.plate_stats(raw), layers=layers, mass=mass)   # last: overrides the G1A layers
    (rd / 'deposits.pkl').write_bytes(pickle.dumps(D2))
    # the d9 chain's reader env (g1/r9/n11/chain_n11.sh line 11 + d9/chain.out items/fb); n10 inputs read-only
    N10 = RR / 'n10'
    env = dict(os.environ, G1_LOG=str(HERE / 'g1-gates-p0.log'), G1_AIR_NPZ=str(N10 / 'air/a2/b12b/n10v6.npz'),
               G1_SOCK_DIR=str(N10 / 'gear/g1/r6/pin'), MG_BRACE_END_X='188.60', MG_BRACE_REACH='188.40',
               MG_PAD_DW='14.28', MG_PAD_DB='8.14', G1_NFLAT_M='0.45', G1_CONFIG=str(G / 'd9/config.json'),
               N11_ITEMS='g2,m2,g1v2', **{'N11_G%d_FB' % i: '0' for i in range(1, 7)})
    pr = subprocess.run([PY, '-B', str(READER), str(rd), '--only', 'WR,BR'], env=env, capture_output=True, text=True)
    (HERE / 'p0-pivot-reader.out').write_text(pr.stdout + '\n--- stderr\n' + pr.stderr)
    keep = [l for l in pr.stdout.splitlines()
            if any(k in l for k in ('G-FIT', 'G-CAP', 'G-R ', 'G-STOP', 'G-FREE')) and (' WR' in l or ' BR' in l)
            and not l.startswith('g1 ')]
    out += ['P0 deposits: %s plate_1 %s; reader %s --only WR,BR rc %d' % (HERE / 'p0d9/sliced.3mf', sha, READER, pr.returncode)]
    out += keep
    (HERE / 'pivot-lines.txt').write_text('\n'.join(out) + '\n')
    print('\n'.join(out[len(NAMES):]))


if __name__ == '__main__':
    main()
