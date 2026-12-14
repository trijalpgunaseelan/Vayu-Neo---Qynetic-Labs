# Vayu Neo — Schematic (Rev A0, Stage 3)

**Updated:** 13 December 2026 · **Status:** captured; all four checks pass; 92 values marked CONFIRM wait on vendor datasheets and Rockchip documents.

## 1. How the schematic is made

The schematic is generated, not drawn. `tools/gen_neo.py` builds the KiCad project from Python sheet scripts. Each part, pin and net in those scripts carries its source.

| File | Content |
|---|---|
| `tools/neo_sheets_power.py` | sheets 01 to 03 |
| `tools/neo_sheets_core.py` | sheets 04 to 06; SoC nets come from the pinmux CSV |
| `tools/neo_sheets_io.py` | sheets 07 to 12 |
| `tools/neo_parts.py` | custom symbols with their pin-table source |
| `tools/neo_sheet.py`, `tools/schgen.py` | placement and KiCad writer (schgen from Vayu Ultra) |

Every symbol pin gets a short wire and a net label, or a no-connect flag. Nets with a sheet prefix (`PI_`, `PS_`, `PM_` and so on) are local to their sheet; all others are global. The root sheet holds the 12 sub-sheets and no wiring.

Regenerate and check everything:

```bash
python3 tools/gen_neo.py
```

```bash
kicad-cli sch export netlist --format kicadsexpr -o /tmp/neo.net hardware/kicad/vayu-neo.kicad_sch
```

```bash
python3 tools/check_netlist.py /tmp/neo.net --flags docs/evidence/stage3-generator-check.json --json docs/evidence/stage3-netlist-check.json
```

```bash
python3 tools/check_decoupling.py /tmp/neo.net --json docs/evidence/stage3-decoupling-check.json
```

```bash
tools/run_erc.sh
```

```bash
python3 tools/erc_selftest.py
```

`run_erc.sh` needs KiCad 9. The build machine runs it in an Ubuntu 25.10 chroot (`/opt/questing`, KiCad 9.0.3), because the host has KiCad 7.0.11, which has no `sch erc`.

## 2. Sheets

| # | Sheet | Paper | Content |
|---|---|---|---|
| 01 | power-input | A2 | 12 V barrel (PJ-063AH) and USB-C PD sink (HUSB238, 15 V), each through an LM74700 + CSD18540Q5B ideal diode onto VIN_SYS |
| 02 | pol-rails | A1 | 5× TPS56637: VCC4V0_SYS, 5V0_SYS, 3V3_SYS, 3V3_AI, 3V3_NVME; AP22816 slot switches with a shared fault line |
| 03 | pmic-core | A0 | RK806-1, 3× RK860 (BIG0, BIG1, NPU), SY8089 ×2, SGM2576; power and reset buttons |
| 04 | soc | A0 | RK3588, 1088 balls from the pinmux CSV; 277 decoupling caps on 25 rails; 24 MHz crystal; REXT/RESREF/ZQ resistors; SARADC recovery key and board ID |
| 05 | lpddr5 | A0 | 2× LPDDR5 x32 (U500 CH0, U501 CH1), ZQ, decoupling. Footprint placeholder |
| 06 | storage-boot | A0 | eMMC 5.1, W25Q128JV NOR with boot-disable jumper, microSD with switched 3.3 V |
| 07 | pcie-m2 | A1 | 9FGV0841 refclk generator; M.2 Key-M AI (Gen3 ×2) and NVMe 2280 (Gen3 ×2) |
| 08 | eth-wifi | A1 | RTL8125BG 2.5GbE with magjack; M.2 Key-E (PCIe 2.1 ×1 + USB 2.0) |
| 09 | usb | A0 | USB-C (USB 3 + DP alt + OTG, FUSB302B), 2× USB-A 3.0, USB2514B hub with 2× USB-A 2.0 and Key-E, debug UART |
| 10 | video | A1 | HDMI 2.1 TX0 with FRL termination switch; CAM0, CAM1, DSI 22-pin (Pi 5 layout) |
| 11 | audio | A3 | ES8388 codec, CTIA headset jack with detect |
| 12 | gpio-misc | A2 | 40-pin header, PCF8563T RTC, PWM fan, LEDs, recovery key, test points, mounting holes |

