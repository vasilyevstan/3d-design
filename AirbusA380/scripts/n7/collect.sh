#!/bin/bash
# u11b collect.sh : appendix of every GATE / CONTROL / NEGATIVE CONTROL / RESULT / SUMMARY line from the u11b gate logs (full lines)
R=/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11b
cd $R || exit 2
sec() { local f=$1; [ -f "$f" ] || { echo "### $f (missing)"; return; }; echo; echo "### \`$f\` (last line: $(tail -1 $f | cut -c1-120))"; echo '```'; grep -E "GATE|CONTROL|RESULT|SUMMARY|overall|PASSED \(BAD\)|KIT19 PASS|K-RESLICE" "$f" | grep -v "^CMD"; echo '```'; }
for f in gates/build.log gates/slice.log gates/gjoint.log gates/gwidth.log gates/gcolour.log gates/tclip.log gates/tclip-verdict.log gates/lipfaces-strict.log \
         gates/insert/u11b-zc004-N-stand.out gates/insert/u11b-zc004-WR-stand.out gates/insert/u11b-zc004-WL-stand.out gates/insert/u11b-zc004-BR-stand.out gates/insert/u11b-zc004-BL-stand.out \
         gates/insert/ctl-bcap0.2392-BR-stand.out gates/insert/ctl-bcap0.2392-BL-stand.out \
         gates/insert/ctl-wcap0.302-WR-stand.out gates/insert/ctl-wcap0.302-WL-stand.out gates/insert/ctl-wcap0.31-WR-stand.out gates/insert/ctl-wcap0.31-WL-stand.out \
         gates/gjoint-off06.log gates/gjctrl.log gates/seatctl.log gates/a1a2-seated.log gates/gear-stand.log gates/endgap.log gates/cad-u11b.log gates/gv4d.log \
         kit21/reslice-p4-fixpoint.log kit21/reslice-p4-vs-u11b.log kit21/p4diff.log kit21/p4gates/gwidth.log kit21/p4gates/gcolour.log kit21/p4gates/gjoint.log kit21/p4gates/gv4d.log \
         gates/insert/kit21-zc004-N-stand.out gates/insert/kit21-zc004-WR-stand.out gates/insert/kit21-zc004-WL-stand.out gates/insert/kit21-zc004-BR-stand.out gates/insert/kit21-zc004-BL-stand.out \
         gates/insert/kit21b-zc004-N-stand.out gates/insert/kit21b-zc004-WR-stand.out gates/insert/kit21b-zc004-WL-stand.out \
         gates/insert/ctl-bcap0.2392-caponly-zc04-BR-stand.out gates/insert/ctl-bcap0.2392-caponly-zc04-BL-stand.out \
         gates/insert/ctl-wcap0.302-zc04-WR-stand.out gates/insert/ctl-wcap0.302-zc04-WL-stand.out gates/insert/ctl-wcap0.31-zc04-WR-stand.out gates/insert/ctl-wcap0.31-zc04-WL-stand.out \
         kit21/check.log kit21/projcheck.log kit21/reslice-gear.log r3s/r3s-list-kit21.log; do sec $f; done
echo; echo "### exit codes"; echo '```'; cat gates/times.txt gates/times2.txt gates/insert/times.txt kit21/times.txt r3s/times.txt; echo '```'
