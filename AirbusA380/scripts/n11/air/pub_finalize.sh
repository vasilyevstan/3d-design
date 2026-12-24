#!/bin/bash
# Finalize n11/publish/air: copy glift5 evidence, regenerate the gate-line index, write MANIFEST.sha256 and check it.
set -e
N=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11
O=$N/publish/air
mkdir -p $O/data/glift
cp $N/air/b10/s3c/glift5/glift5-d9.log $N/air/b10/s3c/glift5/gates-sock.json $O/data/glift/
cp $N/air/b10/s3c/glift4/glift4-d9.log $N/air/b10/s3c/glift4/belly-dep2.json $O/data/glift/
cp $N/air/progress.log $O/data/n11-air-progress.log
cd $O/data
G=n11-air-gate-lines.txt
{ echo "# MERIDIAN 380 N11 air gate lines (kit-b18 a60e8fa5): every GATE/CONTROL/verdict line from the shipped-gate logs in data/ (superseded-* folders excluded)"
find . -type f \( -name "*.log" -o -name "*.txt" \) ! -name $G ! -name n11-air-progress.log ! -path "*superseded*" ! -path "./rulings/*" | sort | while read f; do
  L=$(grep -hE "^(GATE|CONTROL|EVENT|RESULT|VERDICT)|NEGATIVE CONTROL|-> (PASS|FAIL)|: (PASS|FAIL)$" "$f" || true)
  [ -n "$L" ] && { echo "## $f"; echo "$L"; } || true
done; } > $G
echo "gate lines: $(wc -l < $G); BROKEN: $(grep -c BROKEN $G || true)"
cd $O
find . -type f ! -name MANIFEST.sha256 ! -name .DS_Store | sed 's|^\./||' | sort | while read f; do shasum -a 256 "$f"; done > MANIFEST.sha256
echo "files: $(find . -type f ! -name .DS_Store | wc -l)"
echo "manifest not-OK: $(shasum -a 256 -c MANIFEST.sha256 | grep -vc ': OK$' || true) of $(wc -l < MANIFEST.sha256)"
