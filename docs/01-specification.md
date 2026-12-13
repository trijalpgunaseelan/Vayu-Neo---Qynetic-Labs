# Vayu Neo — Specification (Rev A0)

Source: "Vayu Neo — Board Specification", Rev A0 draft, 13 December 2026, plus the locked A0 decisions of 13 December 2026. Items marked **changed** follow the Stage 1 conflict fixes C-01 to C-06 in [`02-architecture.md`](02-architecture.md) §8, approved 13 December 2026.

Specifications and pricing are indicative and evolve through development and certification.

## Key figures

| Item | Value |
|---|---|
| SoC | Rockchip RK3588, 4 × Cortex-A76 up to 2.4 GHz + 4 × Cortex-A55 up to 1.8 GHz |
| NPU | 6 TOPS (Rockchip rating), plus one M.2 AI slot |
| Memory | 8 GB or 16 GB LPDDR5, 64-bit, 2 packages |
| Board | 100 × 72 mm (Pico-ITX), 8-layer HDI |
| Price | Rs. 8,999 (8 GB), Rs. 13,999 (16 GB), indicative |

## Processor and memory

| Item | Value |
|---|---|
| GPU | Arm Mali-G610 MP4 |
| LPDDR5 | 64-bit (4 × 16-bit channels), 2 packages, part from the Rockchip DRAM support list (open) |
| eMMC | 32 GB (Neo 8) / 64 GB (Neo 16), eMMC 5.1 HS400 |
| SPI NOR | 16 MB, 3.3 V, FSPI M2, boot device |
| microSD | UHS-I SDR104, power-switched for UHS reset |
| Boot order | SPI NOR → eMMC → microSD → USB MaskROM (boot ROM order CONFIRM) |

## Expansion and connectivity

| Item | Value |
|---|---|
| AI slot | M.2 Key-M 2242/2280, PCIe 3.0 ×2, 3.3 V / 3 A eFuse |
| NVMe slot | M.2 Key-M 2280, PCIe 3.0 ×2, 3.3 V / 3 A eFuse |
| Ethernet | 2.5GbE, RTL8125BG on PCIe 2.1 ×1 |
| Second Ethernet | **changed:** not fitted at A0 (C-05) |
| Wi-Fi / BT | M.2 Key-E 2230 for Intel AX210: PCIe 2.1 ×1 + USB 2.0 |
| USB-C | **changed:** two connectors (C-02). Data: USB 3 + DP 1.4 alt mode + OTG + MaskROM. Power: PD sink only |
| USB-A | 2 × USB 3.0 (USB 3.1 Gen1), 2 × USB 2.0 |
| USB 2.0 hub | **changed:** required, 4-port, on HOST0 (C-01) |

## Video, camera, display, audio

| Item | Value |
|---|---|
| HDMI | HDMI 2.1 out from the RK3588's own TX0, up to 8K60 |
| Second display | USB-C DP alt mode; MIPI DSI 4-lane, 22-pin 0.5 mm (Raspberry Pi 5 layout) |
| Cameras | 2 × MIPI CSI-2 4-lane, 22-pin 0.5 mm (Raspberry Pi 5 layout), 3.3 V I2C |
| Audio | ES8316-class codec on I2S0, 3.5 mm headphone + mic jack; HDMI audio |

## I/O and misc

| Item | Value |
|---|---|
| GPIO | 40-pin header, Raspberry Pi layout, 3.3 V: UART, 2 × I2C (incl. ID), SPI with 2 CS, 2 × PWM, I2S |
| Debug | 3-pin UART2, 1.5 Mbaud |
| Buttons | power, MaskROM / recovery, reset |
| RTC | HYM8563 class + 2-pin battery connector |
| Fan | 4-pin PWM, tied to the CPU thermal zone |
| LEDs | power, status, NVMe activity |

## Power

| Item | Value |
|---|---|
| Input | 12 V barrel (5.5 × 2.1 mm) or USB-C PD sink (HUSB238). **changed:** PD request 15 V (C-04) |
| Budget | **changed:** expected 42 W, worst case 73 W at the input (C-03). Input rated 6 A at 12 V. Recommended adapter 12 V / 5 A or 65 W PD |
| Rails | VIN → 4 V (RK806 + discrete bucks), 5 V, one 3.3 V buck per M.2 slot (**changed**, C-06), 3.3 V system |
| Protection | reverse polarity and TVS on both inputs; ESD on every external port (IEC 61000-4-2) |

## Mechanical and environment

| Item | Value |
|---|---|
| Board | 100 × 72 mm, 4 × M2.5 holes (Pico-ITX pattern, positions CONFIRM) |
| PCB | 8-layer HDI, FR-4, ENIG, blind/buried vias; 50 Ω SE, 90 Ω USB, 100 Ω PCIe/HDMI/MIPI differential |
| Cooling | copper spreader + heatsink, optional 30 mm fan |
| Temperature | 0 to +60°C ambient |

## Standards

IPC-2221/2222, IPC-7351, IPC-6012 Class 2, IPC-A-610 Class 2; JEDEC LPDDR5 and Rockchip LPDDR5 rules; PCI-SIG M.2 and PCIe CEM; USB-IF Type-C/PD; HDMI 2.1 layout guidance; IEC 61000-4-2 ESD. Designed for BIS IS 13252, FCC Part 15B and CE (RED).

## Known limitations

- PCIe 3.0 is split 2 × 2: an ×4 AI card or SSD runs at ×2.
- 4-lane DP on the USB-C port excludes USB 3 on that port.
- Every ball assignment is CONFIRM until the Rockchip datasheet is checked.
