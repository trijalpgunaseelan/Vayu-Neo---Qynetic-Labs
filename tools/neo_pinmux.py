#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Vayu Neo RK3588 pinmux: assign every one of the 1088 balls, then check it.

Inputs (copied unchanged from the Vayu Ultra repo, SHA-256 in tools/data/README.md):
  tools/data/rk3588_balls.json       ball -> Rockchip pin name, 1088 balls.
                                     Source S1: Radxa ROCK 5B+ v1.2 public schematic,
                                     pages 4-13 (SoC symbol). SECONDARY source.
  tools/data/rk3588_kernel_mux.json  pinctrl group -> [(function, GPIO, mux)].
                                     Source S2: Linux rk3588-base-pinctrl.dtsi. SECONDARY.
Primary source still needed (S0): Rockchip RK3588 datasheet ball map + IO-domain
table + hardware design guide. Until S0 is checked every row is status CONFIRM.

Outputs:
  hardware/pinmux/vayu-neo-rk3588-pinmux.csv   one row per ball (the pinmux sheet)
  docs/08-soc-pinmux.md                        human-readable tables
  docs/evidence/stage1-pinmux-check.json       check results

Run: python3 tools/neo_pinmux.py   (exit code 1 if any check fails)
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"
BALLS = json.loads((DATA / "rk3588_balls.json").read_text())
KMUX = json.loads((DATA / "rk3588_kernel_mux.json").read_text())

SRC = {
    "S0": "Rockchip RK3588 datasheet / hardware design guide (not yet available: CONFIRM)",
    "S1": "Radxa ROCK 5B+ v1.2 schematic p4-13, SoC ball map (secondary)",
    "S2": "Linux arch/arm64/boot/dts/rockchip/rk3588-base-pinctrl.dtsi (secondary)",
    "S3": "Radxa ROCK 5B+ v1.2 schematic p4-13 rail names, REXT/ZQ values (secondary)",
    "S4": "Vayu Neo spec Rev A0 (13 December 2026) and locked A0 decisions",
    "S5": "Raspberry Pi 40-pin header pinout (Raspberry Pi documentation; CONFIRM vs RPi 5 schematic)",
}

# ---------------------------------------------------------------------------
# IO domains. Bank membership: as used on Vayu Ultra (derived from ROCK 5B+).
# Banks marked None are not placed in a domain by any reference we hold.
# ---------------------------------------------------------------------------
DOMAIN_V = {"PMUIO1": "1.8", "PMUIO2": "3.3", "VCCIO1": "1.8", "VCCIO2": "SD", "VCCIO3": "1.8",
            "VCCIO4": "3.3", "VCCIO5": "3.3", "VCCIO6": "3.3", "EMMCIO": "1.8"}
DOMAIN_RAIL = {"PMUIO1": "VCC1V8_PMU_DDR_S3", "PMUIO2": "VCC_3V3_S3", "VCCIO1": "VCC_1V8_S0",
               "VCCIO2": "VCCIO_SD_S0 (3.3/1.8 V)", "VCCIO3": "VCC_1V8_S0", "VCCIO4": "VCC_3V3_S0",
               "VCCIO5": "VCC_3V3_S0", "VCCIO6": "VCC_3V3_S0", "EMMCIO": "VCC_1V8_S3"}


def domain_of(gpio):
    b, p = gpio.split("_")
    bank, port, idx = int(b[4]), p[0], int(p[1])
    n = "ABCD".index(port) * 8 + idx
    if bank == 0:
        if n <= 11:  # A0..B3
            return "PMUIO1" if n >= 1 else None   # GPIO0_A0 not placed by our references
        return "PMUIO2"
    if bank == 1:
        if n <= 15 or n >= 30:  # A0..B7, D6..D7
            return "VCCIO4"
        if 16 <= n <= 26:       # C0..D2
            return "VCCIO1"
        return None             # D3..D5 not placed by our references
    if bank == 2:
        if n <= 3 or n >= 24:   # A0..A3, D0..D7
            return "EMMCIO"
        if n in (17, 18):       # C1, C2
            return "VCCIO3"
        return None
    if bank == 3:
        return "VCCIO5"
    if bank == 4:
        if n <= 17:             # A0..C1
            return "VCCIO6"
        if n >= 24:
            return "VCCIO2"
        return None
    return None


# ---------------------------------------------------------------------------
# GPIO plan: gpio -> (net, function, required IO voltage, block, note)
# function "gpio" = mux 0. Everything else must exist in the kernel mux table.
# ---------------------------------------------------------------------------
P = {}


def a(gpio, net, func, volt, block, note=""):
    assert gpio not in P, gpio
    P[gpio] = (net, func, volt, block, note)


