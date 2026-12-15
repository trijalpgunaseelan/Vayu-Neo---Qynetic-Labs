# Vayu Neo — Q2 2027 launch plan (Rev A0)

**Updated:** 15 December 2026 · **Status:** plan. Every date is a design target that depends on the gate before it. Durations marked (est.) are estimates to be replaced by vendor quotes.

## 1. Direct answer on Q2 2027

A **certified, general-availability launch in Q2 2027 is unlikely** on the current path. The board cannot be routed until Rockchip's LPDDR5 documents arrive (OI-SRC-01 to 04, OI-SRC-07). After that, one build, bring-up and a probable A1 respin take most of Q2 before formal certification testing can start.

What Q2 2027 can realistically hold:
- A0 first articles brought up;
- A1 built;
- three paying pilots running on engineering units;
- certification testing started.

General availability then moves to Q3 2027 (est.).

## 2. Schedule (design targets, assuming Rockchip documents by 15 January 2027)

| # | Gate | Target date | Depends on | Owner |
|---|---|---|---|---|
| 0 | Send Rockchip request (`14-lpddr5-layout-review.md` section 2) and JLC stack-up request (OI-DEC-12, OI-FAB-03); order long-lead samples (SoC, AVL LPDDR5, eMMC, AX210, Hailo-8) | 22 December 2026 | — | you |
| 1 | Rockchip documents in hand; LPDDR5 part chosen; your decisions on the second display (`15` section 5), Wi-Fi in the base SKU and prices (`16` section 6) | 15 January 2027 | 0 | Rockchip, you |
| 2 | DRAM footprint, DDR re-placement, hand routing (DDR, PCIe, USB 3, HDMI, MIPI), low-speed fill; DRC 0, unconnected 0, parity 0, `ddrcheck` passed | 5 March 2027 (7 weeks, est.) | 1 | us |
| 3 | BOM with MPN, alternate and price on every line (Stage 7); fab package (Stage 8) | 5 March 2027 | 2, quotes | us, distributors |
| 4 | A0 fab and assembly, 10 boards (8-layer HDI, two-sided, X-ray) | 2 April 2027 (4 weeks, est.) | 3 | JLC or EMS |
| 5 | Bring-up (`05-bringup-validation.md` sections 3–4); DDR rate sweep (`14` section 4); firmware from the Vayu One build | 23 April 2027 | 4 | us |
| 6 | 72 h burn-in on 5 boards (`05` section 7); EMC and ESD pre-scan at a lab (IEC 61000-4-2 on every port) | 30 April 2027 | 5 | us, test lab |
| 7 | A1 changes frozen; A1 Gerbers | 7 May 2027 | 5, 6 | us |
| 8 | A1 build, 50 boards (DVT, `05` section 5) | 4 June 2027 (4 weeks, est.) | 7 | EMS |
| 9 | Pilot units shipped (A0 for one early pilot, A1 for the others) | from 7 May 2027 | 5 | you, us |
| 10 | Formal certification testing on A1 | June–July 2027 (est.) | 8 | test labs |
| 11 | Certificates and registrations; PVT 100 boards; factory test under 3 minutes (`05` section 6) | August 2027 (est.) | 10 | labs, BIS, EMS |
| 12 | General availability | Q3 2027 (est.) | 11 | you |

If the Rockchip documents slip, every row from 2 onwards slips by the same amount.

## 3. First-article build (gate 4)

- 10 boards: 6 × 8 GB, 4 × 16 GB. These are design targets; the split lets the DDR sweep cover both densities.
- Build package:
  - Gerbers, drill, IPC-D-356, IPC-2581 or ODB++, pick and place, assembly drawing with X-ray callouts for U400, U500 and U501;
  - stack-up per the JLC answer;
  - BOM with alternates.
- Inspection on arrival:
  - X-ray all BGAs on every board;
  - AOI report;
  - impedance coupon report from the fab;
  - first-article inspection report from the EMS.
- Two boards stay unpowered as references for rework and cross-sections if a BGA defect appears.

## 4. Bring-up and burn-in (gates 5 and 6)

