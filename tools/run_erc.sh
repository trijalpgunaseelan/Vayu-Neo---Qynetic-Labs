#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Run KiCad 9 ERC on the Vayu Neo schematic. Expects kicad-cli 9 on PATH, or an Ubuntu
# 25.10 chroot at $KICAD9_ROOT (default /opt/questing) with the repo bind-mounted at /work.
set -euo pipefail
ROOT=${KICAD9_ROOT:-/opt/questing}
OUT=docs/evidence/stage3-erc.json
if kicad-cli version 2>/dev/null | grep -q '^9'; then
  kicad-cli sch erc --format json --severity-all --units mm -o "$OUT" hardware/kicad/vayu-neo.kicad_sch
else
  KICAD9_ROOT=$ROOT "$(dirname "$0")/kicad9_chroot.sh" kicad-cli sch erc --format json --severity-all --units mm -o $OUT hardware/kicad/vayu-neo.kicad_sch
fi
python3 tools/erc_summary.py "$OUT"