# PMUIO1 1.8 V: PMIC, RTC, SD detect (copy of ROCK 5B+ where noted)
a("GPIO0_A1", "TSADC_SHUT", "tsadc_shut", "1.8", "power", "SoC over-temp reset to PMIC; S0 for target pin")
a("GPIO0_A2", "PMIC_PWR_CTRL1", "gpio", "1.8", "power", "RK806 PWRCTRL1 (ROCK 5B+)")
a("GPIO0_A3", "CPU_BIG0_VSEL", "gpio", "1.8", "power", "big-core buck 0 VSEL (ROCK 5B+)")
a("GPIO0_A4", "SDMMC_DET", "sdmmc_det", "1.8", "storage", "microSD card detect")
a("GPIO0_A5", "PMIC_SPI_CLK", "spi2_clk_m2", "1.8", "power", "RK806 SPI (ROCK 5B+)")
a("GPIO0_A6", "PMIC_SPI_MOSI", "spi2_mosi_m2", "1.8", "power", "RK806 SPI (ROCK 5B+)")
a("GPIO0_A7", "PMIC_INT_L", "gpio", "1.8", "power", "RK806 INT")
a("GPIO0_B0", "RTC_INT_L", "gpio", "1.8", "misc", "HYM8563 INT, open drain, pull-up to 1.8 V")
a("GPIO0_B1", "PMIC_SPI_CS_N", "spi2_cs0_m2", "1.8", "power", "RK806 SPI (ROCK 5B+)")
a("GPIO0_B2", "RTC_CLKOUT_32K", "clk32k_in", "1.8", "clock", "32.768 kHz sleep clock from RTC CLKOUT (open drain); S0")
a("GPIO0_B3", "PMIC_SPI_MISO", "spi2_miso_m2", "1.8", "power", "RK806 SPI readback; RK806 pin 16 role CONFIRM")
# PMUIO2 3.3 V
a("GPIO0_B5", "UART2_TX_DBG", "uart2_tx_m0", "3.3", "debug", "3-pin debug header, 1.5 Mbaud")
a("GPIO0_B6", "UART2_RX_DBG", "uart2_rx_m0", "3.3", "debug", "")
a("GPIO0_B7", "HDR_ID_SC", "i2c2_scl_m0", "3.3", "gpio40", "40-pin pin 28 (ID_SC)")
a("GPIO0_C0", "HDR_ID_SD", "i2c2_sda_m0", "3.3", "gpio40", "40-pin pin 27 (ID_SD)")
a("GPIO0_C1", "NPU_VSEL", "gpio", "3.3", "power", "NPU buck VSEL (ROCK 5B+)")
a("GPIO0_C2", "TP_SPARE0", "gpio", "3.3", "misc", "spare, test pad")
a("GPIO0_C3", "PMIC_PWR_CTRL2", "gpio", "3.3", "power", "RK806 PWRCTRL2 (ROCK 5B+)")
a("GPIO0_C4", "TYPEC0_SBU1_DC", "gpio", "3.3", "usb", "USB-C data port SBU1 DC sense (ROCK 5B+)")
a("GPIO0_C5", "TYPEC0_SBU2_DC", "gpio", "3.3", "usb", "USB-C data port SBU2 DC sense (ROCK 5B+)")
a("GPIO0_C6", "HDR_GPIO23", "gpio", "3.3", "gpio40", "40-pin pin 16")
a("GPIO0_C7", "HDR_GPIO24", "gpio", "3.3", "gpio40", "40-pin pin 18")
a("GPIO0_D0", "HDR_GPIO25", "gpio", "3.3", "gpio40", "40-pin pin 22")
a("GPIO0_D1", "I2C0_SCL", "i2c0_scl_m2", "3.3", "power", "CPU big-core bucks (ROCK 5B+)")
a("GPIO0_D2", "I2C0_SDA", "i2c0_sda_m2", "3.3", "power", "")
a("GPIO0_D3", "TP_SPARE1", "gpio", "3.3", "misc", "spare, test pad")
a("GPIO0_D4", "I2C1_SCL", "i2c1_scl_m2", "3.3", "power", "NPU buck, RTC, FUSB302B")
a("GPIO0_D5", "I2C1_SDA", "i2c1_sda_m2", "3.3", "power", "")
a("GPIO0_D6", "CPU_BIG1_VSEL", "gpio", "3.3", "power", "big-core buck 1 VSEL (ROCK 5B+)")
# VCCIO1 1.8 V: audio codec
a("GPIO1_C0", "I2C3_SDA_CODEC", "i2c3_sda_m0", "1.8", "audio", "ES8316 control")
a("GPIO1_C1", "I2C3_SCL_CODEC", "i2c3_scl_m0", "1.8", "audio", "")
a("GPIO1_C2", "I2S0_MCLK", "i2s0_mclk", "1.8", "audio", "ES8316 MCLK")
a("GPIO1_C3", "I2S0_SCLK", "i2s0_sclk", "1.8", "audio", "")
a("GPIO1_C4", "LED_STATUS", "gpio", "1.8", "misc", "drives an N-MOSFET; LED from 3.3 V")
a("GPIO1_C5", "I2S0_LRCK", "i2s0_lrck", "1.8", "audio", "")
a("GPIO1_C6", "HP_DET_L", "gpio", "1.8", "audio", "3.5 mm jack detect")
a("GPIO1_C7", "I2S0_SDO0", "i2s0_sdo0", "1.8", "audio", "to ES8316 DAC")
a("GPIO1_D0", "FAN_TACH", "gpio", "1.8", "misc", "open-collector tach, pull-up to 1.8 V")
a("GPIO1_D1", "M2_FLT_N", "gpio", "1.8", "pcie", "wired-OR open-drain fault from both M.2 eFuses")
a("GPIO1_D4", "I2S0_SDI0", "i2s0_sdi0", "1.8", "audio", "from ES8316 ADC; bank domain CONFIRM (fallback: i2s0_sdi2 on GPIO1_D2)")
# VCCIO2 SD
for g, f in (("GPIO4_D0", "d0"), ("GPIO4_D1", "d1"), ("GPIO4_D2", "d2"), ("GPIO4_D3", "d3"),
             ("GPIO4_D4", "cmd"), ("GPIO4_D5", "clk")):
    a(g, f"SDMMC_{f.upper()}", f"sdmmc_{f}", "SD", "storage", "microSD UHS-I")
# EMMCIO 1.8 V
for i in range(8):
    a(f"GPIO2_D{i}", f"EMMC_D{i}", f"emmc_d{i}", "1.8", "storage", "eMMC 5.1 HS400")
