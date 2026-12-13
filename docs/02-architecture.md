# Vayu Neo — Architecture (Rev A0)

Stage 1 of the hardware plan, 13 December 2026. Status: **draft; conflict fixes C-01 to C-06 approved 13 December 2026; Rockchip documents pending.** Updated at Stage 3 (13 December 2026): codec, hub crystal, RTC, NOR-disable circuit, refclk generator and HDMI FRL termination enable now match the schematic.

This document allocates controllers, PHYs and lanes. Ball-level detail is in [`08-soc-pinmux.md`](08-soc-pinmux.md) and the full sheet [`hardware/pinmux/vayu-neo-rk3588-pinmux.csv`](../hardware/pinmux/vayu-neo-rk3588-pinmux.csv). Power is in [`03-power.md`](03-power.md). Blockers and owners are in [`06-open-items.md`](06-open-items.md).

## Source status

No Rockchip primary document was available for this stage: no RK3588 datasheet, hardware design guide (HDG), EVB schematic or DRAM support list. Everything here rests on secondary sources, which are listed in `08-soc-pinmux.md` (codes S0–S5). Every ball, IO domain, PHY-to-controller mapping and clock direction below is **CONFIRM** until it is checked against Rockchip's documents. Section 8 lists the conflicts found.

## 1. Block diagram

```mermaid
flowchart LR
  subgraph PWR[Power]
    DC[12 V barrel 5.5 x 2.1 mm] --> OR[Ideal-diode OR]
    PD[USB-C PWR, HUSB238 sink 9-20 V] --> OR
    OR --> VIN[VIN_SYS 9-20 V]
    VIN --> B4[VCC4V0_SYS buck] --> PMIC[RK806-1 + 3x RK860 + 2x SY8089]
    VIN --> B5[5V0_SYS buck]
    VIN --> BAI[3V3_AI buck] --> EF1[eFuse 3 A AI]
    VIN --> BNV[3V3_NVME buck] --> EF2[eFuse 3 A NVMe]
    VIN --> B3[3V3_SYS buck]
  end

  SOC[RK3588<br/>4x A76 + 4x A55<br/>NPU 6 TOPS]
  DDR[(LPDDR5 64-bit<br/>2 packages, 8/16 GB)]
  SOC === DDR
  SOC -- HS400 --> EMMC[eMMC 5.1]
  SOC -- FSPI M2 --> NOR[SPI NOR 16 MB]
  SOC -- SDMMC --> SD[microSD UHS-I]

  SOC == PCIe 3.0 x2, PHY port 0 ==> AI[M.2 Key-M AI 2242/2280]
  SOC == PCIe 3.0 x2, PHY port 1 ==> NV[M.2 Key-M NVMe 2280]
  SOC -- combo PHY0 PCIe 2.1 x1 --> LAN[RTL8125BG] --> RJ[RJ45 2.5GbE]
  SOC -- combo PHY1 PCIe 2.1 x1 --> KE[M.2 Key-E AX210]
  SOC -- combo PHY2 USB 3 --> UA2[USB-A 3.0 #2]
  SOC -- USBDP PHY1 USB 3 --> UA1[USB-A 3.0 #1]
  SOC -- USBDP PHY0 USB 3 + DP --> UC[USB-C data, OTG]
  SOC -- USB 2.0 HOST0 --> HUB[USB 2.0 hub] --> U2[2x USB-A 2.0]
  HUB --> KE
  SOC -- HDMI TX0 --> HD[HDMI 2.1]
  SOC -- CSI0 4-lane --> C0[CAM0 22-pin]
  SOC -- CSI1 4-lane --> C1[CAM1 22-pin]
  SOC -- DC-PHY0 TX 4-lane --> DSI[DSI 22-pin]
  SOC -- I2S0 --> COD[ES8388] --> JACK[3.5 mm]
  SOC --- HDR[40-pin header]
```

## 2. PCIe and high-speed lane map

