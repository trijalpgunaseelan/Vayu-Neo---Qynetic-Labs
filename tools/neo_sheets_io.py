# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Neo sheets 07-12: PCIe and M.2, Ethernet and Wi-Fi, USB, video, audio, GPIO and misc."""
from neo_parts import (M2M_HOST, CK9FGV, CK_DIF, CK_VDD, CK_VDDIO, CK_GND, RTL8125BG, RTL_PINS, MAGJACK, SY8089, SY6280,
                       ES8388)
from neo_sheet import NeoSheet, C0201, C0402, C0603, C0805, C1206, R0402, FB0402, SOT23

M2M_FP = "Vayu:M.2_Socket_KeyM_TE_1-2199230-5"
M2E_FP = "Vayu:M.2_Socket_KeyE_TE_1-2199230-1"
CMC = "Inductor_SMD:L_CommonModeChoke_TDK_ACM2520-2P"
FPC22 = "Connector_FFC-FPC:TE_2-1734839-2_1x22-1MP_P0.5mm_Horizontal"


# ======================================================================== 07 PCIe 3.0 + M.2 Key-M x2
def _m2_keym(s, ref, slot, rail, lanes, refclk, perst, clkreq, wake, value, mpn):
    """Key-M socket, host side. Pin map as Vayu Ultra captured_slots._m2 (KiCad Bus_M.2_Socket_M numbering)."""
    pin_per = {0: ("43", "41"), 1: ("31", "29"), 2: ("19", "17"), 3: ("7", "5")}   # card PERp/n (host TX)
    pin_pet = {0: ("49", "47"), 1: ("37", "35"), 2: ("25", "23"), 3: ("13", "11")}  # card PETp/n (host RX)
    nets = {n: "GND" for n in ("1", "3", "9", "15", "21", "27", "33", "39", "45", "51", "57", "71", "73", "75")}
    nets.update({n: rail for n in ("2", "4", "12", "14", "16", "18", "70", "72", "74")})
    nets.update({n: "NC" for n in ("6", "8", "20", "22", "24", "26", "28", "30", "32", "34", "36", "38", "40", "42",
                                   "44", "46", "48", "56", "58", "67", "68", "69")})
    for i in range(4):
        (pp, pn), (tp, tn) = pin_per[i], pin_pet[i]
        if i < lanes:
            nets[pp], nets[pn] = f"PC_{slot}_PER{i}_P", f"PC_{slot}_PER{i}_N"
            nets[tp], nets[tn] = f"PCIE3_{slot}_RX{i}_P", f"PCIE3_{slot}_RX{i}_N"
        else:
            nets[pp] = nets[pn] = nets[tp] = nets[tn] = "NC"
    nets.update({"50": perst, "52": clkreq, "54": wake, "55": refclk + "_P", "53": refclk + "_N",
                 "10": f"PC_{slot}_LED"})
    s.add(ref, M2M_HOST, nets=nets, value=value, fp=M2M_FP, mpn=mpn)
    for i in range(lanes):
        s.C(f"PCIE3_{slot}_TX{i}_P", f"PC_{slot}_PER{i}_P", "220n", C0201)
        s.C(f"PCIE3_{slot}_TX{i}_N", f"PC_{slot}_PER{i}_N", "220n", C0201)
    s.caps(rail, [("22u 10V", 2, C0805), ("100n", 2, C0402)])
    s.R("3V3_SYS", clkreq, "10k")
    s.R("3V3_SYS", wake, "10k")
    s.R(perst, "GND", "100k")
    s.R(rail, f"PC_{slot}_LEDA", "1k")
    s.LED(f"PC_{slot}_LEDA", f"PC_{slot}_LED", f"{slot} activity")
    s.newrow()


def sheet_pcie():
    notes = ["PCIe 3.0 AND M.2 - Vayu Neo Rev A0 (locked: 2x2 split)",
             "J700 AI M.2 Key-M 2280 (Hailo-8 class): PCIe 3.0 x2 on PHY port 0 / pcie3x4 controller",
             "J701 NVMe M.2 Key-M 2280: PCIe 3.0 x2 on PHY port 1 / pcie3x2 controller",
             "100 MHz refclk: 9FGV0841 (Renesas, pin table checked on Vayu Ultra) DIF0/1 -> SoC PHY ports 0/1, DIF2 -> AI, DIF3 -> NVMe ; DIF4-7 disabled",
             "Decision pending Rockchip (C-08, OI-CLK-01): if the EVB sources refclk from the SoC, U701 and Y700 become DNP",
             "Host TX AC caps 220 nF 0201 ; PERST# 100k pull-down (held in reset until software) ; CLKREQ#/WAKE# 10k pull-ups",
             "Slot 3.3 V: 3V3_AI_SLOT / 3V3_NVME_SLOT from sheet 02 (buck + 3 A limit per slot)"]
    s = NeoSheet("07-pcie-m2", "PCIe 3.0 clock and M.2 Key-M slots", notes, "PC_", 7000)
    s.add("U700", "Regulator_Linear:AP2112K-1.8", nets={"1": "3V3_SYS", "2": "GND", "3": "3V3_SYS", "4": "NC",
          "5": "PC_CK_1V8"}, value="AP2112K-1.8", mpn="AP2112K-1.8TRG1")
    s.C("3V3_SYS", "GND", "1u")
    s.C("PC_CK_1V8", "GND", "1u")
    ck = {str(n): "PC_CK_1V8" for n in CK_VDD + CK_VDDIO}
    ck.update({str(n): "GND" for n in CK_GND})
    ck.update({"3": "PC_XIN", "4": "PC_XOUT", "10": "I2C1_SCL", "11": "I2C1_SDA", "48": "PC_CKPWRGD", "1": "NC", "7": "NC"})
    outs = ["PCIE3_PHY_REFCLK0", "PCIE3_PHY_REFCLK1", "PC_AI_REFCLK", "PC_NVME_REFCLK"]
    for i, (p, n, oe) in enumerate(CK_DIF):
        if i < len(outs):
            ck[str(p)], ck[str(n)], ck[str(oe)] = outs[i] + "_P", outs[i] + "_N", "GND"
        else:
            ck[str(p)], ck[str(n)], ck[str(oe)] = "NC", "NC", "PC_CK_1V8"
    s.add("U701", CK9FGV, nets=ck, value="9FGV0841AKILF", mpn="9FGV0841AKILF, CONFIRM need (C-08) and lifecycle")
    s.add("Y700", "Device:Crystal_GND24", nets={"1": "PC_XIN", "3": "PC_XOUT", "2": "GND", "4": "GND"},
          value="25MHz 8pF", fp="Crystal:Crystal_SMD_2520-4Pin_2.5x2.0mm", mpn="25 MHz per 9FGV0841 datasheet, TBD Stage 7")
    s.R("PC_CK_1V8", "PC_CKPWRGD", "10k")
    s.caps("PC_CK_1V8", [("100n", len(CK_VDD) + len(CK_VDDIO), C0201)])
    s.newrow()
    _m2_keym(s, "J700", "AI", "3V3_AI_SLOT", 2, "PC_AI_REFCLK", "AI_PERST_N", "AI_CLKREQ_N", "AI_WAKE_N",
             "M.2 M 2280 AI (Gen3 x2)", "TE 1-2199230-5")
    _m2_keym(s, "J701", "NVME", "3V3_NVME_SLOT", 2, "PC_NVME_REFCLK", "NVME_PERST_N", "NVME_CLKREQ_N", "NVME_WAKE_N",
             "M.2 M 2280 NVMe (Gen3 x2)", "TE 1-2199230-5")
    return s