a("GPIO2_A0", "EMMC_CMD", "emmc_cmd", "1.8", "storage", "")
a("GPIO2_A1", "EMMC_CLK", "emmc_clkout", "1.8", "storage", "")
a("GPIO2_A2", "EMMC_DATA_STROBE", "emmc_data_strobe", "1.8", "storage", "HS400")
a("GPIO2_A3", "EMMC_RST_N", "emmc_rstn", "1.8", "storage", "")
# VCCIO4 3.3 V: 40-pin header block + HDMI HPD + camera 1 I2C
a("GPIO1_A0", "HDR_UART6_RX", "uart6_rx_m1", "3.3", "gpio40", "40-pin pin 10 (RXD)")
a("GPIO1_A1", "HDR_UART6_TX", "uart6_tx_m1", "3.3", "gpio40", "40-pin pin 8 (TXD)")
a("GPIO1_A2", "I2C4_SDA_CAM1", "i2c4_sda_m3", "3.3", "camera", "CAM1 22-pin FPC")
a("GPIO1_A3", "I2C4_SCL_CAM1", "i2c4_scl_m3", "3.3", "camera", "")
a("GPIO1_A4", "HDR_GPIO17", "gpio", "3.3", "gpio40", "40-pin pin 11")
a("GPIO1_A5", "HDMI_TX0_HPD", "hdmim0_tx0_hpd", "3.3", "display", "via level shift / HPD buffer (ROCK 5B+)")
a("GPIO1_A6", "HDR_GPIO27", "gpio", "3.3", "gpio40", "40-pin pin 13")
a("GPIO1_A7", "HDR_PWM3", "pwm3_ir_m3", "3.3", "gpio40", "40-pin pin 32 (PWM0 position)")
a("GPIO1_B0", "HDR_GPIO22", "gpio", "3.3", "gpio40", "40-pin pin 15")
a("GPIO1_B1", "HDR_SPI0_MISO", "spi0_miso_m2", "3.3", "gpio40", "40-pin pin 21")
a("GPIO1_B2", "HDR_SPI0_MOSI", "spi0_mosi_m2", "3.3", "gpio40", "40-pin pin 19")
a("GPIO1_B3", "HDR_SPI0_SCLK", "spi0_clk_m2", "3.3", "gpio40", "40-pin pin 23")
a("GPIO1_B4", "HDR_SPI0_CS0", "spi0_cs0_m2", "3.3", "gpio40", "40-pin pin 24")
a("GPIO1_B5", "HDR_SPI0_CS1", "spi0_cs1_m2", "3.3", "gpio40", "40-pin pin 26")
a("GPIO1_B6", "HDR_GPIO26", "gpio", "3.3", "gpio40", "40-pin pin 37")
a("GPIO1_B7", "HDR_PWM13", "pwm13_m2", "3.3", "gpio40", "40-pin pin 33 (PWM1 position)")
a("GPIO1_D6", "HDR_I2C8_SCL", "i2c8_scl_m2", "3.3", "gpio40", "40-pin pin 5 (SCL)")
a("GPIO1_D7", "HDR_I2C8_SDA", "i2c8_sda_m2", "3.3", "gpio40", "40-pin pin 3 (SDA)")
# VCCIO5 3.3 V: SPI NOR, board control, PCIe sideband
for g, f, m in (("GPIO3_A0", "D0", "fspi_d0_m2"), ("GPIO3_A1", "D1", "fspi_d1_m2"),
                ("GPIO3_A2", "D2", "fspi_d2_m2"), ("GPIO3_A3", "D3", "fspi_d3_m2"),
                ("GPIO3_A5", "CLK", "fspi_clk_m2"), ("GPIO3_C4", "CS0_N", "fspi_cs0n_m2")):
    a(g, f"FSPI_{f}", m, "3.3", "storage", "16 MB SPI NOR boot (FSPI M2, as ROCK 5B+)")
a("GPIO3_A4", "USB_HOST_PWREN", "gpio", "3.3", "usb", "VBUS switches, all four USB-A")
a("GPIO3_A6", "TYPEC0_5V_PWREN", "gpio", "3.3", "usb", "USB-C data port VBUS source (OTG host)")
a("GPIO3_A7", "FAN_PWM", "pwm8_m0", "3.3", "misc", "4-pin fan PWM (as Ultra)")
a("GPIO3_B0", "AI_PWR_EN", "gpio", "3.3", "pcie", "AI M.2 3.3 V eFuse enable")
a("GPIO3_B1", "NVME_PWR_EN", "gpio", "3.3", "pcie", "NVMe M.2 3.3 V eFuse enable")
a("GPIO3_B2", "HUB_RST_N", "gpio", "3.3", "usb", "USB 2.0 hub reset")
a("GPIO3_B3", "DCIN_DET", "gpio", "3.3", "power", "12 V barrel present (divider)")
a("GPIO3_B4", "CAM0_PWR_EN", "gpio", "3.3", "camera", "CAM0 FPC pin 17 (CAM_IO0)")
a("GPIO3_B5", "WIFI_PERST_N", "gpio", "3.3", "wifi", "M.2 Key-E PERST0#")
a("GPIO3_B6", "WIFI_WAKE_N", "gpio", "3.3", "wifi", "M.2 Key-E PEWAKE0#")
a("GPIO3_B7", "WIFI_DISABLE1_N", "gpio", "3.3", "wifi", "M.2 Key-E W_DISABLE1# (Wi-Fi)")
a("GPIO3_C0", "WIFI_DISABLE2_N", "gpio", "3.3", "wifi", "M.2 Key-E W_DISABLE2# (BT)")
a("GPIO3_C1", "CC_INT_L", "gpio", "3.3", "usb", "FUSB302B INT_N")
a("GPIO3_C2", "CAM1_PWR_EN", "gpio", "3.3", "camera", "CAM1 FPC pin 17 (CAM_IO0)")
a("GPIO3_C3", "DSI_IO0", "gpio", "3.3", "display", "DSI FPC GPIO (panel reset)")
a("GPIO3_C5", "DSI_IO1", "gpio", "3.3", "display", "DSI FPC GPIO (backlight enable)")
a("GPIO3_C6", "HDMI0_TX_ON_H", "gpio", "3.3", "display", "HDMI TX0 FRL 499 R termination enable (ROCK 5B+ p17 circuit)")
a("GPIO3_C7", "LAN_CLKREQ_N", "pcie20x1_2_clkreqn_m0", "3.3", "pcie", "RTL8125BG on combo PHY0 (pcie2x1l2)")
a("GPIO3_D0", "LAN_WAKE_N", "pcie20x1_2_waken_m0", "3.3", "pcie", "")
a("GPIO3_D1", "LAN_PERST_N", "pcie20x1_2_perstn_m0", "3.3", "pcie", "")
a("GPIO3_D2", "NVME_CLKREQ_N", "pcie30x2_clkreqn_m2", "3.3", "pcie", "NVMe slot, PCIe 3.0 x2 controller")
a("GPIO3_D3", "NVME_WAKE_N", "pcie30x2_waken_m2", "3.3", "pcie", "")
a("GPIO3_D4", "NVME_PERST_N", "pcie30x2_perstn_m2", "3.3", "pcie", "")
a("GPIO3_D5", "SD_PWR_EN", "gpio", "3.3", "storage", "microSD VDD switch; power-cycle needed to leave UHS 1.8 V")
# VCCIO6 3.3 V: header I2S, camera 0 I2C, DSI touch I2C, AI PCIe sideband, HDMI DDC/CEC
a("GPIO4_A0", "HDR_GPIO4", "gpio", "3.3", "gpio40", "40-pin pin 7 (i2s1m0_mclk available as GPCLK)")
a("GPIO4_A1", "HDR_I2S1_SCLK", "i2s1m0_sclk", "3.3", "gpio40", "40-pin pin 12 (PCM_CLK)")
a("GPIO4_A2", "HDR_I2S1_LRCK", "i2s1m0_lrck", "3.3", "gpio40", "40-pin pin 35 (PCM_FS)")
a("GPIO4_A3", "HDR_GPIO5", "gpio", "3.3", "gpio40", "40-pin pin 29")
a("GPIO4_A4", "HDR_GPIO6", "gpio", "3.3", "gpio40", "40-pin pin 31")
a("GPIO4_A5", "HDR_I2S1_SDI0", "i2s1m0_sdi0", "3.3", "gpio40", "40-pin pin 38 (PCM_DIN)")
a("GPIO4_A6", "I2C5_SCL_CAM0", "i2c5_scl_m2", "3.3", "camera", "CAM0 22-pin FPC")
a("GPIO4_A7", "I2C5_SDA_CAM0", "i2c5_sda_m2", "3.3", "camera", "")
a("GPIO4_B0", "HDR_GPIO16", "gpio", "3.3", "gpio40", "40-pin pin 36")
a("GPIO4_B1", "HDR_I2S1_SDO0", "i2s1m0_sdo0", "3.3", "gpio40", "40-pin pin 40 (PCM_DOUT)")
a("GPIO4_B2", "I2C7_SCL_DSI", "i2c7_scl_m3", "3.3", "display", "DSI FPC I2C (touch / panel MCU)")
a("GPIO4_B3", "I2C7_SDA_DSI", "i2c7_sda_m3", "3.3", "display", "")
a("GPIO4_B4", "AI_CLKREQ_N", "pcie30x4_clkreqn_m1", "3.3", "pcie", "AI slot, PCIe 3.0 x4 controller in x2 (ROCK 5B+ pins)")
a("GPIO4_B5", "AI_WAKE_N", "pcie30x4_waken_m1", "3.3", "pcie", "")
a("GPIO4_B6", "AI_PERST_N", "pcie30x4_perstn_m1", "3.3", "pcie", "")
a("GPIO4_B7", "HDMI_TX0_SCL", "hdmim0_tx0_scl", "3.3", "display", "DDC via level shifter to 5 V (ROCK 5B+)")
a("GPIO4_C0", "HDMI_TX0_SDA", "hdmim0_tx0_sda", "3.3", "display", "")
a("GPIO4_C1", "HDMI_TX0_CEC", "hdmim0_tx0_cec", "3.3", "display", "")