| Lane group | SoC PHY / controller | Width, gen | Destination | Sideband (GPIO, mux) | Notes |
|---|---|---|---|---|---|
| PCIE30 PHY port 0, lanes 0–1 | pcie3x4 controller in 2×2 mode | ×2, Gen3 | M.2 Key-M AI (J_AI) | AI_CLKREQ_N GPIO4_B4, AI_WAKE_N GPIO4_B5, AI_PERST_N GPIO4_B6 (pcie30x4 m1) | Locked A0. Host TX AC caps on board. M.2 lanes 2–3 NC |
| PCIE30 PHY port 1, lanes 2–3 | pcie3x2 controller | ×2, Gen3 | M.2 Key-M NVMe 2280 (J_NVME) | NVME_CLKREQ_N GPIO3_D2, NVME_WAKE_N GPIO3_D3, NVME_PERST_N GPIO3_D4 (pcie30x2 m2) | Locked A0. ≈ 1.97 GB/s raw per direction |
| Combo PHY0 | pcie2x1l2 | ×1, Gen2 | RTL8125BG | LAN_CLKREQ_N GPIO3_C7, LAN_WAKE_N GPIO3_D0, LAN_PERST_N GPIO3_D1 (pcie20x1_2 m0) | PHY-to-controller pairing CONFIRM |
| Combo PHY1 | pcie2x1l0 | ×1, Gen2 | M.2 Key-E (AX210) | WIFI_PERST_N GPIO3_B5, WIFI_WAKE_N GPIO3_B6 (GPIO); CLKREQ# pulled up, refclk free-running | PHY-to-controller pairing CONFIRM |
| Combo PHY2 | USB 3 host (xHCI host 2) | USB 3.1 Gen1 | USB-A 3.0 #2 | — | Locked A0. SATA/PCIe on this PHY unavailable |
| USBDP PHY0 | USB 3 OTG + DP0 | USB 3.1 Gen1 + DP 1.4 | USB-C data port | FUSB302B on I2C1, CC_INT_L GPIO3_C1, SBU DC sense GPIO0_C4/C5 | 4-lane DP excludes USB 3 on this port; 2-lane DP + USB 3 concurrent |
| USBDP PHY1 | USB 3 host | USB 3.1 Gen1 | USB-A 3.0 #1 | — | SSTX1/SSRX1 used, lane 2 and SBU NC (as ROCK 5B+) |
| HDMI/eDP TX0 | HDMI 2.1 TX | 4 lanes, TMDS or FRL | HDMI type A | DDC/CEC/HPD hdmim0 (GPIO4_B7, C0, C1, GPIO1_A5) | Locked A0: native, no LT8918. GPIO3_C6 = HDMI0_TX_ON_H switches the FRL 499 Ω termination (ROCK 5B+ p17) |
| MIPI CSI0 D-PHY RX | CSI host 0 | 4-lane (CLK0 + D0–D3) | CAM0 22-pin | I2C5 m2, CAM0_PWR_EN | CLK1 NC |
| MIPI CSI1 D-PHY RX | CSI host 1 | 4-lane | CAM1 22-pin | I2C4 m3, CAM1_PWR_EN | CLK1 NC |
| MIPI DC-PHY0 TX | DSI-2 host 0 (D-PHY mode) | 4-lane | DSI 22-pin | I2C7 m3, DSI_IO0/1 | DC-PHY0 RX and DC-PHY1 unused |

### PCIe 3.0 bandwidth check

Gen3 ×2 is 2 × 8 GT/s × 128/130 ≈ 15.75 Gb/s ≈ 1.97 GB/s per direction before protocol overhead.

| Slot | Card | Card's native width | On Neo | Effect |
|---|---|---|---|---|
| AI | Hailo-8L | ×2 per Hailo M.2 product brief, CONFIRM with Hailo | ×2 | no loss |
| AI | Hailo-8, Axelera Metis M.2 | ×4 (CONFIRM with vendor) | ×2 | half host bandwidth; check per model |
| NVMe | Gen3 ×4 SSD | ×4 | ×2 | sequential capped near 1.6–1.8 GB/s real |