A PDF of all sheets is at `hardware/output/vayu-neo-schematic-A0.pdf`.

## 3. Check results

| Check | Tool | Result | Evidence |
|---|---|---|---|
| Footprints exist, pins match pads, refs unique | `gen_neo.py` | `passed  schematic  12 sheets, 1016 components, 0 missing footprints, 0 pin/pad mismatches, 0 duplicate refs` | `stage3-generator-check.json` |
| Connectivity: no split nets, no single-pin nets, every SoC signal reaches a part | `check_netlist.py` | `passed  netlist  1016 components, 1117 nets, 0 errors` | `stage3-netlist-check.json` |
| Decoupling: every SoC rail has its planned caps; every IC supply has a cap | `check_decoupling.py` | `passed  decoupling  25 SoC rails, 277 SoC caps, 0 errors` | `stage3-decoupling-check.json` |
| KiCad ERC, all rules, all severities | KiCad 9.0.3 | `passed  erc  kicad 9.0.3, 13 sheets, 0 errors, 0 warnings` | `stage3-erc.json` |
| ERC is live (catches injected faults) | `erc_selftest.py` | `passed  erc-selftest  2/2 injected faults caught` | `stage3-erc-selftest.json` |

Faults found and fixed during this stage:

- **DDR clocks and reset were unconnected.** The DRAM-side labels came from ROCK 5B+ (`DDR_CH0_CLKP_A`, `DDR_RESET`); the SoC side uses ball names (`DDR_CH0_CK_A`, `DDR_RESET_N`). `ddr_net()` now maps both. The netlist check caught it: 115 errors.
- **No input capacitor on the PD path.** U102's anode had none; the barrel side did. Added 10 µF / 50 V. The decoupling check caught it.
- **VIN-side MLCCs were 25 V.** The SMBJ22A clamps above 25 V in a surge, and MLCC capacitance falls with DC bias. Changed to 50 V, as on Vayu Ultra.
- **ERC pin types.** SoC supply balls were typed bidirectional in the Ultra symbol, so ERC could not check that they are driven. They are now power_in. Doubled switch pins on the RK806 and RK860 are now passive. M.2 host REFCLK is typed input. After the change, ERC confirms that every SoC rail is driven.

What the checks do not prove: that a value is right. Values come from secondary sources (ROCK 5B+ v1.2 via Vayu Ultra, KiCad library tables) until the Rockchip and vendor documents arrive. Section 5 lists each one.

## 4. Review checklist

Status: **pass** = shown by a check above or by inspection against a cited source; **CONFIRM** = needs a document we do not have yet; **open** = work still to do.

