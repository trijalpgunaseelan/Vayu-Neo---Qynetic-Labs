To: support@jlcpcb.com
Subject: Vayu Neo — 8-layer 1.6 mm stack-up and impedance confirmation before layout

Hello,

We are starting the layout of a new 8-layer board (100 × 72 mm, Rockchip RK3588 in a 0.65 mm pitch BGA, LPDDR5) and would like your engineers to confirm a stack-up before we route. This follows the same process as our Vayu One orders (JLC12121H-2313 and JLC12161H-2313).

What we would like to build:

| Layer | Use | Copper | Dielectric below |
|---|---|---|---|
| L1 | signal, components | 1 oz finished | prepreg about 0.10 mm |
| L2 | ground plane | 0.5 oz | core about 0.13 mm |
| L3 | signal (stripline) | 0.5 oz | prepreg about 0.13 mm |
| L4 | ground plane | 0.5 oz | core, thickness as needed for 1.6 mm |
| L5 | power plane | 0.5 oz | prepreg about 0.13 mm |
| L6 | signal (stripline) | 0.5 oz | core about 0.13 mm |
| L7 | ground plane | 0.5 oz | prepreg about 0.10 mm |
| L8 | signal, components | 1 oz finished | |

Board 1.6 mm, ENIG, green mask, via-in-pad epoxy filled and copper capped (POFV) on all vias.

Questions:

1. Which of your standard 8-layer 1.6 mm impedance stack-ups is closest to the table above? Please send its name, every core and prepreg thickness, prepreg type and Dk, and copper weights.
2. On that stack-up, please confirm or correct the widths in the attached `JLC-impedance-requirements.csv`: 50 Ω single-ended, 90 Ω and 100 Ω differential, on the outer layers (L1, L8) and the inner signal layers (L3, L6).
3. Please confirm that 3.5 mil (0.089 mm) track and space is allowed everywhere, and 3 mil (0.0762 mm) inside the two BGA fan-out areas (the SoC and two LPDDR5 packages), as on Vayu One.
4. Via sizes: 0.15 mm drill / 0.30 mm pad for BGA via-in-pad and 0.20 / 0.40 mm elsewhere. Is that within your standard process for 8 layers with POFV?
5. Do you offer laser-drilled microvias (1+N+1 HDI) on 8 layers? If yes, please send the rules and the price difference for 10 and 100 boards. We plan to route without them, but want the option.

We will set the layout to the stack-up you recommend and send the impedance sheet again with the Gerbers.

Best regards,
Trijal P G
Founder | Qynetic Labs Private Limited
Chennai, India | contact@qyneticlabs.com | +91 92174 21779 | qyneticlabs.com