UNUSED_GPIO_NOTE = {
    "GPIO0_A0": "refclk_out available; not used",
    "GPIO1_D2": "spare 1.8 V (codec ADC fallback i2s0_sdi2)",
    "GPIO1_D3": "spare, bank domain unknown",
    "GPIO1_D5": "spare, bank domain unknown",
}
for g in ("GPIO2_A6", "GPIO2_A7", "GPIO2_B0", "GPIO2_B1", "GPIO2_B2", "GPIO2_B3", "GPIO2_B4", "GPIO2_B5",
          "GPIO2_B6", "GPIO2_B7", "GPIO2_C0", "GPIO2_C1", "GPIO2_C2", "GPIO2_C3", "GPIO2_C4", "GPIO2_C5",
          "GPIO4_C2", "GPIO4_C3", "GPIO4_C4", "GPIO4_C5", "GPIO4_C6"):
    UNUSED_GPIO_NOTE[g] = "reserved: GMAC0 RGMII for the optional second GbE (not fitted at A0)"

HEADER = {  # RPi physical pin -> net (S5). Power and ground pins listed for completeness.
    1: "VCC_3V3_HDR", 2: "VCC5V0_HDR", 3: "HDR_I2C8_SDA", 4: "VCC5V0_HDR", 5: "HDR_I2C8_SCL", 6: "GND",
    7: "HDR_GPIO4", 8: "HDR_UART6_TX", 9: "GND", 10: "HDR_UART6_RX", 11: "HDR_GPIO17", 12: "HDR_I2S1_SCLK",
    13: "HDR_GPIO27", 14: "GND", 15: "HDR_GPIO22", 16: "HDR_GPIO23", 17: "VCC_3V3_HDR", 18: "HDR_GPIO24",
    19: "HDR_SPI0_MOSI", 20: "GND", 21: "HDR_SPI0_MISO", 22: "HDR_GPIO25", 23: "HDR_SPI0_SCLK",
    24: "HDR_SPI0_CS0", 25: "GND", 26: "HDR_SPI0_CS1", 27: "HDR_ID_SD", 28: "HDR_ID_SC", 29: "HDR_GPIO5",
    30: "GND", 31: "HDR_GPIO6", 32: "HDR_PWM3", 33: "HDR_PWM13", 34: "GND", 35: "HDR_I2S1_LRCK",
    36: "HDR_GPIO16", 37: "HDR_GPIO26", 38: "HDR_I2S1_SDI0", 39: "GND", 40: "HDR_I2S1_SDO0"}

