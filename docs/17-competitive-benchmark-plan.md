# Vayu Neo — Competitive benchmark plan (Rev A0, extends `12-benchmark-plan.md`)

**Updated:** 15 December 2026 · **Status:** plan; no results. Pre-register this plan, publishing it before the first run, so the method cannot be tuned after we see the numbers. Every number in a published report comes from our own bench.

## 1. Devices under test

| ID | Board | Accelerator used | Bought from / price record |
|---|---|---|---|
| N8 | Vayu Neo 8 GB | RK3588 NPU (RKNN), CPU | own build |
| NA | Vayu Neo 8 GB + Hailo-8 M.2 (Neo AI) | Hailo-8 at PCIe Gen3 ×2 | own build |
| R5 | Radxa ROCK 5B+ 8 GB | RK3588 NPU, CPU | retail in India, receipt kept |
| PH | Raspberry Pi 5 + AI HAT+ 26 TOPS | Hailo-8 at Gen3 ×1 | retail in India, receipt kept; record the Pi 5 RAM size [ask: which RAM size your workbook priced] |
| JN | NVIDIA Jetson Orin Nano Super 8 GB developer kit | GPU (TensorRT, CUDA) | retail in India, receipt kept |

Two units of each where budget allows. Run on the one with median idle power.

## 2. Common setup (all boards)

| Item | Setting |
|---|---|
| OS | each vendor's current image (Vayu Neo: our image; R5: Radxa OS; PH: Raspberry Pi OS 64-bit; JN: JetPack 6.x). Versions printed in every table |
| Clocks | highest vendor power mode with the stock cooler. Jetson: `sudo nvpmodel -q` to record, set the highest listed mode, `sudo jetson_clocks`. RK3588: `echo performance \| sudo tee /sys/devices/system/cpu/cpufreq/policy*/scaling_governor` and the NPU devfreq governor (find the node with `ls /sys/class/devfreq`). Pi 5: performance governor |
| Cooling | stock or vendor-recommended active cooler; Vayu Neo in its production case. Ambient 25 ± 2 °C, logged |
| Network | all boards and the stream server on one 2.5 GbE switch |
| Repeats | 3 per test; report the median and the spread (max − min). A spread over 5% is re-run once, then reported as is |
| Throttling | log SoC temperature and clocks every 1 s; any clock drop in the measured window marks the run "throttled" in the table |
| Power | see section 6 |
| Pinning | llama.cpp commit, RKNN toolkit and runtime, HailoRT, TensorRT, DeepStream and Ultralytics versions recorded in `versions.json` per board |

## 3. Workload 1: YOLOv8s detection

**License note.** YOLOv8 (Ultralytics) is AGPL-3.0. Benchmarking is fine; shipping it in a product needs an Ultralytics licence. Keep YOLOX-S (Apache-2.0) from plan 12 as the second model in every report.

**Model and data.** `yolov8s.pt` from Ultralytics; 640 × 640; INT8 everywhere; COCO val2017 (5000 images) for mAP; 500 train2017 images for calibration (list published).

**Export (on an x86 host):**

```bash
pip install ultralytics==<pinned> && yolo export model=yolov8s.pt format=onnx imgsz=640 opset=17 simplify=True
```

**Jetson (JN):**

```bash
yolo export model=yolov8s.pt format=engine int8=True data=coco.yaml imgsz=640 batch=1 device=0
```

```bash
/usr/src/tensorrt/bin/trtexec --loadEngine=yolov8s.engine --warmUp=60000 --duration=600 --useSpinWait --percentile=50,90,99
```

```bash
yolo val model=yolov8s.engine data=coco.yaml imgsz=640 batch=1 int8=True
```

**RK3588 NPU (N8, R5).** Use the Rockchip model zoo's YOLOv8 export, which moves the DFL head to the CPU, from the `airockchip` forks. Record its commit.

```bash
python convert.py ../model/yolov8s.onnx rk3588 i8 ../model/yolov8s.rknn
```

```bash
./rknn_benchmark yolov8s.rknn "" 1000 7
```

```bash
python yolov8.py --model_path yolov8s.rknn --target rk3588 --img_folder ./val2017 --coco_map_test
```

`7` is the core mask for all three NPU cores; check the binary's usage line for the argument order of the RKNN version used. List any layers that fall back to the CPU.

**Hailo-8 (NA, PH).** Use the same HEF file on both hosts, from the Hailo Model Zoo for `hailo8`, version recorded.

```bash
hailortcli fw-control identify
```

```bash
hailortcli benchmark yolov8s.hef
```

```bash
hailortcli run yolov8s.hef --batch-size 8 --time-to-run 600 --measure-power
```

```bash
hailomz eval yolov8s --hef yolov8s.hef --target hardware
```

Check `hailortcli run --help` for the option names in the HailoRT version used, and print the PCIe link (`sudo lspci -vv | grep -i "LnkSta"`) for each Hailo host. That link is the difference between ×1, ×2 and ×4.

**Report:** FPS at the best batch, p50/p90/p99 latency at batch 1, mAP@0.5:0.95, board W, FPS/W, Rs./FPS. The rows run first on the RK3588 NPU, then on the Hailo-8.

## 4. Workload 2: multi-camera video analytics

**Streams.** One 10-minute 1080p30 street clip we record and publish (CC BY), encoded in both H.265 and H.264 (`ffmpeg -c:v libx265 -preset slow -g 30` and `-c:v libx264 -g 30`). Served as N RTSP streams from a separate PC with mediamtx:

```bash
for i in $(seq 1 16); do ffmpeg -re -stream_loop -1 -i street_1080p30_h265.mp4 -c copy -f rtsp rtsp://server:8554/cam$i & done
```

