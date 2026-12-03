# Meizu 18 Linux

[简体中文](README.zh-CN.md)

Linux and Mobian port for the Meizu 18 (M2181, Snapdragon 888 / SM8350). This repository is a development snapshot intended for bring-up and review.

## Guides

| Topic | English | 简体中文 |
| --- | --- | --- |
| Kernel, DTB, initramfs and boot image | [Build guide](docs/build.md) | [构建手册](docs/build.zh-CN.md) |
| Fastboot flashing and rollback | [Flash guide](docs/flash.md) | [刷入与回滚手册](docs/flash.zh-CN.md) |
| Mobian root filesystem | [Mobian setup](docs/mobian.md) | [Mobian 安装手册](docs/mobian.zh-CN.md) |

## Hardware status

| Area | Verified on the development handset |
| --- | --- |
| CPU | All eight cores online with experimental CPU capability changes |
| Desktop | Mobian with Phosh, built-in display and Goodix touch |
| Display power | Brightness controls in Phosh. Physical brightness and flicker checks are pending. One same-boot wake succeeded with the experimental panel power sequence. Repeated wake is pending. |
| Network | 5 GHz Wi-Fi and USB Ethernet recovery |
| Audio | ADSP, ALSA playback and amplifier feedback. Built-in loudspeaker remains inaudible. General microphone capture is unverified. |
| Docker | The retained `net03` kernel passes rootful IPv4 bridge NAT/nftables, bridge DNS/HTTPS, USB/Wi-Fi TCP/UDP publishing, bidirectional cross-bridge isolation, registry TLS pulls (including the first pull after reboot), local dual-stack DNS/TCP/UDP, 64 KiB transfers, MTU 1500, IPv4/IPv6 loopback publishing, host/none modes, 20 constrained concurrent containers, daemon-restart persistence, and a 15-minute 1,800-request stability loop with zero failures. IPv6 uses an experimental Docker 20.10 setting and a local ULA; public IPv6 is explicitly out of scope. Rootless Docker is not installed or verified. See the [fix and validation report](docs/docker-network-fix-2026-12-03.zh-CN.md) (Chinese). |
| Storage / page cache | The original daily DT can hard-reset during buffered reads under memory pressure. A reservation-only SMEM candidate passed 7 regression runs across 2 boots; long-term stability and the precise reset mechanism remain unconfirmed. Keep the total-memory `memory.high` mitigation; see the [investigation notes](docs/storage-reset-2026-12-03.zh-CN.md) (Chinese). |

## Source layout

- `kernel/` records the Linux v6.18 base, a development patch and kernel configuration snapshots.
- `dts/` contains the full device tree used by the daily eight-core image, the early USB device tree, and experimental ADSP and loudspeaker overlays.
- `boot/` and `initramfs/` contain the boot shim, locked reference edits and early userspace sources.
- `mobian/` contains the package and firmware manifests, Wi-Fi and USB configuration, and Phosh brightness and power-key integration.
- `tools/` contains local panel-data generation, initramfs and audio-analysis tools.

The daily DTB, embedded initramfs and boot image have been reproduced byte for byte with the documented local inputs. The boot image uses the retained Stage A1 kernel as an input. The development kernel compiled from a fresh Linux v6.18 extraction and booted the existing Mobian installation on the handset with newly built UFS modules. A clean Mobian installation on the handset remains to be validated. [Build guide](docs/build.md) · [Mobian setup](docs/mobian.md)

The kernel patch and device tree retain their upstream SPDX notices. See `LICENSES/` for the corresponding texts. Board-specific firmware and generated panel data are local inputs.
