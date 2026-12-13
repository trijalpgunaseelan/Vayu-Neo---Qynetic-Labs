# Vayu Neo — Power design (Rev A0)

Stage 1 of the hardware plan, 13 December 2026. Status: **draft for review, not frozen.**

System-rail numbers come from [`tools/power_budget.py`](../tools/power_budget.py), which also writes [`evidence/stage1-power-budget.json`](evidence/stage1-power-budget.json). Change the script, re-run it, then update this file. SoC rail names and the PMIC channel map are copied from the Radxa ROCK 5B+ v1.2 schematic pages 14, 30 and 31 as captured on Vayu Ultra sheet 03 (secondary source S3). The spec asks for the Rockchip EVB power tree; that schematic was not available, so every SoC rail is **CONFIRM** against the EVB and HDG.

## 1. Power tree

```
12 V barrel (5.5 x 2.1 mm) ─ TVS ─ ideal diode ─┐
                                                 ├─ VIN_SYS (9-20 V) ─┬─ TPS56637 ─ VCC4V0_SYS ─┬─ RK806-1 (10 bucks, 10 LDOs) ─ SoC + DDR rails
USB-C PWR (HUSB238 sink, 15 V request) ─ TVS ─ ideal diode ─┘          │                         ├─ RK860 x3 ─ CPU BIG0, CPU BIG1, NPU
                                                                       │                         └─ SY8089 x2 ─ 1.1 V NLDO supply, 0.9 V VDD2L
                                                                       ├─ TPS56637 ─ 5V0_SYS ──── USB VBUS switches, HDMI 5 V, fan, 40-pin 5 V, hub
                                                                       ├─ TPS56637 ─ 3V3_AI ───── eFuse 3 A ─ M.2 AI
                                                                       ├─ TPS56637 ─ 3V3_NVME ─── eFuse 3 A ─ M.2 NVMe
                                                                       └─ TPS56637 ─ 3V3_SYS ──── RTL8125BG, M.2 Key-E, cameras, codec, hub, 40-pin 3.3 V
                                                                                     (EN from VCC_3V3_S0)
```

- TPS56637 (6 A, 4.5–28 V input) is the converter already in the Vayu Ultra library. Its rating and efficiency must be checked against the TI datasheet before freeze; one part number for all four system bucks keeps the BOM short.
- Reverse polarity and ORing: one ideal-diode controller plus N-FET per input (the LM74700-Q1 + CSD18540Q5B pair is in the Vayu Ultra library). A TVS on each input.
- One 3.3 V buck per M.2 slot (C-06, approved 13 December 2026), so one card hitting its limit can't starve the other.
- Input path, connectors and 5 V buck rated 6 A at 12 V (C-03, approved). The 12 V barrel jack must be rated at least 6 A; many common 5.5 × 2.1 mm jacks are rated well below that, so this is a Stage 2 part check (OI-PWR-10).

## 2. System rail budget

Output of `python3 tools/power_budget.py`:

| Rail | V | Expected W | Worst W | Expected A | Worst A | Converter A | Worst load |
|---|---|---|---|---|---|---|---|
| VCC4V0_SYS | 4.0 | 13.29 | 15.29 | 3.32 | 3.82 | 6.0 | 64% |
| 3V3_AI | 3.3 | 8.0 | 9.9 | 2.42 | 3.0 | 6.0 | 50% |
| 3V3_NVME | 3.3 | 7.0 | 9.9 | 2.12 | 3.0 | 6.0 | 50% |
| 3V3_SYS | 3.3 | 3.3 | 6.95 | 1.0 | 2.11 | 6.0 | 35% |
| 5V0_SYS | 5.0 | 5.8 | 22.3 | 1.16 | 4.46 | 6.0 | 74% |

Input power: expected 42.3 W, worst case 72.6 W (approved input rating 72 W; original spec figure 30 W).
Input current at 12 V: expected 3.53 A, worst 6.05 A. At 15 V (PD): expected 2.82 A, worst 4.84 A.

"Expected" uses the spec's figures (SoC 10 W peak, AI card 8 W, NVMe 7 W, USB 5 W) plus the loads the spec leaves out. "Worst" uses connector and standard ratings (USB 3 0.9 A, USB 2 0.5 A, Type-C 0.9 A, M.2 eFuse 3 A). VCC4V0_SYS includes PMIC conversion loss (85%, estimate).

### Load list and sources

