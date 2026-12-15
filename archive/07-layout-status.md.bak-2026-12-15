# Vayu Neo — Placement, routing, verification and fab package (Rev A0, Stages 5 to 8)

**Updated:** 14 December 2026 · **Status:** not done. Stage 5 has started (board file, outline, stack-up, rules, footprints staged, floorplan below). Stages 6, 7 and 8 are blocked by documents we do not have. Every gate check exists and runs today; each one fails or reports "blocked", as it should on an unplaced board.

## 1. Where each stage stands

| stage | gate | state today | blocked by |
|---|---|---|---|
| 5 Placement | all parts inside the outline, courtyards clear, keep-outs, mounting holes | 1016 footprints staged below the outline; floorplan set, both 2280 slots on the bottom (section 3, OI-DEC-11) | OI-MECH-01 hole positions; OI-SRC-07 LPDDR5 footprint; OI-SRC-03 EVB layout for PMIC and DRAM placement |
| 6 Routing | DRC 0, unconnected 0, parity 0, `ddrcheck` passed | `failed  drc  kicad 9.0.3, 1 errors, 398 warnings, 499 unconnected, 0 parity`; `ddrcheck` 272 checks not routed | stage 5; OI-SRC-02 LPDDR5 routing table (every limit in `tools/data/rk3588_lpddr5_rules.json` is null); OI-FAB-01 JLC stack-up answer |
| 7 Verification and BOM | MPN, alternate, LCSC / Mouser, Rs. at 1K / 10K on every line | 173 lines; 55 with a selected MPN; 118 need an MPN or a CONFIRM value; no prices | OI-SRC-06 (distributor sites unreachable from this build host); Stage 2 datasheet checks |
| 8 Fab package | Gerber, drill, IPC-D-356, IPC-2581, ODB++, pick and place, STEP, assembly drawings, BOM, stack-up | `tools/fab_package.sh` written; its gate refuses to export | stages 6 and 7 |

The gate output today, pasted as run:

```
failed  drc  kicad 9.0.3, 1 errors, 398 warnings, 499 unconnected, 0 parity
failed  ddrcheck  272 checks, 0 DDR nets measured: 0 passed, 0 failed, 0 blocked (no limit), 272 not routed
failed  bom  131 lines without a confirmed MPN
failed  fab  gate not met: no fab files written
```

The DRC error is inside the stock KiCad footprint for J900 (Amphenol 12401610E4-2A): its NPTH pegs sit closer to the footprint's own copper than our 0.3 mm edge rule. It is resolved at placement with a footprint-level rule or a checked local override, not a global exclusion. The 398 warnings are silkscreen on the staged parts. The 499 unconnected items are the ratsnest.

## 2. What was fixed during this stage

- **Schematic parity was not checked before.** The Stage 5 DRC had been run without `--schematic-parity`. With it, 22 items appeared: 6 DNP resistors, 10 test points and 6 mounting holes whose footprint flags did not match their symbols. `gen_pcb.py` now copies DNP and exclude-from-BOM from the netlist, and test points and mounting holes are `in_bom no` in the schematic (they are not purchased parts). Parity is now 0, with the check on.
- **Net classes were lost when the board was regenerated.** A pcbnew save rewrites the project file with the Default class alone, so 202 clearance errors appeared under a 0.2 mm Default rule. `gen_pcb.py` now re-applies the seven net classes after it saves. The DRC above runs with them.

Both fixes are backed up in `archive/stage8-parity-fix/` and the earlier boards are in `archive/pcb/`.

## 3. Floorplan (proposal for Stage 5)

The area budget comes from the real footprint courtyards on the staged board (`tools/area_check.py`, `docs/evidence/stage5-area-budget.json`):

```
info  area  1016 footprints, courtyard total 9802 mm2 = 136 % of one side, 68 % of two sides (100 x 72 mm)
```

Courtyards alone fill 68 % of both sides together. That figure leaves out the M.2 module shadows: a 2280 card covers 22 × 80 mm and a 2230 card 22 × 30 mm, and only parts lower than the socket stand-off can sit under them.

**Physics constraint: both 2280 slots must go on the bottom side.** One 100 × 72 mm side cannot hold two 22 × 80 mm card shadows (44 × 80 mm), the SoC, two LPDDR5 packages, the PMIC and the rear connectors together. Proposed:

| side | region | parts |
|---|---|---|
| top | rear long edge (100 mm) | J800 RJ45 18.8 mm, J901 USB 3 stack 17.7 mm, J902 USB 2 stack 17.2 mm, J1000 HDMI 18.6 mm, J900 USB-C data; about 82 mm of connector width plus gaps |
| top | left short edge (72 mm) | J100 barrel, J101 USB-C power, J1100 audio jack |
| top | centre | U400 RK3588 with U500 and U501 LPDDR5 on the side away from the rear connectors; RK806 and the three RK860 regulators on the opposite side of the SoC, inside the heatsink footprint |
| top | front long edge | J1200 40-pin header (51.9 mm) |
| top | right short edge | J1001, J1002 camera and J1003 DSI FPC connectors |
| bottom | full length | J700 (AI) and J701 (NVMe) 2280 sockets side by side along the 100 mm axis, 44 mm of the 72 mm width; passives under the cards below the stand-off height [CONFIRM TE 1-2199230-5 stand-off] |
| bottom | remaining strip | J801 2230 Key-E, J601 microSD at an edge, SoC and DRAM decoupling under the BGAs |

