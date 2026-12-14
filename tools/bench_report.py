#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""Turn qrt-bench run files (docs/12-benchmark-plan.md section 6) into the comparison table.

usage: python3 tools/bench_report.py <runs_dir> [--md out.md]
       python3 tools/bench_report.py --selftest
Groups runs by device, takes the median of the repeats, and rejects a device whose runs show
throttling (temperature log reaching 'throttle_c'), fewer than 3 repeats, or a spread over 5 %.
"""
import json
import statistics
import sys
import tempfile
from pathlib import Path

THROTTLE_C = 85.0  # flag; replace with the SoC's trip point from the Rockchip datasheet (OI-SRC-01)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def load(d):
    runs = {}
    for f in sorted(Path(d).glob("*.json")):
        r = json.loads(f.read_text())
        runs.setdefault(r["device"], []).append(r)
    return runs


def summarise(runs):
    rows, problems = [], []
    for dev, rs in sorted(runs.items()):
        fps = [r["frames"] / r["seconds"] for r in rs]
        watts = [statistics.mean(r["power_w"]) for r in rs]
        lat = [x for r in rs for x in r["latency_ms"]]
        med = statistics.median(fps)
        spread = (max(fps) - min(fps)) / med if med else 1.0
        if len(rs) < 3:
            problems.append(f"{dev}: {len(rs)} repeats, need 3")
        if spread > 0.05:
            problems.append(f"{dev}: spread {spread:.1%} over 5 %")
        if any(max(r["temp_c"] or [0]) >= THROTTLE_C for r in rs):
            problems.append(f"{dev}: temperature reached {THROTTLE_C} C")
        w = statistics.median(watts)
        price = rs[0].get("price_rs") or 0
        rows.append(dict(device=dev, fps=round(med, 1), p50=round(pct(lat, 50), 2), p99=round(pct(lat, 99), 2),
                         watts=round(w, 2), fps_per_w=round(med / w, 2) if w else None,
                         rs_per_fps=round(price / med) if price and med else None,
                         map=rs[0].get("map50_95"), price_date=rs[0].get("price_date", "")))
    return rows, problems


def table(rows):
    out = ["| Device | FPS | p50 ms | p99 ms | Board W | FPS/W | Rs./FPS | mAP | Price date |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        rpf = f"Rs. {r['rs_per_fps']:,}" if r["rs_per_fps"] else "-"
        out.append(f"| {r['device']} | {r['fps']} | {r['p50']} | {r['p99']} | {r['watts']} | {r['fps_per_w']} | "
                   f"{rpf} | {r['map']} | {r['price_date']} |")
    return "\n".join(out)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        for k in range(3):  # synthetic: 100 fps at 10 W, price 20000 -> 10 FPS/W, Rs. 200/FPS
            Path(d, f"x{k}.json").write_text(json.dumps(dict(device="X", frames=6000, seconds=60.0,
                latency_ms=[10.0] * 95 + [20.0] * 5, power_w=[10.0], temp_c=[50.0], map50_95=0.4,
                price_rs=20000, price_date="13 December 2026")))
        Path(d, "y0.json").write_text(json.dumps(dict(device="Y", frames=100, seconds=1.0, latency_ms=[1.0],
                                                      power_w=[5.0], temp_c=[90.0])))
        rows, probs = summarise(load(d))
    x = rows[0]
    ok = (x["fps"] == 100.0 and x["fps_per_w"] == 10.0 and x["rs_per_fps"] == 200 and x["p99"] == 20.0
          and any("Y: 1 repeats" in p for p in probs) and any("Y: temperature" in p for p in probs)
          and not any(p.startswith("X") for p in probs))
    print(f"{'passed' if ok else 'failed'}  bench-report  selftest: metrics and 2 injected faults")
    return ok


def main():
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    rows, probs = summarise(load(sys.argv[1]))
    md = table(rows)
    print(md)
    for p in probs:
        print(f"error  bench-report  {p}")
    if "--md" in sys.argv:
        Path(sys.argv[sys.argv.index("--md") + 1]).write_text(md + "\n")
    print(f"{'passed' if not probs else 'failed'}  bench-report  {len(rows)} devices, {len(probs)} problems")
    sys.exit(0 if not probs else 1)


if __name__ == "__main__":
    main()
