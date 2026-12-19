# Vayu Neo — Placement, routing, verification and fab package (Rev A0, Stages 5 to 8)

**Updated:** 15 December 2026 · **Status:** Stage 5 placement done and DRC-clean (section 2a); the decoupling-distance check does not pass yet (OI-LAY-04). Stage 6 routing has not passed: planes, fanout and stitching are in, no signal tracks; five autorouter attempts produced no copper, and the LPDDR5 footprint is still a placeholder (section 4a). Stages 7 and 8 stay blocked.

## 1. Where each stage stands

| stage | gate | state today | blocked by |
|---|---|---|---|
| 5 Placement | all parts inside the outline, courtyards clear, keep-outs, mounting holes | **done**: 1017 placed, DRC 0 errors, parity 0 (section 2a); real LPDDR5 footprint since 16 December (section 2b); decap check 89 over our guideline | decap pass with the Rockchip HDG and microvias (OI-LAY-04, OI-LAY-05); Micron drawing to confirm the footprint (OI-SRC-07) |
| 6 Routing | DRC 0, unconnected 0, parity 0, `ddrcheck` passed | **not passed**: real LPDDR5 footprint in (section 2b); six classes autorouted one at a time as a routability study (section 4b); DRC 0 errors, 928 connections unrouted, parity 0; `ddrcheck` 272 not routed | OI-SRC-02 LPDDR5 routing table; hand routing of high-speed nets (OI-LAY-06); power pours (OI-LAY-07); Micron package drawing (OI-SRC-07); OI-FAB-01 JLC stack-up answer |
| 7 Verification and BOM | MPN, alternate, LCSC / Mouser, Rs. at 1K / 10K on every line | 173 lines; 55 with a selected MPN; 118 need an MPN or a CONFIRM value; no prices | OI-SRC-06 (distributor sites unreachable from this build host); Stage 2 datasheet checks |
| 8 Fab package | Gerber, drill, IPC-D-356, IPC-2581, ODB++, pick and place, STEP, assembly drawings, BOM, stack-up | `tools/fab_package.sh` written; its gate refuses to export | stages 6 and 7 |

The gate output today, pasted as run (Stage 6 lines from 19 December 2026, after section 4b):

```
FAILED  drc  errors 0, warnings 222, unconnected 499, parity 0
info  unrouted  928 connections unrouted; DDR class 150 (lengths ungraded until OI-SRC-02)
failed  ddrcheck  272 checks, 0 DDR nets measured: 0 passed, 0 failed, 0 blocked (no limit), 272 not routed
failed  bom  131 lines without a confirmed MPN
failed  fab  gate not met: no fab files written
```

DRC has 0 errors: the J900 NPTH-to-copper error was closed with a footprint-scoped 0.2 mm rule (OI-LAY-01, OI-FAB-03). 199 of the 222 warnings are fanout vias with no track yet. The DRC report caps unconnected items at 499; the true unrouted count is 928.

## 2. What was fixed during this stage

- **Schematic parity was not checked before.** The Stage 5 DRC had been run without `--schematic-parity`. With it, 22 items appeared: 6 DNP resistors, 10 test points and 6 mounting holes whose footprint flags did not match their symbols. `gen_pcb.py` now copies DNP and exclude-from-BOM from the netlist, and test points and mounting holes are `in_bom no` in the schematic (they are not purchased parts). Parity is now 0, with the check on.
- **Net classes were lost when the board was regenerated.** A pcbnew save rewrites the project file with the Default class alone, so 202 clearance errors appeared under a 0.2 mm Default rule. `gen_pcb.py` now re-applies the seven net classes after it saves. The DRC above runs with them.

Both fixes are backed up in `archive/stage8-parity-fix/` and the earlier boards are in `archive/pcb/`.

## 2a. Stage 5 placement, as built (15 December 2026)

`tools/place_neo.py` (KiCad 9 pcbnew, run in the chroot) places the board in two steps:

1. **Anchors at fixed positions:** edge connectors, mounting holes, the M.2 sockets with their stand-offs, the SoC, the LPDDR5 packages and the PMIC.
2. **A grid legaliser for every other part,** on a 0.1 mm grid with no courtyard overlap. It enforces these rules:
   - tall parts and anything a user touches or sees go on top only;
   - medium parts (1210, SMB, SOIC) may go on the bottom but never under a card;
   - the bottom under the SoC and the LPDDR5 is kept for their decoupling;
   - each decoupling cap is placed straight after its IC and aimed at that IC's pins on its rail.