# ======================================================================== 08 2.5GbE + Wi-Fi
def sheet_eth():
    notes = ["2.5GbE + Wi-Fi - Vayu Neo Rev A0",
             "RTL8125BG on combo PHY0 (pcie2x1l2), circuit per ROCK 5B+ v1.2 p25 via Vayu Ultra: LP3218 0.95 V core, 25 MHz crystal, RSET 2.49k",
             "PCIe AC caps both directions (both ends on board) ; refclk from the combo PHY (PCIE2_LAN_REFCLK)",
             "Magjack LINK-PP LPJT4540-8GENL (centre-tap caps inside) ; footprint from LINK-PP drawing LP20082527",
             "M.2 Key-E 2230 (AX210): PCIe 2.1 x1 on combo PHY1 + USB 2.0 from hub port 3 (Bluetooth) ; CLKREQ# tied low (refclk always on)",
             "SUSCLK not connected: the RTC 32 kHz output is a 1.8 V net for the SoC (optional on AX210, CONFIRM with Intel)"]
    s = NeoSheet("08-eth-wifi", "2.5GbE and M.2 Key-E Wi-Fi", notes, "EW_", 8000)
    p = "EW_"
    v33, core = p + "V3P3A", p + "VDD09"
    rail = {"AVDD33_19": p + "AVDD33", "AVDD33_33": p + "AVDD33", "AVDD33_PLL": p + "AVDD33_PLL",
            "AVDD33_XTAL": p + "AVDD33_XTAL", "DVDD33_29": p + "DVDD33", "DVDD33_46": p + "DVDD33",
            "VDDREG_4": p + "VDDREG", "VDDREG_5": p + "VDDREG", "EVDD33": p + "EVDD33",
            "DVDD09_8": core, "DVDD09_28": core, "DVDD09_47": core,
            "AVDD09_11": p + "AVDD09", "AVDD09_16": p + "AVDD09", "AVDD09_22": p + "AVDD09",
            "EVDD09": p + "EVDD09", "GNDTX": "GND", "EPAD": "GND"}
    nets = {str(pin): rail[name] for pin, name in RTL_PINS.items() if name in rail}
    nets.update({"1": p + "ISOLATEB", "2": "LAN_WAKE_N", "3": p + "GPI", "6": p + "SWR_EN", "7": p + "REG_OUT",
                 "9": p + "XT2", "10": p + "XT1", "12": p + "RSET",
                 "13": p + "MDI0P", "14": p + "MDI0N", "17": p + "MDI1P", "18": p + "MDI1N",
                 "20": p + "MDI2P", "21": p + "MDI2N", "23": p + "MDI3P", "24": p + "MDI3N",
                 "25": p + "LED2", "26": "NC", "27": p + "LED1", "30": p + "LED0", "31": "NC", "32": "NC",
                 "35": "NC", "36": "LAN_PERST_N", "38": p + "HSOP", "39": p + "HSON", "41": p + "HSIP",
                 "42": p + "HSIN", "44": "PCIE2_LAN_REFCLK_P", "45": "PCIE2_LAN_REFCLK_N", "48": "LAN_CLKREQ_N"})
    s.add("U800", RTL8125BG, nets=nets, value="RTL8125BG-CG", mpn="RTL8125BG-CG")
    s.newrow()
    s.C("PCIE2_LAN_TX_P", p + "HSIP", "100n")
    s.C("PCIE2_LAN_TX_N", p + "HSIN", "100n")
    s.C(p + "HSOP", "PCIE2_LAN_RX_P", "100n")
    s.C(p + "HSON", "PCIE2_LAN_RX_N", "100n")
    s.R("3V3_SYS", "LAN_CLKREQ_N", "4.7k")
    s.R("3V3_SYS", "LAN_WAKE_N", "4.7k")
    s.R("3V3_SYS", v33, "0")
    s.R(v33, p + "AVDD33", "0")
    s.caps(p + "AVDD33", [("2.2u 6.3V", 3, C0402)])
    s.FB(v33, p + "AVDD33_PLL", fp=FB0402)
    s.caps(p + "AVDD33_PLL", [("100n", 1, C0402), ("10u 6.3V", 1, C0603)])
    s.R(v33, p + "DVDD33", "0")
    s.caps(p + "DVDD33", [("100n", 2, C0402)])
    s.R(v33, p + "VDDREG", "0")
    s.caps(p + "VDDREG", [("100n", 2, C0402), ("4.7u 6.3V", 2, C0402)])
    s.R(v33, p + "EVDD33", "0")
    s.C(p + "EVDD33", "GND", "1u")
    s.R(v33, p + "AVDD33_XTAL", "0")
    s.C(p + "AVDD33_XTAL", "GND", "2.2u 6.3V")
    s.newrow()
    s.R(core, p + "AVDD09", "0")
    s.caps(p + "AVDD09", [("2.2u 6.3V", 3, C0402)])
    s.R(core, p + "EVDD09", "0")
    s.caps(p + "EVDD09", [("100n", 2, C0402)])
    s.caps(core, [("10u 6.3V", 2, C0603), ("2.2u 6.3V", 1, C0603)])
    s.C(p + "REG_OUT", "GND", "100n")
    s.add("U801", SY8089, nets={"4": v33, "1": p + "BUCK_EN", "2": "GND", "3": p + "SW", "5": p + "FB"},
          value="LP3218-AB5F", mpn="LowPower LP3218-AB5F (SY8089 pinout, ROCK 5B+ p25)")
    s.C(v33, "GND", "22u 6.3V", C0805)
    s.C(v33, "GND", "100n")
    s.R(p + "SWR_EN", p + "BUCK_EN", "1k")
    s.L(p + "SW", core, "1u", "Inductor_SMD:L_1008_2520Metric", mpn="1uH 1.5A, TBD Stage 7")
    s.R(core, p + "FB", "69.8k 1%")
    s.R(p + "FB", "GND", "120k 1%")
    s.C(core, p + "FB", "22p")
    s.C(core, "GND", "22u 6.3V", C0805)
    s.C(core, "GND", "100n")
    s.newrow()
    s.R("3V3_SYS", p + "ISOLATEB", "1k")
    s.R(p + "ISOLATEB", "GND", "15k")
    s.R(v33, p + "GPI", "4.7k")
    s.R(v33, p + "LED1", "4.7k")
    s.R(p + "RSET", "GND", "2.49k 1%")
    s.add("Y800", "Device:Crystal_GND24", nets={"1": p + "XT1", "3": p + "XT2", "2": "GND", "4": "GND"},
          value="25MHz 12pF", fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="25 MHz 12 pF 3225, TBD Stage 7")
    s.C(p + "XT1", "GND", "27p")
    s.C(p + "XT2", "GND", "27p")
    s.add("J800", MAGJACK, nets={"2": p + "MDI0P", "3": p + "MDI0N", "4": p + "MDI1P", "5": p + "MDI1N",
          "6": p + "MDI2P", "7": p + "MDI2N", "8": p + "MDI3P", "9": p + "MDI3N", "1": "GND", "10": "GND",
          "11": v33, "12": p + "LEDG_K", "13": v33, "14": p + "LEDY_K", "15": "GND", "16": "GND"},
          value="RJ45 2.5GbE", mpn="LINK-PP LPJT4540-8GENL")
    s.R(p + "LED0", p + "LEDG_K", "249")
    s.R(p + "LED2", p + "LEDY_K", "249")
    s.newrow()
    m2 = {n: "GND" for n in ("1", "7", "18", "33", "39", "45", "51", "57", "63", "69", "75")}
    m2.update({n: "3V3_SYS" for n in ("2", "4", "72", "74")})
    m2.update({"3": "USB_HUB_DN3_DP", "5": "USB_HUB_DN3_DM", "35": "PCIE2_WIFI_RX_P", "37": "PCIE2_WIFI_RX_N",
               "41": p + "WF_PER_P", "43": p + "WF_PER_N", "47": "PCIE2_WIFI_REFCLK_P", "49": "PCIE2_WIFI_REFCLK_N",
               "50": "NC", "52": "WIFI_PERST_N", "53": p + "WF_CLKREQ", "54": "WIFI_DISABLE2_N",
               "55": "WIFI_WAKE_N", "56": "WIFI_DISABLE1_N"})
    for n in ("6", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "19", "20", "21", "22", "23", "32", "34",
              "36", "38", "40", "42", "44", "46", "48", "58", "59", "60", "61", "62", "64", "65", "66", "67", "68", "70",
              "71", "73"):
        m2[n] = "NC"
    s.add("J801", "Connector:Bus_M.2_Socket_E", nets=m2, value="M.2 Key-E 2230 (AX210)", fp=M2E_FP,
          mpn="TE 1-2199230-1")
    s.C("PCIE2_WIFI_TX_P", p + "WF_PER_P", "100n")
    s.C("PCIE2_WIFI_TX_N", p + "WF_PER_N", "100n")
    s.R(p + "WF_CLKREQ", "GND", "0")
    s.caps("3V3_SYS", [("22u 10V", 2, C0805), ("100n", 1, C0402), ("10n", 1, C0402)])
    s.R("3V3_SYS", "WIFI_DISABLE1_N", "10k")
    s.R("3V3_SYS", "WIFI_DISABLE2_N", "10k")
    s.R("3V3_SYS", "WIFI_WAKE_N", "10k")
    s.R("WIFI_PERST_N", "GND", "100k")
    for n in (v33, core, p + "AVDD33", p + "AVDD33_PLL", p + "DVDD33", p + "VDDREG", p + "EVDD33",
              p + "AVDD33_XTAL", p + "AVDD09", p + "EVDD09"):
        s.FLAG(n)
    return s


