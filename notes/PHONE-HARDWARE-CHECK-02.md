# 实机方向收敛与只读检查（2026-11-21）

用户明确提醒不要一直写代码，应推进实机验证。因此暂停扩展主机仿真；
后续工作以可恢复的最小主线首启为目标，只处理确实阻挡首启的问题。
不能将本次 stock Android 检查称为主线已启动。

## 本次真实设备观察

显式使用 `adb -s 181QGFYJ226PW`，设备在线且 Magisk root 有效。
Android `sys.boot_completed=1`，当前槽 `_b`，bootloader 报告 unlocked
（`ro.boot.flash.locked=0`，verified boot state `orange`）。

- 电量 100%，温度 sysfs 原值 250（原厂日志同时报告 25°C），状态 Full。
- 实际 `a600000.dwc3` 为 configured / high-speed；另一个 dummy UDC
  为 not attached，不能把两者混为 USB 断开。
- Type-C 当前 sink / device；一次电压读数 4,778,000 µV。
- `/sys/fs/pstore/console-ramoops-0` 可读，取得 524,276 字节，尾部包含
  之前重启到 bootloader 的原厂日志。本轮没有重启；它不是新主线日志。
- 读到了 pstore 不代表未来主线的 reservation/layout、写入以及跨重启保留
  已验证；仍需在最小首启方案中明确。

证据保存在 `build/phone-hardware-check-02-9Dk9jTGR/`，含 runtime、
原始 console-ramoops、boot/partition symlink 观察和 SHA256SUMS。
本轮没有设备文件写入、分区写入、重启、切槽或服务/电源控制。

## 首启边界

review-01 仍不可直接刷入；它不是已经整合 service Image 的新候选。
下一步必须收敛到明确的最小测试镜像、必要的放置/DTB 与供电交接检查、
失败日志方案和已备份分区的恢复方案，而不是继续无限扩大 host 仿真。
现有 stock sysfs 正常不能证明主线供电/Type-C 接管安全。

本轮曾准备运行新增 placement/full tests，但临时 Unicorn venv 已消失；
仅重新创建空 venv，尚未安装 Unicorn 或启动回归，不得报告新增全套通过。
timer 的 `0x48bb8/0x48bf4` 静态查看发现其通过 dispatcher，不能称为
直接寄存器 leaf；本轮没有新增 firmware execution。
