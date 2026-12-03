# Stage the Mobian root filesystem

[简体中文](mobian.zh-CN.md) · [Fastboot flashing and rollback](flash.md)

The reference handset uses ARM64 Debian Bookworm packages, Phosh 0.24 and a device-specific kernel. The package manifest records the installed versions for comparison. Current Bookworm mirrors can supply newer package revisions. The clean root filesystem procedure below still needs an end-to-end handset test. [Reference package manifest](../mobian/packages-arm64.tsv)

The reference initramfs mounts the existing ext4 root on `/dev/sda22`, the Flyme `userdata` partition. Prepare the filesystem in a host directory first. Before any handset installation, verify the partition mapping and keep an offline backup of userdata, both boot slots, GPT and the existing boot-success policy. Use the existing recovery path for deployment. The commands below stage files in a host directory.

Host validation completed an ARM64 Bookworm bootstrap and installed Phosh, Phoc, NetworkManager and OpenSSH in a fresh root directory. `dpkg --audit` reported no issues and the documented systemd units were enabled offline. The separate handset test booted the existing Mobian installation. See [handset boot results](build.md#handset-boot-test).

## Prepare Bookworm

Run the bootstrap on an ARM64 Linux host. On x86-64 use `qemu-user-static` and registered ARM64 binfmt support for the second stage and subsequent chroot commands. Use a fresh directory rather than an existing mount point.

```sh
rootfs="$PWD/build/mobian-rootfs"
mirror=https://mirrors.tuna.tsinghua.edu.cn/debian/
sudo debootstrap --arch=arm64 --variant=minbase bookworm "$rootfs" "$mirror"
sudo install -m644 mobian/bookworm.sources.list "$rootfs/etc/apt/sources.list"
sudo chroot "$rootfs" apt-get update
sudo chroot "$rootfs" apt-get install \
    systemd-sysv udev dbus kmod ca-certificates iproute2 iw openssh-server \
    network-manager wpasupplicant seatd phosh phoc feedbackd \
    python3-gi gir1.2-gtk-3.0 fonts-wqy-zenhei mesa-vulkan-drivers \
    libgl1-mesa-dri pipewire-audio wireplumber alsa-utils \
    firmware-atheros firmware-qcom-soc
sudo chroot "$rootfs" adduser mobian
```

For a foreign bootstrap, pass `--foreign` to `debootstrap` and run `sudo chroot "$rootfs" /debootstrap/debootstrap --second-stage` before installing packages. The reference uses the Tsinghua APT mirror directly without an APT or environment proxy.

## Stage firmware and modules

Collect the matching files from an offline backup of the working installation under `local/firmware`, using paths relative to `/usr/lib/firmware`. Verify them before copying. The six verified GPU files are available in the matching Flyme vendor image under `/firmware`. Create `local/firmware/qcom`, then extract each file with read-only `debugfs`. For example, run `debugfs -R 'dump /firmware/a660_zap.mdt local/firmware/qcom/a660_zap.mdt' local/vendor.img`. Debian `firmware-qcom-soc` also provides the GMU and SQE filenames. Check those bytes against the manifest before substituting them.

Apply the firmware manifest after installing or upgrading firmware packages. The Bookworm package installed a different `qcom/a660_gmu.bin` during host validation. After staging the verified copy, all ten files in the target directory matched the manifest.

For Wi-Fi the reference uses the `WLAN.HSP.1.1-01651` evaluation `amss.bin` with its matching `board.bin` and `m3.bin`. Keep the verified set from the working backup. The 19,348-byte REGDB comes from ChromiumOS linux-firmware commit `d233ddd89abe06448070471963a58c0a7da81d79`, path `ath11k/WCN6855/hw2.0/regdb.bin`. Decode the Gitiles `?format=TEXT` response with `base64 -d` and stage it under `hw1.1` as shown in the manifest. The matching board fallback controls the radio regulatory domain. Check `iw reg get` before using the radio in your jurisdiction. [Firmware manifest](../mobian/firmware.sha256)

```sh
repo=$PWD
(cd local/firmware && sha256sum -c "$repo/mobian/firmware.sha256") &&
while read -r digest path; do
    sudo install -Dm644 "local/firmware/$path" "$rootfs/usr/lib/firmware/$path" || exit 1
done < mobian/firmware.sha256
```

Stage the complete module tree matching the selected kernel. For the development kernel use `make -C "$kernel_out" ARCH=arm64 LLVM=1 INSTALL_MOD_PATH="$rootfs/usr" modules_install` with elevated privileges. For exact daily reproduction use the retained matching `/usr/lib/modules/6.18.0-m2181-bringup` tree. The release name and vermagic alone do not establish compatibility. Compare build provenance and `Module.symvers`, then verify module loads on the target. The UFS modules required before `switch_root` are also embedded in the initramfs. [Kernel build guide](build.md)

Put the selected R16 `pwrseq-qcom-wcn.ko`, R8 `pci-pwrctrl-pwrseq.ko`, and custom `ath11k.ko` and `ath11k_pci.ko` in `/usr/local/lib/m2181/wifi`. Put `m2181_panel_backlight.ko` in `/usr/local/lib/m2181`. Use the four hashes below for the retained daily Wi-Fi modules. The custom ath11k sources compile, and rebuilt modules have matching vermagic. Their SHA-256 differs from the retained modules and they have not been loaded on the handset.

| Module | Reference SHA-256 |
| --- | --- |
| R16 `pwrseq-qcom-wcn.ko` | `71abb54ce71759b891a278c5a7cd4fd727101d06c08a492f706254a78eb799bb` |
| R8 `pci-pwrctrl-pwrseq.ko` | `5e8deb4ad2a7940c51d8cee64b5d407d70cbaf28e463d88551aae4e91e50daf5` |
| `ath11k.ko` | `7f4662294353c23dfa7cafaed11449482eafd22bc92e175a79101d17940743a0` |
| `ath11k_pci.ko` | `f13022483218d5bd2de2a9cbeb8f6a814a2776bbb26957330c4c45e819928f73` |

## Install runtime files

```sh
sudo install -Dm755 mobian/m2181-wifi-up "$rootfs/usr/local/sbin/m2181-wifi-up"
sudo install -Dm600 mobian/m2181-wifi.conf.example "$rootfs/etc/m2181-wifi.conf"
sudo install -Dm644 mobian/90-m2181-usb.conf "$rootfs/etc/NetworkManager/conf.d/90-m2181-usb.conf"
sudo install -Dm644 mobian/m2181-wifi-modules.conf "$rootfs/etc/modprobe.d/m2181-wifi-modules.conf"
sudo install -Dm644 mobian/blacklist-goodix-berlin.conf "$rootfs/etc/modprobe.d/blacklist-goodix-berlin.conf"
sudo install -Dm644 -t "$rootfs/etc/systemd/system" mobian/systemd/*.service mobian/systemd/*.timer
sudo install -Dm644 mobian/phosh/m2181-powerkey.service "$rootfs/etc/systemd/system/m2181-powerkey.service"
sudo install -Dm644 mobian/phosh/20-exclusive-key.conf "$rootfs/etc/systemd/system/m2181-powerkey.service.d/20-exclusive-key.conf"
sudo install -Dm644 mobian/phosh/10-m2181-powerkey.conf "$rootfs/etc/systemd/logind.conf.d/10-m2181-powerkey.conf"
sudo install -Dm644 mobian/phosh/org.gnome.SettingsDaemon.Power.service "$rootfs/usr/share/dbus-1/services/org.gnome.SettingsDaemon.Power.service"
sudo install -Dm755 -t "$rootfs/usr/local/lib/m2181" \
    mobian/phosh/m2181-phosh-brightness.py mobian/phosh/m2181-power-menu.py mobian/phosh/powerkey-grab.py
sudo depmod -b "$rootfs" 6.18.0-m2181-bringup
sudo systemctl --root="$rootfs" disable NetworkManager.service
sudo systemctl --root="$rootfs" enable ssh.service phosh-test.service \
    m2181-panel-backlight.service m2181-powerkey.service m2181-net.service m2181-wifi.timer
```

Fill `/etc/m2181-wifi.conf` with this handset's factory Wi-Fi MAC from its own OEM record. NetworkManager starts after the delayed Wi-Fi service applies the address. It leaves `usb0` unmanaged. From the USB session after boot, use `nmcli --ask device wifi connect "$ssid" ifname wlp1s0`, then set `ipv4.route-metric 600 ipv6.route-metric 600` on the resulting NetworkManager profile and reconnect it. USB fallback uses metric 2000.

Provision an SSH public key for the local account before boot. Generate fresh SSH host keys for each image and check their fingerprints on first login. The USB ECM host address is `192.168.77.1/24` and the phone address is `192.168.77.2/24`. Use the USB serial console on a trusted host for initramfs recovery. After Wi-Fi association, open a fresh SSH session to the Wi-Fi address and check the server address in `SSH_CONNECTION` before disconnecting the PC USB cable.

## Validate on the handset

- Check `uname -r`, `findmnt /`, `/sys/devices/system/cpu/online`, and the active boot hash against the selected image. The daily image reports `0-7`. Preserve the B slot, recovery image and boot-success policy.
- Check `m2181-wifi.timer`, `m2181-wifi.service`, `ip route` and `iw dev wlp1s0 link`. Allow about 45 seconds from boot for the reference Wi-Fi sequence. Recheck USB recovery and direct APT access.
- Check `phosh-test.service`, the Phosh pull-down brightness slider and the touch power menu. The brightness bridge coalesces writes over 250 ms and uses the kernel cap `0x07ff`. Check physical brightness at several steps, flicker and touch in the former dead zone. Check repeated wake within the same boot and record the boot ID. The daily DCS path and the experimental early-power DPMS path have different power sequences.
- Audio overlays are experimental. Keep the matching Flyme ADSP firmware and the loudspeaker CS35L45 protection program and coefficients local. The tested protected route carries playback and amplifier feedback, but output power stayed zero and loudspeaker playback was inaudible. General microphone capture remains unverified.
- The original Docker baseline used `overlay2`, `"iptables": false` and host networking or `docker-proxy`; its historical bridge limitations remain documented in the [baseline report](docker-network-2026-12-03.zh-CN.md). The retained `net03` kernel and matched modules pass rootful IPv4 bridge DNS/HTTPS, TCP/UDP publishing, bidirectional cross-bridge isolation, registry TLS pulls, local dual-stack DNS/TCP/UDP, 64 KiB transfers, MTU 1500, IPv4/IPv6 loopback publishing, host/none modes, 20 constrained concurrent containers and daemon-restart persistence. A 15-minute loop completed 1,800/1,800 requests with zero failures. Merge [`mobian/docker-daemon-ipv6.example.json`](../mobian/docker-daemon-ipv6.example.json) into `/etc/docker/daemon.json` and install [`mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf`](../mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf), then run `systemctl daemon-reload && systemctl restart docker`. The drop-in makes registry DNS re-read `resolv.conf` after NetworkManager starts; Docker 20.10 also requires `experimental=true` for `ip6tables`. Public IPv6 is explicitly out of scope and not configured; the local ULA `fd42:18:2026:1204::/64` is not a routed global prefix. Rootless Docker is not installed or verified. See the [fix report](docker-network-fix-2026-12-03.zh-CN.md) for exact hashes and limits; do not mix module releases or treat this as a full security audit.

## Experimental audio firmware

The ADSP overlay requests `qcom/meizu/m2181/adsp.mdt`. The Flyme reference supplies `adsp.mdt` and `adsp.b00` through `adsp.b25` under `/vendor/firmware_mnt/image/`. Keep the split files together. The reference `adsp.mdt` SHA-256 is `a0c4768c2544d6ebe9565ae68d7816e273689b38be0c12626e4394300d1eba85`.

For the loudspeaker trial, the Flyme `SPK-cs35l45-dsp1-spk-prot.bin` coefficient file was staged as `cs35l45-dsp1-spk-prot.bin`. Its SHA-256 is `4072b6b95214269a303a33c8ce5f4ee3e93001f721c1ea7e4ebc574ba7ae11a9`. The corresponding `cs35l45-dsp1-spk-prot.wmfw` SHA-256 is `64614f4876fd7378032497b18ce809923e6cc053ab5f73451c164a8a0a388fc5`. The trial retains the protected `DSP_TX1` → `DACPCM` route and uses separate `MultiMedia1` playback and `MultiMedia2` feedback capture. Keep receiver firmware and handset-specific calibration separate from these files.
