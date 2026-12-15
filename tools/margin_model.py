#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""BOM and gross-margin model for Vayu Neo SKUs.

Usage: tools/margin_model.py [inputs.json] [--json out.json]
All costs are estimates from tools/data/margin_inputs.json until replaced by quotes.
"""
import json, sys

def load(path):
    with open(path) as f:
        return json.load(f)

def skus(d):
    acc = d["accelerator"]; pad = d["accelerator_thermal_pad_and_screw"]
    return [("8GB", 8, False), ("16GB", 16, False), ("NeoAI_8GB", 8, True)], acc, pad

def cost(d, vol, gb, usd_per_gb, with_acc):
    key = "u1k" if vol == 1000 else "u10k"
    base = sum(l[key] for l in d["lines"])
    mem = gb * usd_per_gb
    acc = (d["accelerator"][key] + d["accelerator_thermal_pad_and_screw"][key]) if with_acc else 0.0
    material = base + mem + acc
    oh = sum(d["overheads_pct_of_material"].values()) * material
    return {"base_usd": round(base, 2), "memory_usd": mem, "accelerator_usd": round(acc, 2),
            "overheads_usd": round(oh, 2), "cogs_usd": round(material + oh, 2),
            "cogs_rs": round((material + oh) * d["fx_rs_per_usd"])}

def main():
    argv = sys.argv[1:]
    out = None
    if "--json" in argv:
        i = argv.index("--json"); out = argv[i + 1]; del argv[i:i + 2]
    path = argv[0] if argv else "tools/data/margin_inputs.json"
    d = load(path)
    gst, gm = d["gst"], d["target_gross_margin"]
    rows = []
    for name, gb, acc in skus(d)[0]:
        for vol in (1000, 10000):
            for upg in d["memory_usd_per_gb"]:
                c = cost(d, vol, gb, upg, acc)
                min_ex = c["cogs_rs"] / (1 - gm)
                r = {"sku": name, "volume": vol, "memory_usd_per_gb": upg, **c,
                     "min_price_ex_gst_rs": round(min_ex), "min_price_incl_gst_rs": round(min_ex * (1 + gst))}
                for label, p in d["prices_incl_gst"].get(name, {}).items():
                    ex = p / (1 + gst)
                    r["gm_at_" + label] = round((ex - c["cogs_rs"]) / ex, 3)
                rows.append(r)
    for r in rows:
        gms = " ".join(f"{k[6:]} {v:+.0%}" for k, v in r.items() if k.startswith("gm_at_"))
        print(f"info  margin  {r['sku']:<10} {r['volume']:>5} units  mem ${r['memory_usd_per_gb']}/GB  "
              f"COGS Rs {r['cogs_rs']:,}  30% GM needs Rs {r['min_price_incl_gst_rs']:,} incl. GST  GM: {gms}")
    if out:
        with open(out, "w") as f:
            json.dump({"inputs": path, "status": "estimate", "fx_rs_per_usd": d["fx_rs_per_usd"],
                       "gst": gst, "target_gross_margin": gm, "rows": rows}, f, indent=1)
            f.write("\n")

if __name__ == "__main__":
    main()