# ---------------------------------------------------------------------------
# Non-GPIO balls
# ---------------------------------------------------------------------------
RAIL_RULES = [  # S3, as captured on Vayu Ultra sheet 04
    (r"^(VSS|AVSS|TVSS)|PLL_AVSS$", "GND"),
    (r"^VDD_CPU_BIG0", "VDD_CPU_BIG0_S0"), (r"^VDD_CPU_BIG1", "VDD_CPU_BIG1_S0"),
    (r"^VDD_CPU_LIT", "VDD_CPU_LIT_S0"), (r"^VDD_GPU", "VDD_GPU_S0"), (r"^VDD_NPU", "VDD_NPU_S0"),
    (r"^VDD_LOGIC", "VDD_LOG_S0"), (r"^VDD_VDENC", "VDD_VDENC_S0"),
    (r"^DDR_CH[01]_VDD_MIF|^DDR_CH[01]_VDD_\d", "VDD_DDR_S0"),
    (r"^DDR_CH[01]_VDDQ_CKE$", "VDDQ_DDR_CKE_S3"), (r"^DDR_CH[01]_VDDQ_CK$", "VDDQ_DDR_CK_S0"),
    (r"^DDR_CH[01]_VDDQ_\d", "VDDQ_DDR_S0"), (r"^DDR_CH[01]_PLL_DVDD$", "VDDA_DDR_PLL_S0"),
    (r"^DDR_CH[01]_PLL_AVDD1V8$", "VCCA_1V8_S0"), (r"^PMU_0V75$", "VDD_0V75_S3"),
    (r"^PMUIO[12]_1V8$", "VCC1V8_PMU_DDR_S3"), (r"^PMUIO2$", "VCC_3V3_S3"), (r"^EMMCIO_1V8$", "VCC_1V8_S3"),
    (r"^VCCIO2$", "VCCIO_SD_S0"), (r"^VCCIO[456]$", "VCC_3V3_S0"), (r"^VCCIO[1-6]_1V8$", "VCC_1V8_S0"),
    (r"^(MIPI_CSI[01]_AVCC0V75|MIPI_D/C_PHY[01]_VDD|OTP_VDDOTP_0V75|PCIE30_PORT[01]_AVDD0V75|PLL_DVDD0V75)$", "VDD_0V75_S0"),
    (r"^(HDMI/EDP_TX[01]_(A)?VDD_0V75|HDMI_RX_AVDD0V75|USB20_DVDD_0V75)$", "VDDA_0V75_S0"),
    (r"^(PCIE20_SATA30(_USB30)?_\d_AVDD_0V85|TYPEC[01]_DP[01]_VDDA?_0V85)$", "VDDA_0V85_S0"),
    (r"^(PCIE20_SATA30(_USB30)?_\d_AVDD_1V8|PCIE30_PORT[01]_AVDD1V8|PLL_AVDD1V8|OSC_1V8|SARADC_AVDD_1V8|TYPEC[01]_DP[01]_VDDH_1V8|USB20_AVDD_1V8|HDMI/EDP_TX[01]_VDD_CMN_1V8)$", "VCCA_1V8_S0"),
    (r"^(HDMI/EDP_TX[01]_VDD_IO_1V8|MIPI_CSI[01]_AVCC1V8|MIPI_D/C_PHY[01]_VDD_1V8)$", "VCC_1V8_S0"),
    (r"^MIPI_D/C_PHY[01]_VDD_1V2$", "VDDA_1V2_S0"),
    (r"^(USB20_AVDD_3V3|HDMI_RX_DVDD3V3|HDMI_RX_VPH3V3)$", "VCCA_3V3_S0"),
]

LOCAL = {  # ball -> (net, part to GND/rail) values S3
    "TYPEC0_USB20_OTG0_REXT": ("REXT_OTG0", "200 R 1% to GND"),
    "TYPEC1_USB20_OTG1_REXT": ("REXT_OTG1", "200 R 1% to GND"),
    "USB20_HOST0_REXT": ("REXT_HOST0", "200 R 1% to GND"),
    "USB20_HOST1_REXT": ("REXT_HOST1", "200 R 1% to GND"),
    "TYPEC0_DP0_REXT": ("REXT_DP0", "8.2 kR 1% to GND"),
    "TYPEC1_DP1_REXT": ("REXT_DP1", "8.2 kR 1% to GND"),
    "HDMI/EDP_TX0_REXT": ("REXT_HDMITX0", "8.2 kR 1% to GND"),
    "HDMI/EDP_TX1_REXT": ("REXT_HDMITX1", "8.2 kR 1% to GND (PHY unused; S0 for treatment)"),
    "HDMI_RX_REXT": ("REXT_HDMIRX", "200 R 1% to GND (PHY unused; S0 for treatment)"),
    "PCIE30_PORT0_RESREF": ("RESREF_PCIE30_0", "200 R 1% to GND"),
    "PCIE30_PORT1_RESREF": ("RESREF_PCIE30_1", "200 R 1% to GND"),
    "DDR_CH0_ZQ_A": ("ZQ_CH0_A", "240 R 1% to VDDQ_DDR_S0"),
    "DDR_CH0_ZQ_B": ("ZQ_CH0_B", "240 R 1% to VDDQ_DDR_S0"),
    "DDR_CH1_ZQ_C": ("ZQ_CH1_C", "240 R 1% to VDDQ_DDR_S0"),
    "DDR_CH1_ZQ_D": ("ZQ_CH1_D", "240 R 1% to VDDQ_DDR_S0"),
    "MIPI_D/C_PHY0_VREG": ("DCPHY0_VREG", "2.2 nF to GND"),
    "MIPI_D/C_PHY1_VREG": ("DCPHY1_VREG", "2.2 nF to GND (PHY unused; S0 for treatment)"),
}

