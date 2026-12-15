# Vayu Neo — Neo AI bundle: M.2 accelerator comparison (Rev A0)

**Updated:** 15 December 2026 · **Status:** recommendation, pending vendor quotes and our own measurements. Every price is indicative. A figure marked (est.) is an estimate; a figure with a source is the vendor's or a reviewer's, not ours.

## 1. What the AI slot can take (from our design record)

| Property | Value | Source |
|---|---|---|
| Connector | M.2 Key-M, J700, bottom side, 2280 stand-off H5 | `07-layout-status.md` section 2a |
| Link | PCIe 3.0 ×2 (pcie3x4 controller in 2×2 mode); M.2 lanes 2–3 not connected | `02-architecture.md` row PCIE30 port 0 |
| Supply | 3.3 V from its own buck, 3 A eFuse (9.9 W ceiling at the slot) | `02-architecture.md` C-06 |
| Cooling | card faces the case floor; thermal pad to the floor (OI-DEC-11) | `07-layout-status.md` |
| Sizes | 2280 only on the placed board. The architecture lists 2242/2280, but no 2242 stand-off is placed | [CONFIRM] add a 2242 stand-off hole if a 2242 card is chosen |

A card wired for ×4 trains at ×2 here. Any card above 3 A at 3.3 V trips the eFuse.

## 2. Candidates

| Card | INT8 dense TOPS (vendor) | On-card memory | Power (vendor) | M.2 size, key, link | RK3588 driver status | Price, India availability |
|---|---|---|---|---|---|---|
| Hailo-8 M.2 | 26 | none (models run from on-chip SRAM; no LLM use) | 2.5 W typical (Hailo); max from the module datasheet [CONFIRM against 3 A] | 2280 Key-M Gen3 ×4 (also 2242 B+M and 2230 A+E variants) | HailoRT is Linux aarch64; Hailo has not validated RK3588 (Hailo forum). Users report it working on Orange Pi 5 and NanoPi T6 after building the PCIe driver from source; one ROCK 5B+ boot failure is unresolved | Rs. 20,999 incl. GST retail at Hubtronics (India); $179.99 at Waveshare |
| Hailo-8L M.2 | 13 | none | lower than Hailo-8 (est.) | 2242 / 2230 variants | as Hailo-8 | not found at an Indian retailer in this search; verify |
| Hailo-10H M.2 | 20 INT8, 40 INT4 | 4 GB or 8 GB LPDDR4/4X on the card | 2.5 W typical (Hailo) | 2280 Key-M Gen3 ×4 (8 GB is documented for 2280; 2242 appears only with 4 GB) | HailoRT 5.x; RK3588 not validated by Hailo (est.) | 4 GB starter kit $212.50 on Mouser US (on order); 8 GB module $229 at UP Shop; Mouser India lists the kit family |
| DEEPX DX-M1 | 25 | 4 GB LPDDR5 | 1–5 W (vendor) | 2280 Key-M Gen3 ×4 (×1 compatible) | DEEPX SDK; RK3588 support to confirm with DEEPX | $146.63 DigiKey US; $139 DFRobot; India stock not found, verify |
| Rockchip RK1828 card (Forlinx, Geniatech, DFRobot) | 20 | 5 GB stacked DRAM on the chip (RK1820: 2.5 GB) | not found; ask the vendor | M.2 Key-M (DFRobot says B+M), PCIe 2.x ×1 | RKNN3 toolkit; Forlinx lists RK3588 as a supported host | $249 DFRobot; India availability not found |
| Axelera Metis M.2 | 214 (vendor peak) | 512 MB LPDDR4X in the eval kit configuration | 3.5–9.5 W typical; **11.55 W max (3.5 A at 3.3 V)** | 2280 Key-M Gen3 ×4 | Axelera sells its own RK3588 board, so the host stack exists | €229.95 Axelera store; India not checked |

**Excluded.** Axelera Metis needs up to 3.5 A, above our 3 A eFuse. It also expects ×4, and the active cooler does not suit the bottom slot. Google Coral M.2 (4 TOPS) adds less than the RK3588's own 6 TOPS NPU. MemryX MX3 M.2 was not researched here; add it if you want it in the comparison.

## 3. LLMs: what the cards actually do

- **Hailo-10H.** The card's 8 GB is meant for LLMs, but independent results are weak.
  - Jeff Geerling found the Raspberry Pi 5's own CPU faster than the Hailo-10H on most LLMs he ran. The Hailo was close only on Qwen2.5-Coder 1.5B, though slightly more efficient in most cases.
  - CNX Software measured about 6.5 tokens/s in a translation test.
  - Raspberry Pi's own table reports prefill time, not decode speed.
  - Treat the Hailo-10H as a 1–3B model accelerator for VLM and prefill. It does not close the 7–8B gap to Jetson.
- **RK1828.** It targets 7B models in 5 GB of stacked DRAM at 1 TB/s (vendor figure), which matches our LLM gap.
  - The published 59–180 tokens/s are Rockchip's own figures, not independent ones.
  - Its PCIe 2.x ×1 link is narrow, but an LLM that lives on the card needs little host bandwidth.
  - This is the only candidate that could plausibly beat Jetson Orin Nano on 7B decode. Buy two cards and measure before claiming anything.
- **Bandwidth ceiling without a card.** The RK3588 CPU decode limit is about 44 GB/s ÷ 4.4 GB (est., a 7–8B model at Q4_K_M) ≈ 10 tokens/s, before any overhead.
  - The same estimate for Jetson Orin Nano Super is 102 ÷ 4.4 ≈ 23 tokens/s.
  - These are upper bounds, not results; the benchmark plan in `17-competitive-benchmark-plan.md` measures both.
