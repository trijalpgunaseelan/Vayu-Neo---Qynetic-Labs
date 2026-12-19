# Vayu Neo — Open items (Rev A0)

Running list of blockers. Updated 13 December 2026, end of Stage 1 (fixes C-01 to C-06 approved; Rockchip documents on their way). Owner is who must answer. A stage gate can't close while one of its blockers is open.

## Blocking sign-off (Stages 1 to 3, and placement)

| ID | Item | Owner | Blocks | Status |
|---|---|---|---|---|
| OI-SRC-01 | **Rockchip RK3588 datasheet** (ball map, IO-domain table, power table, package drawing) | Rockchip, via distributor (NDA); you to supply | every ball and domain in `08-soc-pinmux.md` | open |
| OI-SRC-02 | **RK3588 hardware design guide** (decoupling, unused-pin handling, layout rules incl. LPDDR5) | Rockchip | Stages 1, 3, 6 | open |
| OI-SRC-03 | **RK3588 EVB schematic and layout** (power tree, PCIe refclk, DDR placement) | Rockchip | Stages 1, 3, 5, 6 | open |
| OI-SRC-04 | **RK3588 DRAM support list** (LPDDR5 8 GB and 16 GB, 2 packages) | Rockchip | DRAM part, footprint, `ddrcheck` table | open |
| OI-SRC-06 | Vendor datasheet hosts and LCSC/Mouser return 403 through the build proxy. Allow them, or drop datasheet PDFs and LCSC/Mouser cart exports into `tools/data/` | you | every datasheet CONFIRM, BOM alternates and Rs. prices | open |
| OI-SRC-07 | LPDDR5 footprint: **real footprint in since 16 December 2026** (`LPDDR5_FBGA-315_12.4x15mm_P0.8x0.7mm`, Antmicro geometry, ball map 315/315 against Antmicro). Still open: read the Micron MT62F 315-ball package drawing for pad size and DS vs DR package code; confirm MT62F1G32D4DS-031 WT (ROCK 5B+ part) and a 16 GB part on the Rockchip AVL (OI-SRC-04) | you (Micron PDF or allow www.farnell.com), Rockchip | DDR routing can start; Gerber release | partly closed |
| OI-SRC-05 | Get the documents above into a place this session can read (repo, attached Mac folder, or allowed host) | you | reading the documents above | in progress: documents coming |

## Decisions for you

| ID | Decision | Recommendation | Ref | Status |
|---|---|---|---|---|
| OI-DEC-12 | Send the JLC stack-up request (`hardware/fab/JLC-stackup-request.md`, `JLC-impedance-requirements.csv`) | send it now; it is the longest lead item after Rockchip | `04` §6 | open |
| OI-DEC-13 | Second display: keep A0 (HDMI + USB-C DP + DSI), or add micro-HDMI from TX1 (B), or swap the USB 2.0 stack for a full HDMI (C); decide before Stage 6 routing | A0 now; B or C only with your approval | `15` §4–5 | open |
| OI-DEC-14 | Prices: today's and recommended prices do not reach 30% gross margin in the model; Wi-Fi card in base SKU, enclosure, eMMC per SKU, a 4 GB SKU, exchange rate, channel margin | set prices from quotes | `16` §4–6 | open |
| OI-DEC-15 | Neo AI bundle: Vayu Neo 8 GB + Hailo-8 M.2 at Rs. 44,999 (design target); RK1828 card evaluated as an LLM option | approve and order 2 Hailo-8 and 2 RK1828 cards | `13` §4 | open |
| OI-DEC-16 | Launch: Q2 2027 holds A0/A1 and three paid pilots; general availability Q3 2027 (est.) | accept the revised target | `18` §1–2 | open |

## Closed decisions