## 3. USB map

| Port | SS source | USB 2.0 source | VBUS | Notes |
|---|---|---|---|---|
| USB-C data (OTG, DP alt mode, MaskROM flashing) | USBDP PHY0 | TYPEC0 OTG (u2phy0) | 5 V source, TYPEC0_5V_PWREN, 0.9 A | FUSB302B on I2C1 |
| USB-A 3.0 #1 | USBDP PHY1 lane 1 | TYPEC1 OTG used as host (u2phy1) | USB_HOST_PWREN | |
| USB-A 3.0 #2 | combo PHY2 | USB 2.0 HOST1 (u2phy3) | USB_HOST_PWREN | xHCI host 2 carries only SS; USB 2.0 devices on this port enumerate on EHCI host 1. CONFIRM in the TRM |
| USB-A 2.0 #1, #2 | — | hub downstream ports 1, 2 | USB_HOST_PWREN | |
| M.2 Key-E Bluetooth | — | hub downstream port 3 | — | AX210 BT is USB only |
| spare | — | hub downstream port 4 | — | test pads |
| Hub upstream | — | USB 2.0 HOST0 (u2phy2) | — | HUB_RST_N GPIO3_B2 |
| USB-C power input | — | not connected | sink only, HUSB238 | separate connector, see conflict C-02 |

## 4. Interface allocation

| Function | Controller / pins | Domain | Device |
|---|---|---|---|
| PMIC control | SPI2 m2 | PMUIO1 1.8 V | RK806-1 |
| CPU big-core bucks | I2C0 m2 | PMUIO2 3.3 V | 2× RK860 (big0, big1) |
| NPU buck, RTC, Type-C | I2C1 m2 | PMUIO2 3.3 V | RK860 (NPU), HYM8563, FUSB302B. Addresses CONFIRM |
| 40-pin ID EEPROM | I2C2 m0 | PMUIO2 3.3 V | pins 27/28 |
| Audio codec control | I2C3 m0 | VCCIO1 1.8 V | ES8388 (Stage 2 change, `10` §3) |
| Audio data | I2S0 (MCLK, SCLK, LRCK, SDO0, SDI0) | VCCIO1 1.8 V | ES8388 (Stage 2 change, `10` §3) |
| CAM1 | I2C4 m3 | VCCIO4 3.3 V | 22-pin FPC |
| CAM0 | I2C5 m2 | VCCIO6 3.3 V | 22-pin FPC |
| DSI touch / panel | I2C7 m3 | VCCIO6 3.3 V | 22-pin FPC |
| 40-pin I2C | I2C8 m2 | VCCIO4 3.3 V | pins 3/5 |
| 40-pin UART | UART6 m1 | VCCIO4 3.3 V | pins 8/10 |
| 40-pin SPI | SPI0 m2, CS0 + CS1 | VCCIO4 3.3 V | pins 19/21/23/24/26 |
| 40-pin PWM | PWM3 m3, PWM13 m2 | VCCIO4 3.3 V | pins 32/33 |
| 40-pin I2S | I2S1 m0 | VCCIO6 3.3 V | pins 12/35/38/40 |
| Debug console | UART2 m0 | PMUIO2 3.3 V | 3-pin header, 1.5 Mbaud |
| SPI NOR boot | FSPI m2 | VCCIO5 3.3 V | 16 MB, 3.3 V part |
| eMMC | eMMC | EMMCIO 1.8 V | eMMC 5.1 HS400 |
| microSD | SDMMC | VCCIO2 3.3/1.8 V | UHS-I SDR104 |
| Fan | PWM8 m0 + tach GPIO | VCCIO5 / VCCIO1 | 4-pin header |
| HDMI DDC/CEC/HPD | hdmim0 | VCCIO6 / VCCIO4 | via 5 V level shifting |

