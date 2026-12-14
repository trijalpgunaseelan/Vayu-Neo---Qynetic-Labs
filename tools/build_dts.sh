#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Compile firmware/linux/rk3588-vayu-neo.dts with cpp + dtc against a mainline kernel tree, compare the
# warning count with the ROCK 5B reference tree, and write docs/evidence/stage9-dts-compile.json.
#   KERNEL=/path/to/linux tools/build_dts.sh
# Inside the KiCad 9 chroot the kernel tree is bind-mounted at /opt/linux (dtc 1.7.2 there).
set -euo pipefail
R=${KICAD9_ROOT:-/opt/questing}
REPO=$(cd "$(dirname "$0")/.." && pwd)
KERNEL=${KERNEL:?set KERNEL to a Linux source tree (v7.2.11 used for A0)}
mkdir -p "$R/opt/linux"; mountpoint -q "$R/opt/linux" || mount --bind "$KERNEL" "$R/opt/linux"
KVER=$(git -C "$KERNEL" describe --tags 2>/dev/null || echo unknown)
# optional: UBOOT=/path/to/u-boot also builds the board DT against U-Boot's dts/upstream copy (OF_UPSTREAM)
UVER=none
if [ -n "${UBOOT:-}" ]; then
  mkdir -p "$R/opt/uboot"; mountpoint -q "$R/opt/uboot" || mount --bind "$UBOOT" "$R/opt/uboot"
  UVER=$(git -C "$UBOOT" describe --tags 2>/dev/null || echo unknown)
fi
"$REPO/tools/kicad9_chroot.sh" '
set -e; K=/opt/linux; I="-I $K/include -I $K/arch/arm64/boot/dts/rockchip -I $K/scripts/dtc/include-prefixes"
mkdir -p /tmp/dts
c() { cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp $I "$1" -o /tmp/dts/$2.pp && dtc -I dts -O dtb -o /tmp/dts/$2.dtb /tmp/dts/$2.pp 2>/tmp/dts/$2.log; echo $? > /tmp/dts/$2.rc; }
c firmware/linux/rk3588-vayu-neo.dts neo || true
c $K/arch/arm64/boot/dts/rockchip/rk3588-rock-5b.dts ref || true
if [ -d /opt/uboot/dts/upstream ]; then
  I="-I /opt/uboot/dts/upstream/include -I /opt/uboot/dts/upstream/src/arm64/rockchip"; c firmware/linux/rk3588-vayu-neo.dts uboot || true
else rm -f /tmp/dts/uboot.rc; fi
dtc --version > /tmp/dts/ver'
python3 - "$R/tmp/dts" "$REPO" "$KVER" "$UVER" <<'P'
import json, sys, pathlib, hashlib
d, repo, kver = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
def res(n):
    log = (d/f"{n}.log").read_text()
    return dict(rc=int((d/f"{n}.rc").read_text()), warnings=[l for l in log.splitlines() if "Warning" in l],
                errors=[l for l in log.splitlines() if "ERROR" in l or "Error" in l])
neo, ref = res("neo"), res("ref")
uver = sys.argv[4]
ub = res("uboot") if (d/"uboot.rc").exists() else None
dtb = d/"neo.dtb"
out = dict(tool=(d/"ver").read_text().strip(), kernel=kver, dts="firmware/linux/rk3588-vayu-neo.dts",
           neo=neo, reference_rock5b=ref, dtb_bytes=dtb.stat().st_size if dtb.exists() else 0,
           dtb_sha256=hashlib.sha256(dtb.read_bytes()).hexdigest() if dtb.exists() else None)
new = [w for w in neo["warnings"] if w.split(":",1)[-1] not in {x.split(":",1)[-1] for x in ref["warnings"]}
       and "rk3588-extra.dtsi" not in w and "rk3588-base.dtsi" not in w]
out["warnings_not_in_reference"] = new
out["uboot"] = dict(version=uver, result=ub)
ok = neo["rc"] == 0 and not neo["errors"] and not new and (ub is None or (ub["rc"] == 0 and not ub["errors"]))
out["status"] = "passed" if ok else "failed"
(repo/"docs/evidence/stage9-dts-compile.json").write_text(json.dumps(out, indent=2) + "\n")
print(f"{out['status']}  dts  {out['tool']}, kernel {kver}, {len(neo['errors'])} errors, "
      f"{len(neo['warnings'])} warnings ({len(ref['warnings'])} on ROCK 5B), {len(new)} new, dtb {out['dtb_bytes']} bytes"
      + (f"; u-boot {uver} dts/upstream rc {ub['rc']}, {len(ub['errors'])} errors" if ub else ""))
sys.exit(0 if ok else 1)
P
