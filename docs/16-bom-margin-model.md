# Vayu Neo — BOM and margin model (Rev A0)

**Updated:** 15 December 2026 · **Status:** model built and run; **every cost is an estimate** until it is replaced by a dated quote. The Stage 7 BOM has no prices yet: 131 lines still lack a confirmed MPN, and distributor sites are unreachable from the build host (OI-SRC-06).

## 1. How to run it

```bash
python3 tools/margin_model.py --json docs/evidence/bom-margin-model.json
```

```bash
python3 tools/margin_model.py tools/data/margin_inputs_lean.json --json docs/evidence/bom-margin-model-lean.json
```

- **Inputs.** `tools/data/margin_inputs.json` holds the base estimates; `margin_inputs_lean.json` holds the lowest plausible costs. Each line names what quote replaces it.
- **Formula.** COGS = material (board lines + memory + accelerator) × (1 + freight and customs + yield loss + warranty reserve). The price for 30% gross margin is COGS ÷ 0.70 × 1.18 (GST). Gross margin is computed on the price excluding GST.
- **Exchange rate.** Rs. 90 per USD, inferred from the brief: Rs. 7,200 per 8 GB at $10/GB. Change `fx_rs_per_usd` if your workbook uses another rate.
- **GST.** 18% as you specified. Confirm the HSN code with your CA.

## 2. Cost lines (USD per board, estimates)

| Line | 1k base | 10k base | 1k lean | 10k lean | Replace with |
|---|---|---|---|---|---|
| RK3588 SoC | 45.0 | 38.0 | 35.0 | 30.0 | Rockchip distributor quote |
| RK806, bucks, inductors, eFuses | 11.0 | 9.0 | 11.0 | 9.0 | Mouser / LCSC price breaks |
| eMMC 32 GB | 9.0 | 8.0 | 9.0 | 8.0 | quote; 64 GB adds about $5 (est.) |
| NOR, RTC, crystals, refclk generator | 5.0 | 4.0 | 5.0 | 4.0 | LCSC / Mouser |
| RTL8125BG | 3.5 | 3.0 | 3.5 | 3.0 | Realtek distributor |
| Wi-Fi 6E AX210 card and antennas | 18.0 | 15.0 | 0 (option) | 0 (option) | Intel distributor |
| HUSB238, FUSB302B, USB 2 hub, ES8316 | 4.0 | 3.2 | 4.0 | 3.2 | LCSC |
| Connectors | 12.0 | 10.0 | 10.0 | 8.0 | LCSC / Mouser |
| ESD and TVS | 2.0 | 1.6 | 2.0 | 1.6 | LCSC |
| Passives | 4.0 | 3.0 | 4.0 | 3.0 | LCSC reels |
| PCB 8L HDI 100 × 72 | 12.0 | 8.0 | 9.0 | 6.0 | JLC quote (OI-DEC-12) |
| SMT assembly, X-ray, AOI | 10.0 | 7.0 | 7.0 | 5.0 | EMS quote |
| Heat-sink plate and fan | 4.0 | 3.0 | 3.0 | 2.5 | mechanical vendor |
| Packaging | 1.5 | 1.0 | 1.5 | 1.0 | vendor |
| Test and burn-in labour | 2.5 | 1.5 | 2.5 | 1.5 | EMS quote |
| **Board without memory** | **143.5** | **118.3** | **106.5** | **85.8** | |
| Memory | 8 or 16 GB × $10 or $20 | | | | your input |
| Hailo-8 M.2 + pad (Neo AI) | 131.0 | 110.8 | 111.0 | 90.8 | Hailo distributor quote |
| Overheads (% of material) | 13% | 13% | 9% | 9% | customs broker, EMS yield data |

Not included: enclosure (not in the A0 scope; ask), NRE (certification, tooling, first articles; see `18-launch-plan-q2-2027.md`), sales channel margin, payment and logistics to the customer.

## 3. Results

**Base estimates** (`docs/evidence/bom-margin-model.json`). "Recommended" means Rs. 19,999 for 8 GB and Rs. 32,999 for 16 GB; the Neo AI candidate price is Rs. 44,999. All prices include GST.