# Rockchip pin name -> (Neo net, block). Order matters: first match wins.
SIG_RULES = [
    # PCIe 3.0 2x2 bifurcation: PORT0 lanes 0-1 -> AI slot, PORT1 lanes 2-3 -> NVMe (locked A0)
    (r"^PCIE30_PORT0_(TX|RX)([01])([PN])$", lambda m: f"PCIE3_AI_{m[1]}{m[2]}_{m[3]}", "pcie"),
    (r"^PCIE30_PORT1_(TX|RX)([01])([PN])$", lambda m: f"PCIE3_NVME_{m[1]}{m[2]}_{m[3]}", "pcie"),
    (r"^PCIE30_PORT0_REF_CLK([PN])$", lambda m: f"PCIE3_PHY_REFCLK0_{m[1]}", "clock"),
    (r"^PCIE30_PORT1_REF_CLK([PN])$", lambda m: f"PCIE3_PHY_REFCLK1_{m[1]}", "clock"),
    # Combo PHYs (locked A0): 0 -> RTL8125BG, 1 -> M.2 Key-E, 2 -> USB 3 host
    (r"^PCIE20_0_(TX|RX)([PN])", lambda m: f"PCIE2_LAN_{m[1]}_{m[2]}", "ethernet"),
    (r"^PCIE20_0_REFCLK([PN])$", lambda m: f"PCIE2_LAN_REFCLK_{m[1]}", "clock"),
    (r"^PCIE20_1_(TX|RX)([PN])", lambda m: f"PCIE2_WIFI_{m[1]}_{m[2]}", "wifi"),
    (r"^PCIE20_1_REFCLK([PN])$", lambda m: f"PCIE2_WIFI_REFCLK_{m[1]}", "clock"),
    (r"^PCIE20_2_(TX|RX)([PN])", lambda m: f"USB3_A2_SS{m[1]}_{m[2]}", "usb"),
    (r"^PCIE20_2_REFCLK", None, "unused"),
    # USBDP PHY0 -> USB-C data port (USB 3 + DP alt mode + OTG)
    (r"^TYPEC0_SS(TX|RX)([12])([PN])", lambda m: f"TYPEC0_SS{m[1]}{m[2]}_{m[3]}", "usb"),
    (r"^TYPEC0_SBU([12])", lambda m: f"TYPEC0_SBU{m[1]}", "usb"),
    (r"^TYPEC0_USB20_OTG_D([PM])$", lambda m: f"TYPEC0_USB2_D{m[1]}", "usb"),
    (r"^TYPEC0_USB20_OTG_ID$", None, "unused"),
    (r"^TYPEC0_USB20_VBUSDET$", lambda m: "TYPEC0_VBUSDET", "usb"),
    # USBDP PHY1 -> USB-A 3.0 #1 (lane pair 1, as ROCK 5B+ / Ultra)
    (r"^TYPEC1_SS(TX|RX)1([PN])", lambda m: f"USB3_A1_SS{m[1]}_{m[2]}", "usb"),
    (r"^TYPEC1_SS(TX|RX)2", None, "unused"),
    (r"^TYPEC1_SBU", None, "unused"),
    (r"^TYPEC1_USB20_OTG_D([PM])$", lambda m: f"USB3_A1_USB2_D{m[1]}", "usb"),
    (r"^TYPEC1_USB20_OTG_ID$", None, "unused"),
    (r"^TYPEC1_USB20_VBUSDET$", lambda m: "USB3_A1_VBUSDET", "usb"),
    # USB 2.0 host PHYs
    (r"^USB20_HOST0_D([PM])$", lambda m: f"USB2_HUB_UP_D{m[1]}", "usb"),
    (r"^USB20_HOST1_D([PM])$", lambda m: f"USB3_A2_USB2_D{m[1]}", "usb"),
    # HDMI TX0 native (locked A0); TX1 and RX unused
    (r"^HDMI_TX0_D([0-3])([PN])", lambda m: f"HDMI_TX0_D{m[1]}_{m[2]}", "display"),
    (r"^HDMI_TX0_SBD([PN])", lambda m: f"HDMI_TX0_SBD_{m[1]}", "display"),
    (r"^HDMI_TX1_", None, "unused"),
    (r"^HDMI_RX_(CLK|D[0-2])", None, "unused"),
    # MIPI: CSI0 and CSI1 D-PHY RX in 4-lane mode (CLK0 + D0..D3); DSI on DC-PHY0 TX (D-PHY mode)
    (r"^MIPI_CSI([01])_CLK0([PN])$", lambda m: f"CSI{m[1]}_CLK_{m[2]}", "camera"),
    (r"^MIPI_CSI([01])_CLK1", None, "unused"),
    (r"^MIPI_CSI([01])_D([0-3])([PN])$", lambda m: f"CSI{m[1]}_D{m[2]}_{m[3]}", "camera"),
    (r"^MIPI_DPHY0_TX_CLK([PN])", lambda m: f"DSI_CLK_{m[1]}", "display"),
    (r"^MIPI_DPHY0_TX_D([0-3])([PN])", lambda m: f"DSI_D{m[1]}_{m[2]}", "display"),
    (r"^MIPI_DPHY0_RX_", None, "unused"),
    (r"^MIPI_DPHY1_", None, "unused"),
    # Misc
    (r"^XIN_24M$", lambda m: "XIN_24M", "clock"),
    (r"^XOUT_24M$", lambda m: "XOUT_24M", "clock"),
    (r"^NPOR_u$", lambda m: "SOC_NPOR", "power"),
    (r"^SARADC_VIN1_KEY/RECOVERY$", lambda m: "SARADC_KEY_RECOVERY", "boot"),
    (r"^SARADC_IN4$", lambda m: "SARADC_HW_ID", "misc"),
    (r"^SARADC_IN[1-7]$", None, "unused"),
    (r"^TSADC_TEST_OUT", None, "unused"),
    (r"^NC_", None, "unused"),
]


def ddr_net(name):
    m = re.match(r"^DDR_CH([01])_LP4/4X_CKE([01])/LP5_CS([01])_([A-D])$", name)
    if m:
        return f"DDR_CH{m[1]}_CS{m[3]}_{m[4]}"
    if re.match(r"^DDR_CH[01]_LP4/4X_CS[01]_[A-D]$", name):
        return None  # LPDDR4-only chip select
    if name in ("DDR_CH0_RESET_A", "DDR_RESET"):
        return "DDR_RESET_N"  # "DDR_RESET" is the ROCK 5B+ DRAM-side label (S3)
    m = re.match(r"^DDR_CH([01])_CLK([PN])_([A-D])$", name)
    if m:  # ROCK 5B+ DRAM-side clock labels -> SoC ball names (CK_t / CK_c)
        return f"DDR_CH{m[1]}_{'CK' if m[2] == 'P' else 'CKB'}_{m[3]}"
    if re.match(r"^DDR_CH[01]_RESET_[B-D]$", name):
        return None  # one reset for both packages, as ROCK 5B+ (S3) - CONFIRM vs S0
    return re.sub(r"[^A-Za-z0-9_]+", "_", name)


# ---------------------------------------------------------------------------
def kernel_index():
    idx = {}
    for group, pins in KMUX.items():
        for func, gpio, mux in pins:
            idx[(func, gpio)] = (mux, group)
    return idx


def controller(func):
    """i2c7_scl_m3 -> ('i2c7','m3'); pcie30x2_perstn_m2 -> ('pcie30x2','m2'); i2s1m0_sclk -> ('i2s1','m0')."""
    m = re.match(r"^(i2s1)(m\d)_", func)
    if m:
        return m[1], m[2]
    m = re.match(r"^((?:[a-z]+\d+)+(?:x\d)?(?:_\d)?|[a-z]+)_.*_(m\d)$", func)
    if m:
        return m[1], m[2]
    m = re.match(r"^(pwm\d+)(?:_ir)?_(m\d)$", func)
    if m:
        return m[1], m[2]
    return None


