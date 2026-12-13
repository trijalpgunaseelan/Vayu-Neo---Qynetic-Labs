# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Custom schematic symbols for Vayu Neo, each built from a cited pin table.

Every symbol here records where its pin numbers come from. Parts whose pin
numbers come straight from the installed KiCad library are not listed here;
the generator copies those from /usr/share/kicad/symbols at build time.

Sources
  U-P   Vayu Ultra tools/captured_pmic.py (commit dcb784b): RK806-1, RK860, SY8089, SGM2576,
        read from the Radxa ROCK 5B+ v1.2 schematic p30/p31 (secondary source).
  U-POL Vayu Ultra tools/captured_pol.py: TPS56637 pin table (TI SLUSD72, RPA VQFN-HR-10).
  U-USB Vayu Ultra tools/captured_usb.py: SY6280 (ROCK 5B+ p26).
  U-ETH Vayu Ultra tools/captured_eth.py: RTL8125BG (ROCK 5B+ p25), LINK-PP LPJT4540-8GENL (drawing LP20082527).
  U-ST  Vayu Ultra tools/captured_storage.py: eMMC BGA-153 (ROCK 5B+ p21), W25Q128JV (Winbond).
  U-CK  Vayu Ultra tools/captured_blocks.py: Renesas 9FGV0841 (datasheet Table 1, checked pad by pad on Ultra).
  K10   KiCad library v10 (gitlab.com/kicad/libraries/kicad-symbols commit 63659d97): HUSB238_xxxDD, ES8388.
        Those two symbols are not in the KiCad 7 library installed here, so they are rebuilt from the
        v10 pin tables, number for number and with the same electrical types.
