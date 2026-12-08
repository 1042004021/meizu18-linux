# 从 UFS 启动 Debian + systemd（2026-11-26 深夜，里程碑）

## 结果

手机现在**真正从 UFS 启动**，PID1 是 systemd，不再是 chroot：

- `cat /proc/1/comm` → `systemd`
- `systemctl is-system-running` → `starting`（无 failed unit：`0 loaded units listed`）
- hostname `mobian`，内核 `6.18.0-m2181-bringup`
- 根：`/dev/sda22` ext4，6 G 镜像（5.9 G 可用，已用 675 M）
- 内存 6.9 G 可用
- 网络：`usb0 192.168.77.2/24`，`sshd` 运行中
- **SSH 可登录**：`ssh root@192.168.77.2`（密码 `<redacted>`）

## 关键的三个坑（都已解决，记录备查）

1. **initramfs 是编进内核的**（`CONFIG_INITRAMFS_SOURCE`），改 boot 分区里的
   ramdisk 字段无效。必须重编 `Image`。
2. **libfdt 要求 DTBO 在 8 字节对齐地址**，否则 `of_overlay_fdt_apply`
   返回 `-EINVAL`（`Invalid overlay_fdt header`）。数组要加 `__aligned(8)`。
3. **`/newroot/sbin/init` 是指向 `/lib/systemd/systemd` 的绝对符号链接**，
   在 initramfs 里用 `[ -x ]` 检查会解析到 initramfs 自己的 `/lib`，
   永远判定 “missing”。必须检测真实路径 `/newroot/usr/lib/systemd/systemd`。

## 启动流程（当前）

1. ABL 加载 boot_a（我们打包的镜像：shim + 内核 + 内置 initramfs + DTB）。
2. initramfs 的 `/init`：配置 USB ACM/ECM → 加载 UFS 模块
   （`phy-qcom-qmp-ufs`、`ufs-qcom`、`m2181_ufs2` 状态 overlay）
   → 等待 `/dev/sda22` → 挂载 → `mount --move` proc/sys/dev
   → `switch_root /newroot /sbin/init`。
3. systemd 启动，`sshd`、`getty@tty1..6` 等运行。

## 访问方式

- SSH：`ssh root@192.168.77.2`，密码 `<redacted>`。
  （已在 rootfs 加 `PermitRootLogin yes` + `PasswordAuthentication yes`）
- 串口：ttyGS0 上的 getty 仍不稳定（cmdline 只声明了 `console=tty0`），
  日常请用 SSH。

## 镜像与产物

- 根文件系统镜像：`build/mobian-boot-01/mobian2.img`
  （6 G，ext4 LABEL=mobian，来自 `build/mobian-rootfs2`）
- 启动镜像：`build/mobian-boot-01/boot_a-final5.img`
  SHA256 `c3424e6928f6808c12da16a53c3a488b55e59dda604fe60ecf0bd41c215d7e3f`
- 维护镜像（加载 UFS 但不挂载，用于修复根文件系统）：
  `build/mobian-boot-01/boot_a-maint.img`
  SHA256 `f365adb0a363261ac9dd36732545cbffd390d94621f77b2e3fa4d7fae52707ef`
- 工具：`tools/build_mobian_initramfs.py`、`tools/package_mobian_boot2.py`、
  `tools/serial_login.py`、`tools/debian_run.py`

## 仍待解决

- 显示栈没有随启动自动加载（可选，之后可把显示 helper 加进 initramfs）。
- UFS 供电、面板供电都仍依赖 bootloader 已打开（“借用状态”）。
- `systemctl is-system-running` 还是 `starting`，可再观察是否有慢启动单元。
- 时间/时区、apt 源可用性（Debian 侧目前没有外网）。
- A 槽每次启动会消耗重试次数，耗尽后需 `fastboot set_active a`。
