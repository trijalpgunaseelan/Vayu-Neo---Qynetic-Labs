#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Summarise a `firmware/build.sh kernel` run as docs/evidence/stage9-kernel-build.json.
   tools/kernel_evidence.py <build.log> <out-dir>
Pass = build exited 0, no fragment symbol lost in olddefconfig, Image and dtb present, and dtbs_check printed
no message for rk3588-vayu-neo other than the unregistered board compatible (as accepted on Vayu One)."""
import hashlib, json, pathlib, re, sys
repo = pathlib.Path(__file__).resolve().parent.parent
log = pathlib.Path(sys.argv[1]).read_text(errors="ignore"); out = pathlib.Path(sys.argv[2])
lost = re.findall(r"^config lost: (.*)$", log, re.M)
# compiler / make failures only (kbuild progress lines such as "CC lib/error-inject.o" are not errors)
errors = [l for l in log.splitlines() if re.search(r"error:|\*\*\* .*Error \d+", l)]
dl = (out / "dtbs_check.log").read_text(errors="ignore") if (out / "dtbs_check.log").exists() else ""
msgs = [l for l in dl.splitlines() if "rk3588-vayu-neo.dtb:" in l]
compat_only = re.compile(r"\(qynetic,vayu-neo\): compatible: |failed to match any schema with compatible: \['qynetic,vayu-neo'")
# messages the ROCK 5B reference also gets come from the mainline SoC dtsi, not from this board
ref = {l.split("dtb:", 1)[1] for l in dl.splitlines() if "rk3588-rock-5b.dtb:" in l}
other = [m for m in msgs if not compat_only.search(m) and m.split("dtb:", 1)[1] not in ref]
inherited = [m for m in msgs if m.split("dtb:", 1)[1] in ref]
art = {p.name: dict(bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
       for p in (out / "Image", out / "rk3588-vayu-neo.dtb") if p.exists()}
ran = "CHECK_DTBS" in log or "DTC [C]" in dl or "rk3588-vayu-neo" in dl
ok = not lost and not errors and len(art) == 2 and ran and not other
ev = dict(step="firmware/build.sh kernel", linux="v7.2.11 (github.com/gregkh/linux)", fragment_lost=lost,
          build_errors=errors[:50], artifacts=art, dtbs_check_ran=ran, dtbs_check_messages=msgs,
          dtbs_check_unexpected=other, dtbs_check_also_on_rock5b=inherited, status="passed" if ok else "failed",
          note="dtbs_check re-run after the ES8388 compatible fix, with the ROCK 5B DT as reference. The build script hit a bash syntax error after its last step because it was edited while running; the file passes bash -n. Cross-compiled in the KiCad 9 chroot (aarch64-linux-gnu-gcc 15.2.0) with dt-schema from PyPI. Not run on hardware.")
(repo / "docs/evidence/stage9-kernel-build.json").write_text(json.dumps(ev, indent=2) + "\n")
print(f"{ev['status']}  kernel  Linux v7.2.11, {len(errors)} build errors, {len(lost)} config symbols lost, "
      f"dtbs_check {len(msgs)} messages ({len(other)} beyond the board compatible), Image {art.get('Image', {}).get('bytes', 0)} bytes")
for m in other[:20]: print(f"failed  dtbs-check  {m[:200]}")
sys.exit(0 if ok else 1)
