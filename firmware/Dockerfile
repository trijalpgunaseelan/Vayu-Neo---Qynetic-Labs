# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
# Build environment for the Vayu Neo boot loader, kernel and Debian image (copied from Vayu One firmware/).
# Native arm64 (Apple Silicon / colima aarch64 or an arm64 CI runner); on x86 the build cross-compiles.
FROM debian:bookworm

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        build-essential bc bison flex libssl-dev libgnutls28-dev uuid-dev python3 python3-dev \
        python3-pyelftools python3-setuptools python3-pip python3-venv swig device-tree-compiler \
        git ca-certificates wget xz-utils cpio kmod rsync file u-boot-tools \
        debootstrap parted gdisk e2fsprogs dosfstools fdisk udev systemd-container \
        yamllint libyaml-dev && \
    rm -rf /var/lib/apt/lists/*

# dt-schema for `make dtbs_check`
RUN python3 -m venv /opt/dtschema && /opt/dtschema/bin/pip install --no-cache-dir dtschema
ENV PATH="${PATH}:/opt/dtschema/bin"

WORKDIR /work
