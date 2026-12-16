# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Neo sheets 04-06: RK3588 SoC, LPDDR5, storage and boot.

The SoC sheet takes every ball's net from hardware/pinmux/vayu-neo-rk3588-pinmux.csv
(written by tools/neo_pinmux.py), so the schematic and the pinmux can't drift apart.
"""
import csv
import json
import re
from pathlib import Path

from schgen import parse, collect_pins
from neo_parts import EMMC, EMMC_SIG, EMMC_PWR, EMMC_BALLS, W25Q, SGM2576
from neo_sheet import NeoSheet, C0201, C0402, C0603, C0805, R0402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"
PINMUX = ROOT / "hardware" / "pinmux" / "vayu-neo-rk3588-pinmux.csv"

# Decoupling per SoC rail: counts from the ROCK 5B+ SoC pages as captured on Vayu Ultra (S3). CONFIRM vs HDG.
DECOUPLING = {
    "VDD_CPU_BIG0_S0": [("22u", 1, C0805), ("10u", 4, C0603), ("1u", 2, C0402), ("100n", 3, C0201)],
    "VDD_CPU_BIG1_S0": [("22u", 1, C0805), ("10u", 4, C0603), ("1u", 2, C0402), ("100n", 3, C0201)],
    "VDD_CPU_LIT_S0": [("10u", 3, C0603), ("4.7u", 1, C0402), ("1u", 2, C0402), ("100n", 2, C0201)],
    "VDD_GPU_S0": [("22u", 1, C0805), ("10u", 5, C0603), ("1u", 3, C0402), ("100n", 2, C0201)],
    "VDD_NPU_S0": [("22u", 1, C0805), ("10u", 5, C0603), ("1u", 2, C0402), ("100n", 2, C0201)],
    "VDD_LOG_S0": [("10u", 4, C0603), ("4.7u", 2, C0402), ("1u", 2, C0402), ("100n", 2, C0201)],
    "VDD_VDENC_S0": [("10u", 4, C0603), ("4.7u", 2, C0402), ("1u", 2, C0402), ("100n", 1, C0201)],
    "VDD_DDR_S0": [("10u", 2, C0603), ("1u", 4, C0402), ("100n", 3, C0201)],
    "VDDQ_DDR_S0": [("10u", 2, C0603), ("4.7u", 2, C0402), ("1u", 4, C0402), ("100n", 4, C0201)],
    "VDDQ_DDR_CK_S0": [("1u", 2, C0402), ("100n", 1, C0201)],
    "VDDQ_DDR_CKE_S3": [("1u", 2, C0402), ("100n", 1, C0201)],
    "VDDA_DDR_PLL_S0": [("1u", 2, C0402), ("100n", 1, C0201)],
    "VDD_0V75_S0": [("10u", 1, C0603), ("4.7u", 2, C0402), ("1u", 6, C0402), ("100n", 6, C0201)],
    "VDDA_0V75_S0": [("4.7u", 3, C0402), ("1u", 5, C0402), ("100n", 4, C0201)],
    "VDDA_0V85_S0": [("4.7u", 2, C0402), ("1u", 4, C0402), ("100n", 4, C0201)],
    "VCCA_1V8_S0": [("4.7u", 2, C0402), ("1u", 6, C0402), ("100n", 8, C0201)],
    "VCC_1V8_S0": [("1u", 4, C0402), ("100n", 8, C0201)],
    "VDDA_1V2_S0": [("1u", 2, C0402), ("100n", 2, C0201)],
    "VCCA_3V3_S0": [("1u", 2, C0402), ("100n", 2, C0201)],
    "VCC_3V3_S0": [("1u", 1, C0402), ("100n", 3, C0201)],
    "VCC_3V3_S3": [("100n", 1, C0201)],
    "VCC_1V8_S3": [("1u", 1, C0402), ("100n", 1, C0201)],
    "VCC1V8_PMU_DDR_S3": [("1u", 1, C0402), ("100n", 2, C0201)],
    "VDD_0V75_S3": [("1u", 1, C0402), ("100n", 1, C0201)],
    "VCCIO_SD_S0": [("1u", 1, C0402), ("100n", 1, C0201)],
}
LOCAL_PARTS = {  # net -> (part, value, other end)   values S3 (ROCK 5B+ via Vayu Ultra)
    "REXT_OTG0": ("R", "200 1%", "GND"), "REXT_OTG1": ("R", "200 1%", "GND"),
    "REXT_HOST0": ("R", "200 1%", "GND"), "REXT_HOST1": ("R", "200 1%", "GND"),
    "REXT_DP0": ("R", "8.2k 1%", "GND"), "REXT_DP1": ("R", "8.2k 1%", "GND"),
    "REXT_HDMITX0": ("R", "8.2k 1%", "GND"), "REXT_HDMITX1": ("R", "8.2k 1%", "GND"),
    "REXT_HDMIRX": ("R", "200 1%", "GND"),
    "RESREF_PCIE30_0": ("R", "200 1%", "GND"), "RESREF_PCIE30_1": ("R", "200 1%", "GND"),
    "ZQ_CH0_A": ("R", "240 1%", "VDDQ_DDR_S0"), "ZQ_CH0_B": ("R", "240 1%", "VDDQ_DDR_S0"),
    "ZQ_CH1_C": ("R", "240 1%", "VDDQ_DDR_S0"), "ZQ_CH1_D": ("R", "240 1%", "VDDQ_DDR_S0"),
    "DCPHY0_VREG": ("C", "2.2n", "GND"), "DCPHY1_VREG": ("C", "2.2n", "GND"),
}
SOC_LOCAL = ("REXT_", "RESREF_", "ZQ_CH", "DCPHY", "XTAL_24M", "SC_")


def pinmux_nets():
    return {r["ball"]: r["net"] for r in csv.DictReader(PINMUX.open())}


SOC_SUPPLY = re.compile(r"(VDD|VCC|VSS|VPH|^PMUIO)")


def soc_fragment():
    """RK3588 symbol fragment (copied from Vayu Ultra) with its supply pins re-typed from
    bidirectional to power_in, so KiCad ERC checks that every SoC rail is driven."""
    frag = (DATA / "rk3588_symbol.kicad_sym_fragment").read_text()

    def fix(m):
        return m.group(0).replace("(pin bidirectional", "(pin power_in", 1) if SOC_SUPPLY.search(m.group(1)) else m.group(0)
    return re.sub(r'\(pin bidirectional line[^()]*\([^)]*\)[^()]*\([^)]*\) \(name "([^"]*)"', fix, frag)


def sheet_soc():
    frag = soc_fragment()
    node = parse(frag)[0]
    pins = collect_pins(node)
    units = sorted({p["unit"] for p in pins})
    bnet = pinmux_nets()
    notes = ["RK3588 SoC - Vayu Neo Rev A0. Every ball's net comes from hardware/pinmux/vayu-neo-rk3588-pinmux.csv",
             "Ball map: ROCK 5B+ v1.2 (S1); mux: Linux rk3588-base-pinctrl.dtsi (S2); rails and REXT values: S3. All CONFIRM vs Rockchip datasheet (S0)",
             "IO domains: PMUIO1 1.8, PMUIO2 3.3, VCCIO1/3 1.8, VCCIO2 SD, VCCIO4/5/6 3.3, EMMCIO 1.8 V",
             "Decoupling counts per rail from the ROCK 5B+ SoC pages; place per the Rockchip EVB layout (OI-SRC-03)",
             "24 MHz crystal: 22R series, 510k bias, 2x 18 pF (ROCK 5B+); SARADC recovery key 10k pull-up ; board ID divider on SARADC_IN4"]
    s = NeoSheet("04-soc", "RK3588 SoC", notes, SOC_LOCAL, 4000)
    missing = [p["num"] for p in pins if p["num"] not in bnet]
    if missing:
        raise SystemExit(f"pinmux CSV has no row for balls {missing[:10]}")
    for u in units:
        nets = {p["num"]: bnet[p["num"]] for p in pins if p["unit"] == u}
        s.add("U400", ("Vayu:RK3588", node), nets=nets, value="RK3588",
              fp="Vayu:RK3588_FCBGA-1088_23x23mm_P0.65mm", mpn="RK3588", unit=u)
    s.newrow()
    used = set(bnet.values())
    for net, (kind, val, other) in sorted(LOCAL_PARTS.items()):
        if net not in used:
            raise SystemExit(f"local net {net} not on any SoC ball")
        (s.R if kind == "R" else s.C)(net, other, val)
    s.newrow()
    s.add("Y400", "Device:Crystal_GND24", nets={"1": "XIN_24M", "3": "XTAL_24M_OUT", "2": "GND", "4": "GND"},
          value="24MHz 12pF", fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
          mpn="24 MHz 3225, load/ESR/tolerance CONFIRM vs HDG")
    s.R("XOUT_24M", "XTAL_24M_OUT", "22")
    s.R("XIN_24M", "XOUT_24M", "510k")
    s.C("XIN_24M", "GND", "18p C0G")
    s.C("XTAL_24M_OUT", "GND", "18p C0G")
    s.R("VCCA_1V8_S0", "SARADC_KEY_RECOVERY", "10k")
    s.C("SARADC_KEY_RECOVERY", "GND", "100n")
    s.R("VCCA_1V8_S0", "SARADC_HW_ID", "10k 1%")
    s.R("SARADC_HW_ID", "GND", "10k 1% (rev ID)", dnp=True)
    s.C("SARADC_HW_ID", "GND", "100n")
    s.newrow()
    for rail in sorted(DECOUPLING):
        s.caps(rail, DECOUPLING[rail])
        s.newrow(4)
    return s


# ======================================================================== 05 LPDDR5
LP5 = json.loads((DATA / "lpddr5_map.json").read_text())
LP5_FP = "Vayu:LPDDR5_FBGA-315_12.4x15mm_P0.8x0.7mm"
LP5_POWER = [(r"^VDD1", "VCC_1V8_S3"), (r"^VDD2H", "VDD2H_DDR_S3"), (r"^VDD2L", "VDD2L_0V9_DDR_S3"),
             (r"^VDDQ", "VDDQ_DDR_S0"), (r"^VSS", "GND"), (r"^(DNU|NC|RFU)", "NC")]


def ddr_net(name):
    """Same mapping as tools/neo_pinmux.py ddr_net (copied from Vayu Ultra)."""
    from neo_pinmux import ddr_net as dn
    return dn(name)


def lp5_symbol():
    pins = next(iter(LP5.values()))
    sig = sorted(((p, b) for b, (p, n) in pins.items() if not re.match(r"^(VDD|VSS|DNU|NC|RFU)", p)), key=lambda x: x[0])
    pwr = sorted(((p, b) for b, (p, n) in pins.items() if re.match(r"^(VDD|VSS|DNU|NC|RFU)", p)), key=lambda x: x[0])
    parts = []
    for ui, lst in ((1, sig), (2, pwr)):
        half = (len(lst) + 1) // 2
        top = round(((half + 1) * 2.54 / 2) / 2.54) * 2.54
        g = []
        for side, chunk in (("L", lst[:half]), ("R", lst[half:])):
            for i, (name, ball) in enumerate(chunk):
                y = top - (i + 1) * 2.54
                x, a = (-30.48, 0) if side == "L" else (30.48, 180)
                et = "power_in" if re.match(r"^(VDD|VSS)", name) else ("no_connect" if re.match(r"^(DNU|NC|RFU)", name) else "bidirectional")
                g.append(f'(pin {et} line (at {x:.2f} {y:.2f} {a}) (length 5.08) (name "{name}" (effects (font (size 1.0 1.0)))) '
                         f'(number "{ball}" (effects (font (size 1.0 1.0)))))')
        bot = top - (half + 1) * 2.54
        parts.append(f'(symbol "LPDDR5_X32_{ui}_1" (rectangle (start -25.4 {top:.2f}) (end 25.4 {bot:.2f}) '
                     f'(stroke (width 0.254) (type default)) (fill (type background))) ' + " ".join(g) + ")")
    text = ('(symbol "LPDDR5_X32" (pin_names (offset 1.016)) (in_bom yes) (on_board yes) '
            '(property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27)))) '
            '(property "Value" "LPDDR5 x32" (at 0 -2.54 0) (effects (font (size 1.27 1.27)))) '
            f'(property "Footprint" "{LP5_FP}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            '(property "Datasheet" "Micron MT62F 315-ball LPDDR5" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) '
            + " ".join(parts) + ")")
    return parse(text)[0]


def sheet_lpddr5():
    node = lp5_symbol()
    notes = ["LPDDR5 - Vayu Neo Rev A0: 2 packages x32 (64-bit), U500 = CH0 (A/B), U501 = CH1 (C/D)",
             "Ball map: ROCK 5B+ v1.21 p14, checked ball by ball against Antmicro MT62F1G32D4DR (A6 = VDD2L fixed 16 Dec 2026)",
             "Part: Micron MT62F1G32D4DS-031 WT (4 GB, as ROCK 5B+ v1.21) for 8 GB; 16 GB part and Rockchip AVL status CONFIRM (OI-SRC-04)",
             "ZQ 240R 1% to VDDQ ; one DDR_RESET_N for both packages (ROCK 5B+) ; layout: copy the Rockchip EVB exactly"]
    s = NeoSheet("05-lpddr5", "LPDDR5 memory", notes, "ZQ_MEM", 5000)
    for k, (_, pins) in enumerate(sorted(LP5.items())):
        ref = f"U{500 + k}"
        for unit in (1, 2):
            nets = {}
            for b, (p, label) in pins.items():
                if (unit == 2) != bool(re.match(r"^(VDD|VSS|DNU|NC|RFU)", p)):
                    continue
                net = next((r for pat, r in LP5_POWER if re.search(pat, p)), None)
                if net is None:
                    net = f"ZQ_MEM{k}" if p.startswith("ZQ") else ddr_net(label)
                nets[b] = net
            s.add(ref, ("Vayu:LPDDR5_X32", node), nets=nets, value="LPDDR5 x32 (AVL)", fp=LP5_FP,
                  mpn="MT62F1G32D4DS-031 WT, AVL CONFIRM (OI-SRC-04)", unit=unit)
        s.newrow()
        s.R(f"ZQ_MEM{k}", "VDDQ_DDR_S0", "240 1%")
        for rail, plan in (("VDD2H_DDR_S3", [("22u", 1, C0805), ("10u", 2, C0603), ("100n", 14, C0201)]),
                           ("VDDQ_DDR_S0", [("22u", 1, C0805), ("1u", 1, C0402), ("100n", 7, C0201)]),
                           ("VDD2L_0V9_DDR_S3", [("22u", 1, C0805), ("10u", 2, C0603), ("1u", 1, C0402), ("100n", 4, C0201)]),
                           ("VCC_1V8_S3", [("1u", 1, C0402), ("100n", 2, C0201)])):
            s.caps(rail, plan)
        s.newrow()
    return s, node


# ======================================================================== 06 storage
def sheet_storage():
    notes = ["STORAGE AND BOOT - Vayu Neo Rev A0, circuits from ROCK 5B+ v1.2 p15 (microSD) and p21 (eMMC, SPI NOR) via Vayu Ultra",
             "eMMC 5.1 HS400, 1.8 V IO (EMMCIO), 3.3 V core ; DS 22R + 47k ; D0/CMD/RST 10k pull-ups",
             "16 MB SPI NOR W25Q128JV at 3.3 V on FSPI M2 (VCCIO5). J600 fitted -> Q600 grounds FSPI_CLK through 22R: skips SPI boot (ROCK 5B+ circuit)",
             "microSD: 3.3 V switched by SD_PWR_EN through SGM2576 ; IO on VCCIO_SD_S0 (RK806 PLDO5, 3.3/1.8 V) ; ESD on every line",
             "Boot order SPI NOR -> eMMC -> microSD -> USB MaskROM (OI-BOOT-01)"]
    s = NeoSheet("06-storage-boot", "eMMC, SPI NOR, microSD", notes, "ST_", 6000)
    sig = {"DAT0": "EMMC_D0", "DAT1": "EMMC_D1", "DAT2": "EMMC_D2", "DAT3": "EMMC_D3", "DAT4": "EMMC_D4",
           "DAT5": "EMMC_D5", "DAT6": "EMMC_D6", "DAT7": "EMMC_D7", "CMD": "EMMC_CMD", "CLK": "EMMC_CLK",
           "RST_n": "EMMC_RST_N", "VDDI": "ST_EMMC_VDDI", "DS": "ST_EMMC_DS"}
    nets = {b: sig[n] for b, n in EMMC_SIG.items()}
    for b, n in EMMC_PWR.items():
        nets[b] = "VCC_1V8_S3" if n.startswith("VCCQ") else ("VCC_3V3_S3" if n.startswith("VCC") else "GND")
    for b in EMMC_BALLS:
        nets.setdefault(b, "NC")
    s.add("U600", EMMC, nets=nets, value="eMMC 5.1 64 GB", mpn="SanDisk SDINBDG4-64G-ZA or AVL equivalent, CONFIRM vs Rockchip eMMC AVL")
    s.newrow()
    s.C("ST_EMMC_VDDI", "GND", "2.2u 6.3V")
    s.FLAG("ST_EMMC_VDDI")  # VDDI is driven by the eMMC internal regulator (JESD84-B51 VDDi); cap only
    s.C("EMMC_CLK", "GND", "10p 25V")
    s.R("ST_EMMC_DS", "EMMC_DATA_STROBE", "22")
    s.R("ST_EMMC_DS", "GND", "47k")
    for n in ("EMMC_RST_N", "EMMC_D0", "EMMC_CMD"):
        s.R("VCC_1V8_S3", n, "10k")
    s.caps("VCC_1V8_S3", [("100n", 4, C0402), ("4.7u 10V", 1, C0603)])
    s.caps("VCC_3V3_S3", [("100n", 2, C0402), ("4.7u 10V", 1, C0603)])
    s.newrow()
    s.add("U601", W25Q, nets={"1": "FSPI_CS0_N", "6": "FSPI_CLK", "5": "FSPI_D0", "2": "FSPI_D1",
          "3": "FSPI_D2", "7": "FSPI_D3", "8": "VCC_3V3_S3", "4": "GND"}, value="W25Q128JVSIQ", mpn="W25Q128JVSIQ")
    s.R("VCC_3V3_S3", "FSPI_CS0_N", "10k")
    s.R("VCC_3V3_S3", "FSPI_D3", "10k")
    s.C("VCC_3V3_S3", "GND", "100n")
    s.C("VCC_3V3_S3", "GND", "1u")
    s.add("J600", "Connector:Conn_01x02_Pin", nets={"1": "ST_NOR_DIS", "2": "VCC1V8_PMU_DDR_S3"},
          value="NOR_BOOT_DISABLE", fp="Connector_PinHeader_2.00mm:PinHeader_1x02_P2.00mm_Vertical")
    s.R("ST_NOR_DIS", "ST_Q600_B", "10k")
    s.add("Q600", "Device:Q_NPN_BEC", nets={"1": "ST_Q600_B", "2": "GND", "3": "ST_Q600_C"},
          value="MMBT3904", fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904")
    s.R("ST_Q600_C", "FSPI_CLK", "22")
    s.R("ST_Q600_B", "GND", "100k")
    s.newrow()
    s.add("J601", "Connector:Micro_SD_Card_Det_Hirose_DM3AT", nets={
          "1": "SDMMC_D2", "2": "SDMMC_D3", "3": "SDMMC_CMD", "4": "ST_SD_VDD", "5": "ST_SD_CLK", "6": "GND",
          "7": "SDMMC_D0", "8": "SDMMC_D1", "9": "ST_SD_DET", "10": "GND", "11": "GND"},
          value="microSD", fp="Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5", mpn="Hirose DM3AT-SF-PEJM5")
    s.add("U602", SGM2576, nets={"5": "VCC_3V3_S3", "4": "SD_PWR_EN", "2": "GND", "1": "ST_SD_VDD",
          "3": "ST_SD_OCB"}, value="SGM2576", mpn="SGM2576YN5G/TR")
    s.R("SD_PWR_EN", "GND", "100k")
    s.R("ST_SD_OCB", "GND", "4.7k")
    s.C("ST_SD_VDD", "GND", "10u 10V", C0603)
    s.C("ST_SD_VDD", "GND", "100n")
    s.R("SDMMC_CLK", "ST_SD_CLK", "0")
    for n in ("SDMMC_D0", "SDMMC_D1", "SDMMC_D2", "SDMMC_D3", "SDMMC_CMD", "ST_SD_CLK", "ST_SD_DET"):
        s.TVS(n)
    s.R("VCC_3V3_S3", "ST_SD_DET", "10k")
    s.R("ST_SD_DET", "GND", "10k")
    s.R("ST_SD_DET", "ST_Q601_B", "22")
    s.add("Q601", "Device:Q_NPN_BEC", nets={"1": "ST_Q601_B", "2": "GND", "3": "SDMMC_DET"},
          value="MMBT3904", fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904")
    s.R("SDMMC_DET", "VCC1V8_PMU_DDR_S3", "100k")
    return s