- Bring-up follows `05-bringup-validation.md` (current-limited first power, rails, MaskROM, DDR, interfaces).
- The DDR rate is chosen by the sweep in `14` section 4, not from the datasheet.
- **72 h burn-in.** Run on 5 A0 boards, then on 10 A1 boards in DVT, in the production case with the AI card fitted.
  - Pass: no errors in the stress logs, no throttling beyond the defined limit, no resets.
- **Exit criteria for A0:** every interface in the spec demonstrated or a fix listed for A1; DDR at a stable rate; burn-in passed on at least 4 of 5 boards with the failures root-caused.

## 5. Certification

| Market | What applies (to verify with an accredited lab or consultant) | Notes |
|---|---|---|
| India BIS | Compulsory Registration Scheme, IS 13252 (Part 1) safety, if the product falls in a notified IT category [verify the category for a bare board versus a cased product] | registration is needed before sale; ask whether paid pilot units need it (section 6) |
| India WPC | Equipment Type Approval for the Wi-Fi and Bluetooth radio (AX210) | verify that the 6 GHz band (Wi-Fi 6E) is permitted in India for this use, and set the regulatory domain to match; otherwise ship with 6 GHz disabled in India |
| EU CE | Radio Equipment Directive (radio, EMC and safety standards for Wi-Fi 2.4/5/6 GHz and Bluetooth; EN 62368-1; EN 55032/55035), RoHS | the AX210 module's test reports cover part of the radio testing if the integration follows Intel's conditions |
| US FCC | Part 15B for the host board; the AX210 modular grant for the radio if the antenna and integration conditions are met | label and user-manual text per FCC rules |

**Other agreements to check with counsel before sale:**
- HDMI Adopter Agreement, needed to use HDMI in the product and its marketing;
- Bluetooth SIG product listing, if Bluetooth is enabled;
- H.264 and H.265 patent-pool terms for hardware codecs.

**Pre-scan first.** HDMI 2.1, USB 3, PCIe and 2.5 GbE are the likely radiated-emission sources. Book a pre-scan at gate 6, before A1 is frozen.

## 6. Three paying pilot customers

**Target profile, matched to where the benchmark should show Vayu Neo ahead.** Confirm against your customer list; I have not assumed any names:

1. **Multi-camera video analytics:** retail, factory floor or campus security with 8–16 cameras. Uses 2.5 GbE, hardware decode and the Hailo-8.
2. **Edge recording plus AI:** NVR-style. Uses 8K-class encode (Jetson Orin Nano has no hardware encoder [verify]) and NVMe on its own link.
3. **On-premise small LLM or VLM:** 16 GB variant, data that cannot leave the site. Only if the measured tokens/s in `17` section 5 meets the customer's need.

**Pilot terms (proposal):**
- 5–20 units each;
- paid at a pilot price fixed in writing;
- 8 weeks;
- success criteria agreed before shipping (for example: N streams at 30 FPS for 4 weeks at 99% uptime);
- a named engineer as contact;
- the customer gives written feedback and a reference if the criteria are met.

**Pipeline.** Shortlist 10 candidates by 31 January 2027 to close 3 by 30 April 2027.

**Regulatory check before shipping.** Ask a BIS consultant whether units supplied for a paid evaluation under contract need BIS registration first, and whether WPC approval is needed for the radio. Until that answer is in, ship pilots with Wi-Fi disabled or the card not fitted.

## 7. Risks

| Risk | Effect | Mitigation | Owner |
|---|---|---|---|
| Rockchip documents late | every gate slips | escalate through the distributor now; meanwhile prepare everything not DDR-dependent (BOM quotes, case, firmware, benchmark rig) | you, Rockchip |
| Memory price or supply | margin (`16`); first articles delayed | quote two AVL suppliers; buy first-article and pilot memory now | you |
| DDR rate below 5500 MT/s | lower bandwidth, weaker LLM result | sweep on both densities; publish the measured rate | us |
| A0 needs more than one respin | GA moves to Q4 2027 | thorough review before gate 4 (`14` section 3; `07` open items) | us |
| EMC failure | certification delay | pre-scan at gate 6 | us, lab |
| Hailo driver on our kernel | Neo AI not ready for pilots | bring up Hailo-8 on a ROCK 5B+ with our kernel before A0 arrives | us |
| Margin below 30% at launch prices | loss per unit | decide prices from quotes, not from estimates (`16` section 5) | you |
