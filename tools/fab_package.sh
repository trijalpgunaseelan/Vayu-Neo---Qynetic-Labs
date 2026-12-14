#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Stage 8 fab package for JLC. Refuses to export unless the Stage 6 and 7 gates pass on the board as it is now:
#   DRC 0 errors / 0 unconnected / 0 parity, ddrcheck passed (no blocked limits), BOM has an MPN on every line.
#   tools/fab_package.sh            # gate, then export to hardware/fab/out/<date>/
#   tools/fab_package.sh --gate     # gate only
# Outputs: Gerbers (8 copper + mask, paste, silk, edge), Excellon drill + map, IPC-D-356 netlist, IPC-2581, ODB++,
# pick-and-place (both sides), STEP, assembly PDFs, BOM copy, stack-up and impedance request, SHA256SUMS.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); cd "$REPO"
PCB=hardware/kicad/vayu-neo.kicad_pcb; EV=docs/evidence
K="tools/kicad9_chroot.sh"
gate=0
$K "kicad-cli pcb drc --format json --schematic-parity --all-track-errors -o /work/$EV/stage8-gate-drc.json /work/$PCB" >/dev/null 2>&1 || true
out=$(python3 tools/drc_summary.py "$EV/stage8-gate-drc.json") || gate=1; echo "${out%%$'\n'*}"
out=$($K "python3 tools/ddrcheck_kicad.py $PCB --json $EV/stage8-gate-ddrcheck.json") || gate=1; echo "${out%%$'\n'*}"
nompn=$(python3 -c "import csv; r=list(csv.DictReader(open('hardware/bom/vayu-neo-bom.csv'))); print(sum(1 for x in r if not x['mpn'] or 'TBD' in x['mpn'] or 'CONFIRM' in x['mpn']+x['value']))")
[ "$nompn" = 0 ] && echo "passed  bom  every line has an MPN" || { echo "failed  bom  $nompn lines without a confirmed MPN"; gate=1; }
if [ $gate != 0 ]; then echo "failed  fab  gate not met: no fab files written"; exit 1; fi
[ "${1:-}" = --gate ] && { echo "passed  fab  gate met"; exit 0; }
O=hardware/fab/out/$(date +%Y-%m-%d); mkdir -p "$O"/{gerber,drill,assembly}
L="F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
$K "kicad-cli pcb export gerbers -l $L --subtract-soldermask -o /work/$O/gerber/ /work/$PCB"
$K "kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 -o /work/$O/drill/ /work/$PCB"
$K "kicad-cli pcb export ipcd356 -o /work/$O/vayu-neo-ipc356.ipc /work/$PCB"
$K "kicad-cli pcb export ipc2581 -o /work/$O/vayu-neo-ipc2581.xml /work/$PCB"
$K "kicad-cli pcb export odb -o /work/$O/vayu-neo-odb.zip /work/$PCB"
$K "kicad-cli pcb export pos --side both --format csv --units mm -o /work/$O/assembly/vayu-neo-pos.csv /work/$PCB"
$K "kicad-cli pcb export step --subst-models -o /work/$O/vayu-neo.step /work/$PCB"
$K "kicad-cli pcb export pdf -l F.Fab,Edge.Cuts -o /work/$O/assembly/vayu-neo-assembly-top.pdf /work/$PCB"
$K "kicad-cli pcb export pdf -l B.Fab,Edge.Cuts --mirror -o /work/$O/assembly/vayu-neo-assembly-bottom.pdf /work/$PCB"
cp hardware/bom/vayu-neo-bom.csv hardware/fab/JLC-stackup-request.md hardware/fab/JLC-impedance-requirements.csv "$O/"
(cd "$O" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
echo "passed  fab  package in $O ($(find "$O" -type f | wc -l) files)"