def build():
    kidx = kernel_index()
    gpio_ball = {}
    for ball, name in BALLS.items():
        if name.startswith("GPIO"):
            g = "_".join(name.split("_")[:2])
            gpio_ball.setdefault(g, []).append(ball)
    errors, warnings, confirms = [], [], []
    rows = []
    used_ctrl = defaultdict(set)

    for g, balls in gpio_ball.items():
        if len(balls) != 1:
            errors.append(f"{g} appears on {len(balls)} balls {balls}")
    for g in P:
        if g not in gpio_ball:
            errors.append(f"plan uses {g}, not in the ball map")

    for ball, name in sorted(BALLS.items(), key=lambda kv: (len(re.match(r'[A-Z]+', kv[0])[0]), kv[0])):
        row = {"ball": ball, "pin_name": name, "gpio": "", "io_domain": "", "domain_v": "", "function": "",
               "mux": "", "net": "", "block": "", "src_ball": "S1", "src_function": "", "status": "CONFIRM-S0",
               "note": ""}
        if name.startswith("GPIO"):
            g = "_".join(name.split("_")[:2])
            dom = domain_of(g)
            row.update(gpio=g, io_domain=dom or "UNKNOWN", domain_v=DOMAIN_V.get(dom, "?"))
            if g in P:
                net, func, volt, block, note = P[g]
                if func == "gpio":
                    mux, src = 0, "S2 (GPIO, mux 0)"
                else:
                    if (func, g) not in kidx:
                        errors.append(f"{g}: function {func} is not a mux option in the kernel table")
                        mux, src = "?", "?"
                    else:
                        mux, grp = kidx[(func, g)]
                        src = f"S2 group {grp}"
                    c = controller(func)
                    if c:
                        used_ctrl[c[0]].add(c[1])
                if dom is None:
                    confirms.append(f"{g} ({ball}) {net}: IO domain not known from our references")
                elif volt != DOMAIN_V[dom]:
                    errors.append(f"{g} ({ball}) {net}: needs {volt} V, domain {dom} is {DOMAIN_V[dom]} V")
                row.update(function=func, mux=mux, net=net, block=block, src_function=src, note=note)
            else:
                row.update(function="-", net="NC", block="unused", src_function="-",
                           note=UNUSED_GPIO_NOTE.get(g, "spare"))
        elif name in LOCAL:
            net, part = LOCAL[name]
            row.update(net=net, block="analog-ref", src_function="S3", note=part)
        else:
            rail = next((r for pat, r in RAIL_RULES if re.search(pat, name)), None)
            if rail:
                row.update(net=rail, block="ground" if rail == "GND" else "supply", src_function="S3")
            elif name.startswith("DDR_"):
                net = ddr_net(name)
                row.update(net=net or "NC", block="ddr" if net else "unused", src_function="S1/S3",
                           note="" if net else "LPDDR4-only / unused reset")
            else:
                for pat, fn, block in SIG_RULES:
                    m = re.search(pat, name)
                    if m:
                        if fn is None:
                            row.update(net="NC", block="unused", src_function="S4",
                                       note="interface unused on Neo; S0 for unused-pin treatment")
                        else:
                            row.update(net=fn(m), block=block, src_function="S4")
                        break
                else:
                    errors.append(f"no rule for {ball} {name}")
        rows.append(row)

    for ctrl, groups in used_ctrl.items():
        if len(groups) > 1:
            errors.append(f"controller {ctrl} used on more than one mux set: {sorted(groups)}")

    nets = Counter(r["net"] for r in rows if r["block"] not in ("ground", "supply", "unused"))
    for net, n in nets.items():
        if n > 1 and not net.startswith(("DDR_",)):
            errors.append(f"signal net {net} on {n} balls")

    # header completeness: every signal pin of the 40-pin map is driven by a planned GPIO
    plan_nets = {v[0] for v in P.values()}
    for pin, net in HEADER.items():
        if net.startswith("HDR_") and net not in plan_nets:
            errors.append(f"40-pin pin {pin} net {net} has no SoC ball")
    return rows, errors, warnings, confirms, used_ctrl


def write_csv(rows):
    out = ROOT / "hardware" / "pinmux" / "vayu-neo-rk3588-pinmux.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return out


def md_table(head, body):
    s = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
    for r in body:
        s += "| " + " | ".join(str(x) for x in r) + " |\n"
    return s


