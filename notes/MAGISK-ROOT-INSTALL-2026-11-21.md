# 用户授权的 Magisk boot_b 刷入（2026-11-21）

用户先在手机上修补已核对版本的原厂 boot，随后明确要求刷入。
本次是真机持久化 `boot_b` 写入，不属于此前仅主机研究或只读复核。

## 输入与检查

- 手机镜像：`/sdcard/Download/magisk_patched-31100_MPpv5.img`。
- 本地证据：`build/magisk-root-install-01/`，保留拉取镜像、原厂/补丁解包、
  header/component/Magisk config 检查、fastboot 输出和启动/root 检查。
- 镜像大小：100663296 bytes。
- 补丁镜像 SHA256：
  `308b0c78dcfd8c51aed45ebe575bfbfcfb4b6d26ae1ee2b88dc342d29c48b7ca`。
- 手机端和本地 SHA256 一致。原厂 kernel 与补丁 kernel 完全一致，boot v3
  header 字段除 ramdisk size 外一致；ramdisk 已变化。
- Magisk `.backup/.magisk` 的 SHA1 与原厂 boot 一致：
  `711c6258b7a46ef52f141b0c07b7699e60b682b6`。
- `KEEPVERITY=true`、`KEEPFORCEENCRYPT=true`、`RECOVERYMODE=false`、
  `VENDORBOOT=false`。
- 刷入前 ADB fingerprint 与 Flyme 10.5.0.1A OTA 匹配，slot=`_b`。
- bootloader 再确认 product=`M2181`、slot=`b`、unlocked=`yes`、
  is-userspace=`no`、boot_b size=`0x6000000`。

## 实际写入与启动

只向 `boot_b` 刷入上述本地补丁镜像。fastboot 的 Sending 和 Writing 均返回
OKAY，随后正常 reboot。没有写入 boot_a、vendor_boot、DTBO、vbmeta 或 ABL，
没有切槽、清数据或修改 AVB 设置。

重启后 ADB 恢复，`sys.boot_completed=1`，slot 仍为 `_b`，fingerprint 未变。
`command -v su` 返回 `/product/bin/su`，`su -v` 返回 `31.1:MAGISKSU`。

首次 root 请求返回 exit=13、Permission denied；未绕过授权或盲目重试。
随后用户明确告知已授权，重新实测 `adb shell su -c id` 返回
`uid=0(root) gid=0(root) groups=0(root) context=u:r:magisk:s0`，**root 已确认**。
后续只读回读见 `notes/PHONE-ROOT-READBACK-2026-11-21.md`，无额外刷写或重启。

原厂恢复镜像仍保留于：
`firmware/Flyme-10.5.0.1A/images/boot.img`，SHA256：
`cb59ca11af6a24b99876b87d5c6b76c43775652ab46ee6682e86b52ea5dde5b3`。
这是 OTA 提取件，不是此次设备分区的 read-back backup。

本次仍运行原厂内核，不是 mainline Linux 启动；此前 mainline 候选的
PMIC/Type-C、完整 fixup、placement 和恢复路径门槛没有因此解除。
