# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Shared helpers for vayu-neo-selftest, vayu-neo-factory and vayu-neo-burnin (sourced, not run).
# Output format (brand book): "<status>  <subsystem>  <message>", status one of passed, failed, skipped, info.
NFAIL=0; NPASS=0; NSKIP=0; RESULTS=()
_rec() { RESULTS+=("$1|$2|$3"); printf '%-7s  %-8s  %s\n' "$1" "$2" "$3"; }
pass() { NPASS=$((NPASS + 1)); _rec passed "$1" "$2"; }
fail() { NFAIL=$((NFAIL + 1)); _rec failed "$1" "$2"; }
skip() { NSKIP=$((NSKIP + 1)); _rec skipped "$1" "$2"; }
info() { _rec info "$1" "$2"; }
have() { command -v "$1" >/dev/null 2>&1; }
soc_temp() { # highest RK3588 thermal zone, degrees C
    local m=0 t; for z in /sys/class/thermal/thermal_zone*/temp; do t=$(( $(cat "$z" 2>/dev/null || echo 0) / 1000 )); [ $t -gt $m ] && m=$t; done; echo $m; }
reg_uv() { # regulator name -> "state microvolts" or "missing"
    for r in /sys/class/regulator/regulator.*; do
        [ "$(cat "$r/name" 2>/dev/null)" = "$1" ] || continue
        echo "$(cat "$r/state" 2>/dev/null || echo on) $(cat "$r/microvolts" 2>/dev/null || echo 0)"; return; done
    echo missing; }
pci_link() { # sysfs pci device -> "speed width" e.g. "8.0 GT/s PCIe 2"
    echo "$(cat "$1/current_link_speed" 2>/dev/null) $(cat "$1/current_link_width" 2>/dev/null)"; }
# PCIe controllers by MMIO base (rk3588.dtsi / rk3588-extra.dtsi): name base want-speed want-width
# pcie3x4 a40000000 (AI J700), pcie3x2 a40400000 (NVMe J701), pcie2x1l0 a40800000 (Wi-Fi J801), pcie2x1l2 a41000000 (LAN U800)
PCIE_PORTS="ai:a40000000:8.0:2 nvme:a40400000:8.0:2 wifi:a40800000:5.0:1 lan:a41000000:5.0:1"
pcie_dev_on() { # controller base -> first endpoint sysfs path behind it
    local rc; rc=$(ls -d /sys/devices/platform/*"$1".pcie 2>/dev/null | head -1); [ -n "$rc" ] || return 1
    # rc/pci<domain>:<bus>/<root port>/<endpoint>: the endpoint is the first function three levels down
    find "$rc" -mindepth 3 -maxdepth 3 -name '*:*:00.0' 2>/dev/null | head -1; }
json_out() { # file board-serial mode
    { printf '{"board":"vayu-neo","serial":"%s","mode":"%s","date":"%s","passed":%d,"failed":%d,"skipped":%d,"results":[' \
        "$2" "$3" "$(date -Is)" "$NPASS" "$NFAIL" "$NSKIP"
      local first=1; for r in "${RESULTS[@]}"; do IFS='|' read -r s sub msg <<<"$r"
        [ $first = 1 ] || printf ','; first=0
        printf '{"status":"%s","subsystem":"%s","message":"%s"}' "$s" "$sub" "$(printf '%s' "$msg" | sed 's/\\/\\\\/g; s/"/\\"/g')"; done
      printf ']}\n'; } > "$1"; }
board_serial() { tr -d '\0' 2>/dev/null </proc/device-tree/serial-number || echo unknown; }