| SKU | units | memory | COGS (Rs.) | price for 30% GM, incl. GST (Rs.) | GM at today's price | GM at recommended / candidate price |
|---|---|---|---|---|---|---|
| 8 GB | 1,000 | $10/GB | 22,730 | 38,316 | −198% | −34% |
| 8 GB | 1,000 | $20/GB | 30,866 | 52,031 | −305% | −82% |
| 8 GB | 10,000 | $10/GB | 19,862 | 33,482 | −160% | −17% |
| 8 GB | 10,000 | $20/GB | 27,998 | 47,197 | −267% | −65% |
| 16 GB | 1,000 | $10/GB | 30,866 | 52,031 | −160% | −10% |
| 16 GB | 1,000 | $20/GB | 47,138 | 79,461 | −297% | −69% |
| 16 GB | 10,000 | $10/GB | 27,998 | 47,197 | −136% | 0% |
| 16 GB | 10,000 | $20/GB | 44,270 | 74,627 | −273% | −58% |
| Neo AI 8 GB | 1,000 | $10/GB | 36,053 | 60,775 | — | 6% |
| Neo AI 8 GB | 1,000 | $20/GB | 44,189 | 74,490 | — | −16% |
| Neo AI 8 GB | 10,000 | $10/GB | 31,130 | 52,476 | — | 18% |
| Neo AI 8 GB | 10,000 | $20/GB | 39,266 | 66,191 | — | −3% |

**Lean estimates** (`docs/evidence/bom-margin-model-lean.json`):

| SKU | units | memory | COGS (Rs.) | price for 30% GM, incl. GST (Rs.) | GM at today's price | GM at recommended / candidate price |
|---|---|---|---|---|---|---|
| 8 GB | 1,000 | $10/GB | 18,296 | 30,842 | −140% | −8% |
| 8 GB | 1,000 | $20/GB | 26,144 | 44,071 | −243% | −54% |
| 8 GB | 10,000 | $10/GB | 16,265 | 27,418 | −113% | 4% |
| 8 GB | 10,000 | $20/GB | 24,113 | 40,648 | −216% | −42% |
| 16 GB | 1,000 | $10/GB | 26,144 | 44,071 | −120% | 6% |
| 16 GB | 1,000 | $20/GB | 41,840 | 70,530 | −253% | −50% |
| 16 GB | 10,000 | $10/GB | 24,113 | 40,648 | −103% | 14% |
| 16 GB | 10,000 | $20/GB | 39,809 | 67,107 | −236% | −42% |
| Neo AI 8 GB | 1,000 | $10/GB | 29,185 | 49,198 | — | 24% |
| Neo AI 8 GB | 1,000 | $20/GB | 37,033 | 62,427 | — | 3% |
| Neo AI 8 GB | 10,000 | $10/GB | 25,172 | 42,433 | — | 34% |
| Neo AI 8 GB | 10,000 | $20/GB | 33,020 | 55,662 | — | 13% |

## 4. What this means

1. **Today's prices (Rs. 8,999 / 13,999) lose money in every case.** Memory alone, at $10/GB (Rs. 7,200), is about 94% of the 8 GB SKU's price excluding GST (Rs. 7,626).
2. **The recommended prices (Rs. 19,999 / 32,999) do not reach 30% in any case modelled.** Working backwards with the lean 10k board cost ($85.8 and 9% overheads):
   - Rs. 19,999 at 30% GM allows a COGS of $131.8. That needs memory at or below about **$4.4/GB**.
   - Rs. 32,999 at 30% GM needs 16 GB at or below about **$7.1/GB**.
3. **Prices for 30% GM.** At $10/GB, 8 GB needs Rs. 27,400–38,300 and 16 GB needs Rs. 40,600–52,000, from lean 10k to base 1k. At $20/GB, add about Rs. 13,700 (8 GB) or Rs. 27,400 (16 GB).
4. **Neo AI at Rs. 44,999.** It reaches 30% only with lean costs, 10k volume and $10/GB memory (34%). It cannot be priced under Pi 5 + AI HAT+ 26 (about Rs. 33,345) at 30% in any case.
5. **ROCK 5B+ at about Rs. 15,209 for 8 GB is below our lowest 30% price by about Rs. 12,000.** Radxa's volume and memory contracts are not ours. The workbook also notes it is often out of stock, which fits a squeezed supply. **We should not plan to match it on price.**

## 5. Levers, in order of effect (each needs your decision)

1. **Memory.** It is 35–75% of material cost across the cases modelled.
   - Get a quote from two LPDDR5 suppliers on the Rockchip AVL.
   - Consider forward buying for the first 1k.
   - Publish prices as valid for a quarter, indexed to memory cost.
2. **A 4 GB SKU.** It would cut about $40–80 from COGS (est.). Ask: does the AVL have a 4 GB 2-package configuration? It halves bandwidth only if it drops to 32-bit, so it must stay 64-bit.
3. **Wi-Fi card as an option, not in the base box.** It saves $15–18 (est.) and is already reflected in the lean case.
4. **Volume to 10k.** Worth Rs. 3,400–4,800 off the 30% price in this model.
5. **SoC price.** Every $5 changes the 30% price by about Rs. 830–860.

## 6. Questions for you

1. Is the Wi-Fi card in the base SKU?
2. Is there an enclosure in the box?
3. Which eMMC size goes with which SKU?
4. Should we model a 4 GB SKU?
5. What exchange rate does your workbook use?
6. Should channel or reseller margin come out of the 30%, or sit on top of it?