**Metric.** The largest N where every stream holds an average of at least 29.5 FPS through decode, YOLOv8s INT8 detection and boxes, with under 0.5% dropped frames over 10 minutes. Also record board W at that N.

**Two pipelines per board, reported separately:**

1. **Common.** `qrt-bench video --src rtsp://server:8554/cam --streams N --model <rknn|engine|hef> --duration 600 --json out.json`. It uses the same application logic on every board, with hardware decode through each board's GStreamer plugin:
   - `mppvideodec` on RK3588;
   - `nvv4l2decoder` on Jetson;
   - the V4L2 stateless HEVC decoder on Pi 5.

   `qrt-bench` lives in the software repository; this fixes its interface.
2. **Vendor best.** DeepStream (`deepstream-app -c ds_yolov8s_N.txt`) on Jetson, Hailo's `hailo-apps` multistream pipeline on PH and NA, and Rockchip's RKNN multi-stream demo on N8 and R5.

**Codec caveat.** Pi 5 has hardware HEVC decode but no hardware H.264 decode [verify in the Pi 5 product brief]. Report H.265 as the primary result and H.264 as the second row, so the Pi's H.264 result is visible rather than hidden. Jetson Orin Nano has no hardware video encoder [verify in the Jetson Orin Nano datasheet]. Add an encode row (1080p30 and 4K30 H.265 transcode streams) where the RK3588 is expected to lead.

## 5. Workload 3: LLM 7–8B at 4-bit

**Models (GGUF, Q4_K_M, SHA-256 recorded):** Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct (Llama licence applies).

**Build llama.cpp at one pinned commit on every board:**

```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j
```

```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON && cmake --build build -j
```

The second command is for Jetson only.

**Run on Jetson:**

```bash
./build/bin/llama-bench -m qwen2.5-7b-instruct-q4_k_m.gguf -p 512 -n 128 -r 5 -ngl 99 -o json > jn_qwen7b.json
```

**Run on RK3588 (CPU, A76 cores are CPUs 4–7):**

```bash
taskset -c 4-7 ./build/bin/llama-bench -m qwen2.5-7b-instruct-q4_k_m.gguf -p 512 -n 128 -r 5 -t 4 -o json > n8_qwen7b.json
```

**Run on Pi 5:**

```bash
./build/bin/llama-bench -m qwen2.5-7b-instruct-q4_k_m.gguf -p 512 -n 128 -r 5 -t 4 -o json > ph_qwen7b.json
```

**RK3588 NPU (extra row, not llama.cpp).** Convert Qwen2.5-7B with `rkllm-toolkit` for `rk3588`, using the quantization RKLLM supports on RK3588 (recorded). Run its demo, and report prefill and decode tokens/s from its performance log. This is labelled a different runtime and a different quantization.

**Pi 5 + AI HAT+ 26.** Hailo-8 has no DRAM and does not run LLMs, so PH runs CPU only. Say so in the table.

**Report:**
- prompt processing (pp512) and generation (tg128) in tokens/s;
- board W during tg128;
- tokens per joule;
- the theoretical bandwidth bound (GB/s ÷ model bytes) next to each tg128 result. The reader can then see how close each board gets to its bandwidth ceiling.

## 6. Power measurement

- **Wall power.** One logging AC meter for every board, with each vendor's own adapter. The figure includes adapter loss.
- **DC power.** A logging inline meter at the board input: a USB-C PD meter for PH and R5, and a DC meter for JN (barrel) and Vayu Neo (12 V barrel).
  - Cross-check both meters on a resistive load at 5, 10 and 20 W before the campaign. Publish the offsets.
- **Rates.** Sample at 1 Hz or faster; report mean and peak over the measured window. Measure idle (desktop off, Ethernet up) separately.
- **On-board sensors.** Jetson `tegrastats --interval 1000 --logfile tegra.log` is logged as supplementary data only, never as the headline power figure.

## 7. Publishing format (losses shown)

Each report has, in this order:

1. **Summary table.** One row per board, one column per metric.
   - Every cell that is worst in its column is marked "worst".
   - Every cell where Vayu Neo is not best is left as measured, never omitted.
2. **"Where Vayu Neo loses".** This section is mandatory. Each loss gets one sentence and the likely cause (for example: "Jetson decodes 7B tokens about 2× faster; LPDDR5 128-bit 102 GB/s vs our 64-bit").
3. **Method.** This document's version, hardware, software versions, power modes, ambient and cooling.
4. **Prices.** Price with date and source for every board (receipt or quote), and Rs./FPS and Rs. per token/s computed from them.
5. **Raw data.** Every run's JSON, logs and scripts in a public repository, including runs that went badly.
   - The only exclusion allowed is a run with a documented setup fault (for example the wrong power mode). It is listed with the reason and re-run.
6. **Vendor review.** Before publishing, send each competitor's results to the vendor or community forum with 14 days to point out setup errors. Record their replies.

Table template:

| Metric | N8 | NA | R5 | PH | JN | Best |
|---|---|---|---|---|---|---|
| YOLOv8s INT8 FPS (best batch) | | | | | | |
| YOLOv8s p99 latency, batch 1 (ms) | | | | | | |
| YOLOv8s mAP@0.5:0.95 | | | | | | |
| Streams at 1080p30 H.265, common pipeline | | | | | | |
| Streams at 1080p30 H.264, common pipeline | | | | | | |
| Qwen2.5-7B Q4_K_M tg128 (tokens/s) | | | | | | |
| Llama-3.1-8B Q4_K_M tg128 (tokens/s) | | | | | | |
| Board W, idle / detection / LLM | | | | | | |
| Price (Rs., date) | | | | | | |
| Rs. per FPS | | | | | | |