| # | Item | Status | Note |
|---|---|---|---|
| 1 | ERC 0 errors, 0 warnings | pass | KiCad 9.0.3 |
| 2 | Every net named (no `Net-(…)` auto names on signals) | pass | every pin is labelled by the generator |
| 3 | Every SoC ball assigned (signal, rail or NC) | pass | 1088 balls, pinmux check |
| 4 | IO-domain voltage of every peripheral matches its SoC bank | pass / CONFIRM | pinmux check; 1 domain CONFIRM (OI-PMX-01) |
| 5 | SoC decoupling per Rockchip | CONFIRM | counts follow ROCK 5B+ pages; the Rockchip HDG is OI-SRC-02 |
| 6 | Every IC supply has local decoupling | pass | decoupling check |
| 7 | Power-on order: RK806 sequence, RK860 enables, 3V3_SYS after VCC_3V3_S0 | pass / CONFIRM | as ROCK 5B+; RK806 OTP order OI-PWR-04 |
| 8 | No back-powering: 3.3 V peripherals off until SoC IO is up | pass | 3V3_SYS enable is VCC_3V3_S0 |
| 9 | Input protection: reverse, surge, OR-ing of two sources | pass / CONFIRM | ideal diodes on both paths; clamp vs VIN max OI-PWR-12 |
| 10 | ESD on every external port (IEC 61000-4-2) | open | ESD on USB, HDMI, microSD, audio, CC. **None on the 40-pin header** yet (OI-ESD-02); part choice OI-ESD-01 |
| 11 | PCIe: AC caps on TX, refclk per slot, PERST#, CLKREQ#, WAKE# pulls | pass | 220 nF TX caps, 9FGV0841 outputs |
| 12 | USB 3: AC caps on SSTX, CMC on USB 2.0 pairs, VBUS switch and current limit per port | pass | SY6280 per port |
| 13 | USB-C: CC via FUSB302B, VBUS sourcing switch, VBUS detect divider | pass | |
| 14 | HDMI: +5 V, DDC/CEC/HPD level shifting, FRL termination switch | pass / open | ROCK 5B+ p17 circuit. +5 V has a Schottky but **no current limit** (OI-HDMI-01) |
| 15 | MIPI: lane order and connector pinout | pass / CONFIRM | Pi pinout primary source; contact side OI-MECH-03 |
| 16 | LPDDR5: byte and bit order, ZQ, reset, decoupling | pass / CONFIRM | ROCK 5B+ map, no swaps; AVL part OI-SRC-04 |
| 17 | Boot: MaskROM key, NOR disable, eMMC reset | pass | recovery key on SARADC; ROCK 5B+ NOR circuit |
| 18 | Debug UART on header pins | pass | UART2 m0, 1.5 Mbaud, J904 |
| 19 | Test points on every rail power-good and key rail | pass / open | PG test points on the 5 bucks; more test points to add at placement |
| 20 | Mounting holes grounded | pass | H1 to H6 pad to GND |
| 21 | BOM: every line with MPN, alternate and price | open | 55 of 173 lines have an MPN; prices OI-SRC-06 |
| 22 | Silkscreen and fab notes | open | Stage 8 |

## 5. Values marked CONFIRM

The full list, with sheet, reference, value and MPN, is in `docs/evidence/stage3-generator-check.json` (`confirm_values`, 92 entries). By topic:

| Topic | Count | Open item |
|---|---|---|
| ESD parts (0.5 pF 5 V class; 24 V on CC) | 35 | OI-ESD-01 |
| LPDDR5 package and part | 4 | OI-SRC-04, OI-SRC-07 |
| USB2514B straps, RBIAS, crystal, VDD caps | 11 | OI-USB-01 |
| ES8388 analog values and jack | 14 | OI-AUD-01, OI-AUD-02 |
| HDMI 2.1 common-mode chokes | 4 | OI-ESD-01 |
| HUSB238 VSET/ISET, I2C links, VBUS cap, variant | 6 | OI-PWR-09 |
| Input path: TVS clamp, LM74700 VCAP, CC ESD rating, PMOS rating, jack rating | 6 | OI-PWR-10, OI-PWR-12, OI-PWR-14 |
| RK860 orderable MPN | 3 | OI-PWR-06 |
| AP22816 3 A limit | 2 | OI-PWR-05 |
| 22-pin FPC contact side | 3 | OI-MECH-03 |
| 24 MHz SoC crystal, 9FGV0841 need, eMMC part, LED FET | 4 | OI-CLK-03, OI-CLK-01, OI-LED-01 |

## 6. Gate

Stage 3 passes its checks (section 3). It is **not signed off**: 92 values and the decoupling plan wait on documents (section 5). Layout can start on everything except the LPDDR5 area once you accept this.
