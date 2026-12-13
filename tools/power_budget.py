#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Neo power budget. Source of truth for the tables in docs/03-power.md.

Every load carries a source tag. A value tagged EST is an engineering allocation,
not a datasheet number: it must be replaced by a datasheet value or an EVT
measurement before the converter is frozen (listed in docs/06-open-items.md).

Source tags
  SPEC    Vayu Neo spec Rev A0, power budget line (~10 W SoC, ~8 W AI, ~7 W NVMe, ~5 W USB)
  LOCK    locked A0 decision (3.3 V / 3 A eFuse per M.2 slot)
  USB2    USB 2.0 spec: 500 mA per high-power port
  USB3    USB 3.2 spec: 900 mA per port
  TYPEC   USB Type-C spec: 900 mA default current for a USB 3.x source port
  HDMI    HDMI spec: source supplies at least 55 mA on +5V Power
  EST     engineering allocation, CONFIRM

Decision OI-DEC-06 (approved 13 December 2026): one 3.3 V buck per M.2 slot.

Run: python3 tools/power_budget.py   (writes docs/evidence/stage1-power-budget.json)
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# name, rail, expected W (spec case), worst-case W, source of worst case
LOADS = [
    ("RK3588 SoC, all domains",          "VCC4V0_SYS", 10.0, 10.0, "SPEC (peak)"),
    ("LPDDR5, 2 packages",               "VCC4V0_SYS",  1.0,  2.0, "EST: DRAM IDD from the AVL part"),
    ("eMMC + SPI NOR + microSD",         "VCC4V0_SYS",  0.3,  1.0, "EST: via RK806 3.3 V/1.8 V rails"),
    ("AI M.2 Key-M (Hailo-8L class)",    "3V3_AI",      8.0,  9.9, "SPEC 8 W / LOCK 3.3 V x 3 A"),
    ("NVMe M.2 2280",                    "3V3_NVME",    7.0,  9.9, "SPEC 7 W / LOCK 3.3 V x 3 A"),
    ("RTL8125BG 2.5GbE",                 "3V3_SYS",     0.8,  1.0, "EST: Realtek datasheet"),
    ("AX210 M.2 Key-E (Wi-Fi 6E + BT)",  "3V3_SYS",     1.5,  2.5, "EST: Intel datasheet"),
    ("2x MIPI CSI cameras (RPi type)",   "3V3_SYS",     0.6,  1.2, "EST: camera module"),
    ("USB 2.0 hub + codec + RTC + misc", "3V3_SYS",     0.4,  0.6, "EST"),
    ("40-pin header 3.3 V allowance",    "3V3_SYS",     0.0,  1.65, "EST: 500 mA allowance"),
    ("USB-A 3.0 x2",                     "5V0_SYS",     2.5,  9.0, "SPEC 5 W all USB / USB3 2 x 0.9 A x 5 V"),
    ("USB-A 2.0 x2",                     "5V0_SYS",     1.5,  5.0, "USB2 2 x 0.5 A x 5 V"),
    ("USB-C data port VBUS out (OTG)",   "5V0_SYS",     1.0,  4.5, "TYPEC 0.9 A x 5 V"),
    ("HDMI +5V",                         "5V0_SYS",     0.3,  0.3, "HDMI 55 mA"),
    ("Fan 5 V, 30 mm",                   "5V0_SYS",     0.5,  1.0, "EST: fan datasheet"),
    ("40-pin header 5 V allowance",      "5V0_SYS",     0.0,  1.5, "OI-PWR-11 approved: 300 mA allowance"),
]

RAIL_V = {"VCC4V0_SYS": 4.0, "3V3_AI": 3.3, "3V3_NVME": 3.3, "3V3_SYS": 3.3, "5V0_SYS": 5.0}
# Converter efficiency from VIN (12 V nominal). EST until the converter part and its curve are fixed.
EFF = {"VCC4V0_SYS": 0.90, "3V3_AI": 0.90, "3V3_NVME": 0.90, "3V3_SYS": 0.88, "5V0_SYS": 0.92}
PMIC_EFF = 0.85            # RK806 + discrete bucks, 4 V -> SoC rails. EST
INPUT_PATH_EFF = 0.98      # reverse-polarity / ideal-diode OR path. EST
CONVERTER_RATING_A = 6.0   # TPS56637 continuous output (Vayu Ultra library part; CONFIRM vs TI datasheet)
SPEC_BUDGET_W = 30.0      # original spec figure, kept for reference
INPUT_RATING_W = 72.0     # OI-DEC-03 approved: input path rated 6 A at 12 V