Second GbE (RTL8211F on GMAC0) is not fitted at A0. Its RGMII pins (GPIO2_A6–C5, GPIO4_C2–C6) are left free and reserved. See conflict C-05.

## 5. Clock tree

| Clock | Source | Frequency | Consumers | Status |
|---|---|---|---|---|
| SoC main | 24 MHz crystal on XIN_24M/XOUT_24M | 24 MHz | All SoC PLLs, USB 2.0 PHYs, combo PHYs, USBDP PHYs, HDMI PHY, MIPI PHYs | Crystal load, ESR and tolerance from HDG: CONFIRM |
| Sleep clock | PCF8563T CLKOUT (HYM8563 is the pin-compatible second source) (32.768 kHz crystal on the RTC) → GPIO0_B2 `clk32k_in` | 32.768 kHz | SoC PMU, RTC timekeeping | Whether the EVB feeds 32 kHz from the RTC or elsewhere: CONFIRM |
| PCIe 3.0 refclk | **Schematic A0:** Renesas 9FGV0841 generator (25 MHz crystal, 1.8 V): DIF0/1 → PHY port 0/1 refclk in, DIF2 → AI slot, DIF3 → NVMe slot. Drop it if Rockchip confirms SoC-sourced clocks | 100 MHz | PCIE30 PHY, M.2 AI, M.2 NVMe | Direction of PCIE30_PORTx_REF_CLK balls and the EVB clock part: CONFIRM (OI-CLK-01) |
| PCIe 2.1 refclk | Combo PHY REFCLK outputs PCIE20_0/1_REFCLK | 100 MHz | RTL8125BG, M.2 Key-E | Output direction and spread-spectrum setting: CONFIRM |
| Ethernet | 25 MHz crystal on RTL8125BG | 25 MHz | RTL8125BG | per Realtek reference |
| USB 2.0 hub | 24 MHz crystal on USB2514B XTALIN/XTALOUT (Stage 1 said 12 MHz; corrected at Stage 3) | 24 MHz | USB2514B | Load caps 18 pF and 1 MΩ: CONFIRM (OI-USB-01) |
| Audio | I2S0_MCLK from SoC | 12.288 / 11.2896 MHz | ES8388 | |
| AX210 SUSCLK | optional: RTC 32.768 kHz to M.2 Key-E SUSCLK | 32.768 kHz | AX210 | optional; CONFIRM with Intel |
| Camera, panel | on the module | — | — | RPi modules carry their own oscillator |

## 6. Reset and power-good tree

| Signal | Driver | Receivers | Notes |
|---|---|---|---|
| RK806 RESETB → SOC_NPOR | RK806 (open drain, pull-up to 1.8 V S3) | SoC NPOR | 0 Ω link as ROCK 5B+ |
| Reset button | to GND on RK806 RESETB net | SoC NPOR | CONFIRM vs EVB (button on RESETB or on PWRON long-press) |
| Power button | to GND on RK806 PWRON | RK806 | short press on, long press off (RK806 OTP: CONFIRM) |
| TSADC_SHUT | SoC GPIO0_A1 | RK806 (pin per EVB) | hardware over-temperature shutdown: CONFIRM target pin |
| DDR_RESET_N | SoC DDR_CH0_RESET_A | both LPDDR5 packages | as ROCK 5B+; CONFIRM vs HDG |
| EMMC_RST_N | SoC | eMMC | |
| AI_PERST_N, NVME_PERST_N, LAN_PERST_N, WIFI_PERST_N | SoC GPIO | each PCIe device | released ≥ 100 ms after 3.3 V and refclk are stable (PCIe CEM) |
| HUB_RST_N | SoC GPIO | USB hub | |
| VCC_3V3_S0 | SGM2576 load switch, enabled by VCC_1V8_S0 | SoC 3.3 V IO, 3V3_SYS enable | prevents back-powering of SoC IO |

## 7. Boot and strap table

