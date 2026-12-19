"""Reopen the sealed physical geometry before using it as a slicer input."""
import subprocess,sys
from pathlib import Path
from c2_geometry import read,write
from c3_slice import main as slice1
S=Path(__file__).parent.resolve()
B="/Applications/Blender.app/Contents/MacOS/Blender"
FN="MERIDIAN-380-C3-body-RD.blend"
def blender(mode,O,src,G,dst,ledger=None,opened=None):
    pre=["-b",str(opened)] if opened else ["-b","--factory-startup"]
    argv=[B,*pre,"--python-exit-code","1","-P",str(S/"c3_scene.py"),"--",mode,str(O),str(src),str(G),str(dst)]
    if ledger:argv.append(str(ledger))
    subprocess.run(argv,check=True)
def main(o,s,g):
    src=o/s;G=o/g;log=G/"stage-failures.json";c=read(src/"C1.json");ge=read(G/"geometry.json")
    write(log,dict(status="R&D PHYSICAL — NOT A RELEASE",attempt=g,C1=c["zones"],minimum_altitude_mm=c["minimum_altitude"],
        minimum_altitude_limit_mm=.02,dihedral_limit_deg=.10,partition=ge["checks"],pending=["reopened geometric and P2S qualification"],
        retained=["six held mechanical decisions","stand clash 9.251 mm3","P2 tip L813 single wall"]))
    if not (src/"inspection").exists():blender("source",o,src,G,src/"inspection")
    blender("build",o,src,G,G/"stage",log);blender("check",o,src,G,G/"roundtrip",opened=G/"stage"/FN)
    slice1(o,G,G/"slice")
if __name__=="__main__":main(Path(sys.argv[1]).resolve(),*sys.argv[2:])
