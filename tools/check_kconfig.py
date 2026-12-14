#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Check that every CONFIG_ symbol in firmware/linux/vayu-neo.config exists in the kernel tree's Kconfig files.
   tools/check_kconfig.py /path/to/linux   -> docs/evidence/stage9-kconfig-check.json"""
import json, pathlib, re, subprocess, sys
repo = pathlib.Path(__file__).resolve().parent.parent
k = pathlib.Path(sys.argv[1])
syms = set()
for f in k.rglob("Kconfig*"):
    syms.update(re.findall(r"^\s*(?:menu)?config\s+([A-Z0-9_]+)", f.read_text(errors="ignore"), re.M))
frag = repo / "firmware/linux/vayu-neo.config"
want = re.findall(r"^CONFIG_([A-Z0-9_]+)=", frag.read_text(), re.M)
missing = [s for s in want if s not in syms]
ver = subprocess.run(["git", "-C", str(k), "describe", "--tags"], capture_output=True, text=True).stdout.strip()
out = dict(kernel=ver, fragment=str(frag.relative_to(repo)), symbols=len(want), kconfig_symbols=len(syms),
           missing=missing, status="passed" if not missing else "failed")
(repo / "docs/evidence/stage9-kconfig-check.json").write_text(json.dumps(out, indent=2) + "\n")
print(f"{out['status']}  kconfig  {len(want)} symbols in the fragment, {len(missing)} not in kernel {ver}"
      + (": " + " ".join(missing) if missing else ""))
sys.exit(1 if missing else 0)