| ID | Decision | Ref | Closed |
|---|---|---|---|
| OI-DEC-01 | 4-port USB 2.0 hub on HOST0 | C-01 | approved 13 December 2026 |
| OI-DEC-02 | Two USB-C connectors: power-only HUSB238 + data/DP/OTG with FUSB302B | C-02 | approved 13 December 2026 |
| OI-DEC-03 | Input path rated 6 A at 12 V; recommended adapter 12 V / 5 A or 65 W PD | C-03 | approved 13 December 2026 |
| OI-DEC-04 | HUSB238 requests 15 V | C-04 | approved 13 December 2026 |
| OI-DEC-05 | Second GbE not fitted at A0; GMAC0 pins reserved | C-05 | approved 13 December 2026 |
| OI-DEC-06 | One 3.3 V buck per M.2 slot (3V3_AI, 3V3_NVME) | C-06 | approved 13 December 2026 |
| OI-DEC-07 | Camera and DSI connectors use the Raspberry Pi 5 22-pin layout, 3.3 V I2C | `02` §9 | approved 13 December 2026 |
| OI-DEC-08 | Codec ES8388 in place of ES8316 (same class; ES8316 has no library data or reachable datasheet) | `10` §3 | decided 13 December 2026 under your "best decisions" instruction; reversible until layout |
| OI-DEC-09 | M.2 slot protection AP22816 current-limited switch until a 3 A eFuse datasheet is available | `10` §3 | decided 13 December 2026; see OI-PWR-05 |
| OI-DEC-11 | Both M.2 2280 slots (AI J700, NVMe J701) on the bottom side; the case floor is the AI-card heat sink, through a thermal pad on the card's component face | `07` §3 | approved 14 December 2026 |
| OI-DEC-10 | NOR-disable jumper pulls FSPI_CLK low through 22 Ω (ROCK 5B+), not CS0 high | `02` §7 | decided 13 December 2026 |
| OI-PWR-11 | 40-pin 5 V allowance 300 mA; worst case 71.5 W inside the 72 W rating | `03` §2 | approved 13 December 2026 |

## Rockchip questions (FAE)

| ID | Question | Ref |
|---|---|---|
| OI-PMX-01 | IO domain of GPIO1_D3–D5, GPIO2_A6–C5, GPIO4_C2–C6 and GPIO0_A0 | C-09 |
| OI-PMX-02 | PCIe 3.0 2×2: confirm PHY port 0 lanes → pcie3x4 controller and port 1 → pcie3x2; both PORTx_REF_CLK inputs needed? | §2 |
| OI-PMX-03 | Combo PHY 0/1/2 → controller pairing (pcie2x1l2 / l0 / l1). **Answered from a secondary source, 14 December 2026:** mainline Linux v7.2.11 `rk3588-base.dtsi` / `rk3588-extra.dtsi` wire combphy0_ps → pcie2x1l2, combphy1_ps → pcie2x1l0, combphy2_psu → usb_host2_xhci; the board DT compiles on that basis. Rockchip to confirm against the datasheet | §2 |
| OI-PMX-04 | Treatment of unused PHYs: HDMI TX1, HDMI RX, DC-PHY1, DC-PHY0 RX, CSI CLK1 (supplies powered or not, signal balls NC or terminated) | `08` |
| OI-PMX-05 | TSADC_SHUT target pin on RK806, and `tsadc_shut` (mux 2) vs `tsadc_shut_org` (mux 1) | C-10 |
| OI-PMX-06 | HDMI_TX0_SBDP/N use in HDMI 2.1 mode | `08` |
| OI-PMX-07 | One DDR reset for both packages (DDR_CH0_RESET_A) acceptable? | §6 |
| OI-CLK-01 | PCIe 3.0 refclk: external generator or SoC; EVB part number. Supporting evidence: the mainline ROCK 5 ITX tree splits the PCIe 3.0 PHY 2×2 with `rx-common-refclk-mode = <0 0 0 0>` and an external clock generator, as Vayu Neo does with the 9FGV0841 | C-08 |
| OI-CLK-02 | 32.768 kHz sleep clock source on the EVB | §5 |
| OI-CLK-03 | 24 MHz crystal specification | §5 |
| OI-BOOT-01 | Boot ROM probe order; FSPI M2 supported for boot; MaskROM entry via SARADC_VIN1_KEY/RECOVERY. Also: which SARADC channel reads that ball (the board DT uses channel 1, as the RK3588 EVB1 tree) | §7 |
| OI-PWR-01 | RK3588 per-rail maximum currents (power table) | `03` §3 |
| OI-PWR-02 | RK806-1 channel ratings, RK860 rating, RK806 OTP variant | `03` §3 |
| OI-PWR-04 | RK806 power-on sequence and RK860 enable order | `03` §4 |
| OI-PWR-06 | RK8602/RK8603 vs RK860-2/RK860-3: orderable MPN; I2C addresses on I2C0/I2C1. The board DT uses the mainline ROCK 5B values (RK8602 big0 at I2C0 0x42, RK8603 big1 at I2C0 0x43, RK8602 NPU at I2C1 0x42) until Rockchip confirms | C-07 |
| OI-PWR-07 | CPU BIG0/BIG1 MEM supply: separate filtered rail or tied to the core rail | C-10 |
| OI-PWR-08 | RK806 pin 16 as SPI MISO | C-11 |
| OI-DDR-01 | Maximum LPDDR5 data rate for RK3588, 2 packages, 64-bit; does it differ for 8 GB vs 16 GB? (the brief assumes 5500 MT/s) | `14` §2 item 2 |
| OI-DDR-02 | Package pin-delay table for the RK3588 DDR balls | `14` §2 item 4 |
| OI-DDR-03 | IBIS models for the RK3588 DDR PHY and the AVL LPDDR5 parts | `14` §2 item 6 |
| OI-DDR-04 | DDR loader blob configuration: frequency, drive strength, ODT, Vref for our part; training log format | `14` §2 item 7 |
| OI-DDR-05 | LPDDR5 errata and the ship rate Rockchip uses on its EVB | `14` §2 item 9 |
| OI-DDR-06 | Rockchip DDR stress and eye-scan tools for RK3588 | `14` §2 item 10 |
| OI-DISP-01 | HDMI TX1 maximum trace length for HDMI 2.1 FRL; concurrent outputs (HDMI0 + DP0 + DSI) and DP alt-mode lane split | `15` §1, §4 |

