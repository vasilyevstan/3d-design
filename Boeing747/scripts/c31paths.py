"""C31b: scratch-input roots for the C30 / C31 gate pipeline (one place, configurable).

The C31 gates were written against two scratch folders (boeing747_c30, boeing747_c31) that were deleted after C31 was published.
Every script now resolves those inputs here:

  C31_SCRATCH   C31 scratch root: build/runNN* (kits, slices, control runs), review/... (default: unset -> a path that names the
                variable, so a missing input fails loudly instead of reading a stale folder)
  C30_SCRATCH   C30 scratch root: build/run9 (C30 deliverables = git 1adec4f), build/proof6 (proof_c30.py at K 1.0),
                ref/pages/p028_0.png (ACAP D6-58326 PDF p.28 image, c31refpages.py), challenger/ (default: $C31_SCRATCH/c30)

Rebuild recipe for every input: README "Files and rebuild" (C31b) and scripts/c31b_inputs.py.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]                       # .../Boeing747
_UNSET = Path("C31_SCRATCH-is-unset")
C31_ROOT = Path(os.environ["C31_SCRATCH"]) if os.environ.get("C31_SCRATCH") else _UNSET
C30_ROOT = Path(os.environ["C30_SCRATCH"]) if os.environ.get("C30_SCRATCH") else C31_ROOT / "c30"


def c31(*p):
    return C31_ROOT.joinpath(*p)


def c30(*p):
    return C30_ROOT.joinpath(*p)
