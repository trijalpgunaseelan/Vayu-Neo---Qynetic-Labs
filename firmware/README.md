# Vayu Neo firmware and OS image

Everything needed to produce a bootable microSD image for Vayu Neo rev A0 (RK3588, LPDDR5, 8-layer). This
extends the Vayu One build (`vayu-one---qynetic-labs/firmware/`, Dockerfile and QEMU smoke test copied, build
script ported to RK3588). The Vayu One repository is not modified.

| file | what it is |
|---|---|
| `linux/rk3588-vayu-neo.dts` | board device tree (Linux 7.2 mainline; also used by U-Boot through `OF_UPSTREAM`) |
| `linux/vayu-neo.config` | kernel config fragment merged onto `arm64 defconfig` |
| `u-boot/rk3588-vayu-neo-u-boot.dtsi` | U-Boot-only additions (SFC, SARADC, eMMC HS200 in U-Boot, FUSB302) |
| `rootfs/` | first-boot partition grow (copied from Vayu One) |
| `bringup/vayu-neo-selftest` | EVT / DVT on-board self-test (about 1 min) |
| `bringup/vayu-neo-factory` | factory functional test on the fixture, hard limit 180 s |
| `bringup/vayu-neo-burnin` | 72 h burn-in with 60 s samples and a pass / fail verdict |
| `bringup/lib-vayu-neo.sh` | shared helpers; output is `<status>  <subsystem>  <message>` plus a JSON record |
| `Dockerfile`, `build.sh` | reproducible build (native arm64, or cross-compiled on x86) |
| `qemu-smoke-test.sh` | boots the kernel and root file system on QEMU `virt` to the `vayu-neo login:` prompt |

## Build

```bash
docker build -t vayu-build firmware/
```

```bash
docker run --rm --privileged -v "$PWD/firmware:/src:ro" -v "$HOME/vayu-sw/build:/work" vayu-build /src/build.sh
```

Steps can be run one at a time: `build.sh uboot`, `kernel`, `rootfs`, `image`. Output in
`~/vayu-sw/build/out/`: `u-boot-rockchip.bin` (microSD / eMMC, sector 64), `u-boot-rockchip-spi.bin` (SPI NOR),
`ddr-fallback/u-boot-rockchip-lp5-2112MHz.bin`, `Image`, `rk3588-vayu-neo.dtb`, `dtbs_check.log`,
`vayu-neo-debian12.img.xz` (+ `.sha256`).

Components:

| part | version | source |
|---|---|---|
| U-Boot | v2026.10, `rock5b-rk3588_defconfig` with the Vayu Neo DT | github.com/u-boot/u-boot (source.denx.de first) |
| DRAM init (TPL) | `rk3588_ddr_lp4_2112MHz_lp5_2400MHz_v1.24.bin` | rockchip-linux/rkbin master, commit 3e288fe |
| DRAM fallback | `rk3588_ddr_lp4_1848MHz_lp5_2112MHz_v1.24.bin` | same |
| BL31 | `rk3588_bl31_v1.56.elf` | same |
| Linux | v7.2.11 | git.kernel.org stable (github.com/gregkh/linux mirror second) |
| root file system | Debian 12 arm64 | deb.debian.org |

Why U-Boot v2026.10 and not Vayu One's v2024.10: U-Boot builds the board DT from its own `dts/upstream` copy, and
the board DT uses the RK3588 HDMI QP, HDPTX and USBDP nodes, which that copy only has in recent releases.
`tools/build_dts.sh` compiles the DT against both the kernel tree and U-Boot v2026.10's `dts/upstream`.

## Checks run in this repository (13 December 2026)

| check | command | evidence |
|---|---|---|
| board DT compiles, no warnings beyond the ROCK 5B reference | `KERNEL=... UBOOT=... tools/build_dts.sh` | `docs/evidence/stage9-dts-compile.json` |
| every config symbol exists in Linux v7.2.11 | `tools/check_kconfig.py <linux>` | `docs/evidence/stage9-kconfig-check.json` |
| U-Boot + DDR blobs build | `build.sh uboot` (cross, KiCad 9 chroot) | `docs/evidence/stage9-uboot-build.json` |
| kernel, modules, `dtbs_check` | `build.sh kernel` | `docs/evidence/stage9-kernel-build.json` |

