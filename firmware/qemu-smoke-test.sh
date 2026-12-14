#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Boot the built kernel + Debian image on QEMU's generic arm64 "virt" machine and wait for a login prompt.
# This checks the kernel build and the root filesystem (systemd, users, getty, fstab); it cannot test
# RK3588-specific hardware. usage: qemu-smoke-test.sh [build-out-dir]
# Uses KVM / HVF when available, otherwise TCG emulation (slower: SMOKE_TIMEOUT defaults to 900 s then).
set -u
OUT=${1:-$HOME/vayu-sw/build/out}
IMG=$OUT/vayu-neo-debian12.img
LOG=$OUT/qemu-smoke.log
[ -f "$IMG" ] || xz -dk "$IMG.xz"
cp "$IMG" "$OUT/qemu-test.img"
if [ "$(uname -s)" = Darwin ]; then ACCEL="-accel hvf -cpu host"; T=240
elif [ "$(uname -m)" = aarch64 ] && [ -w /dev/kvm ]; then ACCEL="-accel kvm -cpu host"; T=240
else ACCEL="-accel tcg,thread=multi -cpu max"; T=900; fi
T=${SMOKE_TIMEOUT:-$T}
echo "qemu accel: $ACCEL, timeout ${T} s"
( exec qemu-system-aarch64 -M virt $ACCEL -smp 4 -m 2048 -nographic \
    -kernel "$OUT/Image" \
    -append "root=PARTLABEL=rootfs rootwait rw console=ttyAMA0" \
    -drive file="$OUT/qemu-test.img",if=virtio,format=raw \
    -netdev user,id=n0 -device virtio-net-pci,netdev=n0,romfile= > "$LOG" 2>&1 ) &
QPID=$!
for i in $(seq 1 $((T / 2))); do
    if grep -q "vayu-neo login:" "$LOG"; then echo "PASS: reached login prompt after ${i}x2 s"; kill $QPID; rm -f "$OUT/qemu-test.img"; exit 0; fi
    kill -0 $QPID 2>/dev/null || { echo "FAIL: qemu exited after ${i}x2 s"; tail -30 "$LOG"; exit 1; }
    sleep 2
done
echo "FAIL: no login prompt in $T s; see $LOG"; tail -30 "$LOG"; kill $QPID 2>/dev/null; exit 1