| Load | Rail | Expected W | Worst W | Source |
|---|---|---|---|---|
| RK3588 SoC, all domains | VCC4V0_SYS | 10.0 | 10.0 | spec (peak) |
| LPDDR5, 2 packages | VCC4V0_SYS | 1.0 | 2.0 | estimate: DRAM IDD from the AVL part |
| eMMC + SPI NOR + microSD | VCC4V0_SYS | 0.3 | 1.0 | estimate |
| AI M.2 Key-M | 3V3_AI | 8.0 | 9.9 | spec 8 W; locked 3.3 V × 3 A eFuse |
| NVMe M.2 2280 | 3V3_NVME | 7.0 | 9.9 | spec 7 W; locked 3.3 V × 3 A eFuse |
| RTL8125BG | 3V3_SYS | 0.8 | 1.0 | estimate: Realtek datasheet |
| AX210 (M.2 Key-E) | 3V3_SYS | 1.5 | 2.5 | estimate: Intel datasheet |
| 2× MIPI CSI cameras | 3V3_SYS | 0.6 | 1.2 | estimate |
| USB hub, codec, RTC, misc | 3V3_SYS | 0.4 | 0.6 | estimate |
| 40-pin 3.3 V allowance | 3V3_SYS | 0.0 | 1.65 | estimate, 500 mA |
| USB-A 3.0 ×2 | 5V0_SYS | 2.5 | 9.0 | USB 3.2: 2 × 0.9 A |
| USB-A 2.0 ×2 | 5V0_SYS | 1.5 | 5.0 | USB 2.0: 2 × 0.5 A |
| USB-C data port VBUS out | 5V0_SYS | 1.0 | 4.5 | Type-C: 0.9 A |
| HDMI +5V | 5V0_SYS | 0.3 | 0.3 | HDMI: 55 mA |
| Fan 5 V | 5V0_SYS | 0.5 | 1.0 | estimate |
| 40-pin 5 V allowance | 5V0_SYS | 0.0 | 2.5 | estimate, 500 mA |

Nine loads are estimates. Each becomes a datasheet value or an EVT measurement before the converters are frozen (OI-PWR-03).

### The 30 W budget does not hold (C-03, fix approved 13 December 2026)

The spec's own case needs about 42 W at the input once you add the parts it leaves out and the conversion losses. A 12 V / 3 A adapter (36 W) is short; a 45 W PD adapter at 15 V / 3 A covers the expected case but not the worst case. Approved fix:

1. Rate the input path, connectors and 5 V buck for 6 A at 12 V (72 W).
2. Ship or recommend a 12 V / 5 A barrel adapter or a 65 W PD adapter.
3. On a smaller adapter, the per-port limits (USB switches, M.2 eFuses) cap the draw. U-Boot reads the HUSB238 contract and DCIN_DET, and QyneticOS warns when the adapter is under 45 W.

**Open (OI-PWR-11):** the worst case, 72.6 W, is 0.6 W over the approved 72 W input rating (`passed`/`failed` lines from the script below). It assumes every USB port, both M.2 eFuse limits and both 40-pin allowances at maximum at the same time. Options: (a) cut the 40-pin 5 V allowance from 500 mA to 300 mA, which brings the worst case to about 71.5 W; (b) rate the input for 7 A; (c) accept it, since the stacked case is not physically plausible and every port is current-limited. Recommendation: (a), because (b) needs a barrel jack rated above 7 A.

```
failed  power  worst case 72.6 W vs 72 W input rating
passed  power  every rail below its converter rating
```

The "SoC 10 W peak" line is from the spec, not a Rockchip number. Replace it with the RK3588 datasheet / HDG figure when available (OI-PWR-01).

## 3. SoC and DRAM rails (RK806-1 + discrete)

Channel map copied from ROCK 5B+ v1.2 (S3). Voltages marked "S3" are as set on that board; regulator ratings and SoC per-rail currents are **not** in any document we hold.

