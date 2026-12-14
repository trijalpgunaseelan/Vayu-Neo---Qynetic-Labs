# Vayu Neo — Stack-up and design rules (Rev A0, Stage 4)

**Updated:** 14 December 2026 · **Status:** proposal ready to send to JLC; rules and net classes in the project and checked. Final widths wait on JLC's stack-up (OI-FAB-01).

## 1. Stack-up proposal

8 layers, 1.6 mm, Dk 4.3. Dk 4.3 is the value JLC gave for its standard prepregs on Vayu One (reply of 20 October 2026). The thicknesses are our request; JLC answers with its nearest standard stack.

| Layer | KiCad | Use | Copper | Dielectric to next layer |
|---|---|---|---|---|
| L1 | F.Cu | components, escape, short high-speed runs | 1 oz finished (0.035) | prepreg 0.100 |
| L2 | In1.Cu (GND1) | ground, reference for L1 and L3 | 0.5 oz (0.0152) | core 0.130 |
| L3 | In2.Cu (SIG2) | stripline: LPDDR5, PCIe, HDMI | 0.5 oz | prepreg 0.130 |
| L4 | In3.Cu (GND3) | ground, reference for L3 | 0.5 oz | core 0.689 |
| L5 | In4.Cu (PWR4) | SoC core rails, VIN_SYS, 3.3/5 V | 0.5 oz | prepreg 0.130 |
| L6 | In5.Cu (SIG5) | stripline: LPDDR5, USB, MIPI, slow signals | 0.5 oz | core 0.130 |
| L7 | In6.Cu (GND6) | ground, reference for L6 and L8 | 0.5 oz | prepreg 0.100 |
| L8 | B.Cu | components (decoupling under the SoC), escape | 1 oz finished | |

Total 1.600 mm with mask. This stack-up is written into `hardware/kicad/vayu-neo.kicad_pcb`.

Why this order:
- Each inner signal layer has a solid reference on both sides. L3 sits between two grounds. L6 has the power plane on one side, so cross L5 splits only at stitching capacitors and keep DDR on L3 where you can.
- Thin outer prepreg (0.10 mm) keeps BGA escape traces near 50 Ω at narrow widths.
- The thick centre core sits between ground and power, so it carries no signals.

**HDI.** The spec asks for 8-layer HDI. We plan through vias with via-in-pad (POFV), as Vayu One routed a 0.65 mm BGA on JLC. Laser microvias are asked about in the JLC request (question 5) and kept as an option. This is a deliberate trade: plain via-in-pad is cheaper and proven at JLC, and 0.65 mm pitch does not need microvias. If the LPDDR5 package chosen from the AVL has a finer pitch, revisit this (OI-SRC-07).

## 2. Impedance

