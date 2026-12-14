# Vayu Neo — Bring-up, factory test and burn-in (Rev A0, Stage 9)

**Updated:** 14 December 2026 · **Status:** plan and software ready; nothing has run on hardware (no board yet). The firmware builds and the device tree compiles (evidence in section 9). Limits marked [CONFIRM] are set at EVT from the first boards and then frozen for DVT.

## 1. Scope

This covers how the first Vayu Neo boards are powered, booted and qualified, then how production boards are tested in under 3 minutes and burned in for 72 hours. The software is in `firmware/`: it extends the Vayu One build. The Vayu One repository is not changed.

| phase | boards | goal | exit |
|---|---|---|---|
| EVT | 5 from the first JLC build | every rail, clock, bus and port works once; fix list for rev A1 | section 4 checklist all passed or explained, `vayu-neo-selftest` 0 failures on 3 boards |
| DVT | 20 | margins, thermals, ESD, pre-compliance | section 5, 72 h burn-in on 10 boards, IEC 61000-4-2 pre-scan |
| PVT | 100 | factory process | factory test under 180 s, first-pass yield recorded |

## 2. Equipment

- Bench supply 0–20 V / 6 A with current limit, and a 65 W USB-C PD charger.
- 4-channel oscilloscope with 1 GHz or better probes for rails and resets; differential probe for 2.5GbE optional.
- USB-to-UART 3.3 V on J904 (UART2 m0, 1 500 000 8N1).
- Thermal camera, thermocouple on the SoC lid, Qynetic heatsink and fan on J1202.
- Golden parts: NVMe 2280 Gen3, Hailo-8L M.2 (AI slot), AX210 (J801), USB 3 sticks, EDID emulator, 2.5GbE switch, iperf3 server.
- USB power meter for the PD path; inline meter on the 12 V barrel for the board power figure.

## 3. First power-on (each EVT board)

Do these in order. Stop at the first failure.

1. **Visual and resistance.** Inspect BGAs by X-ray (U400, U500, U501, U600). Measure each rail to GND with the board unpowered: no rail below 10 Ω. Record the values; the first board sets the reference.
2. **Input path only.** Bench supply at 12 V, limit 0.3 A, no SoC rails enabled (hold RESET SW301). Check VIN after the LM74700 (U100), VCC4V0_SYS and VCC5V0_SYS. Current limit raised to 3 A only after these are in range.
3. **PD path.** 65 W charger on J101. HUSB238 (U101) should negotiate 15 V (OI-DEC-04); check PI_PD_OUT and that the ideal diode U102 blocks back-feed into the barrel.
4. **PMIC sequence.** Release reset. Scope VCC_3V3_S3, VCC_1V8_S3, VDD_LOG_S0, VDD_CPU_LIT_S0, VDD_DDR_S0, VDD2H_DDR_S3, VDDQ_DDR_S0 and RESETn. Compare the order with the RK806 OTP sequence once Rockchip provides it (OI-PWR-04). Record ramp times.
5. **Maskrom.** With no boot media and J600 fitted (NOR disabled), hold RECOVERY (SW1200) at power-on; J900 enumerates as a Rockchip maskrom device (`2207:350b` [CONFIRM against rkdeveloptool]). This proves the SoC, 24 MHz crystal Y400, the USB 2.0 OTG PHY and the 0.75/0.85/1.8 V analog rails.
6. **DRAM.** Load `u-boot-rockchip.bin` over maskrom with `rkdeveloptool db` / `ul`. The DDR banner on J904 must show LPDDR5, 2 channels × 2 sub-channels, the full size, and 2400 MHz. If training fails, retry with `ddr-fallback/u-boot-rockchip-lp5-2112MHz.bin` and log both banners.
7. **Boot.** Flash the microSD image; boot to `vayu-neo login:` on J904. Then flash U601 with `u-boot-rockchip-spi.bin` and boot again from NOR with the card removed (eMMC root).
8. **Self-test.** `sudo vayu-neo-selftest --iperf <server> --interactive`. Attach the `.log` and `.json` to the board record.

## 4. EVT checklist

