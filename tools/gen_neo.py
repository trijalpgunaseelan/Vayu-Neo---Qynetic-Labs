#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Generate the Vayu Neo KiCad 7 schematic (Stage 3).

Writes hardware/kicad/: vayu-neo.kicad_pro, vayu-neo.kicad_sch (root), sheets/*.kicad_sch,
vayu.kicad_sym (custom symbols), sym-lib-table, fp-lib-table. It never writes a .kicad_pcb:
the board is created once in Stage 5 and then only edited by script.

Checks run here (generator exits non-zero on any failure):
  - every symbol pin has a net or an explicit NC (schgen.Sheet.add)
  - every footprint exists, and every symbol pin number exists as a pad in it
  - no duplicate reference designators
Then run:  kicad-cli sch erc  (tools/run_erc.py)

Run: python3 tools/gen_neo.py
"""
import json
import shutil
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schgen import check_footprints, check_pads, dump  # noqa: E402
import neo_parts  # noqa: E402
import neo_sheet  # noqa: E402
import neo_sheets_power as SP  # noqa: E402
import neo_sheets_core as SC  # noqa: E402
import neo_sheets_io as SI  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "hardware" / "kicad"
EVID = ROOT / "docs" / "evidence"
PROJECT = "vayu-neo"
REV = "A0"
DATE = "2026-12-13"

SHEETS = [
    ("01-power-input", SP.sheet_input),
    ("02-pol-rails", SP.sheet_pol),
    ("03-pmic-core", SP.sheet_pmic),
    ("04-soc", SC.sheet_soc),
    ("05-lpddr5", lambda: SC.sheet_lpddr5()[0]),
    ("06-storage-boot", SC.sheet_storage),
    ("07-pcie-m2", SI.sheet_pcie),
    ("08-eth-wifi", SI.sheet_eth),
    ("09-usb", SI.sheet_usb),
    ("10-video", SI.sheet_video),
    ("11-audio", SI.sheet_audio),
    ("12-gpio-misc", SI.sheet_misc),
]


def uid():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def gen_root(rid, sheets):
    out = [f'(kicad_sch (version 20230121) (generator eeschema)\n  (uuid {rid})\n  (paper "A3")\n',
           f'  (title_block (title "Vayu Neo - top level") (date {q(DATE)}) (rev {q(REV)}) '
           f'(company "Qynetic Labs Private Limited")\n'
           f'    (comment 1 "VAYU NEO rev A0 | RK3588 | 8L | 2026-12") (comment 2 "Sheets connect through global labels"))\n',
           "  (lib_symbols)\n",
           f'  (text "VAYU NEO  Rev {REV}  -  RK3588 Pico-ITX 100 x 72 mm, 8-layer HDI" (at 25.4 22.86 0)\n'
           f'    (effects (font (size 3 3) bold) (justify left bottom)) (uuid {uid()}))\n']
    cols, x0, y0, w, h, dx, dy = 4, 30.48, 40.64, 76.2, 25.4, 96.52, 40.64
    for i, (fname, title, suuid) in enumerate(sheets):
        x, y = x0 + (i % cols) * dx, y0 + (i // cols) * dy
        out.append(
            f"  (sheet (at {x:.2f} {y:.2f}) (size {w:.2f} {h:.2f}) (fields_autoplaced)\n"
            f"    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {suuid})\n"
            f"    (property \"Sheetname\" {q(fname)} (at {x:.2f} {y - 0.71:.2f} 0)\n"
            f"      (effects (font (size 1.27 1.27)) (justify left bottom)))\n"
            f"    (property \"Sheetfile\" {q('sheets/' + fname + '.kicad_sch')} (at {x:.2f} {y + h + 0.59:.2f} 0)\n"
            f"      (effects (font (size 1.27 1.27)) (justify left top)))\n"
            f"    (instances (project {q(PROJECT)} (path \"/{rid}\" (page \"{i + 2}\"))))\n  )\n")
        out.append(f'  (text {q(title)} (at {x + 2:.2f} {y + h / 2:.2f} 0) (effects (font (size 1.5 1.5)) '
                   f'(justify left)) (uuid {uid()}))\n')
    out.append('  (sheet_instances (path "/" (page "1")))\n)\n')
    (OUT / f"{PROJECT}.kicad_sch").write_text("".join(out))


NETCLASSES = [  # Stage 4 widths from tools/zsolve.py on the proposed stack (docs/04-stackup-rules.md).
    # name, clearance, track, diff_w, diff_gap, patterns. Track and gap are the OUTER-layer values;
    # hardware/kicad/vayu-neo.kicad_dru sets the inner-layer values. Patterns use KiCad wildcards.
    ("Default", 0.1, 0.127, 0.127, 0.15, []),
    ("SE_50", 0.1, 0.142, 0.142, 0.15, ["EMMC_*", "SDMMC_*", "FSPI_*", "*ST_SD_CLK", "I2S0_*"]),
    ("DDR", 0.089, 0.142, 0.089, 0.147, ["DDR_*"]),  # 50 R SE / 100 R diff, as Vayu One rev 2; RK3588 LPDDR5 value OI-SRC-02
    ("USB_90", 0.15, 0.089, 0.089, 0.098, ["USB*_D?", "USB*_SS*", "TYPEC0_SS*", "TYPEC0_USB2_D?",
                                           "*US_*_D?", "*US_*_DPR", "*US_*_DMR", "*US_*_TX*", "*US_*_RX*"]),
    ("PCIE_100", 0.15, 0.089, 0.089, 0.147, ["PCIE*_TX*", "PCIE*_RX*", "PCIE*REFCLK*", "*PC_*_PER*",
                                             "*PC_*_REFCLK*", "*EW_WF_PER*", "*EW_HS*"]),
    ("DIFF_100", 0.15, 0.089, 0.089, 0.147, ["HDMI_TX0_D*", "HDMI_TX0_SBD*", "*VD_TX_D*", "*VD_TX_SBD*", "CSI*_D*", "CSI*_CLK*", "DSI_D*",
                                             "DSI_CLK*", "*EW_MDI*"]),
    ("PWR", 0.1, 0.3, 0.2, 0.2, [  # 0.1 mm: IPC-2221 Table 6-1 B2 for <= 30 V, CONFIRM vs the standard
            "VIN_SYS", "VCC4V0_SYS", "5V0_SYS", "3V3_*", "VDD_*", "VCC_*", "VDD2*", "VDDQ*"]),
]


def net_settings():
    """Net classes in KiCad 9 form (net_settings meta 4, class priority)."""
    classes, patterns = [], []
    for i, (n, cl, tw, dw, dg, pats) in enumerate(NETCLASSES):
        classes.append({"name": n, "priority": 2147483647 if n == "Default" else i, "clearance": cl,
                        "track_width": tw, "diff_pair_width": dw, "diff_pair_gap": dg,
                        "diff_pair_via_gap": 0.25, "via_diameter": 0.45, "via_drill": 0.2,
                        "microvia_diameter": 0.25, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12,
                        "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
                        "schematic_color": "rgba(0, 0, 0, 0.000)"})
        patterns += [{"netclass": n, "pattern": p} for p in pats]
    return {"classes": classes, "meta": {"version": 4}, "net_colors": None,
            "netclass_assignments": None, "netclass_patterns": patterns}


def apply_netclasses(path=None):
    """Re-apply the net classes to the project file only. gen_pcb.py calls this after pcbnew saves the board,
    because that save rewrites the project file with the Default class alone."""
    path = path or OUT / f"{PROJECT}.kicad_pro"
    proj = json.loads(path.read_text())
    proj["net_settings"] = net_settings()
    path.write_text(json.dumps(proj, indent=2) + "\n")


def gen_project(rid):
    """Write the project file in KiCad 9 form (project meta 3). Merge into an existing project file so the
    board settings pcbnew keeps there (design rules, stack-up) survive."""
    path = OUT / f"{PROJECT}.kicad_pro"
    proj = json.loads(path.read_text()) if path.exists() else {}
    proj.setdefault("meta", {})["filename"] = f"{PROJECT}.kicad_pro"
    proj["meta"]["version"] = max(3, proj["meta"].get("version", 3))
    proj["net_settings"] = net_settings()
    proj.setdefault("schematic", {"legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1}})
    proj.setdefault("erc", {"meta": {"version": 0}, "pin_map": [], "rule_severities": {}})
    proj["sheets"] = [[rid, ""]]
    proj.setdefault("text_variables", {}).update({"REV": REV, "BOARD": "Vayu Neo"})
    path.write_text(json.dumps(proj, indent=2) + "\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sd = OUT / "sheets"
    if sd.exists() and any(sd.iterdir()):
        bk = ROOT / "archive" / f"sheets-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copytree(sd, bk)
        for f in sd.glob("*.kicad_sch"):
            f.unlink()
    sd.mkdir(exist_ok=True)
    rid = uid()
    built, meta = [], []
    for fname, fn in SHEETS:
        for paper, _, _ in neo_sheet.PAPERS:  # smallest paper the sheet fits on
            neo_sheet.FORCE_PAPER = paper
            s = fn()
            if s.fits():
                break
        neo_sheet.FORCE_PAPER = None
        suuid = uid()
        (sd / f"{fname}.kicad_sch").write_text(s.render(REV, DATE, rid, suuid))
        built.append(s)
        meta.append((fname, s.title, suuid))
    real = [p for s in built for p in s.parts if not p["ref"].startswith("#")]
    for s in built:
        s.parts = [p for p in s.parts if not p["ref"].startswith("#")]
    bad = check_footprints(built)
    padbad = check_pads(built)
    refs = [(p["ref"], p["unit"]) for p in real]
    dup = sorted({r for r in refs if refs.count(r) > 1})
    lib = "(kicad_symbol_lib (version 20220914) (generator vayu_neo_gen)\n"
    for _, node in neo_parts.CUSTOM:
        lib += "  " + dump(node, 1) + "\n"
    lib += "  " + SC.soc_fragment().strip() + "\n"
    lib += "  " + dump(SC.lp5_symbol(), 1) + "\n"
    (OUT / "vayu.kicad_sym").write_text(lib + ")\n")
    (OUT / "fp-lib-table").write_text('(fp_lib_table\n  (lib (name "Vayu")(type "KiCad")(uri "${KIPRJMOD}/vayu.pretty")'
                                      '(options "")(descr "Vayu Neo custom footprints"))\n)\n')
    (OUT / "sym-lib-table").write_text('(sym_lib_table\n  (lib (name "Vayu")(type "KiCad")(uri "${KIPRJMOD}/vayu.kicad_sym")'
                                       '(options "")(descr "Vayu Neo custom symbols from cited pin tables"))\n)\n')
    gen_root(rid, meta)
    gen_project(rid)
    confirms = [c for s in built for c in s.confirms]
    comps = sorted({p["ref"] for p in real})
    report = {
        "stage": 3, "check": "generator", "date": DATE,
        "sheets": [m[0] for m in meta], "components": len(comps),
        "missing_footprints": [list(map(str, b)) for b in bad],
        "pins_without_pads": [list(map(str, b)) for b in padbad],
        "duplicate_refs": [list(map(str, d)) for d in dup],
        "status": "passed" if not (bad or padbad or dup) else "failed",
        "pwr_flag_nets": sorted({n for s in built for n in getattr(s, "flags", [])}),
        "confirm_values": [dict(sheet=c[0], ref=c[1], value=c[2], mpn=c[3]) for c in confirms],
    }
    EVID.mkdir(parents=True, exist_ok=True)
    (EVID / "stage3-generator-check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{'passed' if report['status'] == 'passed' else 'failed'}  schematic  {len(meta)} sheets, "
          f"{len(comps)} components, {len(bad)} missing footprints, {len(padbad)} pin/pad mismatches, {len(dup)} duplicate refs")
    print(f"warning  schematic  {len(confirms)} values marked CONFIRM (docs/evidence/stage3-generator-check.json)")
    if report["status"] != "passed":
        for b in (bad + padbad + dup)[:30]:
            print("   ", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
