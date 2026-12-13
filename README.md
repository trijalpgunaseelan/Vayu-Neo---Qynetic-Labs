# Vayu Neo

Hardware design package for Vayu Neo: a chip-down Rockchip RK3588 single-board computer, 100 × 72 mm (Pico-ITX), 8 or 16 GB LPDDR5, one M.2 AI slot, one M.2 NVMe slot, 2.5GbE and Wi-Fi 6E.

**Revision:** A0 · **Updated:** 13 December 2026 · **Stage:** 1 of 10 (architecture pack), waiting for review.

Specifications and pricing are indicative and evolve through development and certification.

## Requirements

- KiCad 9 and `kicad-cli` (from Stage 2)
- Python 3.10 or later for `tools/`

## Stage status

| Stage | Deliverable | Status |
|---|---|---|
| 1 | Architecture pack: pinmux, lane map, power tree, clock tree, boot straps | draft done; checks pass against secondary sources; **blocked on Rockchip documents** (see `docs/06-open-items.md`) |
| 2 | Library | not started |
| 3 | Schematic | not started |
| 4 | Stack-up and rules | not started |
| 5 | Placement | not started |
| 6 | Routing | not started |
| 7 | Verification report | not started |
| 8 | Fab package | not started |
| 9 | Bring-up and test plan | not started |
| 10 | Benchmark plan vs Jetson Orin Nano | not started |

## What is in this repo

| Path | Contents |
|---|---|
| [`docs/01-specification.md`](docs/01-specification.md) | Specification, with the Stage 1 changes marked |
| [`docs/02-architecture.md`](docs/02-architecture.md) | Block diagram, PCIe and USB lane map, interface allocation, clock tree, reset tree, boot straps, conflicts |
| [`docs/03-power.md`](docs/03-power.md) | Power tree, rail budget, SoC rail map, sequencing, protection |
| [`docs/06-open-items.md`](docs/06-open-items.md) | Blockers, decisions and vendor questions, with owners |
| [`docs/08-soc-pinmux.md`](docs/08-soc-pinmux.md) | RK3588 pinmux and IO domains (generated) |
| [`docs/evidence/`](docs/evidence/) | Check results as JSON |
| [`hardware/pinmux/vayu-neo-rk3588-pinmux.csv`](hardware/pinmux/vayu-neo-rk3588-pinmux.csv) | Pinmux sheet, one row per ball (1088) |
| [`tools/neo_pinmux.py`](tools/neo_pinmux.py) | Pinmux plan, generator and checker |
| [`tools/power_budget.py`](tools/power_budget.py) | Power budget, source of the tables in `docs/03-power.md` |
| [`tools/data/`](tools/data/) | Ball map and kernel mux table, with provenance |

## Quick start

Regenerate and check the pinmux:

```bash
python3 tools/neo_pinmux.py
```

Recompute the power budget:

```bash
python3 tools/power_budget.py
```

## Support

contact@qyneticlabs.com

## Licence

© 2026 Qynetic Labs Private Limited. All rights reserved. Rockchip is a trademark of Rockchip Electronics Co., Ltd. NVIDIA and Jetson are trademarks of NVIDIA Corporation.
