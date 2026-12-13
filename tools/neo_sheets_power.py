# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Neo sheets 01-03: power input, point-of-load rails, PMIC and SoC core rails."""
from neo_parts import RK806, RK860, SY8089, SGM2576, TPS56637, HUSB238
from neo_sheet import NeoSheet, C0402, C0603, C0805, C1210, R0402

L_BUCK = "Inductor_SMD:L_1210_3225Metric"     # PMIC bucks: body CONFIRM vs 0.22/0.47 uH part (as Vayu Ultra)
L_SY = "Inductor_SMD:L_1008_2520Metric"
L_POL = "Inductor_SMD:L_Coilcraft_XAL5030-XXX"
CP = "Capacitor_SMD:CP_Elec_6.3x7.7"


# ======================================================================== 01 power input
def sheet_input():
    notes = ["POWER INPUT - Vayu Neo Rev A0",
             "J100 12 V barrel (C-03: path rated 6 A at 12 V) and J101 USB-C power-only sink (C-02), ORed by two LM74700 ideal diodes",
             "HUSB238 requests 15 V (C-04). Q101 passes VBUS only after the contract (GATE). VSET/ISET values: CONFIRM vs HUSB238 datasheet",
             "TVS on each input; CC lines ESD-protected (IEC 61000-4-2 on every external port)",
             "DCIN_DET: 100k/22k divider, 12 V -> 2.16 V, 15 V -> 2.70 V on a 3.3 V GPIO (VCCIO5)",
             "VIN_SYS feeds the five TPS56637 bucks on sheet 02"]
    s = NeoSheet("01-power-input", "Power input: 12 V barrel, USB-C PD sink, ideal-diode OR", notes, "PI_", 1000)
    s.add("J100", "Connector:Barrel_Jack_MountingPin", nets={"1": "PI_DC_RAW", "2": "GND", "MP": "GND"},
          value="DC IN 12 V 5.5x2.1", fp="Connector_BarrelJack:BarrelJack_CUI_PJ-063AH_Horizontal",
          mpn="CUI PJ-063AH, CONFIRM >= 6 A rating (OI-PWR-10)")
    s.TVS("PI_DC_RAW", v="SMBJ22A [CONFIRM clamp vs TPS56637 VIN abs max]", fp="Diode_SMD:D_SMB", mpn="SMBJ22A")
    s.C("PI_DC_RAW", "GND", "10u 50V", C1210)
    s.R("PI_DC_RAW", "DCIN_DET", "100k 1%")
    s.R("DCIN_DET", "GND", "22k 1%")
    s.C("DCIN_DET", "GND", "100n")
    s.newrow()
    # ideal diode, barrel path
    s.add("U100", "Power_Management:LM74700", nets={"6": "PI_DC_RAW", "4": "VIN_SYS", "5": "PI_DC_GATE",
          "1": "PI_DC_VCAP", "3": "PI_DC_RAW", "2": "GND"}, value="LM74700QDBVRQ1", mpn="LM74700QDBVRQ1")
    s.add("Q100", "Transistor_FET:CSD18540Q5B", nets={"1": "PI_DC_RAW", "2": "PI_DC_RAW", "3": "PI_DC_RAW",
          "4": "PI_DC_GATE", "5": "VIN_SYS"}, value="CSD18540Q5B", mpn="CSD18540Q5B")
    s.C("PI_DC_VCAP", "PI_DC_RAW", "100n 50V [CONFIRM vs LM74700 datasheet; Ultra 07 §1 gives min 0.1 uF]")
    s.newrow()
    # USB-C power-only sink
    s.add("J101", "Connector:USB_C_Receptacle_PowerOnly_6P", nets={"A9": "PI_VBUS", "B9": "PI_VBUS", "A5": "PI_CC1",
          "B5": "PI_CC2", "A12": "GND", "B12": "GND", "S1": "GND"}, value="USB-C PWR IN",
          fp="Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal", mpn="GCT USB4125-GF-A")
    s.TVS("PI_VBUS", v="SMBJ22A [CONFIRM clamp vs TPS56637 VIN abs max]", fp="Diode_SMD:D_SMB", mpn="SMBJ22A")
    s.TVS("PI_CC1", v="ESD VRWM >= 24 V [CONFIRM]", mpn="TBD Stage 7")
    s.TVS("PI_CC2", v="ESD VRWM >= 24 V [CONFIRM]", mpn="TBD Stage 7")
    s.add("U101", HUSB238, nets={"1": "PI_VBUS", "4": "PI_CC1", "5": "PI_CC2", "2": "NC", "3": "NC",
          "6": "PI_PD_SDA", "7": "PI_PD_SCL", "8": "PI_VSET", "9": "PI_ISET", "10": "PI_PD_GATE", "11": "GND"},
          value="HUSB238_002DD", mpn="Hynetek HUSB238_002DD, CONFIRM variant")
    s.C("PI_VBUS", "GND", "1u 25V [CONFIRM vs HUSB238 datasheet]", C0603)
    s.R("PI_VSET", "GND", "VSET=15V [CONFIRM value from HUSB238 table]")
    s.R("PI_ISET", "GND", "ISET=3.25A [CONFIRM value from HUSB238 table]")
    s.R("PI_PD_SDA", "I2C1_SDA", "0 [CONFIRM HUSB238 I2C unpowered leakage]")
    s.R("PI_PD_SCL", "I2C1_SCL", "0 [CONFIRM HUSB238 I2C unpowered leakage]")
    s.newrow()
    s.add("Q101", "Transistor_FET:DMP3013SFV", nets={"1": "PI_VBUS", "2": "PI_VBUS", "3": "PI_VBUS",
          "4": "PI_PD_GATE", "5": "PI_PD_OUT"}, value="DMP3013SFV", mpn="DMP3013SFV, CONFIRM Vds/Id vs 20 V 4.8 A")
    s.R("PI_VBUS", "PI_PD_GATE", "100k")
    s.add(s.nx("D"), "Device:D_Zener", nets={"1": "PI_VBUS", "2": "PI_PD_GATE"}, value="12V zener (Vgs clamp)",
          fp="Diode_SMD:D_SOD-323", mpn="BZT52C12S")
    s.add("U102", "Power_Management:LM74700", nets={"6": "PI_PD_OUT", "4": "VIN_SYS", "5": "PI_PD_FGATE",
          "1": "PI_PD_VCAP", "3": "PI_PD_OUT", "2": "GND"}, value="LM74700QDBVRQ1", mpn="LM74700QDBVRQ1")
    s.add("Q102", "Transistor_FET:CSD18540Q5B", nets={"1": "PI_PD_OUT", "2": "PI_PD_OUT", "3": "PI_PD_OUT",
          "4": "PI_PD_FGATE", "5": "VIN_SYS"}, value="CSD18540Q5B", mpn="CSD18540Q5B")
    s.C("PI_PD_VCAP", "PI_PD_OUT", "100n 50V [CONFIRM vs LM74700 datasheet; Ultra 07 §1 gives min 0.1 uF]")
    s.C("PI_PD_OUT", "GND", "10u 50V", C1210)  # local input cap at U102 anode, same as the barrel side (C on PI_DC_RAW)
    s.newrow()
    for _ in range(2):
        s.add(s.nx("C"), "Device:C_Polarized", nets={"1": "VIN_SYS", "2": "GND"}, value="100u 25V polymer",
              fp=CP, mpn="TBD Stage 7 (low-ESR polymer)")
    s.caps("VIN_SYS", [("10u 50V", 2, C1210), ("100n 25V", 2, C0402)])
    for n in ("PI_DC_RAW", "PI_VBUS", "PI_PD_OUT", "VIN_SYS", "GND"):
        s.FLAG(n)
    return s


