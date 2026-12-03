# Meizu 18 build guide

[简体中文](build.zh-CN.md) · [Fastboot flashing and rollback](flash.md)

## Prepare the source tree

The base is Linux v6.18. Verify the archive against the SHA-256 recorded in `kernel/upstream.json`. The development patch describes the local source tree and may contain experimental changes beyond the daily image.

From the repository root, run these commands with a clean source directory, Git, Python 3 and a verified v6.18 archive at `local/linux-6.18.tar.xz`.

```sh
printf '%s  %s\n' \
    9106a4605da9e31ff17659d958782b815f9591ab308d03b0ee21aad6c7dced4b \
    local/linux-6.18.tar.xz | sha256sum -c -
mkdir -p sources
tar -xJf local/linux-6.18.tar.xz -C sources
git -C sources/linux-6.18 apply --check "$PWD/kernel/patches/0001-m2181-development-tree.patch"
git -C sources/linux-6.18 apply "$PWD/kernel/patches/0001-m2181-development-tree.patch"
```

The separate, locally validated `net03` Docker/display-handoff build additionally applies patches
`0002-arm-smmu-qcom-sm8350-mdss-handoff.patch` and
`0003-m2181-bound-boot-display-dma-handoff.patch`, in that order. These are
not part of the locked daily image. See the [validation report](docker-network-fix-2026-12-03.zh-CN.md)
for the network config fragment, unchanged SMEM DTB, matched module requirements and
explicit boot-policy review. Applying these patches alone to the one-core development
example below does not reproduce the eight-core net03 deployment. After applying them,
run the host-stub checks:

```sh
python3 tools/test_m2181_boot_display_handoff.py --kernel-source sources/linux-6.18
python3 tools/test_m2181_net03_wifi_start.py
```

For the panel driver, the generator requires a local copy of the matching Flyme live FDT. Collect it from `/sys/firmware/fdt` on a matching Flyme system with existing read access, or use your retained FDT backup. Its SHA-256 is `2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446`. It creates the command table from the selected panel timing.

```sh
python3 tools/generate_meizu_panel_header.py \
    --dtb local/stock-live-fdt.dtb \
    --out sources/linux-6.18/drivers/gpu/drm/panel/panel-meizu-m2181-data.h
```

## Compile the daily device tree

The flattened DTS is self-contained and retains the overlay symbols from the daily image. With DTC 1.7.2, run the following from the repository root.

```sh
mkdir -p build
dtc -I dts -O dtb -o build/m2181-daily-max8.dtb dts/sm8350-meizu-m2181-daily-max8.dts
printf '%s  %s\n' \
    cfc9d80aa8ca5ba2f79ab5d77e301f947d62b83989f15ef5280266aa84a3be32 \
    build/m2181-daily-max8.dtb | sha256sum -c -
```

The resulting 78,704-byte DTB matches the one embedded in the tested daily image byte for byte. The early USB DTS is a separate development variant.

`kernel/config/display-diagnostic.config` is a development config with the original machine-local initramfs path cleared. The tested boot image embeds a kernel with a built-in Mobian initramfs and uses an ARM64 entry shim. The daily build also has kernel changes for eight-core bring-up and DCS panel power handling. Reproducing the entire boot image from this source snapshot remains pending.

The audio overlays target the development board tree and depend on nodes and symbols from earlier overlays. The experimental playback path uses Flyme amplifier protection firmware and coefficients. External Wi-Fi driver sources are under `kernel/modules` and the [Mobian setup](mobian.md) lists the firmware inputs.

The patch was applied to a freshly extracted v6.18 archive. The panel generator reproduced the local command header byte for byte. The USB device tree and six audio overlays compiled separately.

## Reproduce the reference boot image

This verified path uses the retained Stage A1 boot file `boot_a-stageA1-cpufreq.img` as a local input. Its hash and the expected output hashes are in `boot/daily-lock.json`. The packer checks the input before applying the recorded CPU capability, command-line and panel changes. It compiles the ARM64 shim, combines the resulting kernel with the daily DTB and checks the output hash before saving it.

```sh
python3 tools/rebuild-daily-boot.py \
    --base-boot local/boot_a-stageA1-cpufreq.img \
    --dtb build/m2181-daily-max8.dtb --out build/boot-a-daily.img
```

This command needs `clang`, `ld.lld` and `llvm-objcopy`. The result matched the tested 96 MiB image byte for byte with SHA-256 `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`. The Stage A1 file is required for this command. The source build below produces a development kernel independently of that file.

## Rebuild the Mobian initramfs

The reference kernel includes a gzip-compressed newc archive. The generator produces the raw archive for Kbuild. Supply a static ARM64 BusyBox and the three modules from the matching kernel build.

```sh
python3 tools/build_mobian_initramfs.py --busybox local/busybox-aarch64 \
    --phy local/phy-qcom-qmp-ufs.ko --ufs local/ufs-qcom.ko \
    --ufs-helper local/m2181_ufs2.ko --out build/mobian-initramfs.cpio
```

