#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Bind-mount what the KiCad 9 chroot needs (idempotent), then run the given command inside it from /work.
#   tools/kicad9_chroot.sh kicad-cli version
# The chroot is Ubuntu 25.10 with kicad 9.0.3 at $KICAD9_ROOT (default /opt/questing). The host's KiCad
# symbol and footprint libraries are bind-mounted so KiCad 9 sees the same libraries the generator used.
set -euo pipefail
R=${KICAD9_ROOT:-/opt/questing}
REPO=$(cd "$(dirname "$0")/.." && pwd)
m() { mkdir -p "$2"; mountpoint -q "$2" || mount --bind "$1" "$2"; }
m /proc "$R/proc"; m /sys "$R/sys"; m /dev "$R/dev"
m "$REPO" "$R/work"
m /usr/share/kicad/symbols "$R/usr/share/kicad/symbols"
m /usr/share/kicad/footprints "$R/usr/share/kicad/footprints"
mkdir -p "$R/root/.config/kicad/9.0"
for t in sym-lib-table fp-lib-table; do
  [ -f "$R/root/.config/kicad/9.0/$t" ] || cp "/usr/share/kicad/template/$t" "$R/root/.config/kicad/9.0/"
done
cp /etc/resolv.conf "$R/etc/resolv.conf" 2>/dev/null || true
exec chroot "$R" bash -c "cd /work && $*"
