#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Build the Vayu Neo microSD image inside the firmware/ Docker image (extends the Vayu One build).
#   docker build -t vayu-build firmware/
#   docker run --rm --privileged -v "$PWD/firmware:/src:ro" -v "$HOME/vayu-sw/build:/work" vayu-build /src/build.sh [step...]
#   or on any Linux host as root: SRC=$PWD/firmware W=/path/to/work firmware/build.sh  (x86: cross-compiles)
# steps: uboot kernel rootfs image   (default: all, in that order)
#
# Changes from Vayu One (RK3568):
#   U-Boot v2026.10: the first release whose dts/upstream copy has every node rk3588-vayu-neo.dts uses
#   (checked by tools/build_dts.sh; v2024.10 predates the RK3588 HDMI QP and USBDP nodes).
#   Base defconfig rock5b-rk3588 (same RK806 / FUSB302 / SFC on FSPI m2 as the board), single DT, Winbond NOR.
#   rkbin RK3588 blobs: rk3588_ddr_lp4_2112MHz_lp5_2400MHz_v*.bin and rk3588_bl31_v*.elf (names checked
#   against rockchip-linux/rkbin master, 13 December 2026); LPDDR5 fallback loader at 2112 MHz.
#   Both microSD and SPI NOR loader images are produced.
set -euo pipefail
SRC=${SRC:-/src}; W=${W:-/work}; OUT=$W/out; mkdir -p "$OUT"
if [ "$(uname -m)" != aarch64 ]; then export CROSS_COMPILE=${CROSS_COMPILE:-aarch64-linux-gnu-}; fi
JOBS=$(nproc)
UBOOT_TAG=v2026.10
LINUX_TAG=v7.2.11
DTS=rk3588-vayu-neo
STEPS=${*:-uboot kernel rootfs image}
ROOTFS=/var/tmp/vayu-neo-rootfs

fetch() { # dir tag url...  (first URL that clones wins; re-clones when a cached checkout is at another tag)
    local d=$1 tag=$2; shift 2
    if [ -d "$d/.git" ] && [ "$(git -C "$d" describe --tags --exact-match 2>/dev/null || git -C "$d" rev-parse --abbrev-ref HEAD)" != "$tag" ]; then
        rm -rf "$d"
    fi
    [ -d "$d/.git" ] && return 0
    for try in 1 2 3 4; do
        for url in "$@"; do
            git clone --depth 1 --branch "$tag" "$url" "$d" && return 0
            rm -rf "$d"; echo "clone of $url failed (try $try)"
        done
        sleep $((try * 30))
    done
    return 1
}