# ======================================================================== 09 USB
def sheet_usb():
    notes = ["USB - Vayu Neo Rev A0 (circuits per ROCK 5B+ v1.2 p26/p28 via Vayu Ultra)",
             "J900 USB-C data: USB 3 + DP alt mode (USBDP PHY0) + OTG (MaskROM flashing). FUSB302B on I2C1 (0x22). Not a power input (C-02)",
             "J901 stacked USB-A 3.0: top = USBDP PHY1 lane 1 + OTG1 USB 2.0 ; bottom = combo PHY2 USB 3 + HOST1 USB 2.0",
             "U903 USB2514B hub on HOST0 (C-01): DN1/DN2 -> J902 stacked USB-A 2.0, DN3 -> M.2 Key-E Bluetooth, DN4 -> test pads",
             "VBUS: SY6280 per port (ROCK 5B+ ISET values: 6.8k on USB 3, 4.7k on USB 2) ; ESD on every external line",
             "Hub straps, crystal and filter values: CONFIRM vs Microchip USB2514B datasheet (marked)",
             "J904 debug UART2 3-pin header, 3.3 V, 1.5 Mbaud"]
    s = NeoSheet("09-usb", "USB-C, USB-A, USB 2.0 hub, debug UART", notes, "US_", 9000)

    def esd4(a, b, c, d):
        s.add(s.nx("D"), "Power_Protection:TPD4E05U06DQA", nets={"1": a, "2": b, "4": c, "5": d, "3": "GND",
              "8": "GND", "6": "NC", "7": "NC", "9": "NC", "10": "NC"}, value="TPD4E05U06DQAR", mpn="TPD4E05U06DQAR")

    def choke(dp_in, dm_in, dp_out, dm_out):
        s.add(s.nx("L"), "Device:L_Coupled", nets={"1": dp_in, "2": dp_out, "3": dm_in, "4": dm_out},
              value="90R@100MHz CMC", fp=CMC, mpn="TDK ACM2012D-900 class, TBD Stage 7")

    def vbus_switch(en, out, iset):
        u = s.nx("U")
        s.add(u, SY6280, nets={"5": "5V0_SYS", "4": en, "2": "GND", "1": out, "3": out.replace("VBUS", "ISET")},
              value="SY6280AAC", mpn="SY6280AAC")
        s.R(out.replace("VBUS", "ISET"), "GND", iset)
        s.C("5V0_SYS", "GND", "1u 10V")
        s.C(out, "GND", "22u 10V", C0805)
        s.C(out, "GND", "100n")

    # ---------------- USB-C data
    s.add("J900", "Connector:USB_C_Receptacle", nets={
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
        "A4": "US_VBUS_C", "A9": "US_VBUS_C", "B4": "US_VBUS_C", "B9": "US_VBUS_C",
        "A2": "US_C_TX1P", "A3": "US_C_TX1N", "B11": "US_C_RX1P", "B10": "US_C_RX1N",
        "B2": "US_C_TX2P", "B3": "US_C_TX2N", "A11": "US_C_RX2P", "A10": "US_C_RX2N",
        "A5": "US_CC1", "B5": "US_CC2", "A6": "US_C_DP", "B6": "US_C_DP", "A7": "US_C_DM", "B7": "US_C_DM",
        "A8": "US_SBU1", "B8": "US_SBU2"}, value="USB-C DATA", fp="Connector_USB:USB_C_Receptacle_Amphenol_12401610E4-2A",
        mpn="Amphenol 12401610E4#2A")
    for soc, con in (("TYPEC0_SSTX1_P", "US_C_TX1P"), ("TYPEC0_SSTX1_N", "US_C_TX1N"),
                     ("TYPEC0_SSTX2_P", "US_C_TX2P"), ("TYPEC0_SSTX2_N", "US_C_TX2N")):
        s.C(soc, con, "100n", C0201)
    for soc, con in (("TYPEC0_SSRX1_P", "US_C_RX1P"), ("TYPEC0_SSRX1_N", "US_C_RX1N"),
                     ("TYPEC0_SSRX2_P", "US_C_RX2P"), ("TYPEC0_SSRX2_N", "US_C_RX2N")):
        s.R(soc, con, "0", fp="Resistor_SMD:R_0201_0603Metric")
    esd4("US_C_TX1P", "US_C_TX1N", "US_C_RX1P", "US_C_RX1N")
    esd4("US_C_TX2P", "US_C_TX2N", "US_C_RX2P", "US_C_RX2N")
    s.R("TYPEC0_USB2_DP", "US_C_DPR", "2.2")
    s.R("TYPEC0_USB2_DM", "US_C_DMR", "2.2")
    choke("US_C_DPR", "US_C_DMR", "US_C_DP", "US_C_DM")
    s.C("TYPEC0_SBU1", "US_SBU1", "100n")
    s.C("TYPEC0_SBU2", "US_SBU2", "100n")
    s.R("US_SBU1", "GND", "2M")
    s.R("US_SBU2", "GND", "2M")
    s.R("TYPEC0_SBU1_DC", "US_SBU1", "100k")
    s.R("TYPEC0_SBU2_DC", "US_SBU2", "100k")
    for n in ("US_C_DP", "US_C_DM", "US_CC1", "US_CC2", "US_SBU1", "US_SBU2"):
        s.TVS(n)
    s.newrow()
    s.add("U900", "Interface_USB:FUSB302BMPX", nets={"10": "US_CC1", "11": "US_CC1", "1": "US_CC2",
          "14": "US_CC2", "2": "US_VBUS_C", "3": "VCC_3V3_S3", "4": "VCC_3V3_S3", "5": "CC_INT_L", "6": "I2C1_SCL",
          "7": "I2C1_SDA", "8": "GND", "9": "GND", "15": "GND", "12": "5V0_SYS", "13": "5V0_SYS"},
          value="FUSB302BMPX", mpn="FUSB302BMPX")
    s.C("US_CC1", "GND", "220p 50V")
    s.C("US_CC2", "GND", "220p 50V")
    s.C("VCC_3V3_S3", "GND", "100n")
    s.C("5V0_SYS", "GND", "1u")
    s.C("5V0_SYS", "GND", "100n")
    s.R("VCC_3V3_S0", "CC_INT_L", "10k")
    vbus_switch("TYPEC0_5V_PWREN", "US_VBUS_C", "6.8k")
    s.R("TYPEC0_5V_PWREN", "GND", "100k")
    s.R("US_VBUS_C", "TYPEC0_VBUSDET", "10k")
    s.R("TYPEC0_VBUSDET", "GND", "20k")
    s.C("TYPEC0_VBUSDET", "GND", "100n")
    s.newrow()
    # ---------------- stacked USB-A 3.0
    for u, port, ssp in ((1, "A1", "USB3_A1"), (2, "A2", "USB3_A2")):
        b = 0 if u == 1 else 9
        s.add("J901", "Connector:USB3_A_Stacked", nets={
            str(1 + b): f"US_VBUS_{port}", str(2 + b): f"US_{port}_DM", str(3 + b): f"US_{port}_DP", str(4 + b): "GND",
            str(5 + b): f"US_{port}_RXN", str(6 + b): f"US_{port}_RXP", str(7 + b): "GND",
            str(8 + b): f"US_{port}_TXN", str(9 + b): f"US_{port}_TXP", "19": "GND"},
            value="USB 3.0 A x2 stacked", fp="Connector_USB:USB3_A_Molex_48406-0001_Horizontal_Stacked",
            mpn="Molex 48406-0003", unit=u)
        s.C(f"{ssp}_SSTX_P", f"US_{port}_TXP", "100n", C0201)
        s.C(f"{ssp}_SSTX_N", f"US_{port}_TXN", "100n", C0201)
        s.R(f"{ssp}_SSRX_P", f"US_{port}_RXP", "0", fp="Resistor_SMD:R_0201_0603Metric")
        s.R(f"{ssp}_SSRX_N", f"US_{port}_RXN", "0", fp="Resistor_SMD:R_0201_0603Metric")
        esd4(f"US_{port}_TXP", f"US_{port}_TXN", f"US_{port}_RXP", f"US_{port}_RXN")
        choke(f"{ssp}_USB2_DP", f"{ssp}_USB2_DM", f"US_{port}_DP", f"US_{port}_DM")
        s.TVS(f"US_{port}_DP")
        s.TVS(f"US_{port}_DM")
        vbus_switch("USB_HOST_PWREN", f"US_VBUS_{port}", "6.8k")
        s.newrow()
    s.R("USB_HOST_PWREN", "GND", "100k")
    s.R("US_VBUS_A1", "USB3_A1_VBUSDET", "10k")
    s.R("USB3_A1_VBUSDET", "GND", "20k")
    s.C("USB3_A1_VBUSDET", "GND", "100n")
    s.newrow()
    # ---------------- USB 2.0 hub
    hub = {"1": "US_HUB_DN1_DM", "2": "US_HUB_DN1_DP", "3": "US_HUB_DN2_DM", "4": "US_HUB_DN2_DP",
           "6": "USB_HUB_DN3_DM", "7": "USB_HUB_DN3_DP", "8": "US_HUB_DN4_DM", "9": "US_HUB_DN4_DP",
           "5": "US_HUB_3V3A", "10": "US_HUB_3V3A", "29": "US_HUB_3V3A", "36": "US_HUB_3V3A",
           "15": "3V3_SYS", "23": "3V3_SYS", "11": "GND", "37": "GND",
           "12": "NC", "16": "NC", "18": "NC", "20": "NC",
           "13": "US_HUB_OCS_N", "17": "US_HUB_OCS_N", "19": "US_HUB_OCS_N", "21": "US_HUB_OCS_N",
           "14": "US_HUB_CRFILT", "22": "US_HUB_SDA", "24": "US_HUB_SCL", "25": "US_HUB_CFG1",
           "26": "HUB_RST_N", "27": "US_HUB_VBUSDET", "28": "US_HUB_LOCALPWR",
           "30": "USB2_HUB_UP_DM", "31": "USB2_HUB_UP_DP", "32": "US_HUB_XO", "33": "US_HUB_XI",
           "34": "US_HUB_PLLFILT", "35": "US_HUB_RBIAS"}
    s.add("U903", "Interface_USB:USB2514B_Bi", nets=hub, value="USB2514B/M2", mpn="Microchip USB2514B-AEZC")
    s.FB("3V3_SYS", "US_HUB_3V3A", fp=FB0402)
    s.caps("US_HUB_3V3A", [("100n", 4, C0402), ("4.7u 10V", 1, C0603)])
    s.caps("3V3_SYS", [("100n", 2, C0402)])
    s.C("US_HUB_CRFILT", "GND", "1u [CONFIRM]")
    s.C("US_HUB_PLLFILT", "GND", "1u [CONFIRM]")
    s.R("US_HUB_RBIAS", "GND", "12k 1% [CONFIRM]")
    s.R("3V3_SYS", "US_HUB_OCS_N", "10k")
    s.R("US_HUB_SDA", "GND", "10k strap [CONFIRM]")
    s.R("US_HUB_SCL", "GND", "10k strap [CONFIRM]")
    s.R("US_HUB_CFG1", "GND", "10k strap [CONFIRM]")
    s.R("US_HUB_LOCALPWR", "GND", "10k strap [CONFIRM]")
    s.R("3V3_SYS", "US_HUB_VBUSDET", "10k")
    s.R("3V3_SYS", "HUB_RST_N", "10k")
    s.add("Y903", "Device:Crystal_GND24", nets={"1": "US_HUB_XI", "3": "US_HUB_XO", "2": "GND", "4": "GND"},
          value="24MHz [CONFIRM]", fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="TBD Stage 7")
    s.C("US_HUB_XI", "GND", "18p [CONFIRM]")
    s.C("US_HUB_XO", "GND", "18p [CONFIRM]")
    s.R("US_HUB_XI", "US_HUB_XO", "1M [CONFIRM]")
    s.TP("US_HUB_DN4_DP")
    s.TP("US_HUB_DN4_DM")
    s.newrow()
    s.add("J902", "Connector:USB_A_Stacked", nets={"1": "US_VBUS_B1", "2": "US_B1_DM", "3": "US_B1_DP", "4": "GND",
          "5": "US_VBUS_B2", "6": "US_B2_DM", "7": "US_B2_DP", "8": "GND", "9": "GND"},
          value="USB 2.0 A x2 stacked", fp="Connector_USB:USB_A_Wuerth_61400826021_Horizontal_Stacked",
          mpn="Wurth 61400826021")
    for k in (1, 2):
        choke(f"US_HUB_DN{k}_DP", f"US_HUB_DN{k}_DM", f"US_B{k}_DP", f"US_B{k}_DM")
        s.TVS(f"US_B{k}_DP")
        s.TVS(f"US_B{k}_DM")
        vbus_switch("USB_HOST_PWREN", f"US_VBUS_B{k}", "4.7k")
    s.newrow()
    s.add("J904", "Connector:Conn_01x03_Pin", nets={"1": "GND", "2": "UART2_TX_DBG", "3": "UART2_RX_DBG"},
          value="DEBUG UART2 3.3V", fp="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")
    s.FLAG("US_HUB_3V3A")
    return s


