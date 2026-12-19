"""Section schedule shared by the Blender build and the Stand A collar repair."""

CX = 94.5
# Keep the actual bed footprint. A vertical lower lip gives the slicer's
# .15 elephant-foot correction the entire available first-layer offset.
# The remaining .64 mm top band recedes .24 mm, not 1.70 mm.
RINGS = ((0.,45.8,40.5),(.64,45.8,40.5),(1.36,45.8,40.5),(2.,45.56,40.26))