Anchor positions (KiCad coordinates, y down, board 0..100 × 0..72 mm):

| item | where |
|---|---|
| H1–H4 M2.5 | (3.425, 3.55), (96.575, 3.55), (3.425, 52.55), (96.575, 52.55): ROCK 5B 93.15 × 49.00 pattern (OI-MECH-01 closed) |
| rear edge | J900 USB-C data, J1000 HDMI, J901 USB 3 ×2, J902 USB 2 ×2, J800 RJ45 |
| left edge | J100 barrel, J1100 audio, J101 USB-C PD |
| front edge | J1200 40-pin header (centre x 49), J1003 DSI FPC |
| right edge | J1001 CAM0, J1002 CAM1 |
| top centre | U400 RK3588 at (42.6, 36.2); U500/U501 LPDDR5 (placeholder footprint, area reserved) at x 22.8; U300 RK806 at (60.5, 22.0) |
| top right | J801 Key-E 2230, card toward the front, stand-off H11 |
| bottom | J700 AI 2280 (card centre y 17.8) and J701 NVMe 2280 (card centre y 40.5), sockets at the right, cards toward −x, stand-offs H5 and H6; J601 microSD at the left edge between them; brand line on bottom silk |

Stand-off distance 73.63 mm (2280) and 23.63 mm (2230) from the socket hole line, measured on the Radxa ROCK 5B v1.41 bottom drawing [CONFIRM] (OI-MECH-06).

Check output, pasted as run:

```
passed  place  1017/1017 placed, top 323, bottom 694, failed 0 []
DRC: errors 0, warnings 3 (2 silk_over_copper, 1 silk_overlap), parity 0
FAILED  decap  526 decoupling caps, 82 beyond limit (0201/0402: 6 mm at BGAs, 8 mm elsewhere; bulk 15 mm)
info  decap  U400: 187 caps, 76 over, max 14.0 mm
```

Evidence:
- `docs/evidence/stage5-placement.json` (every position);
- `stage5-drc-placement.json`;
- `stage5-decap-distance.json`;
- `stage5-placement-top.png` and `stage5-placement-bottom-mirrored.png`.

Decisions taken during placement:

- **Silk.** Designators are on the Fab layer and in the assembly PDFs only. Silk keeps outlines and pin-1 marks. Dense 0201/0402 leaves no room for legible designators.
- **J900 vendor pattern.** The shield pad sits 0.225 mm from its own NPTH. This is accepted at 0.2 mm for J900 only; the board floor is 0.2 mm and the kicad_dru 0.3 mm rule applies everywhere else (OI-LAY-01 closed, OI-FAB-03 open).
- **BGA decoupling with through vias.**
  - Every SoC ball via exits on the bottom, so no bottom part may cover another net's via.
  - 0201 caps go exactly between an adjacent rail ball and GND ball. 0402 caps go on a diagonal pair at 45°, since their 0.96 mm pad pitch nearly matches the 0.92 mm diagonal.
  - 47 SoC caps are placed this way; the rest stay off the ball field. This is why 76 SoC caps miss our own 6 mm guideline (OI-LAY-04).
  - Laser microvias would remove the conflict (OI-LAY-05).
- **Heat-sink plate.** It fastens through H1–H4 and needs a pedestal on the SoC, clearing J801's card and the tall top parts (OI-MECH-07).

## 2b. LPDDR5 footprint and DRAM fan-out (16 December 2026)

The placeholder is gone. What changed and how each step was checked:

| Step | Tool | Result, as run |
|---|---|---|
| Ball map cross-check: ROCK 5B+ v1.21 p14 (Micron MT62F1G32D4DS-031 WT) against Antmicro's MT62F1G32D4DR-031 pin functions | `tools/check_lp5_ballmap.py` | `passed  lp5map  U3900: 315 balls, 315 agree with Antmicro, 0 disagree` (same for U3901) |
| Error found and fixed: A6 is VDD2L (0.9 V); our schematic had it on VDDQ (0.5 V), from a net label read as a pin name. The same error is in Vayu Ultra (OI-X-03) | `lpddr5_map.json`, old copy in `archive/` | fixed on both packages |
| Footprint `LPDDR5_FBGA-315_12.4x15mm_P0.8x0.7mm`: 15 × 21 balls, 0.8 × 0.7 mm, 0.41 mm SMD pads, body 12.4 × 15.0 mm (Antmicro geometry, Apache-2.0) | `tools/gen_lp5_footprint.py` | `passed  footprint  ... 315 pads` |
| Schematic regenerated | `tools/gen_neo.py`, `tools/run_erc.sh`, `tools/check_netlist.py` | `passed  schematic  12 sheets, 1017 components, 0 missing footprints, 0 pin/pad mismatches`; `passed  erc  kicad 9.0.3, 13 sheets, 0 errors, 0 warnings`; `passed  netlist  1017 components, 1125 nets, 0 errors` |
| Board: U500/U501 swapped in place, every pad net set from the netlist | `tools/sync_board.py` | 630 pad nets set, 32 no-connect nets added |
| Bottom parts lifted off the DRAM ball fields: 0201/0402 rail caps put across rail/GND ball pairs, the rest moved | `tools/place_dram_decaps.py` | `passed  place  ... lifted 84, via-aligned 49, moved 35, failed 0` |
| Fan-out of SoC and both DRAM packages; unused balls no longer get vias | `tools/route_neo.py prep` | DRAM: 200 GND, 236 power, 100 signal vias; 52 surface escapes; 10 blocked. SoC: 106 unused balls skipped |
| DRC with parity | `tools/route_neo.py report` | `FAILED  drc  errors 0, warnings 205, unconnected 499, parity 0` (199 warnings are fan-out vias with no track yet) |
| Unrouted | `tools/unrouted.py` | `info  unrouted  1754 connections unrouted; DDR class 150` |
| Decoupling distance | `tools/decap_distance.py` | `FAILED  decap  526 decoupling caps, 89 beyond limit` (OI-LAY-04: SoC bulk caps moved off the DRAM fields now sit 28–36 mm away; fix with microvias, OI-LAY-05) |

**What is still [CONFIRM].**
- The pad size (0.41 mm) and the DS vs DR package code need the Micron package drawing. Mouser serves this build host a bot check, and the other datasheet hosts are blocked (OI-SRC-07).
- Rockchip AVL status for MT62F1G32D4DS-031 WT and the 16 GB part (OI-SRC-04).

DDR routing can start. `ddrcheck` still cannot pass until the Rockchip LPDDR5 table fills the null limits (OI-SRC-02).

## 3. Floorplan (decided; as built in section 2a)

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

## 4a. Stage 6 routing, as attempted (15 December 2026)

**Result: not passed.** The board carries the routing infrastructure but no signal tracks.

What `tools/route_neo.py prep` built (`docs/evidence/stage6-prep.json`):

- GND planes on In1, In3 and In6; In4 is the power layer with 38 islands, one per SoC rail, cut by nearest power ball.
- SoC fanout: 422 GND, 151 power and 292 signal vias in pad; 221 outer-ring balls escape on the surface; 2 balls blocked.
- 838 GND stitching vias at SMD ground pads (20 blocked).
- All vias 0.30/0.15 mm through, POFV where in pad.

Checks on that board, as run:

```
FAILED  drc  errors 0, warnings 204, unconnected 499, parity 0
info  unrouted  2190 connections unrouted; DDR class 150 (blocked by OI-SRC-07)
failed  ddrcheck  272 checks, 0 DDR nets measured: 0 passed, 0 failed, 0 blocked (no limit), 272 not routed
```

199 of the 204 warnings are fanout vias with no track on them yet. KiCad's DRC report caps unconnected items at 499; `tools/unrouted.py` reads the true count from the connectivity engine.

Autorouter attempts (`docs/evidence/stage6-autoroute-attempts.json`), LPDDR5 nets excluded in all:

| attempt | router | scope | limit | result |
|---|---|---|---|---|
| A | Freerouting 1.9.0 | all except DDR, 40 passes | 50 min | timed out, no session file |
| B | Freerouting 1.9.0 | high-speed classes only, 5 passes | 90 min | timed out, no session file |
| C | Freerouting 2.1.0 | all except DDR, 3 min job limit | 3 min | pass 1 cut at 181 s: 1692 unrouted, 0 clearance violations; 2.1.0 does not save a timed-out job |
| D | Freerouting 2.1.0 | all except DDR, 1 pass | 10 min | pass 1 not complete |
| E | Freerouting 2.1.0 | high-speed classes only, 3 passes | 80 min | pass 1 not complete |

**Decisions and risk:**