- **A 23B 4-bit model in 16 GB.** It loads, but decodes at under about 4 tokens/s (est., 44 GB/s ÷ about 12 GB per token). Say "runs", not "runs well".

## 4. Recommendation

**Neo AI = Vayu Neo 8 GB + Hailo-8 M.2 2280 (26 TOPS) + thermal pad to the case floor.**

Why Hailo-8:
- It is the same chip as the Pi 5 AI HAT+ 26, so the comparison is like for like. Our board adds the RK3588's own 6 TOPS, 2.5 GbE, Wi-Fi 6E and 8K video decode and encode.
- It is the only candidate with retail stock in India found in this search.
- Its 2.5 W typical power suits the 9.9 W slot.
- Hailo's model zoo covers the vision models customers ask for (YOLO family).
- Combined vendor dense INT8 is 26 + 6 = 32 TOPS, against about 33 for Jetson Orin Nano Super (your workbook figure). This is a marketing sum. Two separate accelerators do not add up on one model, so publish per-accelerator figures.

**Price.** Rs. 44,999 incl. GST (design target).
- It is under Jetson Orin Nano Super (about Rs. 46,683) by about Rs. 1,700. That margin is thin, so watch Jetson street prices.
- It does **not** beat Pi 5 + AI HAT+ 26 (about Rs. 33,345) on price. At 30% gross margin no Neo AI price can (section 5). It has to beat it on what the buyer gets:
  - +6 TOPS NPU;
  - 2.5 GbE and Wi-Fi 6E;
  - NVMe on its own Gen3 ×2 link;
  - 8K decode and encode;
  - Pi 5 has no hardware H.264 decode (verify against the Pi 5 product brief).
  - Show that in the benchmark, not in adjectives.

**Margin at Rs. 44,999** (`tools/margin_model.py`, all costs estimated):

| Case | 1k, $10/GB | 1k, $20/GB | 10k, $10/GB | 10k, $20/GB |
|---|---|---|---|---|
| Base estimates | 6% | −16% | 18% | −3% |
| Lean estimates | 24% | 3% | **34%** | 13% |

Only the lean case at 10k and $10/GB clears 30%. See `16-bom-margin-model.md` for what has to be true.

**Second option, to evaluate, not to launch:** "Neo AI LLM" = Vayu Neo 8 GB + RK1828 M.2. It is the only path in this list to a 7B LLM claim against Jetson. Gate it on our own measurement of two cards (section 3), plus a 2242 stand-off if the card is 2242 [CONFIRM card size with the vendor].

## 5. Open questions for you

1. The competitor workbook did not reach this session. Re-attach it if any figure here should come from it.
2. Is the Wi-Fi 6E card fitted in the base SKU, or sold as an option? It moves the cost by about $15–18 (est.).
3. Do you want a Hailo-8L "Neo AI Lite" price point? Hailo-8L India pricing still needs a quote.

## Sources

- Hailo-10H M.2: [Hailo product page](https://hailo.ai/products/ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/), [Key-M ET datasheet](https://hailo.ai/hailo-files/hailo-10h-m-2-key-m-et-datasheet-en/), [Microchip listing](https://www.microchip.com/en-us/product/hailo-10h-m2), [Mouser India kits](https://www.mouser.in/hailo-hailo-10h-m2-starter-kits/), [UP Shop 8 GB](https://up-shop.org/default/hailo10-8g-m2-key.html)
- Hailo-10H LLM results: [Jeff Geerling](https://jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2), [CNX Software review](https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/), [Raspberry Pi announcement](https://www.raspberrypi.com/news/introducing-the-raspberry-pi-ai-hat-plus-2-generative-ai-on-raspberry-pi-5/)
- Hailo-8: [Hubtronics India](https://hubtronics.in/single-board-computers/sbc-accessories/hailo-8-m.2-ai-accelerator-module), [Waveshare](https://www.waveshare.com/product/ai/boards-kits/hailo-8.htm), [Core Electronics](https://core-electronics.com.au/hailo-8-m2-ai-accelerator-module-26-tops.html)
- Hailo on RK3588: [Hailo forum, RK3588 install](https://community.hailo.ai/t/how-could-i-install-the-hailort-driver-into-rockchip-device-such-as-rk3588/124/2), [Hailo forum, ROCK 5B+](https://community.hailo.ai/t/using-hailo-8-with-radxa-5b-plus/13378), [hailort-drivers](https://github.com/hailo-ai/hailort-drivers), [Orange Pi 5 / NanoPi T6 report](https://medium.com/p/d2ad599311fa)
- DEEPX DX-M1: [DigiKey](https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module), [DFRobot wiki](https://wiki.dfrobot.com/DFR1252), [DFRobot store](https://www.dfrobot.com/product-3018.html)
- RK1820/RK1828: [CNX Software](https://www.cnx-software.com/2025/12/30/rockchip-rk1820-rk1828-so-dimm-and-m-2-llm-vlm-ai-accelerator-modules-devkits-and-benchmarks/), [Forlinx card](https://www.forlinx.net/product/rk182x-m2-computing-card-193.html), [Geniatech](https://www.geniatech.com/rk1828-rk1820-m2-ai-computing-card/), [DFRobot](https://wiki.dfrobot.com/dfr1263/)
- Axelera Metis M.2: [datasheet](https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf), [thermal guide](https://docs.axelera.ai/pdfs/metis/m2/metis-m2-thermal-design-guide.pdf), [integration requirements](https://docs.axelera.ai/docs/hardware/getting-started/requirements/metis-m2-integration-requirements)