**Decision, 14 December 2026 (OI-DEC-11): accepted.** Both 2280 slots go on the bottom side, and the case floor is the heat sink for the AI card.

What this decision sets for the layout and the case:

1. **Card orientation.** A card in a bottom-side socket faces its component side down, toward the case floor. The Hailo module's chip therefore faces the floor, and a thermal pad between the chip face and the floor carries the heat out. The NVMe card gets the same treatment (OI-MECH-05).
2. **Keep-outs on the board.** Under each 2280 shadow (22 × 80 mm), only parts lower than the socket stand-off are allowed (OI-LAY-03). Nothing on the bottom side may stand taller than the card retention standoffs, so the case floor can sit flat against the cards' pads.
3. **Case floor.** Metal (aluminium) floor with raised bosses or a flat face under each card. The gap equals stand-off height plus card thickness plus component height, and the pad thickness follows from that gap. These numbers wait for the TE drawing, the Pico-ITX envelope and the Hailo drawing (OI-MECH-04); none is assumed here.
4. **Bottom-side assembly.** The board needs two-sided assembly with large bottom parts. This is a cost item for JLC, not a blocker.
5. **Validation.** The DVT thermal run (`05` §5) and the benchmark (`12`) are done in the production case with the pad fitted, not on an open bench, because the case is now part of the cooling path.

## 4. Routing approach (for Stage 6, when unblocked)

- **Layers:** as `04-stackup-rules.md`. In1, In3 and In6 are planes. High-speed signals route on F.Cu, In2, In5 and B.Cu, each next to a plane; In4 carries only low-speed signals.
- **Order:** LPDDR5 first (both channels, Rockchip table), then PCIe 3.0 and refclks, USB 3 and USBDP, HDMI 2.1, MIPI, then the rest.
- **DRAM:** `tools/ddrcheck_kicad.py` is the gate. It is the Vayu One length engine with LPDDR5 groups (DQ to DQS, DM to DQS, WCK and CK pairs, WCK to CK, CA and CS to CK, per sub-channel). It passes its self-test. It returns "blocked" while any limit is null, so it cannot pass on guesses.
- **Length engine caveat:** on Vayu One it was used with kicad-cli 10; here it runs on 9.0.3. Prove that 9.0.3 reports `length_out_of_range` the same way on the first routed byte lane before relying on it.

## 5. BOM and pricing (Stage 7)

`hardware/bom/vayu-neo-bom.csv` has the columns the spec asks for: MPN, alternate, LCSC, Mouser, Rs. at 1K and 10K.

```
info  bom  173 lines, 994 placed parts, 6 DNP, 16 not in BOM (test points, mounting holes), 55 lines with a selected MPN
warning  bom  118 lines need an MPN or value CONFIRM; prices CONFIRM on every line (OI-SRC-06)
```

Prices are not estimated. They come from the LCSC and Mouser price breaks once those sites are reachable (OI-SRC-06), or from quotes you forward.

## 6. Fab package (Stage 8)

`tools/fab_package.sh` writes a dated folder under `hardware/fab/out/` with SHA-256 sums:
- Gerbers for 8 copper layers, mask, paste, silk and edge;
- Excellon drill with map;
- IPC-D-356 netlist, IPC-2581 and ODB++;
- pick and place for both sides;
- STEP model;
- top and bottom assembly PDFs;
- the BOM, the JLC stack-up request and the impedance table.

It first runs DRC with parity, `ddrcheck` and a BOM completeness check, and writes nothing unless all three pass. `--gate` runs only the checks.

## 7. What unblocks the board, in order

1. **You:** Pico-ITX hole positions and bottom envelope (OI-MECH-01). The AI-card cooling decision is made (OI-DEC-11).
2. **Rockchip:** RK3588 datasheet, hardware design guide with the LPDDR5 routing table, EVB layout, DRAM support list (OI-SRC-01 to 04). This also fixes the LPDDR5 footprint (OI-SRC-07).
3. **JLC:** the stack-up answer (OI-FAB-01). The request is drafted in `hardware/fab/JLC-stackup-request.md` and has not been sent.
4. **You or IT:** distributor and datasheet access for this build host, or the PDFs dropped in the repository (OI-SRC-06).

With 1 to 3 in hand, placement and DDR routing can start. Stage 6 then runs until DRC, unconnected, parity and `ddrcheck` all pass.
