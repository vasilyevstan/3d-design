"""Read the same signed manifests in Blender and the numerical environment."""
import json
from pathlib import Path

SCRATCH = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380")


def read(path):
    # Relocate legacy absolute A380 references without rewriting signed bytes.
    data = Path(path).read_bytes()
    return json.loads(data.replace(b'"/Volumes/BigMac_Ext/A380-', f'"{SCRATCH}/A380-'.encode()))