"""
import json
from pathlib import Path

from schgen import custom_symbol

DATA = Path(__file__).resolve().parent / "data"
I, O, B, P, PW, PO, OC, NCx = ("input", "output", "bidirectional", "passive", "power_in", "power_out",
                               "open_collector", "no_connect")
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"

# ---------------------------------------------------------------- PMIC family (U-P)
RK806_NAMES = {
    1: "VCC9", 2: "SYNC", 3: "SYNC_CLK", 4: "PWRON", 5: "VOUT8", 6: "SW8", 7: "VCC8", 8: "NLDO5", 9: "VCC14",
    10: "NLDO4", 11: "NLDO3", 12: "NLDO2", 13: "VCC13", 14: "NLDO1", 15: "MOSI/SDA", 16: "SO/PWRCTRL3",
    17: "CLK/SCL", 18: "CS", 19: "INT", 20: "VCCIO", 21: "VCCA", 22: "VCC4", 23: "SW4", 24: "VOUT4",
    25: "VOUT10", 26: "SW10", 27: "VCC10", 28: "VCC6", 29: "SW6", 30: "VOUT6", 31: "FB6", 32: "VDC",
    33: "VCC2_1", 34: "VCC2_2", 35: "SW2_1", 36: "SW2_2", 37: "VOUT2", 38: "FB2", 39: "EXT_EN",
    40: "RESETB", 41: "VOUT7", 42: "SW7", 43: "VCC7", 44: "VCC5", 45: "SW5", 46: "VOUT5", 47: "FB5",
    48: "FB1", 49: "VOUT1", 50: "SW1_1", 51: "SW1_2", 52: "VCC1_1", 53: "VCC1_2", 54: "VCC3", 55: "SW3",
    56: "VOUT3", 57: "PLDO3", 58: "PLDO2", 59: "VCC11", 60: "PLDO1", 61: "PWRCTRL2", 62: "PWRCTRL1",
    63: "PLDO4", 64: "VCC12", 65: "PLDO5", 66: "FB9", 67: "VOUT9", 68: "SW9", 69: "EPAD"}


def _rk806_type(n):
    if n.startswith(("VCC", "EPAD")):
        return PW
    if n in ("SW1_2", "SW2_2"):
        return P  # second pin of a doubled switch node: passive, so ERC sees one driver per net
    if n.startswith(("SW", "PLDO", "NLDO")):
        return PO
    if n.startswith(("VOUT", "FB")):
        return I  # buck output sense / feedback inputs
    if n in ("INT", "RESETB"):
        return OC
    return B


_rk = [(str(k), v, _rk806_type(v)) for k, v in sorted(RK806_NAMES.items())]
RK806 = ("Vayu:RK806-1", custom_symbol("RK806-1", "U", _rk[:35], _rk[35:],
         "Package_DFN_QFN:QFN-68-1EP_8x8mm_P0.4mm_EP5.2x5.2mm_ThermalVias",
         "Rockchip RK806-1 (pin table: ROCK 5B+ v1.2 p31; CONFIRM vs Rockchip datasheet)", body_w=30.48))
RK860 = ("Vayu:RK860", custom_symbol("RK860", "U", [
    ("D1", "VIN_1", PW), ("D2", "VIN_2", PW), ("E1", "VIN_3", PW), ("E2", "VIN_4", PW),
    ("A2", "EN", I), ("A1", "VSEL", I), ("B1", "SDA", B), ("A3", "SCL", I), ("B4", "AGND", PW)], [
    ("D3", "SW_1", PO), ("D4", "SW_2", P), ("E3", "SW_3", P), ("E4", "SW_4", P), ("A4", "VOUT", I),
    ("B2", "GND1", PW), ("B3", "GND2", PW), ("C1", "GND3", PW), ("C2", "GND4", PW), ("C3", "GND5", PW),
    ("C4", "GND6", PW)],
    "Package_CSP:ST_WLCSP-20_1.94x2.40mm_Layout4x5_P0.4mm",
    "Rockchip RK860-2/-3 (pin table: ROCK 5B+ v1.2 p30; package CONFIRM)"))
SY8089 = ("Vayu:SY8089", custom_symbol("SY8089", "U", [("4", "VIN", PW), ("1", "EN", I), ("2", "GND", PW)],
          [("3", "LX", PO), ("5", "FB", I)], SOT235, "Silergy SY8089AAAC (ROCK 5B+ p14/p30)", body_w=12.7))
SGM2576 = ("Vayu:SGM2576", custom_symbol("SGM2576", "U", [("5", "IN", PW), ("4", "EN", I), ("2", "GND", PW)],
           [("1", "VOUT", PO), ("3", "OCB", OC)], SOT235, "SG Micro SGM2576 (ROCK 5B+ p30)", body_w=12.7))

# ---------------------------------------------------------------- POL (U-POL)
TPS56637 = ("Vayu:TPS56637", custom_symbol("TPS56637", "U", [
    ("8", "VIN", PW), ("1", "EN", I), ("10", "MODE", I), ("3", "AGND", PW), ("9", "PGND", PW)], [
    ("6", "SW", PO), ("7", "BOOT", P), ("2", "FB", I), ("4", "PG", OC), ("5", "NC", NCx)],
    "Vayu:TI_RPA0010A_VQFN-HR-10_3x3mm", "https://www.ti.com/lit/ds/symlink/tps56637.pdf", body_w=15.24))

# ---------------------------------------------------------------- USB VBUS switch (U-USB)
SY6280 = ("Vayu:SY6280", custom_symbol("SY6280", "U", [("5", "IN", PW), ("4", "EN", I), ("2", "GND", PW)],
          [("1", "VOUT", PO), ("3", "ISET", P)], SOT235, "Silergy SY6280AAC (ROCK 5B+ p26)", body_w=12.7))

# ---------------------------------------------------------------- Ethernet (U-ETH)
RTL_PINS = {1: "ISOLATEB", 2: "LANWAKEB", 3: "GPI", 4: "VDDREG_4", 5: "VDDREG_5", 6: "POW_EXT_SWR",
            7: "REG_OUT", 8: "DVDD09_8", 9: "CKXTAL2", 10: "CKXTAL1", 11: "AVDD09_11", 12: "RSET",
            13: "MDIP0", 14: "MDIN0", 15: "AVDD33_PLL", 16: "AVDD09_16", 17: "MDIP1", 18: "MDIN1",
            19: "AVDD33_19", 20: "MDIP2", 21: "MDIN2", 22: "AVDD09_22", 23: "MDIP3", 24: "MDIN3",
            25: "LED2/EEDO", 26: "SPICSB/LED0", 27: "LED1/EESK", 28: "DVDD09_28", 29: "DVDD33_29",
            30: "LED0/EEDI/SDA", 31: "EECS/SCL", 32: "EEPROM_SEL", 33: "AVDD33_33", 34: "AVDD33_XTAL",
            35: "LED3", 36: "PERSTB", 37: "EVDD09", 38: "HSOP", 39: "HSON", 40: "GNDTX", 41: "HSIP",
            42: "HSIN", 43: "EVDD33", 44: "REFCLK_P", 45: "REFCLK_N", 46: "DVDD33_46", 47: "DVDD09_47",
            48: "CLKREQB", 49: "EPAD"}


def _rtl_type(n):
    return PW if n.startswith(("AVDD", "DVDD", "EVDD", "VDDREG", "GNDTX", "EPAD")) else B


RTL8125BG = ("Vayu:RTL8125BG", custom_symbol("RTL8125BG", "U",
             [(str(k), v, _rtl_type(v)) for k, v in sorted(RTL_PINS.items()) if k <= 24],
             [(str(k), v, _rtl_type(v)) for k, v in sorted(RTL_PINS.items()) if k > 24],
             "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.3x4.3mm",
             "Realtek RTL8125BG (pin table: ROCK 5B+ v1.2 p25; package CONFIRM vs Realtek drawing)", body_w=30.48))
MAGJACK = ("Vayu:LPJT4540-8GENL", custom_symbol("LPJT4540-8GENL", "J", [
    ("2", "TD1+", P), ("3", "TD1-", P), ("4", "TD2+", P), ("5", "TD2-", P), ("6", "TD3+", P),
    ("7", "TD3-", P), ("8", "TD4+", P), ("9", "TD4-", P), ("1", "GND(CT)", P), ("10", "CHS.GND", P)], [
    ("11", "LEDG_A", P), ("12", "LEDG_K", P), ("13", "LEDY_A", P), ("14", "LEDY_K", P), ("15", "SHIELD", P),
    ("16", "SHIELD", P)],
    "Vayu:RJ45_LINK-PP_LPJT4540-8GENL_Horizontal",
    "LINK-PP LPJT4540-8GENL 2.5GBASE-T RJ45 with magnetics (drawing LP20082527)", body_w=20.32))

# ---------------------------------------------------------------- Storage (U-ST)
EMMC_SIG = {"A3": "DAT0", "A4": "DAT1", "A5": "DAT2", "B2": "DAT3", "B3": "DAT4", "B4": "DAT5", "B5": "DAT6",
            "B6": "DAT7", "M5": "CMD", "M6": "CLK", "K5": "RST_n", "C2": "VDDI", "H5": "DS"}
EMMC_PWR = {"C6": "VCCQ1", "M4": "VCCQ2", "N4": "VCCQ3", "P3": "VCCQ4", "P5": "VCCQ5",
            "E6": "VCC1", "F5": "VCC2", "J10": "VCC3", "K9": "VCC4",
            "J5": "VSS1", "A6": "VSS2", "C4": "VSS3", "E7": "VSS4", "G5": "VSS5", "H10": "VSS6",
            "K8": "VSSQ1", "N2": "VSSQ2", "N5": "VSSQ3", "P4": "VSSQ4", "P6": "VSSQ5"}
EMMC_VSF = {"E9": "VSF1", "E10": "VSF2", "F10": "VSF3", "K10": "VSF4"}
EMMC_BALLS = json.loads((DATA / "emmc_balls.json").read_text())


def _emmc():
    named = {**EMMC_SIG, **EMMC_PWR, **EMMC_VSF}
    left = [(b, n, B if n == "CMD" or n.startswith("DAT") else (I if n in ("CLK", "RST_n") else
            (O if n == "DS" else PW))) for b, n in EMMC_SIG.items()] + [None] + \
           [(b, n, PW) for b, n in EMMC_PWR.items() if n.startswith("VCC")]
    right = [(b, n, PW) for b, n in EMMC_PWR.items() if n.startswith("VSS")] + [None] + \
            [(b, n, NCx) for b, n in EMMC_VSF.items()] + \
            [(b, f"NC_{b}", NCx) for b in EMMC_BALLS if b not in named]
    return ("Vayu:eMMC_153", custom_symbol("eMMC_153", "U", left, right, "Vayu:eMMC_BGA-153_11.5x13mm_P0.5mm",
            "JEDEC eMMC 5.1 BGA-153 (ball list: ROCK 5B+ v1.2 p21)", body_w=25.4))


EMMC = _emmc()
W25Q = ("Vayu:W25Q128JV", custom_symbol("W25Q128JV", "U", [
    ("1", "~{CS}", I), ("6", "CLK", I), ("5", "DI(IO0)", B), ("2", "DO(IO1)", B), ("3", "~{WP}(IO2)", B),
    ("7", "~{HOLD}(IO3)", B)], [("8", "VCC", PW), ("4", "GND", PW)],
    "Package_SO:SOIC-8_5.23x5.23mm_P1.27mm", "Winbond W25Q128JV", body_w=17.78))

# ---------------------------------------------------------------- PCIe clock (U-CK)
CK_FP = "Vayu:Renesas_NDG48P2_VFQFPN-48_6x6mm_P0.4mm_EP4.2x4.2mm"
CK_DIF = [(15, 16, 14), (18, 19, 17), (23, 24, 25), (26, 27, 28), (32, 33, 34), (35, 36, 37), (41, 42, 43), (44, 45, 46)]
CK_VDD = [5, 6, 12, 20, 38, 30]
CK_VDDIO = [13, 21, 31, 39, 47]
CK_GND = [2, 8, 9, 22, 29, 40, 49]


def _ck():
    names = {5: "VDDXTAL1.8", 6: "VDDREF1.8", 12: "VDDDIG1.8", 20: "VDD1.8", 38: "VDD1.8", 30: "VDDA1.8",
             2: "GNDXTAL", 8: "GNDREF", 9: "GNDDIG", 22: "GND", 29: "GNDA", 40: "GND", 49: "EPAD"}
    left = [(str(n), names[n], PW) for n in CK_VDD] + [(str(n), "VDDIO", PW) for n in CK_VDDIO] + [None] + \
           [("3", "X1_25", I), ("4", "X2", O), ("10", "SCLK_3.3", I), ("11", "SDATA_3.3", B),
            ("48", "~{CKPWRGD_PD}", I), ("1", "vSS_EN_tri", I), ("7", "vSADR/REF1.8", B), None] + \
           [(str(n), names[n], PW) for n in CK_GND]
    right = []
    for i, (p, n, oe) in enumerate(CK_DIF):
        right += [(str(oe), f"~{{vOE{i}}}", I), (str(p), f"DIF{i}", O), (str(n), f"~{{DIF{i}}}", O)]
    return ("Vayu:9FGV0841AKILF", custom_symbol("9FGV0841AKILF", "U", left, right, CK_FP,
            "Renesas 9FGV0841 8-output 1.8 V PCIe clock generator (pin table as checked on Vayu Ultra)", body_w=40.64))


CK9FGV = _ck()

# ---------------------------------------------------------------- K10 rebuilds
HUSB238 = ("Vayu:HUSB238_xxxDD", custom_symbol("HUSB238_xxxDD", "U", [
    ("1", "VIN", PW), ("4", "CC1", B), ("5", "CC2", B), ("2", "D+", B), ("3", "D-", B), ("11", "GND", PW)], [
    ("6", "SDA", B), ("7", "SCL", I), ("8", "VSET", I), ("9", "ISET", I), ("10", "GATE", OC)],
    "Package_DFN_QFN:WDFN-10-1EP_3x3mm_P0.5mm_EP1.8x2.5mm",
    "https://cdn-learn.adafruit.com/assets/assets/000/125/150/original/husb238_datasheet_full.pdf", body_w=15.24))
ES8388 = ("Vayu:ES8388", custom_symbol("ES8388", "U", [
    ("1", "MCLK", I), ("5", "SCLK", B), ("7", "LRCK", B), ("6", "DSDIN", I), ("8", "ASDOUT", O),
    ("28", "CCLK", I), ("27", "CDATA", B), ("26", "CE", I), None,
    ("24", "LIN1", I), ("23", "RIN1", I), ("22", "LIN2", I), ("21", "RIN2", I), None,
    ("9", "NC", NCx), ("25", "NC", NCx)], [
    ("2", "DVDD", PW), ("3", "PVDD", PW), ("17", "AVDD", PW), ("16", "HPVDD", PW), None,
    ("12", "LOUT1", O), ("11", "ROUT1", O), ("15", "LOUT2", O), ("14", "ROUT2", O), None,
    ("10", "VREF", I), ("19", "ADCVREF", I), ("20", "VMID", I), None,
    ("4", "DGND", PW), ("18", "AGND", PW), ("13", "HPGND", PW), ("29", "EPAD", P)],
    "Vayu:Everest_QFN-28-1EP_4x4mm_P0.45mm_EP2.6x2.6mm", "http://www.everest-semi.com/pdf/ES8388%20DS.pdf",
    body_w=20.32))

def _m2_host():
    """KiCad Bus_M.2_Socket_M with REFCLKp/n re-typed output -> input. The library symbol types the
    socket's REFCLK from the card's view; on a host board the clock generator drives it."""
    import schgen
    node, _ = schgen.lib_symbol("Connector:Bus_M.2_Socket_M")
    node[1] = schgen.q("Bus_M.2_Socket_M_Host")
    schgen._rename_units(node, "Bus_M.2_Socket_M", "Bus_M.2_Socket_M_Host")
    for sub in node:
        if isinstance(sub, list) and sub[0] == "symbol":
            for p in sub:
                if isinstance(p, list) and p[0] == "pin":
                    nm = next(x for x in p if isinstance(x, list) and x[0] == "name")
                    if schgen.unq(nm[1]) in ("REFCLKp", "REFCLKn"):
                        p[1] = "input"
    return node


M2M_HOST = ("Vayu:Bus_M.2_Socket_M_Host", _m2_host())

CUSTOM = [M2M_HOST, RK806, RK860, SY8089, SGM2576, TPS56637, SY6280, RTL8125BG, MAGJACK, EMMC, W25Q, CK9FGV, HUSB238, ES8388]
