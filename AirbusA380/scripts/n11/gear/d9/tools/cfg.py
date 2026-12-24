#!/usr/bin/env python3
"""N11 gear config reader. CLI: cfg.py KEY[.SUB] prints the value (env G1_CONFIG overrides the file).
Python: from cfg import C, get."""
import json, os, sys
from pathlib import Path

PATH = Path(os.environ.get("G1_CONFIG", str(Path(__file__).resolve().parents[1] / "config.json")))
C = json.loads(PATH.read_text())


def get(key, default=None):
    v = C
    for k in key.split("."):
        if not isinstance(v, dict) or k not in v:
            return default
        v = v[k]
    return v


def layout_pin():
    e = os.environ.get("G1_LAYOUT_PIN")
    return (e == "1") if e in ("0", "1") else bool(get("layout.pin", False))


if __name__ == "__main__":
    k = sys.argv[1]
    v = layout_pin() if k == "layout.pin" else get(k)
    if v is None:
        sys.exit("cfg: no key %s in %s" % (k, PATH))
    print(("1" if v else "0") if isinstance(v, bool) else v)
