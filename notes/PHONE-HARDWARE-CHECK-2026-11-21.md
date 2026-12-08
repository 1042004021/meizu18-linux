# 真机连接与权限复核（2026-11-21）

用户要求不再仅推进主机代码后，已实际通过 USB ADB 连接手机进行只读复核。
这份记录发生在 caller/auxiliary 主机 milestone 之后；此前笔记中的“无设备
命令”仅描述此前主机研究，不涵盖本次 ADB 查询。

## 实测

- `adb devices -l`：一台已授权、online 的 MEIZU 18；fastboot 当前无设备。
- `id`：uid=2000(shell)，SELinux context=`u:r:shell:s0`。
- `uname -a`：原厂 `5.4.233-qgki-g8a9fc1d03fa2`，aarch64。
- 系统：Flyme 10.5.0.1A，incremental=`1682814786`，project=`M2181-10`。
- 当前 slot=`_b`；`sys.boot_completed=1`。
- `ro.boot.verifiedbootstate=orange`，`ro.boot.flash.locked=0`，
  `ro.boot.vbmeta.device_state=unlocked`。这些属性不是 Linux 候选可启动的证明。
- `ro.boot.dtb_idx=2`，`ro.boot.dtbo_idx=7`。
- `/proc/meminfo` 的 `MemTotal=7377784 kB`；这是原厂内核报告的可用内存总量，
  **不是** ABL RAM-protocol ranges，也不足以推导物理地址/保留区分布。
- `command -v su` 无输出。未执行提权、未安装任何 root 工具。
- 两个 ABL 分区 symlink 可见，目标均为 root-only block devices；活动槽 ABL
  的 `test -r` 返回不可读。未读取分区数据，也未取得 installed ABL hash。
- `/proc/cmdline`、live FDT/model/compatible、电池 capacity/temp 查询均被拒绝；
  live FDT 的 `test -r` 也返回不可读。没有绕过权限。

## 边界与后续

本次是实际手机上的连接/状态/权限测试，**不是 mainline Linux 启动测试**。
没有重启、切槽、下载镜像、刷写、修改 AVB 或启动实验候选。当前手机仍运行
原厂系统。review-01 的供电/Type-C 与恢复路径问题不因 USB 在线而解除。

下一优先级是打通可恢复的硬件启动验证路径，或取得可读取 installed ABL/live
FDT 的访问方式；不能把继续增加主机模拟覆盖率当成真机启动的替代结果。