The RK3588 has no boot-mode strap pins in the references we hold; the boot ROM probes boot media in a fixed order. This must be confirmed against the datasheet / TRM boot chapter (OI-BOOT-01).

| Item | Implementation on Neo | Default | Source / status |
|---|---|---|---|
| Boot order | SPI NOR (FSPI M2) → eMMC → microSD → USB MaskROM | as spec | Spec order; boot ROM probe order and FSPI M2 support: CONFIRM. ROCK 5B+ boots from FSPI M2 (secondary evidence) |
| Recovery / MaskROM button | pulls SARADC_VIN1_KEY/RECOVERY to GND; 10 kΩ pull-up to SARADC_AVDD_1V8 | released | Ball name says KEY/RECOVERY. Whether the boot ROM itself enters MaskROM on this pin or U-Boot does: CONFIRM |
| SPI NOR boot disable | Jumper J600 turns on Q600, which pulls FSPI_CLK to GND through 22 Ω (ROCK 5B+ circuit). The Stage 1 plan, a 1 kΩ pull on CS0, cannot override the SoC driver and is dropped | open | Lets you skip a corrupt NOR without the button |
| microSD detect | SDMMC_DET on GPIO0_A4, pull-up, card switch to GND | — | Also gates the SDMMC/JTAG pin sharing in the GRF: CONFIRM |
| USB OTG for MaskROM | USB-C data port, TYPEC0 OTG | device mode in MaskROM | |
| IO-domain voltages | PMUIO1 1.8, PMUIO2 3.3, VCCIO1 1.8, VCCIO2 SD, VCCIO3 1.8, VCCIO4/5/6 3.3, EMMCIO 1.8 V | fixed by rails | Kernel `io-domains` node must match; a mismatch can damage pads |
| RK806 power-on behaviour | auto power-on when VCC4V0_SYS rises, or on PWRON | per OTP | RK806-1 OTP variant and sequence: CONFIRM |
| HUSB238 PD request | VSET / ISET resistors: request **15 V**, 3 A | 15 V | PD 3.0 does not require a 12 V PDO, so a 12 V request often falls back to 5 V. See C-04. Resistor values from the HUSB238 datasheet: CONFIRM |
| Board revision ID | resistor divider on SARADC_IN4 | rev A0 code | U-Boot selects the device tree |
| RTL8125BG straps | per Realtek reference | — | Stage 3 |

## 8. Conflicts and decisions found in Stage 1

