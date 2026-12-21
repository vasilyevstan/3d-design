import sys,time
from pathlib import Path as _P; sys.path[:0] = [str(_P(__file__).resolve().parent), str(_P(__file__).resolve().parents[1])]
from pathlib import Path
import json,numpy as np
import c3_detail as D
src=Path(sys.argv[1]);dst=Path(sys.argv[2])
spec=None
if len(sys.argv)>3 and sys.argv[3]!='-':
    spec=json.load(open(D.Path(D.__file__).with_name('r10_sections.json')))['pane_n4'];spec.update(json.loads(sys.argv[3]))
pocket=None
if len(sys.argv)>4:
    z=np.load(sys.argv[4]);pocket=D.mm(z['v'],z['f'])
t=time.time();D.recolour_cockpit(src,dst,spec,pocket);print('done',round(time.time()-t,1),'s')