| # | item | method | pass |
|---|---|---|---|
| 1 | Rails | DMM at the test points; scope ripple at 20 MHz BW | within ±3 % DC [CONFIRM per rail against the RK3588 datasheet table, OI-PWR-01]; ripple below the RK3588 limit |
| 2 | Big-core rails under load | `stress-ng --cpu 8` and scope VDD_CPU_BIG0/1_S0 at the SoC | no droop below the OPP voltage minus 3 % [CONFIRM] |
| 3 | DRAM | `memtester 4G 10`, `stress-ng --vm` 1 h | 0 errors at 2400 MHz |
| 4 | eMMC | HS400 ES in `/sys/kernel/debug/mmc0/ios`; 1 GB read | HS400, ≥ 250 MB/s [CONFIRM] |
| 5 | microSD | SDR104 card | SDR104, ≥ 70 MB/s [CONFIRM] |
| 6 | NVMe J701 | `lspci -vv` LnkSta; `fio` 1 GB sequential read | 8 GT/s ×2; ≥ 1600 MB/s [CONFIRM] |
| 7 | AI slot J700 | Hailo card LnkSta, `hailortcli fw-control identify` | 8 GT/s ×2, card identifies |
| 8 | 2.5GbE | iperf3 30 s each way to a 2.5G server | ≥ 2300 Mbit/s, 0 CRC errors |
| 9 | Wi-Fi J801 | AX210 LnkSta, scan, iperf3 over 5 GHz | 5 GT/s ×1, association |
| 10 | USB-C J900 | USB 3 stick, DP alt-mode monitor, OTG to a PC (gadget), flip the plug | 5 Gb/s both orientations, DP picture, gadget enumerates |
| 11 | USB-A 3.0 J901 | USB 3 stick in each port | 5000M in both, ≥ 350 MB/s |
| 12 | USB-A 2.0 J902 | sticks through the USB2514B | 480M in both |
| 13 | HDMI J1000 | 4K60 and an HDMI 2.1 FRL sink | picture at 3840×2160 60 Hz; FRL link trains [CONFIRM driver support at bring-up] |
| 14 | Cameras J1001/J1002 | Pi camera modules with an overlay | stream at full lanes, no CSI errors |
| 15 | DSI J1003 | Pi 7-inch panel with an overlay | picture and touch |
| 16 | Audio J1100 | playback, headset mic, plug detect | clean 1 kHz at −3 dBFS, detect toggles |
| 17 | 40-pin J1200 | loop-back board, `gpioset` on every GPIO | all pins toggle; 5 V draw 300 mA allowance (OI-PWR-11) |
| 18 | RTC | set, power off 24 h on the cell, read | drift ≤ 2 s/day [CONFIRM crystal ppm] |
| 19 | Fan and thermals | `stress-ng` 30 min with heatsink and fan | SoC < 85 °C, fan starts at 55 °C |
| 20 | Buttons | POWER SW300 short and long press, RESET SW301, RECOVERY SW1200 | expected actions |
| 21 | Power figures | barrel meter: idle, `stress-ng`, NPU YOLOX-S, all ports loaded | below 30 W typical; record each |
| 22 | M.2 eFuse | short 3V3_AI and 3V3_NVME to GND through 0.1 Ω | AP22816 limits, board keeps running (OI-PWR-05) |

## 5. DVT additions

- **Signal integrity:** eye diagrams for PCIe Gen3 (compliance board), USB 3 (USB-IF fixtures), HDMI 2.1 at an authorised test lab. These feed the Stage 6 routing record.
- **ESD:** IEC 61000-4-2 ±8 kV contact and ±15 kV air on every external port (J100, J101, J800, J900–J902, J1000, J1100, J601). The 40-pin header is not protected (OI-ESD-02); test it at ±2 kV only, or declare it an internal port.
- **Thermal:** 72 h burn-in (section 7) at 25 °C and a 4 h run at 40 °C ambient, in the production case with the floor pads fitted (OI-DEC-11). Log the AI card's own temperature (HailoRT reports it) and the case-floor temperature under the card, in addition to the SoC.
- **Pre-compliance:** radiated emissions scan with all ports loaded before the BIS, FCC and CE labs.
- **Power:** brown-out at 9 V input; plug and unplug PD while running; barrel and PD inserted together.

## 6. Factory test, under 3 minutes

`vayu-neo-factory --server <fixture-pc>` runs from a fixture microSD. Each step has its own time budget and the script fails the board if the whole run exceeds 180 s. The result is a JSON record per serial, uploaded to the fixture PC.