def write_md(rows, errors, confirms, used_ctrl):
    by_block = Counter(r["block"] for r in rows)
    gp = [r for r in rows if r["gpio"]]
    doms = defaultdict(list)
    for r in gp:
        doms[r["io_domain"]].append(r)
    order = ["PMUIO1", "PMUIO2", "VCCIO1", "VCCIO2", "VCCIO3", "VCCIO4", "VCCIO5", "VCCIO6", "EMMCIO", "UNKNOWN"]

    def gkey(r):
        b, p = r["gpio"].split("_")
        return (b, p)

    md = []
    md.append("# Vayu Neo — RK3588 pin-mux and IO domains (Rev A0)\n")
    md.append("Generated by `tools/neo_pinmux.py` on every run. Do not edit by hand: change the plan in the "
              "script, re-run it, and commit the CSV, this file and the evidence JSON together.\n")
    md.append("**Status: draft, every row is CONFIRM.** The ball map and IO-domain banks come from secondary "
              "sources (S1, S3). No Rockchip primary document (S0) was available when this was generated. "
              "Each mux function was checked against the Linux pinctrl table (S2), so every function is a real "
              "mux option of its GPIO, but S2 is also secondary. Freeze nothing until S0 is checked.\n")
    md.append("## Sources\n")
    md.append(md_table(["Code", "Source"], [[k, v] for k, v in SRC.items()]))
    md.append("\nThe full sheet, one row per ball (1088 rows), is "
              "[`hardware/pinmux/vayu-neo-rk3588-pinmux.csv`](../hardware/pinmux/vayu-neo-rk3588-pinmux.csv). "
              "Columns: ball, Rockchip pin name, GPIO, IO domain, domain voltage, function, mux, net, block, "
              "source of the ball, source of the function, status, note.\n")
    md.append("## Check result\n")
    md.append("```\n" + ("passed  pinmux  " if not errors else "failed  pinmux  ") +
              f"{len(rows)} balls, {len(errors)} errors, {len(confirms)} domain CONFIRMs\n```\n")
    if errors:
        md.append("\n".join(f"- {e}" for e in errors) + "\n")
    md.append("Checks run: every planned GPIO exists on exactly one ball; every function is a mux option of "
              "that GPIO in S2 with the right mux number; no GPIO, signal net or controller mux set is used "
              "twice; each net's required voltage matches its IO domain; every 40-pin signal has a ball; every "
              "non-GPIO ball matches a rule (rail, DDR, interface or unused).\n")
    md.append("## Ball count by block\n")
    md.append(md_table(["Block", "Balls"], sorted(by_block.items(), key=lambda kv: -kv[1])))
    md.append("\n## IO domains\n")
    md.append(md_table(["Domain", "Voltage on Neo", "Supply net", "GPIOs used / bonded"],
                       [[d, DOMAIN_V.get(d, "?") + (" V" if DOMAIN_V.get(d, "?")[0].isdigit() else ""),
                         DOMAIN_RAIL.get(d, "—"),
                         f"{sum(1 for r in doms[d] if r['net'] != 'NC')} / {len(doms[d])}"] for d in order if d in doms]))
    md.append("\nVCCIO1 and VCCIO3 stay at 1.8 V and VCCIO4/5/6 at 3.3 V, the same as the ROCK 5B+ power tree "
              "the PMIC sheet copies. Neo puts cameras, DSI and the 40-pin header on 3.3 V banks so the "
              "Raspberry Pi style connectors need no level shifters. The kernel `io-domains` node must match "
              "this table exactly.\n")
    md.append("\n## Controller allocation\n")
    md.append(md_table(["Controller", "Mux set"], sorted([k, ", ".join(sorted(v))] for k, v in used_ctrl.items())))
    md.append("\n## GPIO assignments by IO domain\n")
    for d in order:
        if d not in doms:
            continue
        md.append(f"\n### {d} — {DOMAIN_V.get(d, '?')}{' V' if DOMAIN_V.get(d, '?')[0].isdigit() else ''}\n")
        md.append(md_table(["GPIO", "Ball", "Net", "Function (S2)", "Mux", "Note"],
                           [[r["gpio"], r["ball"], r["net"], r["function"], r["mux"], r["note"]]
                            for r in sorted(doms[d], key=gkey)]))
    md.append("\n## 40-pin header (Raspberry Pi layout, S5)\n")
    hdr = {v[0]: (g, v[1]) for g, v in P.items()}
    ball_of = {r["gpio"]: r["ball"] for r in gp}
    body = []
    for pin in range(1, 41, 2):
        def cell(p):
            net = HEADER[p]
            if net in hdr:
                g, f = hdr[net]
                return [p, net, f"{g} ({ball_of[g]})", f]
            return [p, net, "—", "—"]
        body.append(cell(pin) + cell(pin + 1))
    md.append(md_table(["Pin", "Net", "GPIO (ball)", "Function", "Pin", "Net", "GPIO (ball)", "Function"], body))
    md.append("\nAll header signals are 3.3 V. Each gets a series resistor and ESD protection at schematic stage.\n")
    md.append("\n## High-speed and analog balls\n")
    hs = [r for r in rows if r["block"] in ("pcie", "usb", "display", "camera", "ethernet", "wifi", "clock",
                                            "boot", "analog-ref") and not r["gpio"]]
    md.append(md_table(["Ball", "Rockchip pin", "Net", "Block", "Note"],
                       [[r["ball"], r["pin_name"], r["net"], r["block"], r["note"]]
                        for r in sorted(hs, key=lambda r: (r["block"], r["net"]))]))
    md.append("\n## Unused interfaces (balls left NC)\n")
    un = Counter()
    for r in rows:
        if r["block"] == "unused" and not r["gpio"]:
            un[re.sub(r"(_?[A-Z]?\d*[PN]?)$", "", r["pin_name"].split("/")[0])[:28]] += 1
    md.append("HDMI TX1, HDMI RX, DC-PHY0 RX, DC-PHY1 (RX and TX), CSI0/CSI1 CLK1, USBDP PHY1 lane 2 and SBU, "
              "combo PHY2 REFCLK, OTG ID pins, SARADC inputs other than IN1 and IN4, LPDDR4-only chip selects "
              "and the unused DDR resets. Their supply balls stay connected (as on Vayu Ultra). Whether the "
              "Rockchip design guide asks for the supplies of an unused PHY to be powered, grounded or left "
              "open is open item OI-PMX-04.\n")
    md.append(f"\n{sum(1 for r in rows if r['block'] == 'unused')} balls are NC.\n")
    if confirms:
        md.append("\n## Domain CONFIRMs\n")
        md.append("\n".join(f"- {c}" for c in confirms) + "\n")
    (ROOT / "docs" / "08-soc-pinmux.md").write_text("\n".join(md))


def selftest():
    """Inject known faults and confirm the checker reports each one."""
    import copy
    saved = copy.deepcopy(P)
    cases = {
        "wrong mux option": ("GPIO1_A0", ("X", "uart6_rx_m2", "3.3", "t", ""), "not a mux option"),
        "controller on two mux sets": ("GPIO1_D1", ("Y", "i2c7_sda_m0", "1.8", "t", ""), "controller i2c7"),
        "voltage mismatch": ("GPIO1_C4", ("LED_STATUS", "gpio", "3.3", "t", ""), "needs 3.3 V"),
        "duplicate signal net": ("GPIO0_C2", ("HDR_GPIO26", "gpio", "3.3", "t", ""), "signal net HDR_GPIO26"),
    }
    results = {}
    for name, (g, entry, expect) in cases.items():
        P.clear(); P.update(saved); P[g] = entry
        errs = build()[1]
        results[name] = {"injected": f"{g} -> {entry[:2]}", "caught": any(expect in e for e in errs)}
    P.clear(); P.update(saved)
    ok = all(r["caught"] for r in results.values())
    (ROOT / "docs" / "evidence" / "stage1-pinmux-selftest.json").write_text(
        json.dumps({"check": "stage1-pinmux-selftest", "status": "passed" if ok else "failed",
                    "cases": results}, indent=2) + "\n")
    print(f"{'passed' if ok else 'failed'}  selftest  {sum(r['caught'] for r in results.values())}/{len(results)} injected faults caught")
    return ok


def main():
    if not selftest():
        return 1
    rows, errors, warnings, confirms, used_ctrl = build()
    csv_path = write_csv(rows)
    write_md(rows, errors, confirms, used_ctrl)
    ev = {"check": "stage1-pinmux", "tool": "tools/neo_pinmux.py", "balls": len(rows),
          "balls_by_block": dict(Counter(r["block"] for r in rows)),
          "gpios_planned": len(P), "errors": errors, "domain_confirms": confirms,
          "status": "passed" if not errors and len(rows) == 1088 else "failed",
          "primary_source_checked": False,
          "note": "passed = internally consistent against secondary sources S1/S2/S3; S0 not yet checked",
          "outputs": [str(csv_path.relative_to(ROOT)), "docs/08-soc-pinmux.md"]}
    (ROOT / "docs" / "evidence").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "evidence" / "stage1-pinmux-check.json").write_text(json.dumps(ev, indent=2) + "\n")
    print(f"{ev['status']}  pinmux  {len(rows)} balls, {len(P)} GPIOs planned, {len(errors)} errors, "
          f"{len(confirms)} domain CONFIRMs")
    for e in errors:
        print(f"failed  pinmux  {e}")
    return 0 if ev["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
