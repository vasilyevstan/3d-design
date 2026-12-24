# B14i: G-INSTALL f138 + r9e FAIL on min gap only (tongue cleared)
Run a3/inst/GINST-f138-r9e.{log,json}: f138 1389c7c3a9d4 + r9e P5 (gear/g1/r9/e/prod/sliced.3mf plate 1), 8.5 deg, 810 poses, step 0.02.
- Intersecting pairs: 0 over the whole stroke (key tongue trim works; t 5.3-6.9 band clean).
- Min lateral gap 0.01703 (< 0.02) at t 0.58: male [29.05289, -1.19] vs host [29.06992, -1.19007], host layer z 23.47521
  = r9e tenon X+ / -Y corner vs the f137/f138 sheared void X+ wall. 6 steps < 0.02 (t 0.10-0.58, 0.01703-0.01999), all this layer.
  Seated 0.0213 at (29.04862, -1.19) z 23.475. Fully clear: 0 pairs. Same on f137+r9e (void identical above Z 14).
- Cause: B14h CAD X+ clearance 0.046 minus deposited wall growth and the 0.12-layer stair of two 8.5 deg sheared parts (tan8.5*0.12 = 0.018).
- Not covered by B14i fallbacks (those are visibility). Candidate fixes (not taken): void X+ wall +0.01..0.02 above Z ~20.1 (keeps the ZL 19.935
  section identical), or the r9e tenon X+ face -0.01..0.02 (gear).
Controls: K-tongue FAIL OK (t 6.04 0.30948 reproduced); K-trim-short (-0.10) FAIL OK 0.07726 @ t 6.16 (27.975,-0.004,13.155);
K3 (r9e @5.0) FAIL OK 5042 pairs; K4 (r9e in f136j, seated) FAIL OK 64 pairs 1.230; K1/K2 on b15F FAIL OK (B14h).
Trim: f138 removes 0.196 mm3 from fore-body-1 only (bodies 2/3 byte-identical); CAD nose X 28.12-28.24 (|Y|<=0.45, Z 13-14).
Carry-over (Z >= 14.5 box) FAIL 1118 changed moves (body-1 re-mesh) -> land/ring/SUP/CLR/N-STOCK/W-SKIN/J re-running on f138 (a2/b15/gates138).
