# Vayu Neo — Library and sourcing (Rev A0, Stage 2)

**Updated:** 13 December 2026 · **Status:** library complete for the captured schematic; part verification against vendor datasheets is open (vendor hosts were not reachable from the build machine).

## 1. Rules used

- A stock KiCad symbol is used where one exists for the exact part. Its pin numbers are the vendor's.
- A custom symbol is built only from a cited pin table. The source is in the symbol's Datasheet field and in the table below.
- Every symbol pin must land on a footprint pad. `tools/gen_neo.py` checks this for every placed part.
- Footprints are KiCad stock, or copied from Vayu Ultra (`hardware/kicad/vayu.pretty`). Ultra was not modified.
- Distributor numbers and prices are never estimated. Where they could not be read, the BOM says CONFIRM.

Check output (`docs/evidence/stage3-generator-check.json`):

```
passed  schematic  12 sheets, 1016 components, 0 missing footprints, 0 pin/pad mismatches, 0 duplicate refs
```

KiCad 9.0.3 ERC also checks that every symbol matches its library and every footprint link resolves: 0 `lib_symbol_issues`, 0 `footprint_link_issues` (`docs/evidence/stage3-erc.json`).

## 2. Parts other than generic passives

Generated from the exported netlist. Generic R, C, L, ferrites, diodes and FETs from the KiCad `Device` library are in the BOM (`hardware/bom/vayu-neo-bom.csv`).