- Autorouting a 1017-part, 8-layer RK3588 board does not converge on this 4-CPU build host. Even had it done so, its copper would only show the board can be routed. PCIe 3.0, USB 3, HDMI 2.1 and MIPI need hand routing against the Stage 4 impedance and skew rules (OI-LAY-06), so I am not spending more host time on the autorouter.
- LPDDR5 routing waits for the real footprint (OI-SRC-07) and the Rockchip routing table (OI-SRC-02). `ddrcheck` stays the gate.
- Routing order when unblocked stays as section 4: LPDDR5, then PCIe and refclks, USB 3 and USBDP, HDMI 2.1, MIPI, then low-speed and power. Freerouting can then fill the low-speed nets on top of the hand-routed copper, run on a larger host (16+ cores) with the `-inc` list extended to every hand-routed class.

## 4b. Stage 6 routing, class by class (16 to 19 December 2026)

**Result: not passed, but the board now carries signal copper.** One Freerouting 1.9.0 run per net class, every other class ignored with `-inc`, the optimiser off with `-mt 0`. Each whole-board session is imported into the board with `ImportSpecctraSES` (a session replaces all routing, so the classes run in sequence and the DSN is re-exported after each), zones refilled, checks run. Steps and times: `docs/evidence/stage6-route-classes.json`.

| step | class | route time | unrouted after |
|---|---|---|---|
| start | (planes, fan-out, islands, stitching) | | 1754 |
| 1 | USB_90 | 16 min 47 s | 1695 |
| 2 | PCIE_100 | 8 min 5 s | 1669 |
| 3 | DIFF_100 | 34 min 3 s | 1632 |
| 4 | SE_50 | 8 min 42 s | 1601 |
| fix | US_C_TX2P/N removed (0.156 mm to the J900 NPTH peg, rule 0.2 mm) | | 1605 |
| 5 | PWR | 34 min 46 s | 1224 |
| 6 | Default | 62 min 8 s | 928 |
| 7 | Default, second pass with 4 rip-up passes | timed out at 117 min, nothing written | 928 |

One run of every non-DDR class together (6 passes) hit its 90 min limit and wrote nothing, as attempts A to E did. Splitting by class is what made the job fit this host.

Checks after the last committed step, as run:

```
FAILED  drc  errors 0, warnings 222, unconnected 499, parity 0
info  unrouted  928 connections unrouted; per class (non-zone nets) {'PWR': 53, 'Default': 422, 'DDR': 150, 'PCIE_100': 24, 'SE_50': 14, 'DIFF_100': 40, 'USB_90': 33}; DDR class 150 (lengths ungraded until OI-SRC-02)
failed  ddrcheck  272 checks, 0 DDR nets measured: 0 passed, 0 failed, 0 blocked (no limit), 272 not routed
FAILED  decap  526 decoupling caps, 89 beyond limit (0201/0402: 6 mm at BGAs, 8 mm elsewhere; bulk 15 mm)
```

Warnings: 199 fan-out vias still without a track, 17 dangling track stubs from the autorouter, 3 isolated copper, 3 silkscreen. Of the 928 unrouted, 150 are LPDDR5, 586 are signal and PWR nets the router could not finish, and 192 are on GND or power-island nets: `tools/plane_pads.py` finds 123 SMD pads there with no via path, because the In4 islands only cover the SoC ball field (OI-LAY-07).

**What this copper is, and is not:**

- It shows the board can be routed with this placement and stack. It is not fab copper.
- High-speed pairs (USB_90, PCIE_100, DIFF_100) have no length or skew matching, no coupling control and no return-path review. They are rerouted by hand against the Stage 4 rules and the Rockchip EVB (OI-LAY-06).
- PWR copper is 0.3 mm track. DC input, VBUS, buck switch nodes and buck outputs above about 1 A need pours (OI-LAY-07).
- LPDDR5 is not routed: `ddrcheck` stays the gate and the limits wait for the Rockchip table (OI-SRC-02).
- Per-class counts in `stage6-unrouted.json` cover nets without zones; GND and island nets are only in the engine total.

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

1. **Done:** hole positions (OI-MECH-01, ROCK 5B pattern) and the AI-card cooling decision (OI-DEC-11). Still open from you: send the JLC request (OI-DEC-12) with OI-FAB-03 added.
2. **Rockchip:** RK3588 datasheet, hardware design guide with the LPDDR5 routing table, EVB layout, DRAM support list (OI-SRC-01 to 04). This also fixes the LPDDR5 footprint (OI-SRC-07).
3. **JLC:** the stack-up answer (OI-FAB-01). The request is drafted in `hardware/fab/JLC-stackup-request.md` and has not been sent.
4. **You or IT:** distributor and datasheet access for this build host, or the PDFs dropped in the repository (OI-SRC-06).

With 1 to 3 in hand, placement and DDR routing can start. Stage 6 then runs until DRC, unconnected, parity and `ddrcheck` all pass.