# ======================================================================== 10 video
def _fpc22(s, ref, lanes, clk, io0, io1, scl, sda, v33, value):
    """22-pin 0.5 mm CSI/DSI connector, Raspberry Pi pinout (raspberrypi/documentation
    accessories/camera/pinouts.adoc; Pi 5 ports are combined CSI/DSI: sbcs/sbc-models.adoc)."""
    d = lanes
    nets = {"1": "GND", "2": d[0] + "_N", "3": d[0] + "_P", "4": "GND", "5": d[1] + "_N", "6": d[1] + "_P",
            "7": "GND", "8": clk + "_N", "9": clk + "_P", "10": "GND", "11": d[2] + "_N", "12": d[2] + "_P",
            "13": "GND", "14": d[3] + "_N", "15": d[3] + "_P", "16": "GND", "17": io0, "18": io1, "19": "GND",
            "20": scl, "21": sda, "22": v33, "MP": "GND"}
    s.add(ref, "Connector_Generic_MountingPin:Conn_01x22_MountingPin", nets=nets, value=value, fp=FPC22,
          mpn="TE 2-1734839-2 (22 pos 0.5 mm), CONFIRM contact side vs Pi 5 cable")


def sheet_video():
    notes = ["VIDEO - Vayu Neo Rev A0",
             "HDMI 2.1 TX0: circuit per ROCK 5B+ v1.2 p17 via Vayu Ultra: 220 nF AC caps, 499R FRL termination switched by HDMI0_TX_ON_H, CMC + ESD, MOSFET DDC/CEC/HPD level shift",
             "J1001 CAM0 (CSI0, I2C5), J1002 CAM1 (CSI1, I2C4), J1003 DSI (DC-PHY0 TX, I2C7): 22-pin 0.5 mm Raspberry Pi 5 layout (OI-DEC-07)",
             "Pinout source: raspberrypi/documentation pinouts.adoc (22-pin table) ; Pi 5 ports are combined CSI/DSI (sbc-models.adoc), so DSI uses the same pinout",
             "CAM_IO0 = camera power enable (CAMx_PWR_EN) ; I2C pulled up to 3.3 V on the board, as the Pi ; 3.3 V supply through a ferrite"]
    s = NeoSheet("10-video", "HDMI out, 2x CSI, DSI", notes, "VD_", 10000)

    def esd4(a, b, c, d):
        s.add(s.nx("D"), "Power_Protection:TPD4E05U06DQA", nets={"1": a, "2": b, "4": c, "5": d, "3": "GND",
              "8": "GND", "6": "NC", "7": "NC", "9": "NC", "10": "NC"}, value="TPD4E05U06DQAR", mpn="TPD4E05U06DQAR")

    def schottky(a, k):
        s.add(s.nx("D"), "Device:D_Schottky", nets={"1": k, "2": a}, value="1N5819WT", fp="Diode_SMD:D_SOD-523",
              mpn="1N5819WT")

    lanes = [("D2", "HDMI_TX0_D2", "1", "3"), ("D1", "HDMI_TX0_D1", "4", "6"),
             ("D0", "HDMI_TX0_D0", "7", "9"), ("CK", "HDMI_TX0_D3", "10", "12")]
    con = {"2": "GND", "5": "GND", "8": "GND", "11": "GND", "17": "GND", "SH": "GND",
           "13": "VD_TX_CEC_P", "14": "VD_TX_SBDP", "15": "VD_TX_SCL_P", "16": "VD_TX_SDA_P",
           "18": "VD_TX_5V", "19": "VD_TX_SBDN"}
    for name, soc, cp, cn in lanes:
        ap, an, op, on = f"VD_TX_{name}P_AC", f"VD_TX_{name}N_AC", f"VD_TX_{name}P", f"VD_TX_{name}N"
        s.C(soc + "_P", ap, "220n 10V")
        s.C(soc + "_N", an, "220n 10V")
        s.add(s.nx("L"), "Device:L_Coupled", nets={"1": ap, "2": op, "3": an, "4": on}, value="HDMI CMC", fp=CMC,
              mpn="HDMI 2.1 rated CMC (ROCK 5B+: BCMF062P120T), CONFIRM")
        s.R(ap, f"VD_TERM_{name}", "499")
        s.R(an, f"VD_TERM_{name}", "499")
        s.NFET("HDMI0_TX_ON_H", "GND", f"VD_TERM_{name}", "WNM6002-3/TR", SOT23)
        con[cp], con[cn] = op, on
    s.R("HDMI0_TX_ON_H", "GND", "100k")
    esd4("VD_TX_D2P", "VD_TX_D2N", "VD_TX_D1P", "VD_TX_D1N")
    esd4("VD_TX_D0P", "VD_TX_D0N", "VD_TX_CKP", "VD_TX_CKN")
    s.newrow()
    s.add("J1000", "Connector:HDMI_A", nets=con, value="HDMI OUT (2.1)",
          fp="Connector_HDMI:HDMI_A_Amphenol_10029449-x01xLF_Horizontal", mpn="Amphenol 10029449-111RLF")
    s.C("HDMI_TX0_SBD_P", "VD_TX_SBDP", "1u")
    s.C("HDMI_TX0_SBD_N", "VD_TX_SBDN", "1u")
    schottky("5V0_SYS", "VD_TX_5V")
    s.C("VD_TX_5V", "GND", "1u 10V")
    for n in ("VD_TX_CEC_P", "VD_TX_SBDP", "VD_TX_SCL_P", "VD_TX_SDA_P", "VD_TX_SBDN"):
        s.TVS(n)
    s.R("VCC_3V3_S0", "HDMI_TX0_SCL", "10k")
    s.NFET("VCC_3V3_S0", "HDMI_TX0_SCL", "VD_TX_SCL_P")
    s.R("VD_TX_5V", "VD_TX_SCL_P", "1.8k")
    s.R("VCC_3V3_S0", "HDMI_TX0_SDA", "10k")
    s.NFET("VCC_3V3_S0", "HDMI_TX0_SDA", "VD_TX_SDA_P")
    s.R("VD_TX_5V", "VD_TX_SDA_P", "1.8k")
    s.C("HDMI_TX0_SDA", "GND", "100p 50V")
    s.R("VCC_3V3_S0", "HDMI_TX0_CEC", "27k")
    s.NFET("VCC_3V3_S0", "HDMI_TX0_CEC", "VD_TX_CEC_P")
    schottky("VCC_3V3_S0", "VD_TX_CEC_PU")
    s.R("VD_TX_CEC_PU", "VD_TX_CEC_P", "27k")
    s.R("VD_TX_SBDN", "VD_HPD_G1", "1.2k")
    s.R("VD_HPD_G1", "GND", "47k")
    s.NFET("VD_HPD_G1", "GND", "VD_HPD_G2")
    s.R("VCC_3V3_S0", "VD_HPD_G2", "47k")
    s.NFET("VD_HPD_G2", "GND", "HDMI_TX0_HPD")
    s.R("VCC_3V3_S0", "HDMI_TX0_HPD", "47k")
    s.newrow()
    for k, (ref, csi, en, scl, sda, i2cname) in enumerate((
            ("J1001", "CSI0", "CAM0_PWR_EN", "I2C5_SCL_CAM0", "I2C5_SDA_CAM0", "CAM0"),
            ("J1002", "CSI1", "CAM1_PWR_EN", "I2C4_SCL_CAM1", "I2C4_SDA_CAM1", "CAM1"))):
        v33 = f"VD_{i2cname}_3V3"
        _fpc22(s, ref, [f"{csi}_D0", f"{csi}_D1", f"{csi}_D2", f"{csi}_D3"], f"{csi}_CLK", en, "NC", scl, sda, v33,
               f"{i2cname} 22P (Pi 5 layout)")
        s.FB("3V3_SYS", v33)
        s.caps(v33, [("10u 10V", 1, C0603), ("100n", 1, C0402)])
        s.R("3V3_SYS", scl, "2.2k")
        s.R("3V3_SYS", sda, "2.2k")
        s.R(en, "GND", "100k")
        s.newrow()
    _fpc22(s, "J1003", ["DSI_D0", "DSI_D1", "DSI_D2", "DSI_D3"], "DSI_CLK", "DSI_IO0", "DSI_IO1",
           "I2C7_SCL_DSI", "I2C7_SDA_DSI", "VD_DSI_3V3", "DSI 22P (Pi 5 layout)")
    s.FB("3V3_SYS", "VD_DSI_3V3")
    s.caps("VD_DSI_3V3", [("10u 10V", 1, C0603), ("100n", 1, C0402)])
    s.R("3V3_SYS", "I2C7_SCL_DSI", "2.2k")
    s.R("3V3_SYS", "I2C7_SDA_DSI", "2.2k")
    s.R("DSI_IO0", "GND", "100k")
    s.R("DSI_IO1", "GND", "100k")
    for n in ("VD_CAM0_3V3", "VD_CAM1_3V3", "VD_DSI_3V3", "VD_TX_5V"):
        s.FLAG(n)
    return s