step_uboot() {
    fetch "$W/rkbin" master https://github.com/rockchip-linux/rkbin.git
    fetch "$W/u-boot" "$UBOOT_TAG" https://source.denx.de/u-boot/u-boot.git https://github.com/u-boot/u-boot.git
    local RKBIN=$W/rkbin/bin/rk35
    TPL=$(ls "$RKBIN"/rk3588_ddr_lp4_2112MHz_lp5_2400MHz_v*.bin | sort -V | tail -1)
    BL31=$(ls "$RKBIN"/rk3588_bl31_v*.elf | sort -V | tail -1)
    echo "DDR init: $TPL"; echo "BL31: $BL31"
    cd "$W/u-boot"
    cp "$SRC/linux/$DTS.dts" dts/upstream/src/arm64/rockchip/
    cp "$SRC/u-boot/$DTS-u-boot.dtsi" arch/arm/dts/
    sed -e "s#^CONFIG_DEFAULT_DEVICE_TREE=.*#CONFIG_DEFAULT_DEVICE_TREE=\"rockchip/$DTS\"#" \
        -e 's#^CONFIG_DEFAULT_FDT_FILE=.*#CONFIG_DEFAULT_FDT_FILE="rockchip/'$DTS'.dtb"#' \
        -e '/^CONFIG_OF_LIST=/d' \
        configs/rock5b-rk3588_defconfig > configs/vayu-neo-rk3588_defconfig
    {   echo CONFIG_OF_LIBFDT_OVERLAY=y           # extlinux fdtoverlays (camera / display)
        echo CONFIG_SPI_FLASH_WINBOND=y           # U601 W25Q128JV
        echo CONFIG_DM_PMIC=y; echo CONFIG_PMIC_RK8XX=y; echo CONFIG_REGULATOR_RK8XX=y; echo CONFIG_ROCKCHIP_SPI=y
    } >> configs/vayu-neo-rk3588_defconfig
    # The ROCK 5B board file reads SARADC channel 5 to pick a 5B+/5T DT. Vayu Neo has no HW_ID divider there,
    # and extlinux.conf names its fdt explicitly, so a stray match only changes $fdtfile, never the boot.
    make vayu-neo-rk3588_defconfig
    rm -rf "$OUT/ddr-fallback"; mkdir -p "$OUT/ddr-fallback"
    local T; T=$(ls "$RKBIN"/rk3588_ddr_lp4_1848MHz_lp5_2112MHz_v*.bin | sort -V | tail -1)
    rm -f u-boot-rockchip.bin u-boot-rockchip-spi.bin
    make -j"$JOBS" BL31="$BL31" ROCKCHIP_TPL="$T"
    cp u-boot-rockchip.bin "$OUT/ddr-fallback/u-boot-rockchip-lp5-2112MHz.bin"
    (cd "$OUT/ddr-fallback" && sha256sum "$T" u-boot-rockchip-lp5-2112MHz.bin > SHA256SUMS)
    rm -f u-boot-rockchip.bin u-boot-rockchip-spi.bin
    make -j"$JOBS" BL31="$BL31" ROCKCHIP_TPL="$TPL"
    cp u-boot-rockchip.bin u-boot-rockchip-spi.bin "$OUT/"
    sha256sum "$TPL" "$BL31" u-boot-rockchip.bin u-boot-rockchip-spi.bin > "$OUT/u-boot.sha256"
    [ "$(sha256sum "$OUT"/u-boot-rockchip.bin "$OUT"/ddr-fallback/*.bin | awk '{print $1}' | sort -u | wc -l)" = 2 ] || \
        { echo "DDR fallback loader is not distinct"; exit 1; }
}

step_kernel() {
    export ARCH=arm64
    fetch "$W/linux" "$LINUX_TAG" https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git \
        https://github.com/gregkh/linux.git
    cd "$W/linux"
    cp "$SRC/linux/$DTS.dts" arch/arm64/boot/dts/rockchip/
    grep -q "$DTS.dtb" arch/arm64/boot/dts/rockchip/Makefile || \
        echo "dtb-\$(CONFIG_ARCH_ROCKCHIP) += $DTS.dtb" >> arch/arm64/boot/dts/rockchip/Makefile
    make defconfig
    scripts/kconfig/merge_config.sh -m .config "$SRC/linux/vayu-neo.config"
    make olddefconfig
    # every fragment symbol must survive olddefconfig (a dropped dependency shows up here, not at bring-up)
    miss=0
    while IFS= read -r l; do grep -qx "$l" .config || { echo "config lost: $l"; miss=1; }; done \
        < <(grep -E '^CONFIG_' "$SRC/linux/vayu-neo.config")
    [ $miss = 0 ] || exit 1
    make -j"$JOBS" Image modules
    make -j1 CHECK_DTBS=y rockchip/$DTS.dtb 2>&1 | tee "$OUT/dtbs_check.log"
    rm -rf "$OUT/modules"; make INSTALL_MOD_PATH="$OUT/modules" modules_install >/dev/null
    cp arch/arm64/boot/Image arch/arm64/boot/dts/rockchip/$DTS.dtb .config "$OUT/"
    mv "$OUT/.config" "$OUT/kernel.config"
}

