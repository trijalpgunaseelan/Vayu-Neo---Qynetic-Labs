# tools/data — provenance

These files were copied unchanged from the Vayu Ultra repository (`tools/data/`, commit `dcb784b`) on 13 December 2026. None of them is a Rockchip primary document.

| File | SHA-256 | What it is | Origin |
|---|---|---|---|
| `rk3588_balls.json` | `a85f60b2ff243fcf5d85ee89563494d96d2e220dbd4e7effe76ad409753060c4` | 1088 balls → Rockchip pin name | Extracted from the public Radxa ROCK 5B+ v1.2 schematic, pages 4–13, by word geometry (see Ultra `tools/gen_rk3588.py`) |
| `rk3588_kernel_mux.json` | `49e4b3f22e36d182b96253c9ae2ea393f9dc8c9f49c19e35e18cec4595c48f39` | pinctrl group → (function, GPIO, mux) | Linux `rk3588-base-pinctrl.dtsi` |
| `lpddr5_map.json` | `e1e59cbdf43efaa92b98383c7248161e642379341be08c6f9e10d24ac684cba8` | LPDDR5 package ball → pin name and SoC net, CH0/CH1 | ROCK 5B+ page 14. **Changed 16 December 2026** (old file: `archive/lpddr5_map.json.bak-2026-12-16`, SHA-256 `05844a62…`): A6 corrected from "VDDQ_DDR_S0" (a net label read as a pin name) to VDD2L_2, per ROCK 5B+ v1.21 page 14 and Antmicro; RFU_0..3 added at J4, J6, P1, P15; 17 wrong SoC-net labels on supply balls cleared (never used by the generator). Checked by `tools/check_lp5_ballmap.py`: 315/315 balls agree with Antmicro |
| `rk3588_symbol.kicad_sym_fragment` | `65302d49009dd89848af3bb0607f9161a4fec71f5372d564a736e85a9ae4f7ed` | RK3588 KiCad symbol, 1088 pins in units | Vayu Ultra `tools/data/`; ball map as above. Supply pins are re-typed power_in at load time by `neo_sheets_core.soc_fragment()`; the file itself is unchanged |
| `emmc_balls.json` | `26203a0011231de76e1a5f64d8a11e814aa33170d4a20ca5cf81628f6a90d102` | eMMC BGA-153 ball → signal | Vayu Ultra; ROCK 5B+ page 21 |

## Primary sources fetched for Vayu Neo

| File | SHA-256 | What it is | Origin |
|---|---|---|---|
| `sources/rpi-camera-pinouts.adoc` | `65d4922a9bc9e77bce76b15edce59c603a75a1891182e0ecb1f1d591663b73a4` | Raspberry Pi 15-pin and 22-pin camera/display connector pinouts | `raw.githubusercontent.com/raspberrypi/documentation/master/documentation/asciidoc/accessories/camera/pinouts.adoc`, fetched 13 December 2026 |
| `sources/rpi-sbc-models.adoc` | `c51d726e0f1396cded56209cbe4e835466c30defd6f7d0aab039ad5c86b1af49` | Raspberry Pi 5 connector list (two combined 4-lane CSI/DSI ports) | same repository, `computers/raspberry-pi` model page, fetched 13 December 2026 |

## LPDDR5 package sources (16 December 2026)

| File | SHA-256 | What it is | Origin |
|---|---|---|---|
| `sources/antmicro-lpddr5-315-pinfunctions.json` | `8d8b466e49fc1121cc596e8395057d752a5f301210c0d278ad7a0f93fa01bdc7` | 315 ball → pin function of Micron MT62F1G32D4DR-031 WT:B | Read from the footprint pads of `github.com/antmicro/lpddr5-testbed` (Apache-2.0), `lpddr5-testbed.kicad_pcb`, U1 |
| ROCK 5B+ v1.21 schematic | not stored | names the shipping part: Micron MT62F1G32D4DS-031 WT (4 GB), page 14 | `dl.radxa.com/rock5/5b+/docs/hw/radxa_rock_5b%2B_schematic_v1.21.pdf`, fetched 16 December 2026 |

Neither is the Micron datasheet. The footprint (`tools/gen_lp5_footprint.py`) takes Antmicro's grid (15 × 21, 0.8 × 0.7 mm, 0.41 mm pads, 12.4 × 15.0 mm body); the body size matches Micron's published 315-ball listing. Pad size and the DS vs DR package code stay [CONFIRM] until the Micron package drawing is read (OI-SRC-07). The Micron PDFs on Mouser return a bot check to this build host; Farnell, DigiKey media and LCSC datasheet hosts are blocked by the network policy.

## Footprints and symbols from KiCad 10 libraries

| Item | Origin | Change |
|---|---|---|
| `hardware/kicad/vayu.pretty/Everest_QFN-28-1EP_4x4mm_P0.45mm_EP2.6x2.6mm.kicad_mod` | `kicad-footprints` commit `eccfd9e` | down-converted to KiCad 7 format (version 20221018; fp_text for Reference/Value; KiCad 10-only fields removed). Pads and geometry unchanged |
| ES8388 and HUSB238 symbols in `tools/neo_parts.py` | `kicad-symbols` (KiCad 10) pin tables | rebuilt as custom symbols; pin numbers and names unchanged |

Check each file against the RK3588 datasheet ball map (OI-SRC-01) before schematic freeze. If a value changes, archive the old file under `archive/` and record the change here.
