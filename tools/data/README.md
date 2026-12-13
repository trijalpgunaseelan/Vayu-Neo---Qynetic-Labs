# tools/data — provenance

These files were copied unchanged from the Vayu Ultra repository (`tools/data/`, commit `dcb784b`) on 13 December 2026. None of them is a Rockchip primary document.

| File | SHA-256 | What it is | Origin |
|---|---|---|---|
| `rk3588_balls.json` | `a85f60b2ff243fcf5d85ee89563494d96d2e220dbd4e7effe76ad409753060c4` | 1088 balls → Rockchip pin name | Extracted from the public Radxa ROCK 5B+ v1.2 schematic, pages 4–13, by word geometry (see Ultra `tools/gen_rk3588.py`) |
| `rk3588_kernel_mux.json` | `49e4b3f22e36d182b96253c9ae2ea393f9dc8c9f49c19e35e18cec4595c48f39` | pinctrl group → (function, GPIO, mux) | Linux `rk3588-base-pinctrl.dtsi` |
| `lpddr5_map.json` | `05844a626c6454fb24a94678c9cc1d4c72263ef27d12d1f3f15835de3964d7ba` | LPDDR5 package ball → SoC net, CH0/CH1 | ROCK 5B+ page 14. Placeholder until the AVL part is chosen |

Check each file against the RK3588 datasheet ball map (OI-SRC-01) before schematic freeze. If a value changes, archive the old file under `archive/` and record the change here.
