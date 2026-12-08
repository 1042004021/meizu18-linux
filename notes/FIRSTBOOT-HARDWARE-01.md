# 第一次主线实机尝试：headless / init / ramoops

2026-11-21。用户明确要求优先开机，并在说明三项 B 槽写入、无屏幕/USB、
故意 panic、手动 fastboot 恢复之后，确认“在旁边，现在测试”。

## 范围和当前阶段

准备目录：`build/firstboot-hardware-01/`，精确 SHA256 在该目录
`SHA256SUMS` 和 `manifest.json`。只允许本轮 B 槽 `dtbo_b`、
`vendor_boot_b`、`boot_b` 的测试和原样恢复；不切槽、不改 vbmeta，
不写 ABL/XBL、用户数据或 A 槽。

已通过 AOSP 独立解包核对 kernel/ramdisk/DTB。原始 USB Image 未重编。
最小 DT 禁用 USB/PHY/regulator providers 和既有 disabled DSP 等外设。
CPU 单核、禁用 cpuidle。ramoops 的全部 DT 属性与原机捕获值一致。
八项空 overlay 本地合并均不改变本次 DT 语义和 reserve map。
不是完整功能系统；实际加载、内核启动、日志保存尚待设备测试。

启动标记为 `M2181_FIRSTBOOT_01: INIT_REACHED` 和
`M2181_FIRSTBOOT_01: ALIVE_AFTER_5_SECONDS`。init 在 15 秒后主动 SysRq
panic，panic=0，要求手动回 fastboot。黑屏本身不是成功证据。

当前已从 Android 进入原生 fastboot。设备 `181QGFYJ226PW`，current-slot=b，
unlocked=yes，is-userspace=no，容量依次为 96/96/24 MiB，max-download
为 768 MiB。查询记录在 `fastboot-preflight.txt`。本文件创建时尚未刷写。
后续以该目录各命令的完整结果和追加记录为准；不得因本文件存在就声称启动。

## 故障/中断时的精确恢复材料

**仅当这三项已被本实验改动且设备回到 fastboot 后恢复。**
三项间不重启；任一写入失败时停下核对，不启动不匹配组合。

```sh
fastboot -s 181QGFYJ226PW flash dtbo_b /home/elder/satam2/meizu18-linux/build/phone-root-readback-01/dtbo_b.img
fastboot -s 181QGFYJ226PW flash vendor_boot_b /home/elder/satam2/meizu18-linux/build/phone-root-readback-01/vendor_boot_b.img
fastboot -s 181QGFYJ226PW flash boot_b /home/elder/satam2/meizu18-linux/build/phone-root-readback-01/boot_b-magisk.img
```

每步必须看到 sending/writing 的 OKAY，不能只相信 fastboot 返回码。
三项均成功并确认仍是 b 后才 `fastboot -s 181QGFYJ226PW reboot`。
原 Android root 启动后重新核对三项完整分区 hash 和未改动的 vbmeta hash，
立即保存 pstore。备份在本地已再次核对，且测试前与设备现值一致：

- boot_b: `308b0c78dcfd8c51aed45ebe575bfbfcfb4b6d26ae1ee2b88dc342d29c48b7ca`
- vendor_boot_b: `227610c644bb19227d77782e71f98917a6ca1d0d29e78c0c8eb2bd6c53e50243`
- dtbo_b: `39bac8bf12f1194ca7ab8db15519409a1c79c9421f1588ca760d36cdf2bc76ad`
- vbmeta_b（不写）: `f0be5a24ac59397e0fd497c89ad4af620e6efc946aadf0bf67a0aa9d53cf2116`

## 已发生的实机结果和后续对照

第一次三项写入均明确 OKAY，随后实际 reboot。35 秒观察已回到 fastboot；
用户确认没有按键，是自动返回。仍是 b，retry count=6。三项完整备份随后
全部刷回，原 Android 完成启动/root 有效，三项 hash 与上述备份完全一致，
vbmeta 未变。pstore 没有 FIRSTBOOT 标记，只有之前原 Android 到 bootloader
的日志；不能证明主线内核执行过，也不能断言具体报错。

`build/firstboot-format-control-01/` 是随后的单因素封装对照：保留实际原机
三项的 `original_image_size` 前所有字节，仅去除各自 AVB 尾部和 embedded
metadata，再补零至原分区长度。相同三项写入后，Android **正常完成启动**，
root、b 槽、三项对照 hash 和未变的 vbmeta hash 全部实测确认。
这证明该原厂 payload 的无 footer 封装能启动，不等于主线成功。
此刻三项为上述对照内容（不是完整原备份），最后仍须恢复完整原备份。

第二次主线输入在 `build/firstboot-hardware-02/`：只替换 vendor_boot 的
DTB bundle，三个相同的 headless mainline 硬件树各使用原包 base 0/1/2 的
完整原始 numeric selector records，第四项 173 字节原始 metadata tree
保持原样。这些是原包的候选选择记录，不当作实际 PMIC/getter 值；没有
编造身份强迫 exact match。kernel/init/DTBO 与第一次逐 hash 相同。