Not run here: `rootfs` and `image` (need debootstrap from deb.debian.org, which this build host cannot reach)
and the QEMU smoke test, which needs the image. Run them in CI or on an arm64 host. Nothing has run on
hardware: there is no board yet.

## Flash

- microSD: `xz -dc vayu-neo-debian12.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync`
- SPI NOR (U601), from a running board: `sudo flashcp -v u-boot-rockchip-spi.bin /dev/mtd0`
- Blank board: hold RECOVERY (SW1200) at power-on for maskrom on J900; `rkdeveloptool ld` lists it.
- Fit J600 (NOR_BOOT_DISABLE) to skip a bad NOR image and boot from eMMC or microSD.

First login on the debug UART (J904, 1500000 8N1) or SSH: `vayu` / `vayu`, password change forced.

## Board-specific choices (from the netlist and pin map)

| item | setting | source |
|---|---|---|
| PMIC | RK806 on SPI2 m2, IRQ GPIO0_A7; supplies VCC4V0_SYS except vcc11 (2.0 V PLDO) and vcc13/14 (1.1 V NLDO) | sheet 03; ROCK 5B mainline tree, same circuit |
| CPU / NPU regulators | RK8602 big0 I2C0 0x42, RK8603 big1 I2C0 0x43, RK8602 NPU I2C1 0x42 | ROCK 5B mainline tree; orderable part and address [CONFIRM] OI-PWR-06 |
| PCIe 3.0 | `data-lanes = <1 1 2 2>`, `rx-common-refclk-mode = <0 0 0 0>`; pcie3x4 x2 AI (PERST GPIO4_B6), pcie3x2 x2 NVMe (PERST GPIO3_D4) | locked A0 split; ROCK 5 ITX uses the same split with an external clock |
| PCIe 2.0 | combphy0 to pcie2x1l2 RTL8125BG (PERST GPIO3_D1), combphy1 to pcie2x1l0 Wi-Fi (PERST GPIO3_B5) | mainline combo PHY pairing |
| USB | USBDP0 to USB-C J900 with DP alt mode (FUSB302 I2C1 0x22, IRQ GPIO3_C1); USBDP1 to USB-A 3.0 #1; combphy2 to USB-A 3.0 #2; host0 USB 2.0 to the USB2514B | sheet 09 |
| HDMI | HDMI0 QP TX, FRL termination switch GPIO3_C6 active low | ROCK 5B circuit |
| microSD | 3.3 V switched by GPIO3_D5, VCCIO_SD from RK806 PLDO5, card detect GPIO0_A4 | sheet 06 |
| eMMC | HS400 enhanced strobe in Linux, HS200 in U-Boot | |
| SPI NOR | U601 W25Q128JV on FSPI m2, 50 MHz for first boards | Vayu One rev 2 practice |
| audio | ES8388 on I2C3 0x10 [CONFIRM] and I2S0, headphone detect GPIO1_C6 | sheet 11; OI-AUD-01 |
| RTC | PCF8563 on I2C1 0x51, IRQ GPIO0_B0 | sheet 12 |
| fan | `pwm-fan` on PWM8 m0, inverted, tach GPIO1_D0; on at 55 C, full at 65 C | Vayu One practice |
| recovery key | `adc-keys` on SARADC channel 1, thresholds as the RK3588 EVB1 | ball AM16; channel [CONFIRM] at EVT |
| header | I2C2 m0 (ID EEPROM), I2C8 m2, UART6 m1, SPI0 m2 CS0/CS1 | pin map |

## Open firmware items

- The ROCK 5B board file in U-Boot reads SARADC channel 5 to choose a ROCK 5B+ or 5T DT. Vayu Neo has no HW_ID
  divider on that channel and `extlinux.conf` names the DT explicitly, so this cannot change what boots. A
  Vayu Neo board file in U-Boot removes the dependency before DVT.
- LPDDR5 at 2400 MHz on a first board is not assumed: if training fails, swap in the 2112 MHz loader.
- Camera and DSI overlays are not written yet; the I2C buses for J1001, J1002 and J1003 are enabled.