| Symbol | Footprint | Refs (qty) | Symbol source | Datasheet |
|---|---|---|---|---|
| `Connector:Barrel_Jack_MountingPin` | `Connector_BarrelJack:BarrelJack_CUI_PJ-063AH_Horizontal` | J100 (1) | KiCad library (stock) |  |
| `Connector:Bus_M.2_Socket_E` | `Vayu:M.2_Socket_KeyE_TE_1-2199230-1` | J801 (1) | KiCad library (stock) | [link](http://read.pudn.com/downloads794/doc/project/3133918/PCIe_M.2_Electromechanical_Spec_Rev1.0_Final_11012013_RS_Clean.pdf#page=150) |
| `Connector:Conn_01x02_Pin` | `Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal` | J1201 (1) | KiCad library (stock) |  |
| `Connector:Conn_01x02_Pin` | `Connector_PinHeader_2.00mm:PinHeader_1x02_P2.00mm_Vertical` | J600 (1) | KiCad library (stock) |  |
| `Connector:Conn_01x03_Pin` | `Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical` | J904 (1) | KiCad library (stock) |  |
| `Connector:Conn_01x04_Pin` | `Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal` | J1202 (1) | KiCad library (stock) |  |
| `Connector:HDMI_A` | `Connector_HDMI:HDMI_A_Amphenol_10029449-x01xLF_Horizontal` | J1000 (1) | KiCad library (stock) | [link](https://en.wikipedia.org/wiki/HDMI) |
| `Connector:Micro_SD_Card_Det_Hirose_DM3AT` | `Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5` | J601 (1) | KiCad library (stock) | [link](https://www.hirose.com/product/en/download_file/key_name/DM3/category/Catalog/doc_file_id/49662/?file_category_id=4&item_id=195&is_series=1) |
| `Connector:TestPoint` | `TestPoint:TestPoint_Pad_D1.0mm` | TP12001, TP12002, TP12003 … (10) | KiCad library (stock) |  |
| `Connector:USB3_A_Stacked` | `Connector_USB:USB3_A_Molex_48406-0001_Horizontal_Stacked` | J901 (1) | KiCad library (stock) |  |
| `Connector:USB_A_Stacked` | `Connector_USB:USB_A_Wuerth_61400826021_Horizontal_Stacked` | J902 (1) | KiCad library (stock) |  |
| `Connector:USB_C_Receptacle` | `Connector_USB:USB_C_Receptacle_Amphenol_12401610E4-2A` | J900 (1) | KiCad library (stock) | [link](https://www.usb.org/sites/default/files/documents/usb_type-c.zip) |
| `Connector:USB_C_Receptacle_PowerOnly_6P` | `Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal` | J101 (1) | KiCad library (stock) | [link](https://www.usb.org/sites/default/files/documents/usb_type-c.zip) |
| `Connector_Audio:AudioJack4_SwitchTR1` | `Connector_Audio:Jack_3.5mm_PJ31060-I_Horizontal` | J1100 (1) | KiCad library (stock) |  |
| `Connector_Generic:Conn_02x20_Odd_Even` | `Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical` | J1200 (1) | KiCad library (stock) |  |
| `Connector_Generic_MountingPin:Conn_01x22_MountingPin` | `Connector_FFC-FPC:TE_2-1734839-2_1x22-1MP_P0.5mm_Horizontal` | J1001, J1002, J1003 (3) | KiCad library (stock) |  |
| `Interface_USB:FUSB302BMPX` | `Package_DFN_QFN:WQFN-14-1EP_2.5x2.5mm_P0.5mm_EP1.45x1.45mm` | U900 (1) | KiCad library (stock) | [link](http://www.onsemi.com/pub/Collateral/FUSB302B-D.PDF) |
| `Interface_USB:USB2514B_Bi` | `Package_DFN_QFN:QFN-36-1EP_6x6mm_P0.5mm_EP3.7x3.7mm` | U903 (1) | KiCad library (stock) | [link](http://ww1.microchip.com/downloads/en/DeviceDoc/00001692C.pdf) |
| `Mechanical:MountingHole_Pad` | `MountingHole:MountingHole_2.2mm_M2_Pad_Via` | H5, H6 (2) | KiCad library (stock) |  |
| `Mechanical:MountingHole_Pad` | `MountingHole:MountingHole_2.7mm_M2.5_Pad_Via` | H1, H2, H3 … (4) | KiCad library (stock) |  |
| `Power_Management:AP22816AKEWT` | `Package_TO_SOT_SMD:SOT-23-5` | U210, U211 (2) | KiCad library (stock) | [link](https://www.diodes.com/assets/Datasheets/AP22816_17_18.pdf) |
| `Power_Management:LM74700` | `Package_TO_SOT_SMD:SOT-23-6` | U100, U102 (2) | KiCad library (stock) | [link](http://www.ti.com/lit/gpn/LM74700-Q1) |
| `Power_Protection:TPD4E05U06DQA` | `Package_SON:USON-10_2.5x1.0mm_P0.5mm` | D10001, D10002, D9001 … (6) | KiCad library (stock) | [link](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf) |
| `Regulator_Linear:AP2112K-1.8` | `Package_TO_SOT_SMD:SOT-23-5` | U700 (1) | KiCad library (stock) | [link](https://www.diodes.com/assets/Datasheets/AP2112.pdf) |
| `Switch:SW_Push` | `Button_Switch_SMD:SW_SPST_TL3342` | SW1200, SW300, SW301 (3) | KiCad library (stock) |  |
| `Timer_RTC:PCF8563T` | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | U1201 (1) | KiCad library (stock) | [link](https://www.nxp.com/docs/en/data-sheet/PCF8563.pdf) |
| `Transistor_FET:CSD18540Q5B` | `Package_TO_SOT_SMD:TDSON-8-1` | Q100, Q102 (2) | KiCad library (stock) | [link](http://www.ti.com/lit/gpn/csd18540q5b) |
| `Transistor_FET:DMP3013SFV` | `Package_SON:Diodes_PowerDI3333-8` | Q101 (1) | KiCad library (stock) | [link](https://www.diodes.com/assets/Datasheets/DMP3013SFV.pdf) |
| `Vayu:9FGV0841AKILF` | `Vayu:Renesas_NDG48P2_VFQFPN-48_6x6mm_P0.4mm_EP4.2x4.2mm` | U701 (1) | Vayu Ultra | Renesas 9FGV0841 8-output 1.8 V PCIe clock generator (pin table as checked on Vayu Ultra) |
| `Vayu:Bus_M.2_Socket_M_Host` | `Vayu:M.2_Socket_KeyM_TE_1-2199230-5` | J700, J701 (2) | KiCad Bus_M.2_Socket_M, REFCLK re-typed input (host side) | [link](http://read.pudn.com/downloads794/doc/project/3133918/PCIe_M.2_Electromechanical_Spec_Rev1.0_Final_11012013_RS_Clean.pdf#page=155) |
| `Vayu:ES8388` | `Vayu:Everest_QFN-28-1EP_4x4mm_P0.45mm_EP2.6x2.6mm` | U1100 (1) | KiCad 10 library pin table, rebuilt; footprint down-converted from kicad-footprints eccfd9e | [link](http://www.everest-semi.com/pdf/ES8388%20DS.pdf) |
| `Vayu:HUSB238_xxxDD` | `Package_DFN_QFN:WDFN-10-1EP_3x3mm_P0.5mm_EP1.8x2.5mm` | U101 (1) | KiCad 10 library pin table (kicad-symbols), rebuilt for KiCad 7/9 | [link](https://cdn-learn.adafruit.com/assets/assets/000/125/150/original/husb238_datasheet_full.pdf) |
| `Vayu:LPDDR5_X32` | `Vayu:LPDDR5_x32_FBGA-315_PLACEHOLDER` | U500, U501 (2) | Vayu Ultra, ROCK 5B+ p14 (placeholder footprint) | Rockchip RK3588 LPDDR5 AVL part |
| `Vayu:LPJT4540-8GENL` | `Vayu:RJ45_LINK-PP_LPJT4540-8GENL_Horizontal` | J800 (1) | Vayu Ultra (LINK-PP drawing LP20082527) | LINK-PP LPJT4540-8GENL 2.5GBASE-T RJ45 with magnetics (drawing LP20082527) |
| `Vayu:RK3588` | `Vayu:RK3588_FCBGA-1088_23x23mm_P0.65mm` | U400 (1) | Vayu Ultra (ROCK 5B+ v1.2 ball map, S1) | Rockchip RK3588 datasheet (NDA) |
| `Vayu:RK806-1` | `Package_DFN_QFN:QFN-68-1EP_8x8mm_P0.4mm_EP5.2x5.2mm_ThermalVias` | U300 (1) | Vayu Ultra, ROCK 5B+ p31 | Rockchip RK806-1 (pin table: ROCK 5B+ v1.2 p31; CONFIRM vs Rockchip datasheet) |
| `Vayu:RK860` | `Package_CSP:ST_WLCSP-20_1.94x2.40mm_Layout4x5_P0.4mm` | U301, U302, U303 (3) | Vayu Ultra, ROCK 5B+ p30 | Rockchip RK860-2/-3 (pin table: ROCK 5B+ v1.2 p30; package CONFIRM) |
| `Vayu:RTL8125BG` | `Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.3x4.3mm` | U800 (1) | Vayu Ultra, ROCK 5B+ p25 | Realtek RTL8125BG (pin table: ROCK 5B+ v1.2 p25; package CONFIRM vs Realtek drawing) |
| `Vayu:SGM2576` | `Package_TO_SOT_SMD:SOT-23-5` | U306, U602 (2) | Vayu Ultra, ROCK 5B+ p30 | SG Micro SGM2576 (ROCK 5B+ p30) |
| `Vayu:SY6280` | `Package_TO_SOT_SMD:SOT-23-5` | U9001, U9002, U9003 … (5) | ROCK 5B+ p26 | Silergy SY6280AAC (ROCK 5B+ p26) |
| `Vayu:SY8089` | `Package_TO_SOT_SMD:SOT-23-5` | U304, U305, U801 (3) | Vayu Ultra, ROCK 5B+ p14/p30 | Silergy SY8089AAAC (ROCK 5B+ p14/p30) |
| `Vayu:TPS56637` | `Vayu:TI_RPA0010A_VQFN-HR-10_3x3mm` | U200, U201, U202 … (5) | Vayu Ultra | [link](https://www.ti.com/lit/ds/symlink/tps56637.pdf) |
| `Vayu:W25Q128JV` | `Package_SO:SOIC-8_5.23x5.23mm_P1.27mm` | U601 (1) | Vayu Ultra | Winbond W25Q128JV |
| `Vayu:eMMC_153` | `Vayu:eMMC_BGA-153_11.5x13mm_P0.5mm` | U600 (1) | Vayu Ultra, ROCK 5B+ p21 | JEDEC eMMC 5.1 BGA-153 (ball list: ROCK 5B+ v1.2 p21) |

## 3. Part decisions made at Stage 2

| Item | Decision | Why | Open point |
|---|---|---|---|
| Audio codec | **ES8388** (Everest), in place of ES8316 | No ES8316 symbol, footprint or reachable datasheet. ES8388 has a published pin table (KiCad 10 library) and a mainline Linux driver (`sound/soc/codecs/es8328`). It is the "ES8316-class" stereo codec with headphone driver and mic input the spec asks for. | VREF, VMID, mic-bias and DC-block values CONFIRM against the Everest datasheet (OI-AUD-01) |
| M.2 slot 3.3 V protection | **AP22816AKEWT** current-limited switch after each slot buck | No 3.3 V / 3 A eFuse symbol in the library, and no datasheet reachable to build one. AP22816 gives enable, current limit and a fault flag in SOT-23-5. | 3 A limit setting CONFIRM; replace with a true eFuse if the datasheet shows it cannot hold 3 A (OI-PWR-05) |
| USB 2.0 hub | **USB2514B** (Microchip), stock symbol | 4-port hub for C-01. Crystal is **24 MHz**; the Stage 1 note said 12 MHz and is corrected in `02-architecture.md`. | Strap, RBIAS (12k) and crystal load values CONFIRM (OI-USB-01) |
| PCIe reference clocks | **Renesas 9FGV0841** 8-output generator | Each Gen3 ×2 slot needs its own 100 MHz refclk, and PHY port 0/1 need theirs (C-08). Pin table already checked on Ultra. | Whether the SoC can source the slot clocks (OI-CLK-01); part lifecycle |
| Camera and DSI connectors | **TE 2-1734839-2**, 22-pos 0.5 mm, stock footprint | Pinout from the Raspberry Pi documentation repo (primary source, `tools/data/sources/rpi-camera-pinouts.adoc`). Closes OI-MECH-02. | Top or bottom contact must match the Pi 5 cable (OI-MECH-03) |
| Headset jack | **PJ31060-I** 3.5 mm 4-pole, stock footprint | CTIA headset with a tip-switch for headphone detect | Pole order vs the drawing (OI-AUD-02) |
| 12 V input | **CUI PJ-063AH** barrel jack | Stock footprint; locking-capable 5.5 × 2.1 mm | 6 A rating (OI-PWR-10) |
| PD sink | **HUSB238** (Hynetek) | Stand-alone PD sink, no firmware (C-02) | VSET/ISET resistor values from the HUSB238 table (OI-PWR-09) |
| NOR boot disable | ROCK 5B+ circuit: jumper J600 turns on Q600, which pulls FSPI_CLK to GND through 22 Ω | The Stage 1 plan (1 kΩ pull on CS0) cannot override the SoC driver. This circuit is proven on ROCK 5B+. | none |
| HDMI 2.1 FRL termination | GPIO3_C6 = HDMI0_TX_ON_H drives the 499 Ω termination FETs (ROCK 5B+ p17) | Needed for FRL mode | none |
| LPDDR5 | Footprint is a **placeholder** | The package depends on the AVL part (OI-SRC-04) | **Blocks placement (Stage 5)** |

## 4. Sourcing status

- BOM: `hardware/bom/vayu-neo-bom.csv`, written by `tools/bom.py` from the netlist.

```
info  bom  173 lines, 994 placed parts, 6 DNP, 16 not in BOM (test points, mounting holes), 55 lines with a selected MPN
warning  bom  118 lines need an MPN or value CONFIRM; prices CONFIRM on every line (OI-SRC-06)
```

- LCSC, Mouser and the vendor datasheet hosts (ti.com, diodes.com, everest-semi.com, rock-chips.com, radxa.com) returned 403 through the build machine's proxy. Alternates, distributor numbers and Rs. prices at 1K and 10K therefore stay CONFIRM. The fix is in OI-SRC-06: allow those hosts, or export the LCSC/Mouser carts and drop the CSVs into `tools/data/`.
- Generic passives carry value, voltage and package only. MPNs get assigned once the LCSC basic-parts list is available, so the JLC assembly fee stays low.

## 5. Gate

Stage 2 is **not signed off**. The library is complete and checked (pin/pad 0 mismatches, ERC library checks 0). Signing off needs the datasheet checks in section 3 and the sourcing data in section 4.
