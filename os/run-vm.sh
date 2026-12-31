#!/bin/sh
# Try the image in a window before writing it to a disk. Needs QEMU and OVMF
# (apt install qemu-system-x86 qemu-system-gui ovmf). Your changes stay in the image.
set -eu
image=${1:-$(dirname "$0")/../out/kriti-os.img}
accel=tcg; [ -w /dev/kvm ] && accel=kvm
# QEMU gets some AVX2 instructions wrong when it emulates, and the browser crashes.
[ $accel = kvm ] && cpu=host || cpu=max,avx2=off
exec qemu-system-x86_64 -machine q35,accel=$accel -cpu $cpu -smp "${CPUS:-4}" -m "${MEMORY:-12G}" \
  -bios "${OVMF:-/usr/share/ovmf/OVMF.fd}" -drive file="$image",format=raw,if=virtio \
  -nic user,model=virtio-net-pci -vga std
