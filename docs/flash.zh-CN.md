# 魅族 18（M2181）Fastboot 刷入与回滚

[English](flash.md) · [项目首页](../README.zh-CN.md)

实测流程适用于 **已解锁、当前活动槽为 A、`/dev/sda22` 已有 Mobian ext4 根文件系统**的 M2181。此流程只写 `boot_a`。仅刷启动镜像无法在原厂 Flyme 上安装 Mobian。全新根文件系统已完成主机端构建，实机部署仍待验证。 [Mobian 根文件系统手册](mobian.zh-CN.md)

## 准备镜像和恢复备份

- 安装 Android SDK Platform-Tools，准备能传输数据的 USB 线并保证手机电量充足。
- 按构建手册生成 `build/boot-a-development.img`，或使用重建的日用 `build/boot-a-daily.img`。两个文件均应为 100,663,296 字节。开发配置默认启动 CPU0，日用镜像启动八核。 [构建手册](build.zh-CN.md)
- 在电脑上保存**当前已验证可启动的 `boot_a` 完整镜像**作为回滚文件。使用已有 root SSH 权限时，可以在手机还运行 Mobian 时读取。将 `phone` 替换为手机的 SSH 地址，并将备份写入新文件。保留另外的 `boot_b`、GPT、`userdata` 和启动成功策略备份。

```sh
mkdir -p local
(set -C; ssh root@phone 'cat /dev/disk/by-partlabel/boot_a' > local/boot-a-before.img)
ssh root@phone 'sha256sum /dev/disk/by-partlabel/boot_a'
sha256sum local/boot-a-before.img
wc -c < local/boot-a-before.img
```

确认两个 SHA-256 一致，备份长度为 `100663296`。核对待刷文件的长度及构建时记录的校验值。参考日用镜像的 SHA-256 为 `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`。其他构建产物应使用各自的校验值。

## 核对设备并刷入

让手机进入 bootloader Fastboot，并保持 USB 连接。使用 `fastboot devices` 列出的目标设备序列号替换 `YOUR_SERIAL`。

```sh
fastboot devices
serial=YOUR_SERIAL
fastboot -s "$serial" getvar product
fastboot -s "$serial" getvar is-userspace
fastboot -s "$serial" getvar current-slot
fastboot -s "$serial" getvar slot-successful:a
fastboot -s "$serial" getvar slot-unbootable:a
fastboot -s "$serial" getvar partition-size:boot_a
```

实测返回 `product: M2181`、`is-userspace: no`、`current-slot: a`、`slot-successful:a: yes`、`slot-unbootable:a: no` 和 `partition-size:boot_a: 0x6000000`。设备或槽位与实测条件不符，或回滚镜像尚未校验时，先停止。当前流程使用现有活动槽和启动成功策略。

选定镜像后执行刷入。日志中的 `Sending 'boot_a'` 和 `Writing 'boot_a'` 均显示 `OKAY` 后，再执行重启命令。

```sh
fastboot -s "$serial" flash boot_a build/boot-a-development.img
```

```sh
fastboot -s "$serial" reboot
```

## 启动检查与回滚

手机 USB SSH 地址为 `192.168.77.2`，电脑 USB 网卡可配置为 `192.168.77.1/24`。登录后用 `findmnt /`、`cat /sys/devices/system/cpu/online`、`systemctl is-active phosh-test` 和 `sha256sum /dev/disk/by-partlabel/boot_a` 核对根文件系统、在线 CPU、桌面服务及实际镜像。Wi‑Fi 延时启动，参考配置给它约 45 秒完成关联。

如果无法启动、SSH 无法连通，或测试结束需要恢复，重新进入 bootloader Fastboot，按上面的命令核对设备和 A 槽，再刷入已校验的回滚文件。确认 `Sending` 和 `Writing` 均为 `OKAY` 后重启。

```sh
fastboot -s "$serial" flash boot_a local/boot-a-before.img
```

```sh
fastboot -s "$serial" reboot
```

恢复后复查 `boot_a`、`boot_b` 和启动成功策略的 SHA-256，以及 USB SSH、Phosh 和 Wi‑Fi。此次实机测试通过 Fastboot 刷入开发镜像，启动后在 Mobian 内写回已校验的日用镜像并重启，确认恢复八核。 [实机验证记录](build.zh-CN.md#实机启动验证)