# ======================================================================== 02 point of load
# rail, enable, R6 top (R7 = 10k), L, output caps. TPS56637 values from TI datasheet Table 4 as used on Vayu Ultra.
POL = [("VCC4V0_SYS", "PS_EN_MAIN", "56.2k", "3.3u", [("47u", 2), ("22u", 2)]),
       ("5V0_SYS", "PS_EN_MAIN", "73.2k", "3.3u", [("47u", 2), ("22u", 2)]),
       ("3V3_SYS", "VCC_3V3_S0", "45.3k", "2.2u", [("47u", 2), ("22u", 2)]),
       ("3V3_AI", "AI_PWR_EN", "45.3k", "2.2u", [("47u", 3), ("22u", 2)]),
       ("3V3_NVME", "NVME_PWR_EN", "45.3k", "2.2u", [("47u", 3), ("22u", 2)])]


def sheet_pol():
    notes = ["POINT-OF-LOAD RAILS - Vayu Neo Rev A0",
             "5x TPS56637 (4.5-28 V in, 6 A) from VIN_SYS. Feedback and inductor values: TI datasheet Table 4 (R7 = 10k), as Vayu Ultra",
             "VCC4V0_SYS and 5V0_SYS start when VIN_SYS > ~6.7 V (EN divider 100k/22k, EN rising threshold CONFIRM)",
             "3V3_SYS follows VCC_3V3_S0 so the SoC IO is never back-powered",
             "One buck per M.2 slot (C-06), then a 3 A current-limited switch per slot; FLG lines wire-ORed to M2_FLT_N (1.8 V VCCIO1)",
             "MODE floating = forced PWM on all rails"]
    s = NeoSheet("02-pol-rails", "Point-of-load rails and M.2 slot power", notes, "PS_", 2000)
    s.R("VIN_SYS", "PS_EN_MAIN", "100k 1%")
    s.R("PS_EN_MAIN", "GND", "22k 1%")
    s.R("AI_PWR_EN", "GND", "100k")
    s.R("NVME_PWR_EN", "GND", "100k")
    s.newrow()
    for k, (rail, en, r6, lval, outs) in enumerate(POL):
        sw, boot, fb, ff, pg, mode = (f"PS_SW{k}", f"PS_BOOT{k}", f"PS_FB{k}", f"PS_FF{k}", f"PS_PG{k}", f"PS_MODE{k}")
        s.add(f"U{200 + k}", TPS56637, nets={"8": "VIN_SYS", "1": en, "10": mode, "3": "GND", "9": "GND",
              "6": sw, "7": boot, "2": fb, "4": pg, "5": "NC"}, value="TPS56637RPAR", mpn="TPS56637RPAR")
        s.C("VIN_SYS", "GND", "10u 50V", C1210)
        s.C("VIN_SYS", "GND", "10u 50V", C1210)
        s.C("VIN_SYS", "GND", "100n 50V", C0603)
        s.C(boot, sw, "100n")
        s.L(sw, rail, lval, L_POL, mpn=f"{lval}H, Isat >= 8 A, TBD Stage 7")
        s.R(rail, fb, r6 + " 1%")
        s.R(fb, "GND", "10k 1%")
        s.C(rail, ff, "150p")
        s.R(ff, fb, "20k")
        s.R(mode, "GND", "10k", dnp=True)
        s.R(pg, "5V0_SYS", "100k")
        s.TP(pg, f"PG {rail}")
        for val, n in outs:
            for _ in range(n):
                s.C(rail, "GND", val + " 10V", C1210 if val == "47u" else C0805)
        s.newrow()
    for k, (vin, vout, en) in enumerate((("3V3_AI", "3V3_AI_SLOT", "AI_PWR_EN"),
                                          ("3V3_NVME", "3V3_NVME_SLOT", "NVME_PWR_EN"))):
        s.add(f"U{210 + k}", "Power_Management:AP22816AKEWT", nets={"5": vin, "1": vout, "4": en, "3": "M2_FLT_N",
              "2": "GND"}, value="AP22816AKEWT [CONFIRM 3 A limit; eFuse alternative]",
              mpn="Diodes AP22816AKEWT-7")
        s.C(vin, "GND", "1u 10V")
        s.C(vout, "GND", "22u 10V", C0805)
    s.R("VCC_1V8_S0", "M2_FLT_N", "10k")
    for n in ("VCC4V0_SYS", "5V0_SYS", "3V3_SYS", "3V3_AI", "3V3_NVME"):
        s.FLAG(n)
    return s