| Reference input | SHA-256 |
| --- | --- |
| `busybox-aarch64` | `198f6f675a49ac734082e054b823d3e2e947180ca2f632852ae1c09e950fd676` |
| `phy-qcom-qmp-ufs.ko` | `b3a6cfaa2ccbca5036df0ffe30ca4bed1bb0fadcab132eedd4fe135eb175bc2f` |
| `ufs-qcom.ko` | `afd6d9463a5c841aa3f1b5f0a248a5e273872c03fc9366ed7dc6dceaffd62210` |
| `m2181_ufs2.ko` | `31404cda09d58b6239753d7e85e88d56987da85b1052d87b1b4a63de6bab7431` |
| Output `mobian-initramfs.cpio` | `eed1161d682e203121e33130531550070edf88c83a3d5f3f0fa9e9a6024200e4` |

The reference inputs reproduced the archive extracted from Stage A1 byte for byte. The init script expects the existing ext4 Mobian root on `/dev/sda22` and provides a local USB serial recovery shell. Connect that USB interface only to a trusted host because the recovery shell runs as root without a login prompt.

## Compile a development kernel and modules

Use LLVM and LLD 23.1.5 to match the reference toolchain. Linux also needs the usual Kbuild host dependencies, including `make`, `bc`, `flex`, `bison`, ELF and OpenSSL development headers and `pahole` when BTF is enabled.

```sh
kernel_src="$PWD/sources/linux-6.18"
kernel_out="$PWD/build/kernel"
mkdir -p "$kernel_out"
cp kernel/config/display-diagnostic.config "$kernel_out/.config"
"$kernel_src/scripts/config" --file "$kernel_out/.config" \
    --disable LOCALVERSION_AUTO --set-str LOCALVERSION '-m2181-bringup'
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=meizu18-linux
export KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP='1970-01-01 00:00:00 +0000'
make -C "$kernel_src" O="$kernel_out" ARCH=arm64 LLVM=1 olddefconfig
make -C "$kernel_src" O="$kernel_out" ARCH=arm64 LLVM=1 -j"$(nproc)" Image modules
for module in ufs wifi-r16 wifi-r8 ath/ath11k panel-backlight battery; do
    make -C "$kernel_out" ARCH=arm64 LLVM=1 M="$PWD/kernel/modules/$module" modules
done
```

Use the generated `phy-qcom-qmp-ufs.ko`, `ufs-qcom.ko` and `m2181_ufs2.ko` to generate the archive, then use `scripts/config` with `--set-str INITRAMFS_SOURCE "$PWD/build/mobian-initramfs.cpio"` and rebuild `Image`. Check the release string and module ABI before pairing any modules with a boot image. The development config starts with one core. The reference eight-core image relaxes ARM64 capability checks for this handset, and the wider CPU configuration still needs a reviewed source rebuild and hardware validation. The exact kernel source revision of the historical Stage A1 build and a clean-install run of the assembled daily system remain open.

Package a rebuilt `Image` with the retained Stage A1 Android boot container as the template. Development mode uses the source-built kernel as supplied and skips the reference binary edits. The resulting image requires its own hardware validation.

```sh
python3 tools/rebuild-daily-boot.py \
    --base-boot local/boot_a-stageA1-cpufreq.img \
    --development-image "$kernel_out/arch/arm64/boot/Image" \
    --dtb build/m2181-daily-max8.dtb --out build/boot-a-development.img
```

The [Mobian setup notes](mobian.md) describe the runtime files and firmware inputs.

## Host validation

With LLVM and LLD 23.1.5 and the retained initramfs, the patched Linux v6.18 tree built an ARM64 `Image` and 1,390 in-tree modules. All six external module directories built against its `Module.symvers`, producing nine modules with vermagic `6.18.0-m2181-bringup SMP preempt mod_unload aarch64`. The development boot image passed the packer's offline kernel and DTB checks.

The first development `Image` had SHA-256 `8ae398b4e03d9e6a8642a307f364031d0f7ac9d8adc6427b7776805b06f4bab4`. It includes this run's local build metadata and has a different hash from the retained Stage A1 kernel.

A follow-up build generated an initramfs from the three newly built UFS modules. Decompressing the archive from the new `Image` reproduced the generated archive byte for byte. The repacked development image had SHA-256 `88007937842858076310d9fa4a185b92d6000bb6a93ae6e6e346de3f4089a739`. With the modules installed to a staging directory on the host, `depmod -e -F System.map` reported no issues and `modprobe --show-depends` resolved the custom `ath11k_pci` dependency chain.

## Handset boot test

The follow-up development image booted on the M2181 with the existing Mobian root on `/dev/sda22`. The rebuilt initramfs brought up USB Ethernet and mounted the ext4 root. Phosh started, the DSI connector and Goodix input device registered, and SSH worked over USB and 5 GHz Wi-Fi. The development configuration brought CPU0 online. Runtime services used the existing root filesystem and its installed modules. The clean root filesystem and its rebuilt runtime modules still need handset validation. After restoring the daily image, all eight cores came online and the A/B boot images and boot-success policy passed checksum verification.