# ======================================================================== 11 audio
def sheet_audio():
    notes = ["AUDIO - Vayu Neo Rev A0",
             "ES8388 codec (ES8316 class per spec; ES8388 chosen because its pin table is in the KiCad library, see docs/library-sourcing.md)",
             "Control on I2C3 (1.8 V, VCCIO1) ; data on I2S0 (1.8 V): MCLK, SCLK, LRCK, SDO0 -> DSDIN, ASDOUT -> SDI0 (C-09: SDI0 domain CONFIRM)",
             "DVDD/PVDD 1.8 V ; AVDD/HPVDD 3.3 V through a ferrite ; passive values from the Everest reference: CONFIRM (marked)",
             "J1100 3.5 mm 4-pole CTIA headset jack with tip switch: T = L, R1 = R, R2 = GND, S = MIC ; TN -> HP_DET_L (high = plug in)",
             "ESD on every jack line (IEC 61000-4-2)"]
    s = NeoSheet("11-audio", "Audio codec and headset jack", notes, "AU_", 11000)
    s.add("U1100", ES8388, nets={"1": "I2S0_MCLK", "5": "I2S0_SCLK", "7": "I2S0_LRCK", "6": "I2S0_SDO0",
          "8": "I2S0_SDI0", "28": "I2C3_SCL_CODEC", "27": "I2C3_SDA_CODEC", "26": "GND",
          "24": "AU_MIC_IN", "23": "AU_MIC_REF", "22": "NC", "21": "NC", "9": "NC", "25": "NC",
          "2": "VCC_1V8_S0", "3": "VCC_1V8_S0", "17": "AU_AVDD", "16": "AU_AVDD",
          "12": "AU_HPL", "11": "AU_HPR", "15": "NC", "14": "NC", "10": "AU_VREF", "19": "AU_ADCVREF",
          "20": "AU_VMID", "4": "GND", "18": "GND", "13": "GND", "29": "GND"},
          value="ES8388", mpn="Everest ES8388")
    s.R("VCC_1V8_S0", "I2C3_SCL_CODEC", "2.2k")
    s.R("VCC_1V8_S0", "I2C3_SDA_CODEC", "2.2k")
    s.caps("VCC_1V8_S0", [("100n", 2, C0402), ("10u 10V", 1, C0603)])
    s.FB("3V3_SYS", "AU_AVDD")
    s.caps("AU_AVDD", [("100n", 2, C0402), ("10u 10V", 2, C0603)])
    for n in ("AU_VREF", "AU_ADCVREF", "AU_VMID"):
        s.C(n, "GND", "10u [CONFIRM]", C0603)
        s.C(n, "GND", "100n [CONFIRM]")
    s.newrow()
    s.add(s.nx("C"), "Device:C_Polarized", nets={"1": "AU_HPL", "2": "AU_JL"}, value="100u 6.3V [CONFIRM]", fp=C1206)
    s.add(s.nx("C"), "Device:C_Polarized", nets={"1": "AU_HPR", "2": "AU_JR"}, value="100u 6.3V [CONFIRM]", fp=C1206)
    s.R("AU_JL", "GND", "10k")
    s.R("AU_JR", "GND", "10k")
    s.R("AU_AVDD", "AU_MICBIAS_F", "1k [CONFIRM]")
    s.C("AU_MICBIAS_F", "GND", "10u [CONFIRM]", C0603)
    s.R("AU_MICBIAS_F", "AU_JMIC", "2.2k [CONFIRM]")
    s.C("AU_JMIC", "AU_MIC_IN", "1u [CONFIRM]")
    s.C("AU_MIC_REF", "GND", "1u [CONFIRM]")
    s.add("J1100", "Connector_Audio:AudioJack4_SwitchTR1", nets={"T": "AU_JL", "TN": "HP_DET_L", "R1": "AU_JR",
          "R1N": "NC", "R2": "GND", "S": "AU_JMIC"}, value="3.5mm headset (CTIA)",
          fp="Connector_Audio:Jack_3.5mm_PJ31060-I_Horizontal", mpn="PJ31060-I, CONFIRM pole order vs drawing")
    s.R("VCC_1V8_S0", "HP_DET_L", "100k")
    for n in ("AU_JL", "AU_JR", "AU_JMIC", "HP_DET_L"):
        s.TVS(n)
    s.FLAG("AU_AVDD")
    return s


