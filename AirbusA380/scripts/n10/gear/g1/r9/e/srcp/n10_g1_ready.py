import json, sys, time, hashlib
from pathlib import Path
O=Path(sys.argv[1]).resolve(); P=json.loads((O/'parts.json').read_text())
# r7/d is a byte copy of r6/d: parts.json still records r6/d paths, so list the STLs in this round folder.
def rp(fn):
    q=O/('stl/'+fn.split('/stl/',1)[1]); assert q.is_file(), q; return str(q)
L=[]
L.append('N10 G1 assembly-ready  %s  (round folder %s)'%(time.strftime('%Y-%m-%d %H:%M'),O))
L.append('Frame: 1:200 body frame (N9 x1.25 about the N9 origin): X aft from the nose tip, Y starboard, Z up; table pose = main pivots Z 3.50, nose axle Z 3.175. All STLs below are ALREADY placed in this frame (no further transform).')
L.append('Poses: bogies "table" = table-flat (bogie angle 0, all wheels level on the table plane Z 0.0); "hang" = hanging on the stops at body +4.0 deg (WLG) / +4.0 deg (BLG) (r9 B14: world -11.0 on the 15.0 deg stand, rear-low; r8 +18.5 / +12.0), aft end up in the body frame (rotation about the pivot axis +Y through (Xpin, Ym, 3.50), X->Z positive). Hang STLs are the ruled nominal angles; the deposited hang is reported by G-STOP in report-g1.md.')
L.append('Pivot pins: WLG X 169.975 Z 3.50, BLG X 186.355 Z 3.50 (2.10 aft of mid-wheelbase 167.875 / 184.255). Bogie mid-plane Y: W +/-31.64, B +/-13.76 (strut axis Y 31.14 / 13.16; mid-plane 0.50 / 0.60 outboard, F-L deviation). NLG axle (24.70, 0, 3.175).')
L.append('Colours: white slot 1, charcoal slot 2, alloy slot 3.')
L.append('')
for r in P['parts']:
    if r['plate']=='C1': continue
    for col,v in r['vols'].items():
        for pose,fn in sorted(v.get('body',{}).items()):
            fn=rp(fn)
            L.append('%-18s %-6s %-8s %s  sha256 %s'%(r['name'],pose,col,fn,hashlib.sha256(Path(fn).read_bytes()).hexdigest()[:16]))
L.append('')
L.append('Print-frame STLs (as sliced) and the 4x4 print->body matrices per pose: %s/parts.json (keys parts[].vols[].stl, parts[].maps; its paths read gear/g1/r6/d, byte-identical to the same relative paths in this folder).'%O)
n=[r for r in P['parts'] if r['name']=='N-leg'][0]['info']
L.append('NLG: fixed, printed whole upright (body orientation). Straight strut (B8, no knee): one cylinder r %.3f on the %.1f deg BODY axis (bottom forward, top aft) from the axle (24.70, 0, 3.175) to the bay-roof land Z 19.875 at X %.4f; the leg part is translated rigidly dX +2.059 at the land vs r4/r5. On the +10 deg stand the world rake reads about 1.5 deg bottom-aft, on the table -8.5 deg. Tenon = sockets v4 N profile (1.20 key chamfer, R/air/sockets 16:48) inset 0.10/side, vertical, X %.3f-%.3f Y +/-%.3f Z %.3f-%.3f, area-centroid offset %+.3f X from the strut top; shoulder flange = deposited socket-mouth outline + 0.30 (B10), footprint X %.4f-%.4f Y %.4f..%.4f, 0.10 lower-edge chamfer, flare from Z %.2f.'%(n['strut_r'],n['rake_body_deg'],n['strut_top'][0],n['tenon']['bounds'][0],n['tenon']['bounds'][2],n['tenon']['bounds'][3],n['tenon']['z0'],n['tenon']['z1'],n.get('tenon_offset_x',float('nan')),n['shoulder']['footprint'][0],n['shoulder']['footprint'][2],n['shoulder']['footprint'][1],n['shoulder']['footprint'][3],n['shoulder']['z0']))
L.append('Main legs: F-L split at the gland (alloy lower = paddle/eye/piston/torque links/BTA (+BLG drag brace), white upper = cylinder/gland/collar r1.60/tenon (+WLG drag brace, side stay, strut door to the gland Z 7.674)). Tenons = sockets v4 profiles (1.20 key chamfer, air/sockets, CAD) inset 0.10/side (B10); shoulder flanges = deposited socket-mouth outline + 0.30 (B10); BLG beam lower face trimmed to CAD -1.30 outside the r 2.75 pivot boss (B10; boss arc r 2.69 below the trimmed face); WLG tenons shifted 0.059 outboard (body Y) to centre on the deposited, layer-quantised wing socket walls (Y 29.699..32.699); shoulder faces at the counterbore lands W 17.875 / B 10.32; tenon tops 0.30 below the socket roofs (leg geometry of round r2/r3; r4 = B1 W stop option (a): pad x 5.10-5.70 at d 0.78, lens -1..20 deg, 45 deg chamfer on the pad and beam tail inside the aft tyre disc, fresh W trim -1.62 (B trim -1.06 unchanged); B bogie unchanged).')
L.append('Status: r7 = r6/d bytes, NO geometry change: all 22 tyres already carry the r5 shoulder round (main r 0.70, R 3.50, W 2.65; nose r 0.60, R 3.175, W 2.275), measured on the meshes and the deposited layers (r7/tyres-r7.log). Gated on sockets v5 (air/sockets, B12) and the b12 f120 airframe (air/a2/b12/n10v5.npz 88e22b87). asmcheck (process=True, 46 manifolds): NLG wheels vs leg 0, table pose 0, bogie halves A/B 0; the only CAD overlaps are the separately printed lower/upper split slab (W 0.027, B 0.027 mm3 per leg) and the hang stop contact (W 0.022, B 0.146/0.149 mm3), identical to r5 (flag F2). OPEN, airframe side (DISPUTE-g1.md "r6 D3"): G-MOUTH N -0.098 at (26.31, -1.50) on sockets v5 (the r6/d N skin cut against the n10v4 lugs removed the flange corner; fix = B12 legcut from the ideal N-leg). G-NLG-STRAIGHT (d) PASS 0.324 on n10v5 (Z 13.065). FLAG: NLG strut-side doors vs the B11 belly-closure notch (X 28.746, |Y| <= 1.955) 0.324 aft / 0.330 side (airframe deposited 0.313): keep the leg-door envelope (a <= 2.2, |Y| 0.975-1.625). Gates and deposited masses: report-g1.md "## r7" / r7/masses.json.')
(O/'assembly-ready.ok').write_text('\n'.join(L)+'\n')
print('\n'.join(L[:8])); print('... %d lines'%len(L))
