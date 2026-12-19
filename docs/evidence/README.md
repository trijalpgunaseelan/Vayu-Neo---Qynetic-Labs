# Evidence

Every check result is saved here as JSON by the tool that produced it. A stage is reported done only when its files here say `passed`.

| File | Tool | Stage | What "passed" means |
|---|---|---|---|
| `stage1-pinmux-check.json` | `tools/neo_pinmux.py` | 1 | 1088 balls assigned; mux, domain, duplicate and header checks clean **against secondary sources**. `primary_source_checked` stays `false` until the RK3588 datasheet is checked |
| `stage1-pinmux-selftest.json` | `tools/neo_pinmux.py` | 1 | the checker caught every injected fault |
| `stage1-power-budget.json` | `tools/power_budget.py` | 1 | worst case within the approved 72 W input rating and every rail below its converter rating. Passes at 71.5 W after OI-PWR-11 |
| `stage3-generator-check.json` | `tools/gen_neo.py` | 3 | every footprint exists, every symbol pin has a pad, no duplicate references. Also lists every CONFIRM value and every PWR_FLAG net |
| `stage3-netlist-check.json` | `tools/check_netlist.py` | 3 | no split or single-pin nets, every SoC signal reaches another part, no driver conflicts, every power input driven |
| `stage3-decoupling-check.json` | `tools/check_decoupling.py` | 3 | each SoC rail has its planned caps; each IC supply net has a cap |
| `stage3-erc.json` | KiCad 9.0.3 `kicad-cli sch erc` via `tools/run_erc.sh` | 3 | 0 errors and 0 warnings, all rules |
| `stage3-erc-selftest.json` | `tools/erc_selftest.py` | 3 | ERC caught each injected fault, so the clean result above is real |
| `stage4-impedance.json` | `tools/zsolve.py` | 4 | every impedance target solved within 3 % at a width JLC can build (≥ 0.089 mm) on the proposed stack |
| `stage4-netclass-check.json` | `tools/check_netclasses.py` | 4 | every differential net is in a controlled class; every pattern matches a net |
| `stage5-drc-staging.json` | KiCad 9.0.3 `kicad-cli pcb drc --schematic-parity` | 5 | baseline only: rules and net classes load, schematic parity 0 (checked). Not a pass (parts unplaced, nothing routed) |
| `stage5-area-budget.json` | `tools/area_check.py` | 5 | information: courtyard area of every footprint against the outline (68 % of two sides) |
| `stage6-ddrcheck-staging.json` | `tools/ddrcheck_kicad.py` | 6 | LPDDR5 length groups measured against `tools/data/rk3588_lpddr5_rules.json`. Today: 272 checks, nothing routed, every limit null (blocked) |
| `stage5-placement.json` | `tools/place_neo.py` | 5 | placement summary: 1017/1017 placed, top 323, bottom 694, failed 0; 47 SoC decaps via-aligned; brand silk position |
| `stage5-drc-placement.json` | KiCad 9.0.3 `kicad-cli pcb drc --schematic-parity` | 5 | placed board: 0 errors, 3 silk warnings, parity 0 |
| `stage5-decap-distance.json` | `tools/decap_distance.py` | 5 | failed: 526 decoupling caps, 82 beyond our guideline (76 at U400), OI-LAY-04 |
| `stage5-placement-top.png`, `stage5-placement-bottom-mirrored.png` | KiCad PDF export, rendered | 5 | placement images (v1; v2 moved only bottom decaps under the SoC) |
| `stage6-prep.json` | `tools/route_neo.py prep` | 6 | planes, SoC fanout vias, 38 In4 power islands, 838 GND stitching vias |
| `stage6-drc.json` | `tools/route_neo.py report` | 6 | failed: 0 errors, 222 warnings (199 dangling fanout vias, 17 dangling autorouter stubs), unconnected 499 shown (capped), parity 0 |
| `stage6-unrouted.json` | `tools/unrouted.py` | 6 | true unrouted count from the connectivity engine: 928 (19 December); per class for nets without zones; DDR class 150 |
| `stage6-ddrcheck.json` | `tools/ddrcheck_kicad.py` | 6 | failed: 272 checks, none routed |
| `stage6-autoroute-attempts.json` | Freerouting 1.9.0 and 2.1.0 | 6 | every autorouter attempt, its limit and exit code; none produced copper |
| `stage6-route-classes.json` | Freerouting 1.9.0, one class per run, `pcbnew` import | 6 | class-by-class autoroute steps, times and unrouted after each: 1754 to 928; routability study only (OI-LAY-06) |
| `stage6-plane-pads.json` | `tools/plane_pads.py` | 6 | failed: 123 SMD pads on GND or power-island nets with no via path to their plane (OI-LAY-07) |
| `stage6-lp5-ballmap-check.json` | `tools/check_lp5_ballmap.py` | 6 | passed: LPDDR5 315-ball map against the Antmicro footprint (secondary source), 315/315 on U500 and U501; Micron drawing still open (OI-SRC-07) |
| `stage5-dram-decaps.json` | `tools/place_dram_decaps.py` | 5 | after the real LPDDR5 footprint: 84 parts lifted off the DRAM ball fields, 49 via-aligned, 35 moved, 0 failed |
| `bom-margin-model.json`, `bom-margin-model-lean.json` | `tools/margin_model.py` | 7 | estimate only: COGS and 30% gross-margin prices for 8 GB, 16 GB and Neo AI at 1k / 10k, memory $10 and $20/GB |
| `stage8-gate-drc.json`, `stage8-gate-ddrcheck.json` | `tools/fab_package.sh --gate` | 8 | the fab gate's own DRC and ddrcheck runs. Today the gate refuses |
| `stage9-dts-compile.json` | `tools/build_dts.sh` | 9 | board DT compiles with cpp + dtc 1.7.2 against Linux v7.2.11 and U-Boot v2026.10 `dts/upstream`, with no warning beyond those of the ROCK 5B reference |
| `stage9-kconfig-check.json` | `tools/check_kconfig.py` | 9 | every symbol in `firmware/linux/vayu-neo.config` exists in Linux v7.2.11 |
| `stage9-uboot-build.json` | `firmware/build.sh uboot` | 9 | U-Boot v2026.10 with the rkbin LPDDR5 TPL and BL31 builds with 0 errors; hashes of the loaders and blobs |
| `stage9-kernel-build.json` | `firmware/build.sh kernel` | 9 | kernel and modules build; no fragment symbol lost in olddefconfig; `dtbs_check` messages listed |