# ======================================================================== 12 GPIO + misc
def sheet_misc():
    from neo_pinmux import HEADER
    notes = ["40-PIN HEADER AND MISC - Vayu Neo Rev A0",
             "J1200: Raspberry Pi 40-pin layout (net per pin from tools/neo_pinmux.py HEADER). IO is 3.3 V (VCCIO4/6, PMUIO2); not 5 V tolerant",
             "Header 5 V through a 300 mA PTC (OI-PWR-11) ; header 3.3 V through a 500 mA PTC",
             "I2C pull-ups: I2C0/I2C1 2.2k to VCC_3V3_S3 ; I2C2 (HAT ID) 3.9k to VCC_3V3_S3 ; I2C8 (pins 3/5) 1.8k to 3V3_SYS",
             "RTC PCF8563T (HYM8563 compatible) on I2C1 0x51, coin cell on a 2-pin JST SH ; CLKOUT 32.768 kHz -> SoC clk32k_in (1.8 V pull-up)",
             "Fan 4-pin 5 V: PWM through an open-drain FET (fan pulls up to 5 V) ; tach pulled up to 1.8 V (VCCIO1)",
             "Status LED driven by a low-threshold FET from the 1.8 V LED_STATUS GPIO ; recovery button on SARADC_KEY_RECOVERY",
             "Mounting holes and fiducials: positions set in Stage 5 (Pico-ITX holes: CONFIRM OI-MECH-01)"]
    s = NeoSheet("12-gpio-misc", "40-pin header, RTC, fan, LEDs, buttons, mechanical", notes, "MS_", 12000)
    hdr = {str(k): v for k, v in HEADER.items()}
    s.add("J1200", "Connector_Generic:Conn_02x20_Odd_Even", nets=hdr, value="40-PIN (RPi layout)",
          fp="Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical", mpn="2x20 2.54 mm header")
    s.add(s.nx("F"), "Device:Polyfuse", nets={"1": "5V0_SYS", "2": "VCC5V0_HDR"}, value="0.3A hold PTC",
          fp="Fuse:Fuse_1206_3216Metric", mpn="Bourns MF-PSMF030X-2 class, TBD Stage 7")
    s.add(s.nx("F"), "Device:Polyfuse", nets={"1": "3V3_SYS", "2": "VCC_3V3_HDR"}, value="0.5A hold PTC",
          fp="Fuse:Fuse_1206_3216Metric", mpn="Bourns MF-PSMF050X-2 class, TBD Stage 7")
    s.C("VCC5V0_HDR", "GND", "10u 10V", C0603)
    s.C("VCC_3V3_HDR", "GND", "10u 10V", C0603)
    s.R("3V3_SYS", "HDR_I2C8_SDA", "1.8k")
    s.R("3V3_SYS", "HDR_I2C8_SCL", "1.8k")
    s.R("VCC_3V3_S3", "HDR_ID_SD", "3.9k")
    s.R("VCC_3V3_S3", "HDR_ID_SC", "3.9k")
    for n in ("I2C0_SCL", "I2C0_SDA", "I2C1_SCL", "I2C1_SDA"):
        s.R("VCC_3V3_S3", n, "2.2k")
    s.newrow()
    s.add("U1201", "Timer_RTC:PCF8563T", nets={"1": "MS_OSCI", "2": "MS_OSCO", "3": "RTC_INT_L", "4": "GND",
          "5": "I2C1_SDA", "6": "I2C1_SCL", "7": "RTC_CLKOUT_32K", "8": "MS_RTC_VDD"},
          value="PCF8563T", mpn="NXP PCF8563T/5 or Haoyu HYM8563")
    s.add("Y1200", "Device:Crystal", nets={"1": "MS_OSCI", "2": "MS_OSCO"}, value="32.768kHz 12.5pF",
          fp="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", mpn="32.768 kHz 3215, TBD Stage 7")
    s.C("MS_OSCI", "GND", "12p")
    s.C("MS_OSCO", "GND", "12p")
    s.add(s.nx("D"), "Device:D_Schottky", nets={"1": "MS_RTC_VDD", "2": "VCC_3V3_S3"}, value="BAT54",
          fp="Diode_SMD:D_SOD-323", mpn="BAT54WS")
    s.add(s.nx("D"), "Device:D_Schottky", nets={"1": "MS_RTC_VDD", "2": "MS_VBAT"}, value="BAT54",
          fp="Diode_SMD:D_SOD-323", mpn="BAT54WS")
    s.add("J1201", "Connector:Conn_01x02_Pin", nets={"1": "MS_VBAT", "2": "GND"}, value="RTC BATTERY",
          fp="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal", mpn="JST SM02B-SRSS-TB")
    s.C("MS_RTC_VDD", "GND", "100n")
    s.R("VCC1V8_PMU_DDR_S3", "RTC_INT_L", "10k")
    s.R("VCC1V8_PMU_DDR_S3", "RTC_CLKOUT_32K", "10k")
    s.newrow()
    s.add("J1202", "Connector:Conn_01x04_Pin", nets={"1": "GND", "2": "5V0_SYS", "3": "MS_FAN_TACH", "4": "MS_FAN_PWM"},
          value="FAN 5V PWM", fp="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
          mpn="JST SM04B-SRSS-TB (RPi 5 fan style)")
    s.NFET("FAN_PWM", "GND", "MS_FAN_PWM", "2N7002", SOT23)
    s.R("FAN_PWM", "GND", "100k")
    s.R("MS_FAN_TACH", "FAN_TACH", "1k")
    s.R("VCC_1V8_S0", "FAN_TACH", "10k")
    s.C("5V0_SYS", "GND", "10u 10V", C0603)
    s.R("3V3_SYS", "MS_LED_PWR", "1k")
    s.LED("MS_LED_PWR", "GND", "PWR green")
    s.R("3V3_SYS", "MS_LED_STAT", "1k")
    s.LED("MS_LED_STAT", "MS_LED_STAT_K", "STATUS blue")
    s.NFET("LED_STATUS", "GND", "MS_LED_STAT_K", "N-MOSFET Vgs(th) <= 1.0 V [CONFIRM]", SOT23,
           mpn="DMG2302U class, TBD Stage 7")
    s.R("LED_STATUS", "GND", "100k")
    s.add("SW1200", "Switch:SW_Push", nets={"1": "SARADC_KEY_RECOVERY", "2": "GND"}, value="RECOVERY / MaskROM",
          fp="Button_Switch_SMD:SW_SPST_TL3342", mpn="TS018B or equiv")
    s.TVS("SARADC_KEY_RECOVERY")
    for n in ("TSADC_SHUT", "TP_SPARE0", "TP_SPARE1"):
        s.TP(n)
    s.newrow()
    for k in range(1, 5):
        s.add(f"H{k}", "Mechanical:MountingHole_Pad", nets={"1": "GND"}, value="M2.5",
              fp="MountingHole:MountingHole_2.7mm_M2.5_Pad_Via")
    for ref in ("H5", "H6"):
        s.add(ref, "Mechanical:MountingHole_Pad", nets={"1": "GND"}, value="M2 M.2 standoff",
              fp="MountingHole:MountingHole_2.2mm_M2_Pad_Via")
    # H11: 2230 standoff for the Key-E card J801 (top side; docs/07 section 3). The SoC heat sink is a plate
    # fastened through the four corner holes H1-H4, so no heat-sink holes fall in the bottom M.2 card strip
    s.add("H11", "Mechanical:MountingHole_Pad", nets={"1": "GND"}, value="M2 M.2 standoff",
          fp="MountingHole:MountingHole_2.2mm_M2_Pad_Via")
    s.FLAG("VCC5V0_HDR")
    s.FLAG("VCC_3V3_HDR")
    s.FLAG("MS_RTC_VDD")
    return s