| step | budget (s) | checks | fixture item |
|---|---|---|---|
| identity | 5 | SoC serial, eMMC CID, LAN MAC | — |
| power | 5 | all regulators registered at their voltages | — |
| dram | 45 | full size; `memtester 256M` one pass | — |
| storage | 10 | eMMC read ≥ 150 MB/s, NOR readable, booted from J601 | fixture microSD |
| pcie | 10 | AI and NVMe at 8 GT/s ×2, LAN and Wi-Fi at 5 GT/s ×1; golden NVMe read ≥ 1400 MB/s | golden NVMe, golden AI card, AX210 |
| eth | 15 | iperf3 4 s each way ≥ 2200 Mbit/s; Wi-Fi interface up | 2.5GbE cable to the fixture PC |
| usb | 15 | 3 SuperSpeed sticks (J901 ×2, J900), 2 high-speed (J902 ×2) | 5 sticks |
| av | 8 | HDMI EDID read; headphone-to-mic loop-back RMS ≥ 300 [CONFIRM at EVT] | EDID emulator, TRRS loop-back plug |
| header | 8 | UART6 and SPI0 loop-back; fixture EEPROM ACK on I2C2, I2C8 and on the three FPC I2C buses | 40-pin loop-back board, FPC adapters with a 0x50 EEPROM |
| misc | 6 | RTC write and read; fan above 1000 rpm at full PWM | fan, CR2032 lead |
| operator | 12 | press RECOVERY | operator |
| **total** | **139** | 41 s margin to the 180 s limit | |

Boot time is outside the 180 s: the fixture PC starts the clock when the board's SSH comes up. Including a 25 s boot [CONFIRM at EVT], the station time is about 165 s. Flashing eMMC and NOR adds about 60 s [CONFIRM] at a separate station.

Fixture limits marked [CONFIRM] are set from the EVT boards as mean − 4σ and frozen for PVT.

## 7. 72 h burn-in

`vayu-neo-burnin --hours 72 --server <pc>` runs on every DVT board, and on a sample of production boards (AQL plan set at PVT).

Load: `stress-ng` on 8 CPUs (matrixprod) and 2 verifying memory workers on 70 % of free RAM; `fio` random read/write with CRC verify on the NVMe and the eMMC (2 GiB files); iperf3 bidirectional at 1 Gbit/s if a server is given. The NPU benchmark loop from `12-benchmark-plan.md` is run alongside on 2 boards per lot.

Sampled every 60 s to CSV: highest thermal zone, CPU clocks (cluster 0 and 4), fan rpm, Ethernet speed, throttle count.

The run fails on any of:
- SoC at or above 95 °C;
- a thermal throttle event;
- a stress-ng or fio verify error;
- a PCIe AER, mmc CRC or timeout, NVMe reset, kernel oops, SError or EDAC line;
- an Ethernet link drop;
- a reboot (boot ID changes).

Output is `vayu-neo-burnin-<serial>-<date>.csv` and `.json` with the verdict.

## 8. Device-tree notes

- Base: mainline `rk3588.dtsi` (Linux v7.2.11). The PMIC block is the ROCK 5B one with Vayu Neo supplies, because sheet 03 copies that circuit. Its regulator voltage limits are the ROCK 5B values until the RK3588 datasheet is available (OI-SRC-01).
- PCIe 3.0 2×2: `data-lanes = <1 1 2 2>` and `rx-common-refclk-mode = <0 0 0 0>`, as the ROCK 5 ITX, which also splits the PHY and feeds it from an external clock generator. Our generator is U701, the 9FGV0841.
- RK8602 / RK8603 addresses (0x42, 0x43 on I2C0; 0x42 on I2C1) come from the ROCK 5B tree. They are confirmed only when Rockchip gives the orderable part (OI-PWR-06).
- ES8388 at 0x10 assumes CE low (OI-AUD-01).
- The recovery key uses SARADC channel 1 as on the RK3588 EVB1. The pin map names ball AM16 `SARADC_VIN1_KEY/RECOVERY`; check that channel 1 reads the key at EVT.
- `dtbs_check` (dt-schema 2026.12) found one real fault, which is fixed: the ES8388 node now carries the `everest,es8328` fallback compatible that its binding requires. What remains is the unregistered `qynetic,vayu-neo` compatible, as on Vayu One, and two eDP `clock-names` messages from the mainline SoC file, which the ROCK 5B gets too.

## 9. Evidence

| check | file | result |
|---|---|---|
| DT compiles against Linux v7.2.11 and U-Boot v2026.10 `dts/upstream` | `docs/evidence/stage9-dts-compile.json` | 0 errors; 1 warning, also present on the ROCK 5B |
| kernel config symbols exist | `docs/evidence/stage9-kconfig-check.json` | 70 of 70 |
| U-Boot with the LPDDR5 blobs | `docs/evidence/stage9-uboot-build.json` | builds; SPL carries the Vayu Neo DT |
| kernel, modules and `dtbs_check` | `docs/evidence/stage9-kernel-build.json` | builds; 0 fragment symbols lost; `dtbs_check` messages are only the unregistered board compatible and two eDP messages the ROCK 5B also gets |
| factory script flow off-target | run on the build host: every hardware check fails as expected, timing and JSON work | not a pass of the board |

Not done: root file system, image and QEMU smoke test (deb.debian.org is not reachable from this build host; run in CI); anything on hardware.