Solved with the 2-D field solver from Vayu One (`tools/zsolve.py`; it matched JLC's report there). Rectangular trace cross-section, so the figures read about 2 % low.

```
passed  zsolve  12 targets solved on the proposed stack, 0 outside 3 % or below 0.089 mm
```

| Class | Target | Outer (L1/L8) w / gap mm | Ω | Inner (L3/L6) w / gap mm | Ω |
|---|---|---|---|---|---|
| SE_50, DDR single-ended | 50 Ω | 0.142 | 49.9 | 0.103 | 49.6 |
| PCIE_100, DIFF_100 (HDMI, MIPI, MDI), DDR differential | 100 Ω | 0.089 / 0.147 | 100.4 | 0.089 / 0.202 | 100.2 |
| USB_90 | 90 Ω | 0.089 / 0.098 | 89.5 | 0.089 / 0.108 | 90.2 |

Evidence: `docs/evidence/stage4-impedance.json` (also 40 Ω / 80 Ω widths, in case the RK3588 guide asks for them).

**DDR impedance.** The spec asks for 50 Ω single-ended. Vayu One rev 2 used 50 Ω / 100 Ω for LPDDR4X after its DDR review (11 December 2026); its earlier 40 / 80 Ω was dropped. Neo uses 50 / 100 Ω until the RK3588 hardware design guide gives the LPDDR5 figure (OI-SRC-02).

**Risk: narrow outer pairs.** 100 Ω and 90 Ω on L1/L8 land at the 3.5 mil minimum width. Loss on long outer runs is higher, so route PCIe, HDMI and USB 3 on L3/L6 where the run is longer than about 10 mm, and keep outer segments to escape and connector entry.

## 3. Net classes

Written into `hardware/kicad/vayu-neo.kicad_pro` by `tools/gen_neo.py` (KiCad 9 format). The class holds the outer-layer width. `vayu-neo.kicad_dru` overrides the width on L3/L6.

| Class | Patterns (examples) | Nets |
|---|---|---|
| DDR | `DDR_*` | 149 |
| PCIE_100 | `PCIE*_TX*`, `PCIE*_RX*`, `*REFCLK*`, M.2 lanes | 50 |
| DIFF_100 | HDMI TX and FRL SBD, CSI, DSI, Ethernet MDI | 62 |
| USB_90 | USB 2.0 D+/D−, USB 3 SS pairs, Type-C | 60 |
| SE_50 | eMMC, microSD, SPI NOR, I2S0 | 31 |
| PWR | VIN_SYS, 5 V, 3.3 V, SoC and DDR rails | 30 |
| Default | everything else | 735 |

```
passed  netclass  1117 nets: DDR 149, DIFF_100 62, Default 735, PCIE_100 50, PWR 30, SE_50 31, USB_90 60
```

The check (`tools/check_netclasses.py`) fails if any differential-looking net is left in Default or PWR, or if a pattern matches nothing. It found and fixed: the HDMI 2.1 FRL sideband pair (`HDMI_TX0_SBD_P/N`) was uncontrolled.

PWR clearance is 0.1 mm, the IPC-2221 external value for 30 V and below as we recall it (CONFIRM against the standard). All board voltages are 20 V or less.

## 4. Design rules (`hardware/kicad/vayu-neo.kicad_dru`)

| Rule | Value | Source |
|---|---|---|
| Track and space, general | 0.089 mm (3.5 mil) | JLC capability as quoted on Vayu One |
| Track and space in BGA fan-out areas `BGA_FANOUT_U400/U500/U501` | 0.0762 mm (3 mil) | JLC reply, 23 October 2026 |
| Via | 0.15 mm drill / 0.25 mm pad minimum | JLC capability |
| Hole to hole | 0.2 mm | JLC capability |
| Copper to edge | 0.3 mm | Vayu One |
| Inner-layer widths | per section 2 | `tools/zsolve.py` |
| No signal tracks on In1, In3, In6 (ground) | | keep references whole |
| No high-speed tracks on In4 (power) | | |
| Pair to other nets | 0.27 mm (3 W) outside fan-outs | working value until the RK3588 guide |
| Intra-pair skew | 0.127 mm | working value until the RK3588 guide |

Board-wide floors (board setup) are set to the same JLC values by `tools/gen_pcb.py`.

LPDDR5 length and skew rules are **not** written yet. They need the RK3588 LPDDR5 table from the hardware design guide (OI-SRC-02). `ddrcheck_kicad.py` from Vayu One grades RK3568 Table 34; it is copied and re-targeted once the table arrives.

## 5. Rule check on the board file

`tools/gen_pcb.py` built the board: outline, stack-up, rules, and all 1016 footprints with their nets, staged below the outline. KiCad 9 DRC on that file shows the rules load and work:

```
failed  drc  kicad 9.0.3, 1 errors, 398 warnings, 499 unconnected, 0 parity
error  drc  copper_edge_clearance: 1
warning  drc  silk_over_copper: 199
warning  drc  silk_overlap: 199
```

This is the expected state before placement, not a pass. Correction, 14 December 2026: the first run of this check did not pass `--schematic-parity`, so its "0 parity" proved nothing. Run with parity on, it found 22 footprint-flag mismatches (DNP, exclude-from-BOM). They are fixed in the generators, and the output above is the re-run with parity on (`07-layout-status.md` section 2). The 499 unconnected items are the ratsnest. The one error is inside the stock USB-C footprint (J900: an NPTH peg counts as board edge next to pad A12); the remedy is a DRC exclusion with a note, or a Qynetic copy of the footprint, decided at placement. Silk warnings come from staged parts sitting on top of each other's text.

## 6. JLC request

- `hardware/fab/JLC-stackup-request.md`: email ready to send, from the Vayu One template.
- `hardware/fab/JLC-impedance-requirements.csv`: impedance sheet in JLC's column order, as Vayu One.

**Not sent.** You send it, or tell me to. When JLC answers, update `NEO` in `tools/zsolve.py`, re-run it, then update the widths in `gen_neo.py` (`NETCLASSES`) and the `.kicad_dru`.

## 7. Gate

Stage 4 is **ready for JLC**, not closed. Closing it needs JLC's stack-up (OI-FAB-01) and the RK3588 LPDDR5 routing table (OI-SRC-02).
