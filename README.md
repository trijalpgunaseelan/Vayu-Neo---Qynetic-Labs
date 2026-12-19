# Vayu Neo

Hardware design package for Vayu Neo: a chip-down Rockchip RK3588 single-board computer, 100 × 72 mm (Pico-ITX), 8 or 16 GB LPDDR5, one M.2 AI slot, one M.2 NVMe slot, 2.5GbE and Wi-Fi 6E.

**Revision:** A0 · **Updated:** 14 December 2026 · **Stage:** schematic checks pass; stack-up ready for JLC; layout blocked on Rockchip documents and two decisions (see `docs/06-open-items.md`).

Specifications and pricing are indicative and evolve through development and certification.

## Requirements

- KiCad 9 and `kicad-cli` 9.0.3 or later. On a host with an older KiCad, `tools/kicad9_chroot.sh` runs KiCad 9 from an Ubuntu 25.10 chroot (default `/opt/questing`).
- Python 3.10 or later for `tools/`
- For `firmware/`: Docker (arm64 native, or x86 with `aarch64-linux-gnu-gcc`)

## Stage status

A stage is done only when its check output shows a pass; the output is pasted in each stage document and saved in `docs/evidence/`.

| Stage | Deliverable | Status | Check output |
|---|---|---|---|
| 1 | Architecture pack | draft done; checks pass against secondary sources; Rockchip confirmation open | `passed  pinmux  1088 balls, 124 GPIOs planned, 0 errors, 1 domain CONFIRMs` |
| 2 | Library | done for the schematic; vendor datasheet checks open (OI-SRC-06) | `docs/10-library-sourcing.md` |
| 3 | Schematic | **checks pass**; not signed off: 92 values marked CONFIRM | `passed  erc  kicad 9.0.3, 13 sheets, 0 errors, 0 warnings`; `passed  netlist  1017 components, 1125 nets, 0 errors`; `passed  decoupling  25 SoC rails, 277 SoC caps, 0 errors` |
| 4 | Stack-up and rules | **ready for JLC**; the request is drafted, not sent | `passed  zsolve  12 targets solved on the proposed stack, 0 outside 3 % or below 0.089 mm`; `passed  netclass  1117 nets` |
| 5 | Placement | **done**: 1017/1017 placed, courtyards clear, DRC 0 errors, parity 0; real LPDDR5 315-ball footprint (16 December); decap distance 89 of 526 over guideline (OI-LAY-04) | `passed  place  DRAM shift 0.0 mm; lifted 84, via-aligned 49, moved 35, failed 0 []` |
| 6 | Routing | **not passed**: six net classes autorouted one at a time as a routability study (docs/07 section 4b); high-speed pairs need hand routing (OI-LAY-06), power pours (OI-LAY-07), LPDDR5 waits for the Rockchip table (OI-SRC-02) | `FAILED  drc  errors 0, warnings 222, unconnected 499, parity 0`; 928 unrouted; `failed  ddrcheck  272 checks, 0 DDR nets measured` |
| 7 | Verification and BOM | **blocked**: 118 BOM lines need an MPN or CONFIRM value; no prices (OI-SRC-06) | `info  bom  173 lines, 994 placed parts` |
| 8 | Fab package | **blocked**: script ready, gate refuses | `failed  fab  gate not met: no fab files written` |
| 9 | Bring-up and test | firmware builds (U-Boot, kernel, dtbs_check); self-test, factory test (under 180 s) and 72 h burn-in written; nothing run on hardware | `passed  dts …`; `passed  u-boot  U-Boot SPL 2026.10 …, 0 errors` |
| 10 | Benchmark vs Jetson Orin Nano | plan and report tool ready; no numbers until boards exist | `passed  bench-report  selftest: metrics and 2 injected faults` |

## What is in this repo

