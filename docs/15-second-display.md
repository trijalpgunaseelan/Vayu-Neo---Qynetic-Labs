# Vayu Neo — Second display output: fit check and trade-offs (Rev A0)

**Updated:** 15 December 2026 · **Status:** analysis; no design change made. Measurements come from the placed board `hardware/kicad/vayu-neo.kicad_pcb` (courtyard boxes, pcbnew API, 15 December 2026).

## 1. Correction to the brief

The brief lists "one display output against two on RK3588 rivals". The A0 design already has two external display outputs plus a panel output:

| Output | SoC block | Connector | Source |
|---|---|---|---|
| HDMI 2.1 (up to 8K60, from the spec) | HDMI/eDP TX0 | J1000 HDMI type A, rear edge | `01-specification.md`, `02-architecture.md` |
| DisplayPort 1.4 alt mode | USBDP PHY0 (TYPEC0) | J900 USB-C data, rear edge, FUSB302B for PD and alt mode | `01` (C-02), `02` |
| MIPI DSI 4-lane | DC-PHY0 TX | J1003 22-pin FPC, front edge | `01`, `02` |

So the gap against ROCK 5B+ is narrower than stated: two full-size HDMI outputs plus HDMI in, against our HDMI plus DP over USB-C.

**Please confirm** whether the gap you mean is "a second full-size HDMI port". The rest of this document assumes it is.

Limits of the USB-C DP output that buyers will notice:

- They need a USB-C to HDMI or DP cable or adapter.
- With all four lanes used for DP, the port carries USB 2.0 only. With a 2 + 2 split it carries DP plus USB 3 [CONFIRM in the RK3588 TRM, USBDP chapter].
- The maximum DP mode and the number of simultaneous displays (VOP2 video ports) must come from the RK3588 datasheet and TRM (OI-SRC-01). Do not advertise "three displays at once" until bring-up shows it.

## 2. Is a second HDMI electrically free?

Yes. **HDMI/eDP TX1 is unused at A0** (`08-soc-pinmux.md` line 352: REXT_HDMITX1 terminated, PHY unused). USBDP PHY1 is not free; it drives a USB-A 3.0 port.

Adding HDMI on TX1 needs:
- 4 differential pairs plus SBD;
- DDC, CEC and HPD on free GPIOs in a 3.3 V domain, with level shifting as on TX0 [CONFIRM free pins in `08`];
- a 5 V supply with current limit;
- ESD protection;
- the FRL termination switch if HDMI 2.1 FRL is wanted on TX1 (as GPIO3_C6 does for TX0).

## 3. Does it fit 100 × 72 mm?

Edge occupancy on the placed board (top side, courtyards):

| Edge | Connectors (x or y range, mm) | Free space |
|---|---|---|
| Rear (y = 72) | J900 0.6–11.4, J1000 13.3–31.9, J901 33.4–51.2, J902 52.6–69.8, J800 71.6–90.4 | gaps of 1.4–1.9 mm between connectors; **9.6 mm free at x 90.4–100** |
| Right (x = 100) | J1001 y 8.0–25.6, J1002 y 27.4–45.0 | y 45–72, but J800's body reaches x 90.4, so only 9.6 mm of depth |
| Left (x = 0) | J100, J1100, J101, plus J601 (bottom) | none usable |
| Front (y = 0) | J1200 x 23–75, J1003 x 76–93.6, JST J1201/J1202 | none usable |
| Rear-right corner | x 90.4–100, y 60–72 | **empty on both sides** (no parts placed there) |

A full-size HDMI type A (J1000's courtyard is 18.6 × 11.5 mm) **does not fit** anywhere on the edge without removing another connector.

## 4. Options

| Option | What changes | Pros | Cons |
|---|---|---|---|
| **A. Keep A0** (HDMI + USB-C DP + DSI) | nothing | no cost or schedule; already two external outputs | the second output needs an adapter; marketing must explain it |
| **B. Add micro-HDMI (type D) from TX1** in the rear-right corner | schematic sheet change; one connector in the 9.6 mm × 12 mm free corner; route TX1 from the SoC | a real second HDMI with no port lost; routing has not started, so the layout cost is low now | the receptacle width must fit 9.6 mm with keep-outs [CONFIRM a part datasheet]; micro-HDMI is fragile; TX1 route ~65–85 mm (est.) from the SoC's rear-left ball corner (TX0 balls at x 32, y 44–47) to x ~95, against ~26 mm for TX0, so HDMI 2.1 FRL rates on TX1 may need a redriver or a TMDS-only (HDMI 2.0) limit [ASK ROCKCHIP for the TX1 trace limit]; crosses the USB and RJ45 area on inner layers; BOM +$1.5–2.5 (est.); Stage 3 checks re-run |
| **C. Replace the USB 2.0 stack J902 with a full-size HDMI from TX1** | J902 (17.2 mm) out, HDMI (18.6 mm) in; neighbours shift about 1.4 mm into existing gaps [CONFIRM by re-placement] | matches ROCK 5B+ (2 × HDMI); full-size, robust | loses two USB-A 2.0 ports (2 USB-A 3.0 remain); USB 2.0 hub use changes; a locked A0 decision changes; rear-edge gaps drop to about 0.5 mm, tight for the case |
| **D. DP alt mode on the power USB-C as well** | J101 gets a PD controller with alt mode, and DP lanes from a free PHY | no new connector | no free USBDP PHY: PHY1 drives USB-A 3.0, so it would cost the USB 3 host; adds a second FUSB302B; locked C-02 changes |
| E. Bottom-side connector | — | — | rejected: the case floor is the AI-card heat sink (OI-DEC-11) |

## 5. Recommendation

- **A0: option A.** The board already has two external outputs. Describe them correctly: "HDMI 2.1 + DisplayPort 1.4 over USB-C + MIPI DSI". Prove dual-display operation at bring-up.
- **Decide B or C before Stage 6 routing starts**, while it is still cheap.
  - Pick B if you want to keep every USB port.
  - Pick C if a full-size second HDMI matters more to buyers than two USB 2.0 ports.
  - Either needs your approval: it changes a locked A0 decision (C) or adds a connector (B).
  - I have not made the change.