step_rootfs() {
    local R=$ROOTFS
    rm -rf "$R"
    debootstrap --arch=arm64 --variant=minbase \
        --include=systemd-sysv,udev,dbus,kmod,locales,ca-certificates \
        bookworm "$R" http://deb.debian.org/debian
    mount -t proc proc "$R/proc"; mount -t sysfs sys "$R/sys"; mount --bind /dev "$R/dev"; mount --bind /dev/pts "$R/dev/pts"
    trap 'umount -l "$R/dev/pts" "$R/dev" "$R/sys" "$R/proc" 2>/dev/null || true' RETURN
    chroot "$R" apt-get update
    chroot "$R" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        network-manager openssh-server sudo iproute2 iputils-ping netbase less nano usbutils pciutils \
        i2c-tools ethtool fdisk gdisk e2fsprogs util-linux nvme-cli mtd-utils python3
    # bring-up, factory and burn-in tools (docs/05-bringup-validation.md)
    chroot "$R" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        stress-ng memtester evtest gpiod alsa-utils iperf3 edid-decode spi-tools v4l-utils fio lm-sensors \
        bc curl iw
    echo vayu-neo > "$R/etc/hostname"
    printf '127.0.0.1\tlocalhost\n127.0.1.1\tvayu-neo\n' > "$R/etc/hosts"
    printf 'LABEL=rootfs / ext4 defaults,noatime 0 1\n' > "$R/etc/fstab"
    chroot "$R" useradd -m -s /bin/bash -G sudo vayu
    echo 'vayu:vayu' | chroot "$R" chpasswd
    chroot "$R" passwd -e vayu
    chroot "$R" systemctl enable serial-getty@ttyS2.service ssh NetworkManager
    mkdir -p "$R/etc/systemd/system/serial-getty@ttyS2.service.d"
    printf '[Service]\nExecStart=\nExecStart=-/sbin/agetty -L 1500000 %%I vt100\n' \
        > "$R/etc/systemd/system/serial-getty@ttyS2.service.d/baud.conf"
    install -m 0755 "$SRC/rootfs/vayu-growroot" "$R/usr/local/sbin/vayu-growroot"
    install -m 0644 "$SRC/rootfs/vayu-growroot.service" "$R/etc/systemd/system/"
    chroot "$R" systemctl enable vayu-growroot.service
    install -D -m 0644 "$SRC/bringup/lib-vayu-neo.sh" "$R/usr/local/lib/vayu-neo/lib-vayu-neo.sh"
    install -m 0755 "$SRC/bringup/vayu-neo-selftest" "$R/usr/local/sbin/vayu-neo-selftest"
    install -m 0755 "$SRC/bringup/vayu-neo-factory" "$R/usr/local/sbin/vayu-neo-factory"
    install -m 0755 "$SRC/bringup/vayu-neo-burnin" "$R/usr/local/sbin/vayu-neo-burnin"
    rsync -a "$W/out/modules/lib/" "$R/usr/lib/"
    mkdir -p "$R/boot/extlinux" "$R/boot/dtbs/rockchip/overlays"
    cp "$W/out/Image" "$R/boot/"
    cp "$W/out/$DTS.dtb" "$R/boot/dtbs/rockchip/"
    cat > "$R/boot/extlinux/extlinux.conf" <<EOF
default vayu-neo
timeout 3
label vayu-neo
    kernel /boot/Image
    fdt /boot/dtbs/rockchip/$DTS.dtb
    #fdtoverlays
    append root=PARTLABEL=rootfs rootwait rw console=ttyS2,1500000n8 console=tty1 earlycon
EOF
    chroot "$R" apt-get clean
}

step_image() {
    local IMG=$OUT/vayu-neo-debian12.img
    rm -f "$IMG"; truncate -s 4G "$IMG"
    # GPT; first partition at 16 MiB so the Rockchip loader (sector 64..) fits in front of it
    sgdisk -Z -n 1:32768:0 -c 1:rootfs -t 1:8305 -A 1:set:2 "$IMG"
    dd if="$OUT/u-boot-rockchip.bin" of="$IMG" bs=512 seek=64 conv=notrunc
    local OFF=$((32768 * 512)); local SIZE=$(( $(stat -c %s "$IMG") - OFF - 1048576 ))
    truncate -s "$SIZE" /var/tmp/root.ext4
    mkfs.ext4 -F -L rootfs -d "$ROOTFS" /var/tmp/root.ext4
    dd if=/var/tmp/root.ext4 of="$IMG" bs=1M seek=16 conv=notrunc
    rm -f /var/tmp/root.ext4
    xz -T0 -k -f "$IMG"
    (cd "$OUT" && sha256sum vayu-neo-debian12.img.xz > vayu-neo-debian12.img.xz.sha256)
    ls -la "$OUT"
}

for s in $STEPS; do echo "=== $s"; "step_$s"; done