| ID | Conflict | Why it is a problem | Fix | Status |
|---|---|---|---|---|
| C-01 | **USB 2.0 PHY count.** RK3588 has 4 USB 2.0 PHYs (OTG0, OTG1, HOST0, HOST1). Neo needs 6 USB 2.0 endpoints: USB-C, 2× USB-A 3.0, 2× USB-A 2.0, AX210 Bluetooth | Not enough PHYs; every USB 3 port also needs USB 2.0 | 4-port USB 2.0 hub on HOST0 for the 2 USB-A 2.0 ports and Bluetooth (one spare port). Part chosen in Stage 2 (GL850G class) | **approved 13 December 2026** |
| C-02 | **One USB-C cannot be both the HUSB238 power sink and the data port.** HUSB238 is a fixed-function sink: no alternate mode, no data-role control | DP alt mode and OTG host need a PD controller the SoC can drive (FUSB302B + Linux TCPM) | Two USB-C connectors, as on the ROCK 5B: J_PWR (HUSB238, power only) and J_USBC (USB 3 + DP + OTG, FUSB302B). Costs one more edge connector | **approved 13 December 2026** |
| C-03 | **30 W budget vs port ratings.** Spec budget gives USB 5 W total. Rated loads (2 × 0.9 A USB 3, 2 × 0.5 A USB 2, 0.9 A USB-C out) are 18.5 W. With conversion losses the spec's own case needs about 42 W at the input; worst case is about 73 W | A 12 V / 3 A adapter (36 W) is short even in the expected case | Input path and 5 V buck rated 6 A at 12 V; recommended adapter 12 V / 5 A or 65 W PD; per-port current limits on smaller adapters. 40-pin 5 V allowance 300 mA (OI-PWR-11) | **approved 13 December 2026** |
| C-04 | **HUSB238 at 12 V.** USB PD 3.0 fixed PDOs are 5/9/15/20 V; 12 V is optional | Many 45 W adapters have no 12 V PDO, so a 12 V request lands at 5 V and the board can't run | Request 15 V (45 W adapters offer 15 V / 3 A) | **approved 13 December 2026** |
| C-05 | **Second GbE option.** A second RJ45 does not fit the Pico-ITX edge alongside RJ45, HDMI, 4× USB-A, 2× USB-C, barrel and 3.5 mm, and GMAC0 pins are in banks whose IO domain we can't place yet | No edge space; unconfirmed domain | Not fitted at A0; pins reserved | **approved 13 December 2026** |
| C-06 | **3V3_M2 buck at its limit.** Two slots × 3 A eFuse = 6 A, equal to the 6 A converter rating | No margin if both cards hit their limit together | One 3.3 V buck per slot, as on Vayu Ultra | **approved 13 December 2026** |
| C-07 | **Discrete buck part names.** Spec says RK8602 / RK8603; the ROCK 5B+ schematic copied on Vayu Ultra says RK860-2 / RK860-3 | May be one part with two spellings, or two parts | Confirm the orderable MPN and datasheet with Rockchip | Rockchip |
| C-08 | **PCIe 3.0 refclk source unknown** | Determines whether Neo needs a clock generator | Ask for the EVB clock section | Rockchip |
| C-09 | **Codec ADC pin domain.** I2S0_SDI0 is on GPIO1_D4, whose IO domain no reference we hold places | If it is not VCCIO1 1.8 V, the codec link breaks | Keep SDI0; fallback is i2s0_sdi2 on GPIO1_D2 (VCCIO1 known) | Rockchip datasheet |
| C-10 | **Vayu Ultra inherited data.** (a) Ultra's plan gives `tsadc_shut` mux 1 on GPIO0_A1; the kernel table has `tsadc_shut` = mux 2 and `tsadc_shut_org` = mux 1. (b) Ultra's PMIC sheet creates VDD_CPU_BIG1_MEM_S0 behind a ferrite, but its SoC sheet ties the BIG1_MEM balls to VDD_CPU_BIG1_S0 | Copying either blindly into Neo would carry the error | Neo uses `tsadc_shut` mux 2 pending S0; the CPU MEM rail split is resolved against the EVB in Stage 3. Ultra repo not modified | Rockchip; you, for Ultra |
| C-11 | **RK806 pin 16** is labelled PWRCTRL3 on the ROCK 5B+ but is the SPI MISO in SPI mode; Ultra wired it as MISO | The Linux RK806 SPI driver reads registers | Wire as PMIC_SPI_MISO; drop PWRCTRL3 | Rockchip |
| C-12 | **Edge space.** Pico-ITX edge must carry RJ45, HDMI, 2× stacked USB-A (3.0 pair, 2.0 pair), 2× USB-C, 12 V barrel, 3.5 mm jack | ROCK 5B shows it fits with stacked USB-A | Plan stacked dual USB-A connectors; check in Stage 5 | Stage 5 |

## 9. Raspberry Pi compatibility notes

- The 40-pin header follows the Raspberry Pi physical layout (pin table in `08-soc-pinmux.md`). Linux names differ (for example `/dev/ttyS6`, `i2c-8`, `spidev0`); a QyneticOS overlay maps them.
- The camera and DSI connectors use the 22-pin, 0.5 mm Raspberry Pi 5 layout (OI-DEC-07, approved 13 December 2026). The pinout comes from the Raspberry Pi documentation repository (`tools/data/sources/rpi-camera-pinouts.adoc`, primary source); OI-MECH-02 is closed. Contact side vs the Pi 5 cable is OI-MECH-03.
