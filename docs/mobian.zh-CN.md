# 魅族 18 Mobian 安装手册

[English](mobian.md) · [项目首页](../README.zh-CN.md) · [Fastboot 刷入与回滚](flash.zh-CN.md)

参考手机使用 ARM64 Debian Bookworm 软件包、Phosh 0.24 和设备专用内核。软件包清单记录了参考系统的实际版本，当前镜像源可能提供更新的 Bookworm 软件包。下文的全新根文件系统流程仍待实机验证。[参考软件包清单](../mobian/packages-arm64.tsv)

参考 initramfs 从 `/dev/sda22` 挂载 ext4 根文件系统，该分区在 Flyme 中标记为 `userdata`。以下命令在主机目录中准备文件。部署到手机前，核实分区映射，离线备份 `userdata`、A/B 两个启动槽、GPT 和现有启动成功策略，再使用已验证的恢复路径部署。

已在主机的新目录中完成 ARM64 Bookworm 引导，并安装 Phosh、Phoc、NetworkManager 和 OpenSSH。`dpkg --audit` 未报告问题，手册中的 systemd 服务已离线启用。实机启动测试使用了现有 Mobian 系统。[实机启动验证](build.zh-CN.md#实机启动验证)

## 准备 Bookworm 根文件系统

在 ARM64 Linux 主机上可直接运行。若主机为 x86-64，安装 `qemu-user-static` 并注册 ARM64 binfmt 支持，供第二阶段及后续 `chroot` 使用。使用新目录作为目标。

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

若分两个阶段执行，引导时给 `debootstrap` 加上 `--foreign`，安装软件包前先运行 `sudo chroot "$rootfs" /debootstrap/debootstrap --second-stage`。参考系统直接访问清华镜像源，未使用 APT 或环境变量代理。

## 准备固件和模块

从正常运行系统的离线备份中收集匹配固件，放在 `local/firmware` 下，保留相对于 `/usr/lib/firmware` 的子目录结构。核对哈希后再复制。

六个已校验的 GPU 文件位于配套 Flyme vendor 镜像的 `/firmware`，包括 GMU、SQE 和分段签名 ZAP 固件。创建 `local/firmware/qcom`，再用只读的 `debugfs` 逐个提取。提取 `a660_zap.mdt` 的命令为 `debugfs -R 'dump /firmware/a660_zap.mdt local/firmware/qcom/a660_zap.mdt' local/vendor.img`。Debian 的 `firmware-qcom-soc` 也提供同名的 GMU 和 SQE 文件，替换前需核对哈希。

安装或升级固件软件包后，按清单复制并校验固件。主机验证期间，Bookworm 软件包安装的 `qcom/a660_gmu.bin` 与留档版本不同。复制已校验的留档文件后，目标目录中的十个文件均与清单匹配。

Wi‑Fi 参考配置使用评估版 `WLAN.HSP.1.1-01651` 的 `amss.bin` 和配套的 `board.bin`、`m3.bin`，三者使用已验证的备份。19,348 字节的 REGDB 来自 ChromiumOS linux-firmware 提交 `d233ddd89abe06448070471963a58c0a7da81d79`，源路径为 `ath11k/WCN6855/hw2.0/regdb.bin`。用 `base64 -d` 解码 Gitiles 的 `?format=TEXT` 响应，按清单将文件放在 `hw1.1` 下。参考配置使用板级固件中的回退规则决定无线监管域，启用无线前用 `iw reg get` 确认符合当地要求。[固件校验清单](../mobian/firmware.sha256)

```sh
repo=$PWD
(cd local/firmware && sha256sum -c "$repo/mobian/firmware.sha256") &&
while read -r digest path; do
    sudo install -Dm644 "local/firmware/$path" "$rootfs/usr/lib/firmware/$path" || exit 1
done < mobian/firmware.sha256
```

安装与所选内核配套的完整模块树。开发内核可用 `sudo make -C "$kernel_out" ARCH=arm64 LLVM=1 INSTALL_MOD_PATH="$rootfs/usr" modules_install` 安装。逐字节复现日用环境时，使用留档的 `/usr/lib/modules/6.18.0-m2181-bringup` 模块树。发布标识与 vermagic 一致只是一项检查，还需核对模块构建来源和 `Module.symvers`，并在实机确认能加载。`switch_root` 前需要的 UFS 模块也内嵌在 initramfs 中。[内核构建手册](build.zh-CN.md)

将 R16 的 `pwrseq-qcom-wcn.ko`、R8 的 `pci-pwrctrl-pwrseq.ko` 和自定义 `ath11k.ko`、`ath11k_pci.ko` 放入 `/usr/local/lib/m2181/wifi`。将 `m2181_panel_backlight.ko` 放入 `/usr/local/lib/m2181`。下表列出留档的日用 Wi‑Fi 模块哈希。重新编译的 ath11k 模块 vermagic 一致，SHA-256 与留档不同，仍需实机加载验证。

| 模块 | 参考 SHA-256 |
| --- | --- |
| R16 `pwrseq-qcom-wcn.ko` | `71abb54ce71759b891a278c5a7cd4fd727101d06c08a492f706254a78eb799bb` |
| R8 `pci-pwrctrl-pwrseq.ko` | `5e8deb4ad2a7940c51d8cee64b5d407d70cbaf28e463d88551aae4e91e50daf5` |
| `ath11k.ko` | `7f4662294353c23dfa7cafaed11449482eafd22bc92e175a79101d17940743a0` |
| `ath11k_pci.ko` | `f13022483218d5bd2de2a9cbeb8f6a814a2776bbb26957330c4c45e819928f73` |

## 安装运行配置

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

在目标系统的 `/etc/m2181-wifi.conf` 中填写本机出厂记录中的 Wi‑Fi MAC。延时 Wi‑Fi 服务设置 MAC 后再启动 NetworkManager，`usb0` 由独立配置管理。开机后从 USB 会话执行 `nmcli --ask device wifi connect "$ssid" ifname wlp1s0`。将新建的连接配置设为 `ipv4.route-metric 600 ipv6.route-metric 600`，再重新激活该连接。USB 回退路由的 metric 为 2000。

开机前为本地账户配置 SSH 公钥，为每个镜像生成独立的 SSH 主机密钥，并在首次登录时核对指纹。USB ECM 的主机地址为 `192.168.77.1/24`，手机端为 `192.168.77.2/24`。在可信主机上可通过 USB 串口进入 initramfs 恢复环境。Wi‑Fi 关联后，用无线地址新建 SSH 会话，通过 `SSH_CONNECTION` 确认服务器地址，再拔掉连电脑的 USB 线。

## 实机验证

- 检查 `uname -r`、`findmnt /`、`/sys/devices/system/cpu/online`，核对当前启动镜像的哈希。日用镜像报告 `0-7`。保留 B 槽、恢复镜像和启动成功策略。
- 检查 `m2181-wifi.timer`、`m2181-wifi.service`、`ip route` 和 `iw dev wlp1s0 link`。参考配置开机后约 45 秒连上 Wi‑Fi。复查 USB 恢复和 APT 直连。
- 检查 `phosh-test.service`、Phosh 顶部下拉面板的亮度滑块和可触摸操作的电源菜单。亮度服务在 250 ms 内合并写入，使用内核上限 `0x07ff`。测试多档实际亮度、屏幕闪烁和原触摸失灵区域。在同一次开机中反复测试唤醒，并记录 boot ID。日用 DCS 和实验性早期供电 DPMS 采用不同的面板电源时序。
- 已验证受保护音频通路可以播放 PCM 并采集功放反馈，但 `SPK_OUTPUT_POWER` 一直为零，内置扬声器仍无声。常规麦克风录音仍待验证。
- 原 Docker 基线使用 `overlay2`、`"iptables": false`、host 网络或 `docker-proxy`，历史桥接限制保留在[基线报告](docker-network-2026-12-03.zh-CN.md)。保留的 `net03` 内核和配套模块启用 Docker 规则管理（`"iptables": true`、`iptables-nft`）后，已通过 rootful IPv4 桥接 DNS/HTTPS、TCP/UDP 发布、双向跨桥隔离、registry TLS 拉取、本地双栈 DNS/TCP/UDP、64 KiB 传输、MTU 1500、IPv4/IPv6 回环发布、host/none 模式、20 个并发受限容器和 Docker 重启持久性；15 分钟稳定性循环完成 1,800/1,800 次请求，0 失败。将 [`mobian/docker-daemon-ipv6.example.json`](../mobian/docker-daemon-ipv6.example.json) 合并到 `/etc/docker/daemon.json`，并安装 [`mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf`](../mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf)，然后运行 `systemctl daemon-reload && systemctl restart docker`。该 drop-in 让 registry DNS 在 NetworkManager 就绪后重新读取 `resolv.conf`；Docker 20.10 还需要 `experimental=true` 才接受 `ip6tables`。公网 IPv6 明确不在范围且未配置，本地 ULA `fd42:18:2026:1204::/64` 不是可路由的全局前缀。rootless Docker 未安装、未验证。精确校验和和限制见[修复报告](docker-network-fix-2026-12-03.zh-CN.md)；不能混用模块版本，也不等于完整安全审计。

## 实验音频固件

ADSP 覆盖层请求 `qcom/meizu/m2181/adsp.mdt`。参考 Flyme 在 `/vendor/firmware_mnt/image/` 提供 `adsp.mdt` 和 `adsp.b00` 至 `adsp.b25`。将分段文件一起保存在本地。参考 `adsp.mdt` 的 SHA-256 为 `a0c4768c2544d6ebe9565ae68d7816e273689b38be0c12626e4394300d1eba85`。

扬声器实验将 Flyme 的 `SPK-cs35l45-dsp1-spk-prot.bin` 系数文件存为 `cs35l45-dsp1-spk-prot.bin`，SHA-256 为 `4072b6b95214269a303a33c8ce5f4ee3e93001f721c1ea7e4ebc574ba7ae11a9`。配套的 `cs35l45-dsp1-spk-prot.wmfw` 的 SHA-256 为 `64614f4876fd7378032497b18ce809923e6cc053ab5f73451c164a8a0a388fc5`。实验保留 `DSP_TX1` → `DACPCM` 保护通路，分别使用 `MultiMedia1` 播放和 `MultiMedia2` 采集反馈。听筒固件和每台手机的校准数据单独保存。