# ======================================================================== 03 PMIC
def sheet_pmic():
    notes = ["PMIC + SoC CORE RAILS - Vayu Neo Rev A0, copied from Vayu Ultra sheet 03 (ROCK 5B+ v1.2 p14, p30, p31)",
             "The spec asks for the Rockchip EVB power tree: every value here is CONFIRM against the EVB (OI-SRC-03)",
             "RK806-1 on SPI2 (1.8 V); pin 16 SO -> PMIC_SPI_MISO (C-11)",
             "RK860-2 x2 (CPU BIG0/BIG1, I2C0) and RK860-2 (NPU, I2C1); part names CONFIRM (C-07)",
             "SY8089: 1.1 V NLDO supply and 0.9 V VDD2L ; SGM2576: VCC_3V3_S0 from VCC_3V3_S3",
             "VDD_CPU_BIG1_MEM_S0 ferrite of Vayu Ultra dropped: Neo ties the BIG1 MEM balls to VDD_CPU_BIG1_S0 (C-10b)",
             "SW300 power (PWRON) ; SW301 reset on SOC_NPOR: CONFIRM against the EVB (button on RESETB vs PWRON)"]
    s = NeoSheet("03-pmic-core", "RK806 PMIC and SoC core rails", notes, "PM_", 3000)
    nets = {
        "1": "VCC4V0_SYS", "7": "VCC4V0_SYS", "9": "VCC_1V1_NLDO_S3", "13": "VCC_1V1_NLDO_S3", "21": "VCC4V0_SYS",
        "22": "VCC4V0_SYS", "27": "VCC4V0_SYS", "28": "VCC4V0_SYS", "33": "VCC4V0_SYS", "34": "VCC4V0_SYS",
        "43": "VCC4V0_SYS", "44": "VCC4V0_SYS", "52": "VCC4V0_SYS", "53": "VCC4V0_SYS", "54": "VCC4V0_SYS",
        "59": "VCC_2V0_PLDO_S3", "64": "VCC4V0_SYS", "69": "GND",
        "50": "PM_SW1", "51": "PM_SW1", "35": "PM_SW2", "36": "PM_SW2", "55": "PM_SW3", "23": "PM_SW4",
        "45": "PM_SW5", "29": "PM_SW6", "42": "PM_SW7", "6": "PM_SW8", "68": "PM_SW9", "26": "PM_SW10",
        "49": "PM_VOUT1", "37": "PM_VOUT2", "56": "PM_VOUT3", "24": "PM_VOUT4", "46": "PM_VOUT5",
        "30": "VDD2H_DDR_S3", "41": "VCC_2V0_PLDO_S3", "5": "VCC_3V3_S3", "67": "VDDQ_DDR_S0", "25": "VCC_1V8_S3",
        "48": "NC", "38": "NC", "47": "NC", "31": "PM_FB6", "66": "PM_FB9",
        "60": "VCCA_1V8_S0", "58": "VCC_1V8_S0", "57": "VDDA_1V2_S0", "63": "VCCA_3V3_S0", "65": "VCCIO_SD_S0",
        "14": "VDD_0V75_S3", "12": "VDDA_DDR_PLL_S0", "11": "VDDA_0V75_S0", "10": "VDDA_0V85_S0", "8": "VDD_0V75_S0",
        "20": "PM_VCCIO_PLDO6", "18": "PMIC_SPI_CS_N", "15": "PMIC_SPI_MOSI", "17": "PMIC_SPI_CLK",
        "16": "PMIC_SPI_MISO", "61": "PMIC_PWR_CTRL2", "62": "PMIC_PWR_CTRL1", "39": "PM_EXT_EN_OUT",
        "19": "PMIC_INT_L", "40": "PM_RESET_L", "3": "NC", "2": "NC", "32": "PM_VDC", "4": "PM_PWRON_L"}
    s.add("U300", RK806, nets=nets, value="RK806-1", mpn="RK806-1")
    s.newrow()
    bucks = [("PM_SW1", "PM_VOUT1", "VDD_GPU_S0", "0.22u", [("22u", 1, C0805)], [("47u", 2, C0805), ("22u", 2, C0805)]),
             ("PM_SW2", "PM_VOUT2", "VDD_CPU_LIT_S0", "0.22u", [("22u", 1, C0805)], [("22u", 4, C0805)]),
             ("PM_SW3", "PM_VOUT3", "VDD_LOG_S0", "0.22u", [("22u", 1, C0805)], [("22u", 4, C0805)]),
             ("PM_SW4", "PM_VOUT4", "VDD_VDENC_S0", "0.22u", [("22u", 1, C0805)], [("22u", 4, C0805)]),
             ("PM_SW5", "PM_VOUT5", "VDD_DDR_S0", "0.47u", [("10u", 1, C0603)], [("22u", 2, C0805), ("10u", 1, C0603)])]
    for sw, vo, rail, lv, cin, cout in bucks:
        s.L(sw, rail, lv, L_BUCK, mpn="Sunlord RHP0318T-R22M" if lv == "0.22u" else "0.47uH 2.5A, TBD Stage 7")
        s.R(vo, rail, "100")
        s.C(vo, rail, "1u 10V")
        for val, n, fp in cin:
            for _ in range(n):
                s.C("VCC4V0_SYS", "GND", val + " 10V", fp)
        for val, n, fp in cout:
            for _ in range(n):
                s.C(rail, "GND", val + " 6.3V", fp)
        s.newrow(6)
    plain = [("PM_SW6", "VDD2H_DDR_S3", [("22u", 2, C0805), ("10u", 1, C0603)]),
             ("PM_SW7", "VCC_2V0_PLDO_S3", [("22u", 2, C0805)]),
             ("PM_SW8", "VCC_3V3_S3", [("22u", 2, C0805)]),
             ("PM_SW9", "VDDQ_DDR_S0", [("22u", 2, C0805), ("10u", 1, C0603)]),
             ("PM_SW10", "VCC_1V8_S3", [("22u", 2, C0805)])]
    for sw, rail, cout in plain:
        s.L(sw, rail, "0.47u", L_BUCK, mpn="0.47uH 2.5A, TBD Stage 7")
        s.C("VCC4V0_SYS", "GND", "10u 10V", C0603)
        for val, n, fp in cout:
            for _ in range(n):
                s.C(rail, "GND", val + " 6.3V", fp)
    s.newrow(6)
    s.R("VDD2H_DDR_S3", "PM_FB6", "110k 1%")   # 0.5 V x (1 + 110/100) = 1.05 V
    s.R("PM_FB6", "GND", "100k 1%")
    s.C("VDD2H_DDR_S3", "PM_FB6", "100p 50V")
    s.R("VDDQ_DDR_S0", "PM_FB9", "0")
    s.C("VDDQ_DDR_S0", "PM_FB9", "100p 50V")
    for rail, v in (("VCCA_1V8_S0", "1u"), ("VCC_1V8_S0", "1u"), ("VDDA_1V2_S0", "1u"), ("VCCA_3V3_S0", "1u"),
                    ("VCCIO_SD_S0", "1u"), ("VDD_0V75_S3", "2.2u"), ("VDDA_DDR_PLL_S0", "2.2u"),
                    ("VDDA_0V75_S0", "2.2u"), ("VDDA_0V85_S0", "2.2u"), ("VDD_0V75_S0", "2.2u"),
                    ("VCC_2V0_PLDO_S3", "1u"), ("VCC_1V1_NLDO_S3", "1u"), ("VCC_1V1_NLDO_S3", "1u"),
                    ("PM_VCCIO_PLDO6", "1u")):
        s.C(rail, "GND", v + " 6.3V")
    s.C("VCC4V0_SYS", "GND", "1u 10V")
    s.C("VCC4V0_SYS", "GND", "1u 10V")
    s.newrow(6)
    s.R("PMIC_SPI_CS_N", "GND", "100k")
    s.R("PMIC_SPI_MOSI", "GND", "100k")
    s.R("VCC_1V8_S3", "PMIC_INT_L", "10k")
    s.R("VCC_1V8_S3", "PM_RESET_L", "10k")
    s.C("PM_RESET_L", "GND", "10n 25V")
    s.R("PM_RESET_L", "SOC_NPOR", "0")
    s.C("VCC4V0_SYS", "PM_VDC_RC", "4.7u 10V", C0603)
    s.add(s.nx("D"), "Device:D", nets={"1": "GND", "2": "PM_VDC_RC"}, value="1N5819WT", fp="Diode_SMD:D_SOD-523",
          mpn="1N5819WT")
    s.R("PM_VDC_RC", "PM_VDC", "200k")
    s.R("PM_VDC", "GND", "200k")
    s.C("PM_VDC", "GND", "1n 25V")
    s.C("PM_PWRON_L", "GND", "1n 25V")
    s.add("SW300", "Switch:SW_Push", nets={"1": "PM_PWRON_L", "2": "GND"}, value="POWER",
          fp="Button_Switch_SMD:SW_SPST_TL3342", mpn="TS018B or equiv")
    s.TVS("PM_PWRON_L")
    s.add("SW301", "Switch:SW_Push", nets={"1": "SOC_NPOR", "2": "GND"}, value="RESET",
          fp="Button_Switch_SMD:SW_SPST_TL3342", mpn="TS018B or equiv")
    s.TVS("SOC_NPOR")
    s.TVS("VCC4V0_SYS", v="AZ5825-01F", fp="Diode_SMD:D_SOD-323", mpn="AZ5825-01F")
    s.R("VDDQ_DDR_S0", "VDDQ_DDR_CK_S0", "0")
    s.FB("VDD2H_DDR_S3", "VDDQ_DDR_CKE_S3")
    s.C("VDDQ_DDR_CKE_S3", "GND", "100n")
    s.R("VCC_1V8_S3", "VCC1V8_PMU_DDR_S3", "0")
    s.newrow()
    s.R("VCC_3V3_S3", "PM_BIG_NPU_EN", "100k")
    s.R("PM_BIG_NPU_EN", "GND", "120k")
    for ref, vsel, sda, scl, rail, outs in (
            ("U301", "CPU_BIG0_VSEL", "I2C0_SDA", "I2C0_SCL", "VDD_CPU_BIG0_S0", [("22u", 5)]),
            ("U302", "CPU_BIG1_VSEL", "I2C0_SDA", "I2C0_SCL", "VDD_CPU_BIG1_S0", [("22u", 5)]),
            ("U303", "NPU_VSEL", "I2C1_SDA", "I2C1_SCL", "VDD_NPU_S0", [("47u", 2), ("22u", 3)])):
        sw, vo = f"PM_SW_{ref}", f"PM_VOUT_{ref}"
        val = "RK860-3" if ref == "U302" else "RK860-2"
        s.add(ref, RK860, nets={"D1": "VCC4V0_SYS", "D2": "VCC4V0_SYS", "E1": "VCC4V0_SYS", "E2": "VCC4V0_SYS",
              "A2": "PM_BIG_NPU_EN", "A1": vsel, "B1": sda, "A3": scl, "B4": "GND",
              "D3": sw, "D4": sw, "E3": sw, "E4": sw, "A4": vo,
              "B2": "GND", "B3": "GND", "C1": "GND", "C2": "GND", "C3": "GND", "C4": "GND"},
              value=val, mpn=f"{val}, CONFIRM orderable MPN (C-07)")
        s.C("VCC4V0_SYS", "GND", "22u 10V", C0805)
        s.C("VCC4V0_SYS", "GND", "22u 10V", C0805)
        s.L(sw, rail, "0.22u", L_BUCK, mpn="0.22uH, Isat >= 8 A, TBD Stage 7")
        s.R(vo, rail, "100")
        s.C(vo, rail, "1u 10V")
        for v, n in outs:
            for _ in range(n):
                s.C(rail, "GND", v + " 6.3V", C0805)
        s.newrow(6)
    for ref, rail, en_src, en_r, en_c, rtop, rbot in (
            ("U304", "VCC_1V1_NLDO_S3", "PM_EXT_EN_OUT", "10k", "100n 25V", "100k", "120k"),
            ("U305", "VDD2L_0V9_DDR_S3", "VCC_1V8_S3", "56k", "10n 25V", "100k", "200k")):
        en, lx, fb = f"PM_EN_{ref}", f"PM_LX_{ref}", f"PM_FB_{ref}"
        s.add(ref, SY8089, nets={"4": "VCC4V0_SYS", "1": en, "2": "GND", "3": lx, "5": fb},
              value="SY8089AAAC", mpn="SY8089AAAC")
        s.C("VCC4V0_SYS", "GND", "10u 10V", C0603)
        s.R(en_src, en, en_r)
        s.C(en, "GND", en_c)
        s.L(lx, rail, "2.2u", L_SY, mpn="2.2uH 2A, TBD Stage 7")
        s.R(rail, fb, rtop + " 1%")
        s.R(fb, "GND", rbot + " 1%")
        s.C(rail, fb, "100p 50V")
        s.C(rail, "GND", "22u 6.3V" if ref == "U304" else "10u 6.3V", C0805)
        s.C(rail, "GND", "100n")
    s.newrow(6)
    s.add("U306", SGM2576, nets={"5": "VCC_3V3_S3", "4": "PM_EN_U306", "2": "GND", "1": "VCC_3V3_S0",
          "3": "PM_OCB_U306"}, value="SGM2576", mpn="SGM2576YN5G/TR")
    s.C("VCC_3V3_S3", "GND", "10u 10V", C0603)
    s.R("VCC_1V8_S0", "PM_EN_U306", "10k")
    s.R("PM_OCB_U306", "GND", "4.7k")
    s.C("VCC_3V3_S0", "GND", "10u 10V", C0603)
    # rails whose only driver is an inductor or 0R/ferrite
    for n in ("VDD_GPU_S0", "VDD_CPU_LIT_S0", "VDD_LOG_S0", "VDD_VDENC_S0", "VDD_DDR_S0", "VDD2H_DDR_S3",
              "VCC_2V0_PLDO_S3", "VCC_3V3_S3", "VDDQ_DDR_S0", "VCC_1V8_S3", "VDD_CPU_BIG0_S0", "VDD_CPU_BIG1_S0",
              "VDD_NPU_S0", "VCC_1V1_NLDO_S3", "VDD2L_0V9_DDR_S3", "VDDQ_DDR_CK_S0", "VDDQ_DDR_CKE_S3",
              "VCC1V8_PMU_DDR_S3", "PM_VCCIO_PLDO6"):
        s.FLAG(n)
    return s
