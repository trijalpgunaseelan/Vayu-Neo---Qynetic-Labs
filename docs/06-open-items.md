# Vayu Neo — Open items (Rev A0)

Running list of blockers. Updated 13 December 2026, end of Stage 1 (fixes C-01 to C-06 approved; Rockchip documents on their way). Owner is who must answer. A stage gate can't close while one of its blockers is open.

## Blocking Stage 1 sign-off

| ID | Item | Owner | Blocks | Status |
|---|---|---|---|---|
| OI-SRC-01 | **Rockchip RK3588 datasheet** (ball map, IO-domain table, power table, package drawing) | Rockchip, via distributor (NDA); you to supply | every ball and domain in `08-soc-pinmux.md` | open |
| OI-SRC-02 | **RK3588 hardware design guide** (decoupling, unused-pin handling, layout rules incl. LPDDR5) | Rockchip | Stages 1, 3, 6 | open |
| OI-SRC-03 | **RK3588 EVB schematic and layout** (power tree, PCIe refclk, DDR placement) | Rockchip | Stages 1, 3, 5, 6 | open |
| OI-SRC-04 | **RK3588 DRAM support list** (LPDDR5 8 GB and 16 GB, 2 packages) | Rockchip | DRAM part, footprint, `ddrcheck` table | open |
| OI-SRC-05 | Get the documents above into a place this session can read (repo, attached Mac folder, or allowed host) | you | reading the documents above | in progress: documents coming |

## Decisions for you

| ID | Decision | Recommendation | Ref | Status |
|---|---|---|---|---|
| OI-DEC-07 | Camera and DSI connectors use the Raspberry Pi 5 22-pin layout, 3.3 V I2C | yes | `02-architecture.md` §9 | open |
| OI-PWR-11 | Worst case 72.6 W is 0.6 W over the approved 72 W input rating: (a) 40-pin 5 V allowance 300 mA, (b) rate input 7 A, (c) accept | (a) | `03-power.md` §2 | open |

## Closed decisions

| ID | Decision | Ref | Closed |
|---|---|---|---|
| OI-DEC-01 | 4-port USB 2.0 hub on HOST0 | C-01 | approved 13 December 2026 |
| OI-DEC-02 | Two USB-C connectors: power-only HUSB238 + data/DP/OTG with FUSB302B | C-02 | approved 13 December 2026 |
| OI-DEC-03 | Input path rated 6 A at 12 V; recommended adapter 12 V / 5 A or 65 W PD | C-03 | approved 13 December 2026 |
| OI-DEC-04 | HUSB238 requests 15 V | C-04 | approved 13 December 2026 |
| OI-DEC-05 | Second GbE not fitted at A0; GMAC0 pins reserved | C-05 | approved 13 December 2026 |
| OI-DEC-06 | One 3.3 V buck per M.2 slot (3V3_AI, 3V3_NVME) | C-06 | approved 13 December 2026 |

## Rockchip questions (FAE)

| ID | Question | Ref |
|---|---|---|
| OI-PMX-01 | IO domain of GPIO1_D3–D5, GPIO2_A6–C5, GPIO4_C2–C6 and GPIO0_A0 | C-09 |
| OI-PMX-02 | PCIe 3.0 2×2: confirm PHY port 0 lanes → pcie3x4 controller and port 1 → pcie3x2; both PORTx_REF_CLK inputs needed? | §2 |
| OI-PMX-03 | Combo PHY 0/1/2 → controller pairing (pcie2x1l2 / l0 / l1) | §2 |
| OI-PMX-04 | Treatment of unused PHYs: HDMI TX1, HDMI RX, DC-PHY1, DC-PHY0 RX, CSI CLK1 (supplies powered or not, signal balls NC or terminated) | `08` |
| OI-PMX-05 | TSADC_SHUT target pin on RK806, and `tsadc_shut` (mux 2) vs `tsadc_shut_org` (mux 1) | C-10 |
| OI-PMX-06 | HDMI_TX0_SBDP/N use in HDMI 2.1 mode | `08` |
| OI-PMX-07 | One DDR reset for both packages (DDR_CH0_RESET_A) acceptable? | §6 |
| OI-CLK-01 | PCIe 3.0 refclk: external generator or SoC; EVB part number | C-08 |
| OI-CLK-02 | 32.768 kHz sleep clock source on the EVB | §5 |
| OI-CLK-03 | 24 MHz crystal specification | §5 |
| OI-BOOT-01 | Boot ROM probe order; FSPI M2 supported for boot; MaskROM entry via SARADC_VIN1_KEY/RECOVERY | §7 |
| OI-PWR-01 | RK3588 per-rail maximum currents (power table) | `03` §3 |
| OI-PWR-02 | RK806-1 channel ratings, RK860 rating, RK806 OTP variant | `03` §3 |
| OI-PWR-04 | RK806 power-on sequence and RK860 enable order | `03` §4 |
| OI-PWR-06 | RK8602/RK8603 vs RK860-2/RK860-3: orderable MPN; I2C addresses on I2C0/I2C1 | C-07 |
| OI-PWR-07 | CPU BIG0/BIG1 MEM supply: separate filtered rail or tied to the core rail | C-10 |
| OI-PWR-08 | RK806 pin 16 as SPI MISO | C-11 |

## Other vendors

| ID | Item | Owner |
|---|---|---|
| OI-HAI-01 | Hailo-8L M.2 lane width (×2?), peak 3.3 V current, India pricing and MOQ | Hailo |
| OI-AXL-01 | Axelera Metis M.2 behaviour at Gen3 ×2 | Axelera |
| OI-INT-01 | AX210 3.3 V peak current; SUSCLK needed? | Intel datasheet |
| OI-PWR-03 | Replace the nine EST loads in `tools/power_budget.py` with datasheet values (DRAM, eMMC, RTL8125BG, AX210, cameras, fan, misc) | Stage 2 datasheets |
| OI-PWR-05 | 3.3 V / 3 A eFuse part and datasheet | Stage 2 |
| OI-PWR-09 | HUSB238 VSET/ISET resistor values for 15 V / 3 A | Hynetic datasheet |
| OI-PWR-10 | 12 V barrel jack rated at least 6 A (many 5.5 × 2.1 mm jacks are rated far lower) | Stage 2 |
| OI-MECH-01 | Pico-ITX mounting-hole positions from the official drawing | you / Stage 5 |
| OI-MECH-02 | Raspberry Pi 5 22-pin CSI/DSI connector pinout from the RPi 5 schematic | Stage 2 |
| OI-FAB-01 | 8-layer HDI stack-up and impedance table | the fab, Stage 4 |

## Cross-repository findings (Vayu Ultra not modified)

| ID | Finding | Owner |
|---|---|---|
| OI-X-01 | Ultra `rk3588_gpio_plan.json` gives GPIO0_A1 `tsadc_shut` mux 1; the kernel table says mux 2 (`tsadc_shut_org` is mux 1) | you, for Ultra |
| OI-X-02 | Ultra sheet 03 creates VDD_CPU_BIG1_MEM_S0 behind a ferrite; sheet 04 ties the BIG1_MEM balls to VDD_CPU_BIG1_S0, so the MEM net has no SoC load | you, for Ultra |