## Other vendors

| ID | Item | Owner |
|---|---|---|
| OI-HAI-01 | Hailo-8L M.2 lane width (×2?), peak 3.3 V current, India pricing and MOQ | Hailo |
| OI-AXL-01 | Axelera Metis M.2 behaviour at Gen3 ×2 | Axelera |
| OI-INT-01 | AX210 3.3 V peak current; SUSCLK needed? | Intel datasheet |
| OI-PWR-03 | Replace the nine EST loads in `tools/power_budget.py` with datasheet values (DRAM, eMMC, RTL8125BG, AX210, cameras, fan, misc) | Stage 2 datasheets |
| OI-PWR-05 | 3.3 V / 3 A eFuse part and datasheet; until then AP22816AKEWT, whose 3 A limit is CONFIRM | Stage 2, Diodes datasheet |
| OI-PWR-09 | HUSB238 VSET/ISET resistor values for 15 V / 3 A | Hynetic datasheet |
| OI-PWR-10 | 12 V barrel jack rated at least 6 A (many 5.5 × 2.1 mm jacks are rated far lower) | Stage 2 |
| OI-MECH-01 | ~~Pico-ITX mounting-hole positions~~ **closed 15 December 2026**: H1–H4 use the Radxa ROCK 5B v1.41 pattern (93.15 × 49.00 mm, referenced to the front edge), measured from the Radxa dimension drawing. The SoC heat sink is a plate fastened through these four holes | done |
| OI-MECH-02 | ~~Raspberry Pi 5 22-pin CSI/DSI connector pinout~~ **closed 13 December 2026**: taken from the raspberrypi/documentation repo (`tools/data/sources/rpi-camera-pinouts.adoc`) | done |
| OI-MECH-03 | TE 2-1734839-2 contact side (top/bottom) must match the Pi 5 22-pin cable | TE drawing + a Pi 5 cable sample |
| OI-AUD-01 | ES8388 VREF/ADCVREF/VMID caps, 100 µF DC-block, mic-bias 2.2k/1k values (marked CONFIRM on sheet 11) | Everest datasheet |
| OI-AUD-02 | PJ31060-I pole order vs CTIA (T=L, R1=R, R2=GND, S=MIC) and tip-switch pin | jack drawing |
| OI-USB-01 | USB2514B straps (4× 10k), RBIAS 12k, 24 MHz crystal with 18 pF / 1 MΩ, VDD caps | Microchip datasheet |
| OI-PWR-12 | SMBJ22A clamp vs TPS56637 VIN absolute maximum; LM74700 VCAP value | TI, Littelfuse datasheets |
| OI-PWR-13 | TPS56637 EN rising threshold (sets the 100k/22k start voltage, about 6.7 V assumed) | TI datasheet |
| OI-PWR-14 | DMP3013SFV Vds and Id vs 20 V / 4.8 A on the PD path | Diodes datasheet |
| OI-ESD-01 | ESD part choice: 33 places use a "5 V, ≤ 0.5 pF, BTR04G02 class" placeholder; CC lines need VRWM ≥ 24 V | Stage 7 part selection |
| OI-ESD-02 | 40-pin header has no ESD. Add low-capacitance ESD on the user pins, or state the header is an internal port in the IEC 61000-4-2 test plan | us, Stage 7; you to agree the test plan |
| OI-HDMI-01 | HDMI +5 V (VD_TX_5V) has a Schottky but no current limit. Add a current-limited switch or PTC per the HDMI source +5 V requirement | HDMI spec clause, Stage 7 |
| OI-LED-01 | Status LED FET with Vgs(th) ≤ 1.0 V driven from 1.8 V GPIO (DMG2302U class) | Stage 7 part selection |
| OI-FAB-01 | 8-layer HDI stack-up and impedance table. Request drafted in `hardware/fab/JLC-stackup-request.md` with `JLC-impedance-requirements.csv`; **not sent** (OI-DEC-12) | the fab, Stage 4 |
| OI-LAY-01 | ~~Stock J900 footprint NPTH peg inside the 0.3 mm edge rule~~ **closed 15 December 2026**: measured gap 0.225 mm (vendor land pattern). A kicad_dru rule allows 0.2 mm inside J900 only; the board floor is 0.2 mm and the 0.3 mm rule still holds everywhere else. JLC must accept 0.2 mm NPTH-to-copper (OI-FAB-03) | done, fab check open |
| OI-FAB-03 | JLC NPTH-to-copper minimum: J900 vendor pattern needs 0.2 mm. Add to the JLC request (OI-DEC-12) | the fab |
| OI-MECH-06 | M.2 stand-off distance: 73.63 mm from the socket locating-hole line to the 2280 stand-off, measured on the Radxa ROCK 5B v1.41 bottom drawing (scale from the socket's 20.00 mm hole pitch); 2230 = 23.63 mm. [CONFIRM] against TE C-2199230 and the PCI-SIG M.2 card outline before fab | TE drawing, PCI-SIG spec |
| OI-MECH-07 | Stand-off hardware: H5/H6 (bottom cards) and H11 (top Key-E card) need SMT or press-fit stand-offs with blind threads, so no screw tip enters the other side's card shadow. SoC heat-sink plate needs a pedestal on the SoC and must clear J801's card and the tall top parts (XAL5030 3.1 mm, polymer caps 7.7 mm) | us (mechanical) |
| OI-LAY-04 | **Update 16 December 2026:** 89 of 526 over. Moving the bottom caps off the real LPDDR5 ball fields (they blocked 137 DRAM vias) pushed 35 SoC caps (VDD_VDENC, VDD_GPU, VDD_LOG and others) to 28–36 mm, because no closer free space exists on either side. Fix: blind microvias (OI-LAY-05) so caps can sit under the BGAs. Earlier text: | Decoupling placement (tools/decap_distance.py, guideline: 0201/0402 within 6 mm of a ball at the BGAs, 8 mm elsewhere, bulk 15 mm): 82 of 526 caps over, 76 of them SoC 0402/0603 caps pushed outside the ball field so the through via-in-pad fan-out can exit on the bottom. Needs a manual BGA decoupling pass with the Rockchip layout guide. The guideline itself is ours, not Rockchip's | us, Rockchip HDG (OI-SRC-03) |
| OI-LAY-05 | Through vias at a 0.65 mm BGA: every ball via exits on the bottom, which limits bottom-side decoupling to via-aligned 0201/0402 caps (47 placed so). Laser microvias (JLC question 5) would free the bottom under the SoC. Decide with the JLC answer | the fab, us |
| OI-LAY-06 | **Update 19 December 2026:** routing one net class per Freerouting run (others ignored with `-inc`, optimiser off with `-mt 0`) does finish on this host: USB_90, PCIE_100, DIFF_100, SE_50 and PWR routed in 8 to 35 min each (docs/07 section 4b, `docs/evidence/stage6-route-classes.json`). The caveat below stands: that copper shows routability only, and every high-speed pair must be rerouted by hand. Earlier text: | Autorouted copper is a routability study, not a fab layout: no length matching, no diff-pair coupling control, no return-path review. High-speed nets must be routed by hand with the Rockchip EVB as reference. Five Freerouting runs (1.9.0 and 2.1.0, up to 90 min) produced no copper on this 4-CPU host; low-speed fill needs a 16+ core host after hand routing (docs/07 section 4a) | us, Stage 6 |
| OI-LAY-07 | Autorouted PWR copper is 0.3 mm track (PWR class). Fine for enables, sense and low-current rails; not for DC input, VBUS, buck switch nodes and buck outputs above about 1 A. Those need pours sized from the power tree (docs/03) and IPC-2152 before Stage 6 can pass. Also: 123 SMD pads on plane nets (114 on SoC and DRAM rails, 9 GND) reach no via, because the In4 islands only cover the SoC ball field; each rail needs an In4 or outer-layer pour from its regulator to the SoC (`tools/plane_pads.py`, `docs/evidence/stage6-plane-pads.json`). Added 19 December 2026 | us, Stage 6 |
| OI-LAY-02 | `ddrcheck_kicad.py` length engine was proven on kicad-cli 10 (Vayu One); prove kicad-cli 9.0.3 reports the same on the first routed byte lane | us, Stage 6 |
| OI-LAY-03 | TE 1-2199230-5 socket stand-off height (sets what may sit under the bottom-side M.2 cards, and the card-to-floor gap the thermal pad fills) | TE drawing |
| OI-MECH-04 | Case floor as AI-card heat sink (OI-DEC-11): floor material and thickness, boss height above the floor, thermal pad thickness and conductivity, pad pressure on the card. Needs the stand-off height (OI-LAY-03), the Pico-ITX bottom envelope (OI-MECH-01) and the Hailo module drawing (OI-HAI-01) | us (mechanical), Hailo drawing |
| OI-MECH-05 | NVMe card on the same floor: either a second pad (SSD cooled by the floor as well) or a clearance gap. Recommendation: pad both, so the floor spreads heat from both cards | us (mechanical) |
| OI-PWR-15 | PWR net-class clearance 0.1 mm is the JLC floor; the IPC-2221 B2 spacing for the 12 V / 20 V nets is marked CONFIRM in `gen_neo.py` | us, against IPC-2221 table 6-1 |
| OI-FW-01 | U-Boot uses the ROCK 5B board file, which reads SARADC channel 5 for a HW_ID. Harmless (extlinux names the DT) but replace with a Vayu Neo board file before DVT | us |
| OI-FW-02 | rootfs, image and QEMU smoke test not run: deb.debian.org is not reachable from this build host. Run `build.sh rootfs image` and `qemu-smoke-test.sh` in CI or on an arm64 host | you (CI), or allow the host |
| OI-FW-03 | ES8388 I2C address 0x10 assumes CE low; confirm against the Everest datasheet with OI-AUD-01 | Everest datasheet |
| OI-HAI-02 | Hailo-8 M.2 2280: maximum 3.3 V current (our slot eFuse is 3 A), volume price at 1k and 10k, India distributor, HailoRT support on the RK3588 vendor kernel | Hailo |
| OI-AIC-01 | RK1828 M.2 card: size (2242 or 2280), key, power, price at 1k, and our own 7B tokens/s measurement | Forlinx / Geniatech, then us |
| OI-REG-01 | BIS CRS category for a bare board vs a cased product; whether paid pilot units need registration; WPC ETA and 6 GHz use in India | BIS consultant, test lab |
| OI-REG-02 | HDMI Adopter Agreement, Bluetooth SIG listing, H.264/H.265 patent-pool terms | you, counsel |

## Cross-repository findings (Vayu Ultra not modified)

| ID | Finding | Owner |
|---|---|---|
| OI-X-01 | Ultra `rk3588_gpio_plan.json` gives GPIO0_A1 `tsadc_shut` mux 1; the kernel table says mux 2 (`tsadc_shut_org` is mux 1) | you, for Ultra |
| OI-X-02 | Ultra sheet 03 creates VDD_CPU_BIG1_MEM_S0 behind a ferrite; sheet 04 ties the BIG1_MEM balls to VDD_CPU_BIG1_S0, so the MEM net has no SoC load | you, for Ultra |
| OI-X-03 | Ultra `tools/data/lpddr5_map.json` (SHA-256 `05844a62…`) gives ball A6 the pin name "VDDQ_DDR_S0" on both packages. ROCK 5B+ v1.21 page 14 and Antmicro's MT62F1G32D4DR both say A6 = VDD2L. If Ultra's schematic took its rail from that field, A6 sits on VDDQ (0.5 V) instead of VDD2L (0.9 V) | you, for Ultra |
