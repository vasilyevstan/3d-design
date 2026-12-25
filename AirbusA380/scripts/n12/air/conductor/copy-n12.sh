#!/bin/bash
# Copy the lead-accepted N12 release into the repo (run only after the lead's final accept on kit e62fb58e + the final blend sha).
set -euo pipefail
ROOT=/Users/stanvasilyev/projects/pet/3d_design
A=$ROOT/AirbusA380
B=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012
R=$B/n12
PG=$R/publish/gear
PS=$R/gear/printset/kit-n12-e62fb58e
CP=$R/conductor-pack
O=$R/publish/conductor
S=/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N12
KIT_SHA=e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0
BLEND_SHA=${1:?usage: copy-n12.sh <accepted blend sha256>}

[ "$(shasum -a 256 $CP/kit-n12.gcode.3mf | cut -d' ' -f1)" = "$KIT_SHA" ] || { echo "KIT SHA MISMATCH"; exit 1; }
[ "$(shasum -a 256 $PG/AirbusA380.blend | cut -d' ' -f1)" = "$BLEND_SHA" ] || { echo "BLEND SHA MISMATCH"; exit 1; }
grep -q -E '\{(TS_FINAL|KNECK|LEAD_FINAL|LEAD_LINE|CHAL_FINAL|CRITIC_FINAL|DEF_FINAL|TS_CTL|KNECK_ROW|START_ROW)\}' \
  $S/docs/README-N12-draft.md $S/docs/REVIEW-N12-draft.md && { echo "UNFILLED PLACEHOLDER"; exit 1; }

cd $ROOT
git rm -r -q AirbusA380/stl
mkdir -p $A/stl
cp -p $PS/*.stl $PS/parts.tsv $PS/SHA256SUMS $A/stl/
cp $O/stl-README.txt $A/stl/README.txt

git rm -q AirbusA380/editable-3mf/STAND-b10s3c.3mf
cp $R/air/p3/c/P3.gcode.3mf $A/editable-3mf/P3-engines-ndoors.3mf
cp $R/gear/e1/prod/sliced.3mf $A/editable-3mf/G1-gear-G1W-G1A-C1.3mf
cp $R/gear/p0/p0n12/sliced.3mf $A/editable-3mf/P0-fit-proof.3mf
cp $R/air/s4/s4a/sliced.3mf $A/editable-3mf/STAND-s4a.3mf
(cd $A/editable-3mf && shasum -a 256 G1-gear-G1W-G1A-C1.3mf P0-fit-proof.3mf P1A-aft-body-tail.3mf P1F-fore-body.3mf \
   P2-wings-stabs-spars.3mf P3-engines-ndoors.3mf STAND-s4a.3mf > SHA256SUMS)
cp $O/editable-README.txt $A/editable-3mf/README.txt

cp $CP/kit-n12.gcode.3mf $A/AirbusA380.gcode.3mf
cp $PG/AirbusA380.blend $A/AirbusA380.blend

cp $PG/views/*.png $A/views/
mkdir -p $A/views/n12
cp $PG/views/n12/*.png $A/views/n12/

mkdir -p $A/data/n12/gear
cp -R $PG/data/. $A/data/n12/gear/
cp $PG/SHA256SUMS $A/data/n12/gear/SHA256SUMS-staged
for f in DISCLOSURE-kitmatch.md kit-match.txt README-rebuild.md manifest.json publish-files.txt; do
  [ -f $PG/$f ] && cp $PG/$f $A/data/n12/gear/
done
cp $O/DISCLOSURE-kitmatch.md $A/data/n12/gear/DISCLOSURE-kitmatch.md
[ -f $PG/views/render-cams.json ] && cp $PG/views/render-cams.json $A/data/n12/gear/render-cams.json
cp -R $O/data/n12/. $A/data/n12/

mkdir -p $A/scripts/n12
cp -R $PG/scripts/n12/gear $A/scripts/n12/gear
cp -R $O/scripts/n12/air $A/scripts/n12/air
find $A/scripts/n12 -name '__pycache__' -type d -prune -exec rm -rf {} +

sed "s/{BLEND_SHA}/$BLEND_SHA/" $S/docs/README-N12-draft.md > $A/README.md
sed "s/{BLEND_SHA}/$BLEND_SHA/" $S/docs/REVIEW-N12-draft.md > $A/REVIEW.md

cd $A
{
  for f in AirbusA380.gcode.3mf AirbusA380.blend README.md REVIEW.md; do echo $f; done
  find data/n12 editable-3mf stl views/n12 scripts/n12 -type f ! -name publish-manifest.sha256
  ls views/*.png
} | LC_ALL=C sort | while read -r f; do shasum -a 256 "$f"; done > data/n12/publish-manifest.sha256
wc -l data/n12/publish-manifest.sha256
shasum -a 256 -c data/n12/publish-manifest.sha256 | grep -v ': OK$' || echo "MANIFEST OK"
shasum -a 256 AirbusA380.gcode.3mf AirbusA380.blend
du -sh $A