| Regulator | Rail | V | Feeds | Per-rail current | Source / status |
|---|---|---|---|---|---|
| RK860 #1 (I2C0, VSEL GPIO0_A3) | VDD_CPU_BIG0_S0 | DVS | A76 cluster 0 | CONFIRM: RK3588 datasheet / HDG | S3 |
| RK860 #2 (I2C0, VSEL GPIO0_D6) | VDD_CPU_BIG1_S0 | DVS | A76 cluster 1 | CONFIRM | S3; MEM rail split C-10 |
| RK860 #3 (I2C1, VSEL GPIO0_C1) | VDD_NPU_S0 | DVS | NPU | CONFIRM | S3 |
| RK806 BUCK1 | VDD_GPU_S0 | DVS | Mali-G610 | CONFIRM | S3 |
| RK806 BUCK2 | VDD_CPU_LIT_S0 | DVS | A55 cluster | CONFIRM | S3 |
| RK806 BUCK3 | VDD_LOG_S0 | DVS | logic | CONFIRM | S3 |
| RK806 BUCK4 | VDD_VDENC_S0 | DVS | video codec | CONFIRM | S3 |
| RK806 BUCK5 | VDD_DDR_S0 | DVS | DDR controller / PHY | CONFIRM | S3 |
| RK806 BUCK6 | VDD2H_DDR_S3 | 1.05 | LPDDR5 VDD2H | CONFIRM: DRAM datasheet | S3, FB 110 k / 100 k |
| RK806 BUCK7 | VCC_2V0_PLDO_S3 | 2.0 | PLDO supply | — | S3 |
| RK806 BUCK8 | VCC_3V3_S3 | 3.3 | PMUIO2, SGM2576 input | CONFIRM | S3 |
| RK806 BUCK9 | VDDQ_DDR_S0 | 0.5 | LPDDR5 VDDQ, SoC DDR VDDQ | CONFIRM | S3 |
| RK806 BUCK10 | VCC_1V8_S3 | 1.8 | EMMCIO, PMU, LPDDR5 VDD1 (via 0 Ω) | CONFIRM | S3 |
| RK806 PLDO1 | VCCA_1V8_S0 | 1.8 | PHY analog 1.8 V | CONFIRM | S3 |
| RK806 PLDO2 | VCC_1V8_S0 | 1.8 | VCCIO1/3, PHY IO 1.8 V | CONFIRM | S3 |
| RK806 PLDO3 | VDDA_1V2_S0 | 1.2 | DC-PHY 1.2 V | CONFIRM | S3 |
| RK806 PLDO4 | VCCA_3V3_S0 | 3.3 | USB 2.0 PHY 3.3 V, HDMI RX | CONFIRM | S3 |
| RK806 PLDO5 | VCCIO_SD_S0 | 3.3 / 1.8 | VCCIO2 (microSD) | CONFIRM | S3 |
| RK806 NLDO1 | VDD_0V75_S3 | 0.75 | PMU core | CONFIRM | S3 |
| RK806 NLDO2 | VDDA_DDR_PLL_S0 | CONFIRM | DDR PLL | CONFIRM | S3 |
| RK806 NLDO3 | VDDA_0V75_S0 | 0.75 | HDMI, USB 2.0 0.75 V | CONFIRM | S3 |
| RK806 NLDO4 | VDDA_0V85_S0 | 0.85 | combo PHY, USBDP 0.85 V | CONFIRM | S3 |
| RK806 NLDO5 | VDD_0V75_S0 | 0.75 | PCIe 3.0, MIPI, PLL 0.75 V | CONFIRM | S3 |
| SY8089 #1 | VCC_1V1_NLDO_S3 | 1.1 | RK806 NLDO supply | — | S3, EN from RK806 EXT_EN |
| SY8089 #2 | VDD2L_0V9_DDR_S3 | 0.9 | LPDDR5 VDD2L | CONFIRM: DRAM datasheet | S3 |
| SGM2576 | VCC_3V3_S0 | 3.3 | VCCIO4/5/6, eMMC, SoC 3.3 V | — | S3, EN from VCC_1V8_S0 |
| ferrite + 0 Ω | VDDQ_DDR_CK_S0, VDDQ_DDR_CKE_S3, VCC1V8_PMU_DDR_S3 | — | DDR CK/CKE VDDQ, PMU DDR 1.8 V | CONFIRM | S3 |

The SoC per-rail currents, the RK806 channel ratings and the RK860 rating are the single biggest gap in this stage. The plan uses the reference board's regulator choices unchanged, which is the safe default, but the per-rail numbers the gate asks for need the RK3588 datasheet power table or the HDG (OI-PWR-01, OI-PWR-02).

## 4. Sequencing

| Step | Event |
|---|---|
| 1 | VIN_SYS valid (barrel or PD contract at 15 V) → 4 V and 5 V bucks start |
| 2 | VCC4V0_SYS → RK806 OTP power-on sequence → BUCK8 VCC_3V3_S3, BUCK10 VCC_1V8_S3 → SoC core and DDR rails in Rockchip order |
| 3 | RK806 RESETB released → SOC_NPOR high → boot ROM |
| 4 | VCC_1V8_S0 → SGM2576 → VCC_3V3_S0 → 3V3_SYS buck enable |
| 5 | U-Boot / Linux: AI_PWR_EN, NVME_PWR_EN (eFuses), USB_HOST_PWREN, TYPEC0_5V_PWREN, SD_PWR_EN |
| 6 | ≥ 100 ms after slot 3.3 V and refclk are stable → PERST# released per slot |

The RK806 OTP sequence and the order of the RK860 enables (shared PM_BIG_NPU_EN divider on ROCK 5B+) are CONFIRM against the EVB (OI-PWR-04).

## 5. Protection

- DC input: TVS, reverse-polarity blocking by the ideal-diode FET, input fuse or eFuse sized for 6 A.
- USB-C PWR: TVS on VBUS rated for 20 V operation; HUSB238 keeps VBUS at 5 V until a contract is made.
- M.2: one 3.3 V buck and one 3.3 V eFuse per slot, current limit 3 A (locked A0), open-drain fault wired-OR to M2_FLT_N (GPIO1_D1). Part TBD in Stage 2 (OI-PWR-05).
- USB: current-limited VBUS switch per port pair; USB-C data port source limited to 0.9 A (1.5 A option).
- Thermal: TSADC_SHUT hardware shutdown to the PMIC; PWM fan on PWM8.

## 6. PDN notes for layout (Stage 5–6)

- Copy the EVB plane shapes, via counts and decoupling map for the SoC core rails. Not available yet.
- VIN_SYS pour sized for 6 A; each buck's input caps within 2 mm of its VIN/PGND pads.
- Switch nodes on the outer layer, small, away from DDR, PCIe, HDMI and CSI.
- RK860 remote-sense lines routed as Kelvin pairs to the SoC rail.