def main():
    rails = defaultdict(lambda: [0.0, 0.0])
    for _, rail, exp, mx, _src in LOADS:
        rails[rail][0] += exp
        rails[rail][1] += mx
    out_rows = []
    in_exp = in_max = 0.0
    for rail in ("VCC4V0_SYS", "3V3_AI", "3V3_NVME", "3V3_SYS", "5V0_SYS"):
        exp, mx = rails[rail]
        if rail == "VCC4V0_SYS":   # SoC loads are given at the SoC; the 4 V rail also carries PMIC loss
            exp, mx = exp / PMIC_EFF, mx / PMIC_EFF
        a_exp, a_max = exp / RAIL_V[rail], mx / RAIL_V[rail]
        in_exp += exp / EFF[rail]
        in_max += mx / EFF[rail]
        out_rows.append({"rail": rail, "volts": RAIL_V[rail], "expected_W": round(exp, 2), "worst_W": round(mx, 2),
                         "expected_A": round(a_exp, 2), "worst_A": round(a_max, 2),
                         "converter_A": CONVERTER_RATING_A, "worst_load_pct": round(100 * a_max / CONVERTER_RATING_A),
                         "over_rating": a_max >= CONVERTER_RATING_A - 1e-6, "eff": EFF[rail]})
    in_exp /= INPUT_PATH_EFF
    in_max /= INPUT_PATH_EFF
    res = {"check": "stage1-power-budget", "tool": "tools/power_budget.py",
           "loads": [dict(zip(("name", "rail", "expected_W", "worst_W", "source"), l)) for l in LOADS],
           "rails": out_rows,
           "input_expected_W": round(in_exp, 1), "input_worst_W": round(in_max, 1),
           "input_A_at_12V": {"expected": round(in_exp / 12, 2), "worst": round(in_max / 12, 2)},
           "input_A_at_15V_PD": {"expected": round(in_exp / 15, 2), "worst": round(in_max / 15, 2)},
           "spec_budget_W": SPEC_BUDGET_W,
           "expected_within_spec": in_exp <= SPEC_BUDGET_W * 1.25,
           "worst_within_spec": in_max <= SPEC_BUDGET_W,
           "input_rating_W": INPUT_RATING_W,
           "worst_within_input_rating": in_max <= INPUT_RATING_W,
           "status": "passed" if in_max <= INPUT_RATING_W and not any(r["over_rating"] for r in out_rows) else "failed",
           "estimates_open": sum(1 for l in LOADS if "EST" in l[4])}
    (ROOT / "docs" / "evidence").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "evidence" / "stage1-power-budget.json").write_text(json.dumps(res, indent=2) + "\n")

    print("| Rail | V | Expected W | Worst W | Expected A | Worst A | Converter A | Worst load |")
    print("|---|---|---|---|---|---|---|---|")
    for r in out_rows:
        flag = " **at or over rating**" if r["over_rating"] else ""
        print(f"| {r['rail']} | {r['volts']} | {r['expected_W']} | {r['worst_W']} | {r['expected_A']} | "
              f"{r['worst_A']} | {r['converter_A']} | {r['worst_load_pct']}%{flag} |")
    print(f"\nInput power: expected {in_exp:.1f} W, worst case {in_max:.1f} W (spec budget {SPEC_BUDGET_W:.0f} W)")
    print(f"Input current at 12 V: expected {in_exp/12:.2f} A, worst {in_max/12:.2f} A")
    print(f"Input current at 15 V (PD): expected {in_exp/15:.2f} A, worst {in_max/15:.2f} A")
    print(f"{'passed' if res['worst_within_input_rating'] else 'failed'}  power  worst case {in_max:.1f} W vs {INPUT_RATING_W:.0f} W input rating")
    print(f"{'passed' if not any(r['over_rating'] for r in out_rows) else 'failed'}  power  every rail below its converter rating")
    print(f"{'passed' if res['worst_within_spec'] else 'warning'}  power  worst case vs original 30 W spec figure (reference only)")
    print(f"warning  power  {res['estimates_open']} loads are EST allocations, CONFIRM before converter freeze")


if __name__ == "__main__":
    main()
