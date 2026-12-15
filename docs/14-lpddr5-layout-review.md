# Vayu Neo — LPDDR5 64-bit layout review checklist (Rev A0)

**Updated:** 15 December 2026 · **Status:** checklist ready; every numeric limit waits for the RK3588 hardware design guide (OI-SRC-02). No limit is filled in here from memory. JEDEC facts are cited to JESD209-5; Rockchip facts are marked [ASK ROCKCHIP] until we hold the document.

## 1. What we are verifying

- **Configuration.** 64-bit, 4 × 16-bit channels, 2 packages, 8 or 16 GB (`01-specification.md`).
- **Data rate.** The 44 GB/s in the brief assumes 5500 MT/s × 8 bytes. **5500 MT/s is an assumption.** The search for this review did not find the RK3588 LPDDR5 maximum in a primary source. It must come from the RK3588 datasheet or the DRAM support list (OI-SRC-01, OI-SRC-04).
- **Goal.** Ship the highest data rate that passes the stress and margin tests in section 4 across temperature, with one step of guard band. Choose it by measurement, not from the datasheet ceiling.

## 2. Ask Rockchip for (send as one request, via the distributor, under NDA)

| # | Item | Why we need it | Open item |
|---|---|---|---|
| 1 | RK3588 hardware design guide, LPDDR5 chapter, with the routing table: impedance, trace width per layer, length and skew limits per group (DQ/DMI to RDQS, WCK to CK, CA/CS to CK, pair skew), via-count rules, spacing | fills every null in `tools/data/rk3588_lpddr5_rules.json`; `ddrcheck` is blocked until then | OI-SRC-02 |
| 2 | Maximum LPDDR5 data rate for RK3588 in the 2-package 64-bit configuration, and whether it depends on rank count (8 GB vs 16 GB) | sets the target and the advertised bandwidth | new, OI-DDR-01 |
| 3 | DRAM support list (AVL) for LPDDR5, with the rate each part was qualified at | part choice; the footprint replaces the placeholder (OI-SRC-07) | OI-SRC-04 |
| 4 | Package pin-delay table for the RK3588 DDR balls (die-to-ball length or ps) | without it, length matching ignores the package and wastes margin | new, OI-DDR-02 |
| 5 | EVB LPDDR5 layout (Allegro/PADS files or Gerbers) and its stack-up | the reference topology for a 2-package placement | OI-SRC-03 |
| 6 | IBIS models for the RK3588 DDR PHY and the AVL DRAM | pre-layout and post-layout SI simulation | new, OI-DDR-03 |
| 7 | DDR loader blob (rkbin `rk3588_ddr_*.bin`) configuration notes: how to set frequency, drive strength, ODT and Vref for our part, and the debug log format | sweep the rate on our board (section 4) | new, OI-DDR-04 |
| 8 | PDN requirements for VDD2H, VDD2L, VDDQ and the DDR PHY rails: target impedance or the EVB decoupling and plane pattern | power integrity at the highest rate | OI-PWR-01 |
| 9 | Known errata or training failures at high LPDDR5 rates, and the recommended ship rate on their EVB | sets our guard band | new, OI-DDR-05 |
| 10 | Rockchip DDR stress and eye-scan tools for RK3588, if available, and how to run them | section 4 | new, OI-DDR-06 |

## 3. Layout review checklist (run on the routed board before Gerbers)

**Placement and topology**
- [ ] Both packages placed as the EVB does, with the same channel-to-package mapping. Placement is from `07` section 2a (U500, U501) and is re-checked once the real footprint lands.
- [ ] Byte-lane and bit swaps used only where Rockchip allows them, and recorded in the device tree or loader config if needed [ASK ROCKCHIP].
- [ ] Each channel routed as a point-to-point link. No stubs on CA; test points off the data path.

