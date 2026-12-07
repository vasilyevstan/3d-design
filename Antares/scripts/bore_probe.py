"""Witness the pin, open gap and barrel on both sides of each sliced bearing core."""
from collections import defaultdict
from math import cos, pi, sin, sqrt


class BearingWitness:
    def __init__(self, group):
        self.off = group["offset"]
        self.stations = []
        for name, box in group["protected_world_mm"].items():
            if not (name.endswith(("_door","_wheel")) or "_shaft_" in name):
                continue
            x,y,z = ((a+b)/2 for a,b in zip(box[:3],box[3:]))
            is_door = name.endswith("_door")
            r = 1.55 if name.endswith("_wheel") else 1.10
            if name.endswith("_wheel"):
                y -= .7 if y>0 else -.7  # parallel slice through the small bore, not the head recess
            self.stations.append((name,x,y,z,is_door,r))
        self.z = None
        self.grid = {}
        self.probes = []
        self.sites = []
        self.tally = defaultdict(lambda: {"locations":0,"gap_hit":0,"both_sides_present":0})

    def finish_layer(self):
        for name, side, marks in self.probes:
            self.sites.append([name, round(self.z, 3), side, *map(int, marks)])
            row = self.tally[name]
            row["locations"] += 1
            row["gap_hit"] += int(marks[1])
            row["both_sides_present"] += int(marks[0] and marks[2])

    def layer(self,z):
        self.finish_layer()
        self.z, self.grid, self.probes = z, defaultdict(list), []
        for name,x,y,zc,vertical,r in self.stations:
            dz = z-.06-zc
            if abs(dz) > (.54 if vertical else .70):
                continue
            # Only the straight bearing core. Stops and the collar are not circular gaps.
            angles = [i*pi/12 for i in range(24)] if vertical else [0,pi]
            for i,a in enumerate(angles):
                marks = [False]*3
                self.probes.append((name, f"a{i:02d}" if vertical else ("x+" if i == 0 else "x-"), marks))
                for j,rad in enumerate((r-.23,r+.20,r+.63)):
                    xx = x+cos(a)*(rad if vertical else sqrt(rad*rad-dz*dz))
                    yy = y+sin(a)*rad if vertical else y
                    self.grid[int(xx//3),int(yy//3)].append((xx,yy,j,marks))

    def sample(self,x0,y0,x1,y1,z,width):
        if self.z != z:
            self.layer(z)
        if not self.grid:
            return
        ox,oy,_=self.off
        x0-=ox; x1-=ox; y0-=oy; y1-=oy
        r=width/2
        dx,dy=x1-x0,y1-y0
        den=dx*dx+dy*dy
        if not den: return
        for i in range(int((min(x0,x1)-r)//3),int((max(x0,x1)+r)//3)+1):
            for k in range(int((min(y0,y1)-r)//3),int((max(y0,y1)+r)//3)+1):
                for x,y,j,marks in self.grid.get((i,k),()):
                    if marks[j]: continue
                    t=max(0,min(1,((x-x0)*dx+(y-y0)*dy)/den))
                    if (x-x0-t*dx)**2+(y-y0-t*dy)**2 <= r*r:
                        marks[j]=True

    def report(self):
        self.finish_layer()
        if set(self.tally)!={s[0] for s in self.stations}:
            raise ValueError("Missing G-code bearing layers")
        return {"method":"Centre-of-gap witnesses in straight bearing cores; XY G1 capsules using reported line width, "
                         "two flanking material witnesses at each location. Layer centres; no melt spread, bridge sag or axial end-clearance proof.",
                "counts":dict(self.tally),
                "sites_format":"[station, G-code layer z, side (x+/x- for shafts and wheels, angle index a00-a23 for doors), pin, gap, barrel]",
                "sites":sorted(self.sites)}
