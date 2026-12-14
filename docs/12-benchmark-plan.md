# Vayu Neo — Benchmark plan vs Jetson Orin Nano (Rev A0, Stage 10)

**Updated:** 13 December 2026 · **Status:** plan. No numbers yet: every figure in the comparison comes from our own measurement of both boards on the same bench. We do not quote vendor figures as results.

## 1. Question

What does a customer get per rupee and per watt when running a real detector? We answer it with one model, one dataset and one meter, run on both boards.

## 2. Devices under test

| ID | Board | Accelerator | Software | Notes |
|---|---|---|---|---|
| N0 | Vayu Neo 8 GB | RK3588 NPU only | RKNN toolkit and runtime (version recorded) | no M.2 card fitted |
| N1 | Vayu Neo 8 GB | Hailo-8L M.2 in the AI slot (Gen3 ×2) | HailoRT (version recorded) | Hailo lane width OI-HAI-01 |
| N2 | Vayu Neo 8 GB | Hailo-8 M.2 (if available) | HailoRT | optional |
| J0 | NVIDIA Jetson Orin Nano 8 GB developer kit | Ampere GPU (+ DLA if the model maps) | JetPack and TensorRT (versions recorded), power mode recorded | retail unit, bought in India, receipt kept |

Each board runs its vendor's highest sustained power mode that needs no extra cooling beyond the stock or Qynetic heatsink and fan. Mode names and clocks go in the report.

## 3. Workload

| Item | Setting |
|---|---|
| Model | YOLOX-S (Apache-2.0), 640 × 640, 80 COCO classes; one ONNX export used for all targets |
| Precision | INT8 on every target, calibrated on the same 500 COCO train2017 images |
| Accuracy | mAP@0.5:0.95 on COCO val2017 (5000 images) after quantization, per target; a target that loses more than 2.0 points vs FP32 is reported with that note |
| Pre/post-processing | letterbox, NMS (IoU 0.65, score 0.01 for mAP; score 0.3 for FPS) on the board's CPU, timed separately |
| Throughput run | best batch size per target, 10 min warm-up, then 10 min measured |
| Latency run | batch 1, 1000 frames after warm-up; report p50, p90, p99 |
| Pipeline run | 1080p30 H.264 file decoded on the board's hardware decoder, end to end to boxes; sustained FPS and streams handled at 30 FPS |

## 4. Measurement

| Quantity | How | Instrument |
|---|---|---|
| Power | at the board's DC input, the whole board, averaged over the 10 min run | one inline USB-C PD / DC power meter with logging, used on both boards (Vayu Neo has no on-board input telemetry at A0) |
| Idle power | Linux idle, display off, Ethernet up | same meter |
| Temperature | SoC sensor every 1 s; ambient logged | `/sys/class/thermal`, external thermometer |
| Throttling | clock readback every 1 s; any drop flags the run | sysfs |
| Ambient | 25 ± 2 °C, open bench, board horizontal | |

Each run repeats 3 times; the report gives the median and the spread.

## 5. Metrics in the report

| Metric | Formula |
|---|---|
| FPS (model) | frames / measured seconds, inference only |
| FPS (pipeline) | frames / seconds, decode to boxes |
| Latency | p50 / p90 / p99, batch 1, ms |
| Board W | mean input power during the throughput run |
| FPS per W | FPS (model) / board W |
| Rs. per FPS | board street price in India (Rs., with GST, receipt or quote dated) / FPS (model) |
| mAP | COCO val2017 after INT8 |

Rs. per FPS uses a dated price for each board: the Jetson receipt, and the Vayu Neo list price you set. The price and its date go in the table.

## 6. Tooling

`qrt-bench` drives the runs and writes one JSON per run: device ID, software versions, power mode, batch, frames, seconds, latency list, power log, temperature log, mAP. `tools/bench_report.py` turns a folder of those JSON files into the comparison table and checks each run for throttling and short logs. `qrt-bench` lives in the software repository; its run format is fixed here so the hardware report and the software agree:

```json
{"device": "N1", "versions": {}, "power_mode": "", "batch": 8, "frames": 0, "seconds": 0.0,
 "latency_ms": [], "power_w": [], "temp_c": [], "map50_95": 0.0, "price_rs": 0, "price_date": ""}
```

## 7. Pass criteria for the claim

We publish a comparison only if all of these hold:

- the same model file, dataset and meter on every board
- mAP within 2 points of FP32 on each target, or the gap is printed next to the FPS
- no throttling flagged in the measured window
- 3 repeats with spread under 5 %
- versions and power modes printed in the table

## 8. Risks to the result

- **NPU coverage on the RK3588.** Some YOLOX-S layers may fall back to the CPU in RKNN, which cuts N0 throughput. Report the fallback layers.
- **PCIe ×2 on the AI slot.** A Hailo card wired for ×4 runs at ×2 here (locked A0 decision). Measure the host-to-card transfer time so the effect is visible.
- **Thermals.** The AI card sits on the bottom side and is cooled through a pad to the case floor (OI-DEC-11), so Vayu Neo runs are made in the production case. A Pico-ITX board with a 30 W budget may throttle under NPU plus card load. The 72 h burn-in in `05-bringup-validation.md` gives the sustained figure first.