**Stack-up and reference**
- [ ] DDR on L3 (between two GND planes) where possible, per `04-stackup-rules.md`. L6 is used only with stitching caps where it crosses an In4 power split.
- [ ] No DDR trace crosses a plane split or gap on any reference layer. Run a plane-gap check per net.
- [ ] A GND return via within 1 mm (our rule, [CONFIRM] against the HDG) of every DDR layer-change via.
- [ ] Impedance as the HDG requires. We hold 50 / 100 Ω until the HDG says otherwise (`04` section DDR impedance). Check width against the JLC stack-up answer (OI-FAB-01).

**Length, skew and spacing**
- [ ] `tools/ddrcheck_kicad.py` passes with no blocked limits. This is the gate: DQ/DMI to RDQS, WCK pair, CK pair, WCK to CK, CA/CS to CK, per sub-channel.
- [ ] Package pin delays (item 4) are included in the lengths `ddrcheck` measures.
- [ ] Via count matched within each byte lane.
- [ ] Spacing: DQ to DQ, and DQ to WCK/RDQS, as in the HDG. Serpentine segment and gap rules are followed. No serpentine inside the BGA field.
- [ ] Aggressors: no PCIe, HDMI or USB 3 trace runs parallel to DDR on an adjacent layer without a plane between them.

**Power integrity**
- [ ] The JEDEC LPDDR5 supply set (VDD1, VDD2H, VDD2L, VDDQ; JESD209-5) is mapped to RK806 or discrete rails. Each rail's tolerance, including ripple, is checked against the DRAM datasheet.
- [ ] Decoupling under each DRAM package as the AVL part datasheet and the EVB show. `decap_distance.py` shows 0 over for U500/U501.
- [ ] SoC DDR PHY rails decoupled as the HDG says. 76 SoC caps are over our guideline today (OI-LAY-04).
- [ ] Plane PDN simulated, or at least checked against the HDG target impedance (item 8).

**Thermal**
- [ ] The DRAM case temperature at the worst burn-in ambient stays inside the AVL part's normal refresh range [CONFIRM part datasheet]. The heat-sink plate and the case floor do not leave the DRAM in a hot pocket.

**Manufacturing**
- [ ] DRAM footprint and stencil per IPC-7351 and the part datasheet (0.5 mm or finer pitch needs HDI review, `04` section HDI).
- [ ] X-ray inspection called out for U400, U500 and U501 on the assembly drawing.

## 4. Proving the highest stable data rate on the first article

1. **Bring-up rate.** Start at a conservative rate the AVL part and Rockchip both support [ASK ROCKCHIP item 2]. Confirm boot and `memtester` (1 GB, 3 loops).
2. **Sweep.** Raise the rate in the loader blob config (item 7), one supported step at a time. At each step run:
   - `stressapptest -s 3600 -M <80% of RAM in MB> -W --cc_test`, with exit code and log recorded;
   - `memtester <25% of RAM>M 5`;
   - the loader's training log (per-byte margins, if printed), kept.
3. **Temperature.** Run each passing step at 0 °C, 25 °C and 60 °C ambient (chamber), 4 h each.
4. **Population.** At least 10 boards per memory configuration, from at least 2 DRAM date codes.
5. **Ship rate.** The highest step that passes all of the above on every board, minus one step of guard band.
6. **Burn-in.** Run the 72 h burn-in (`05-bringup-validation.md`) at the ship rate.
7. **Record.** Every run as JSON under `docs/evidence/ddr-*.json`. The advertised GB/s is the ship rate × 8 bytes, with the measured STREAM triad printed next to it.

## 5. Risks

- **Rate shortfall.** If the AVL part or the board margin forces a lower rate than 5500 MT/s, peak bandwidth falls in proportion. LLM decode speed follows bandwidth, so the Jetson gap widens.
- **16 GB vs 8 GB.** 16 GB may use higher-density or dual-rank parts that train lower [ASK ROCKCHIP item 2]. Test both SKUs separately.
- **Package pin delays.** Without the delay table, matched trace lengths can still fail timing. That only shows as an early failure in the sweep.
