# 只改 boot_b：内置 initramfs / DTB 的主线尝试

本地日期 2026-11-22（构建工具保留 UTC 时间）。用户明确拒绝继续 Recovery
菜单检查，要求聚焦启动 Linux；当前原 Android **仍未恢复**。此前过程和
当前 B 三项最后写入内容见 `notes/RECOVERY-CURRENT-STATE.md`。

## 新方案

- 独立输出 `build/kernel-firstboot-builtin-01/`，从原 USB 构建复制，未改
  原 USB / service Image。增量构建成功，32.412 秒。
- 内核 `ea91b5de74f7c3e8312b101c3f41873ad1192c79f4786a0b96af8b77fc2df022`。
  强制自带 cmdline 和内置 RAM-only USB init，忽略外部 Android ramdisk；
  QCOM_WDT 改为 built-in。嵌入 IKCONFIG 与实际 config 逐字节一致，实际
  `usr/initramfs_inc_data` 解压与自建 cpio 逐字节一致。
- `boot/firstboot-shim.S` 是自行编写的 11 条入口指令，不是修改 ABL。
  引导器仍处理原厂 DTB；跳到内部主线 Image 前仅替换 x0 为内嵌主线 DTB，
  x1/x2/x3 清零。没有固件调用、MMIO、分区访问或异常级别切换。
- 内部 Image 偏移 2 MiB，DTB 偏移 `0x29f0000`，位于内部运行/BSS 范围
  之后；静态反汇编和实际 bytes 已核对。没有新增主机固件仿真。
- 内嵌 DTB 使用捕获的实际 `/memory/reg`，现有主线保留区加上原机 live
  splash 未覆盖段，覆盖全部捕获的固定 firmware reservation extents。
  同原 USB profile 的三路实测电压；USB2 peripheral/high-speed；不启用
  DSP、UFS、显示、Type-C/充电服务。USB 物理 parent topology 仍不完整，
  不是生产级电源安全结论。
- 原 boot header 除 kernel_size 外字节不变；原 Magisk 外部 ramdisk 原样保留
  供引导链处理，但内部内核明确忽略它。AOSP 独立解包核对 kernel 完全一致。

测试输入 `build/firstboot-builtin-01/boot_b-builtin-01.img`：
100663296 bytes，SHA256
`b16bf3f62653acb128437cc9a200900830ae3521a25b22f41a012c4ed3ccb24d`。
本文件创建时尚未刷入，后续以同目录硬件操作日志为准。

## 范围与判据

只选择 B（必要时清除固件 unbootable 状态）并写 `boot_b`；不新增
vendor_boot/DTBO/vbmeta/ABL/XBL/A 槽/userdata 写入。现有 vendor/DTBO
仍是之前最后写入的原厂 payload 无 footer 对照件；没有新设备端回读。

目标 USB：VID:PID `1d6b:0104`，serial `m2181-mainline-debug`；
实际读取主线 uname、`M2181_BUILTIN_01: INIT_REACHED`、RAM-only init。
没有设置故意 panic；若失败或循环重启，手动回 fastboot 后停止重复启动。
**黑屏、USB 断开、build 成功均不算主线启动成功。**

## 已执行与新的单因素候选

`hardware-operations.txt` 记录实际只刷 boot_b、设置 B、reboot 的完整输出，
均有明确 OKAY。监测未发现主线 USB，约 60 秒后又看到 fastboot。用户报告
这次 Meizu 首屏会闪屏再重启，与此前有视觉变化，但仍无内核/用户态日志。
不能把这一变化当作 shim 或内核执行证明；原 Android 仍未恢复。

随后发现捕获的原机 config 有 `HH_VIRT_WATCHDOG=y`，live FDT 仅有
`/hypervisor/qcom,hh-watchdog`，并没有上游 QCOM_WDT 的物理节点。
已从真实 stock kernel 静态核对 STATUS=0x86000006 / PET=0x86000007、
x1=0、SMC 指令和 enabled bit 读法。原始二进制与目标反汇编及参考源码
保存在 `haven-reference/`。参考源码为另一厂商公开的 SM8350 同类驱动，
不是冒充匹配 Meizu 源码；ABI 另由本机原始指令确认。

`build/firstboot-builtin-haven-01/` 候选只在内部 Linux payload 上有字节
变化；其余 boot header、shim、DTB、外部 ramdisk 和补零均与前版相同。
本地内核新增默认关闭的 `M2181_HAVEN_HANDOFF` 板级实验选项，仅对
`meizu,m2181` 在 early init 查询状态；仅已有 enabled bit 时喂狗，每秒
一次、最多 180 秒，出错即停。不使用 CONTROL/SET_TIME，不启停或改变
超时，不写 MMIO/磁盘；没有冒充正常完整的 Linux watchdog 设备。
源码 checkpatch 0 error / 0 warning，编译链接成功且真实符号存在。
这是待实机检验的重启原因候选，不是已证实的根因。

新 boot_b 输入 SHA256：
`986787937997633b1824483aa3c4203ee8d391275fba0ca69c453138edcfcf76`。
本文追加时尚未刷该候选；后续以新目录实际操作记录为准。

## Haven 版实测与关机暂停

Haven 版已实际仅刷 boot_b 并启动，sending/writing/reboot 均明确 OKAY；
记录在 `build/firstboot-builtin-haven-01/hardware-operations.txt`。
监测未发现主线 USB，约 32 秒后再次看到 fastboot。用户报告仍闪屏重启；
没有证据证明此补丁有效、状态查询成功或内核运行至 early init。

用户随后要求先关机、明天继续；执行 `fastboot oem poweroff` 明确 OKAY，
2 秒后 fastboot 不再可见。记录在同目录 `poweroff-end-session.txt`。
没有执行入口探针、继续刷写或新的启动。入口 PSCI 关机对照源码仅已准备。

用户重新连接设备并要求续接后，已只读确认原生 fastboot、B 槽、unlocked，
retry=5、B 未标记不可启动。下一轮目录为 `build/firstboot-entry-probe-01/`，
只做入口单因素对照；不能因上述关机成功推断镜像里的 PSCI 调用可达。