| Path | Contents |
|---|---|
| [`docs/01-specification.md`](docs/01-specification.md) | Specification, with the Stage 1 changes marked |
| [`docs/02-architecture.md`](docs/02-architecture.md) | Block diagram, lane map, interface allocation, clock, reset and boot |
| [`docs/03-power.md`](docs/03-power.md) | Power tree, rail budget, sequencing, protection |
| [`docs/04-stackup-rules.md`](docs/04-stackup-rules.md) | 8-layer stack-up, impedance solve, net classes, design rules, JLC request |
| [`docs/05-bringup-validation.md`](docs/05-bringup-validation.md) | EVT / DVT plan, factory test, 72 h burn-in, device-tree notes |
| [`docs/06-open-items.md`](docs/06-open-items.md) | Blockers, decisions and vendor questions, with owners |
| [`docs/07-layout-status.md`](docs/07-layout-status.md) | Stages 5 to 8: state, floorplan, routing approach, BOM, fab package |
| [`docs/08-soc-pinmux.md`](docs/08-soc-pinmux.md) | RK3588 pinmux and IO domains (generated) |
| [`docs/10-library-sourcing.md`](docs/10-library-sourcing.md) | Library, parts and sources |
| [`docs/11-schematic.md`](docs/11-schematic.md) | Schematic, check results, review checklist, CONFIRM list |
| [`docs/12-benchmark-plan.md`](docs/12-benchmark-plan.md) | Benchmark plan vs Jetson Orin Nano |
| [`docs/13-neo-ai-bundle.md`](docs/13-neo-ai-bundle.md) | Neo AI bundle: M.2 accelerator comparison and recommendation |
| [`docs/14-lpddr5-layout-review.md`](docs/14-lpddr5-layout-review.md) | LPDDR5 64-bit layout review checklist and Rockchip request |
| [`docs/15-second-display.md`](docs/15-second-display.md) | Second display output: fit check on the placed board, options |
| [`docs/16-bom-margin-model.md`](docs/16-bom-margin-model.md) | BOM and gross-margin model, 8 GB, 16 GB, Neo AI at 1k / 10k |
| [`docs/17-competitive-benchmark-plan.md`](docs/17-competitive-benchmark-plan.md) | Benchmark plan vs ROCK 5B+, Pi 5 + AI HAT+, Jetson Orin Nano Super |
| [`docs/18-launch-plan-q2-2027.md`](docs/18-launch-plan-q2-2027.md) | Launch plan: first articles, bring-up, burn-in, certification, pilots |
| [`docs/evidence/`](docs/evidence/) | Every check result as JSON, with an index |
| [`hardware/kicad/`](hardware/kicad/) | KiCad 9 project: generated schematic (12 sheets), board file, rules, libraries |
| [`hardware/output/`](hardware/output/) | Schematic PDF |
| [`hardware/bom/`](hardware/bom/) | BOM CSV |
| [`hardware/fab/`](hardware/fab/) | JLC stack-up request and impedance table |
| [`hardware/pinmux/`](hardware/pinmux/) | Pinmux sheet, one row per ball (1088) |
| [`firmware/`](firmware/) | Board device tree, U-Boot and kernel build, self-test, factory test, burn-in |
| [`tools/`](tools/) | Generators and checks (each prints `<status>  <subsystem>  <message>`) |
| [`archive/`](archive/) | Backups taken before bulk edits and replaced board files |

## Quick start

Regenerate the schematic and run the Stage 3 checks:

```bash
python3 tools/gen_neo.py
```

```bash
tools/kicad9_chroot.sh kicad-cli sch export netlist -o hardware/kicad/vayu-neo.net hardware/kicad/vayu-neo.kicad_sch
```

```bash
python3 tools/check_netlist.py hardware/kicad/vayu-neo.net --flags docs/evidence/stage3-generator-check.json --json docs/evidence/stage3-netlist-check.json
```

```bash
tools/run_erc.sh
```

Check the fab gate (it refuses until routing and the BOM are complete):

```bash
tools/fab_package.sh --gate
```

Compile the board device tree against a kernel tree:

```bash
KERNEL=/path/to/linux tools/build_dts.sh
```

Build the firmware:

```bash
docker build -t vayu-build firmware/
```

```bash
docker run --rm --privileged -v "$PWD/firmware:/src:ro" -v "$HOME/vayu-sw/build:/work" vayu-build /src/build.sh
```

## Support

Chennai, India | contact@qyneticlabs.com | +91 92174 21779 | qyneticlabs.com

## Licence

© 2026 Qynetic Labs Private Limited. All rights reserved. Rockchip is a trademark of Rockchip Electronics Co., Ltd. NVIDIA and Jetson are trademarks of NVIDIA Corporation.
