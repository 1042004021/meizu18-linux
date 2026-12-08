# Meizu 18 主线首启成功（2026-11-22）

第一阶段目标已获实际运行证据：Linux 6.18.0、RAM-only /init、USB ACM
root shell，而不是根据关机画面推测。显示仍停在固件 Meizu 第一屏。

## 设备端证据

用户在主机为 elder 授予 /dev/ttyACM0 ACL 后，以普通主机用户打开串口：

```text
Linux (none) 6.18.0-m2181-bringup #1 SMP PREEMPT 1970-01-01 00:00:00 +0000 aarch64 Linux
uid=0 gid=0
init
[    0.303415] Run /init as init process
[    0.322046] M2181_USB_DEPS_01: INIT_REACHED; native kernel, RAM-only USB serial
[    0.325327] M2181_USB_DEPS_01: UDC_FOUND=a600000.usb
[    0.386686] M2181_USB_DEPS_01: GADGET_BOUND=a600000.usb; USB serial only
```

主机真实枚举 1d6b:0104、serial=m2181-mainline-debug、ttyACM0。
设备端 UDC state=configured、current_speed=high-speed。
捕获时 uptime=263.87 秒，MemTotal=7160184 kB，未配置 swap。
挂载只有 rootfs/proc/sysfs/devtmpfs/tmpfs/devpts/debugfs/configfs，未挂载
手机存储。devices_deferred 读取无条目。此次采集不写分区、不重启。

完整串口交互 `build/firstboot-usb-deps-01/serial-proof-20261122T034645Z.txt`。
完整 dmesg/meminfo/mounts/UDC 基线：
`build/firstboot-usb-deps-01/phone-mainline-baseline-20261122T034723Z.txt`，
22178 bytes，SHA256
`6f3bfb16523ea9f361b0d15244b6e781f9f377a4bff608a19af7f21637c55a62`。
结果摘要 `firstboot-success.json`。保留原始 base64 串口 transcript，解码严格
校验；不是截取主机自己的 uname/id 冒充手机结果。

## 成功镜像与限制

当前 boot_b：`build/firstboot-usb-deps-01/boot_b-usb-deps-01.img`，SHA256
`67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424`。
设备树与 init 源码、构建/嵌入/布局/独立解包检查见同目录 manifest.json
及 `notes/USB-ENUMERATION-CONTINUATION.md`。

这是单 CPU（maxcpus=1）、禁用 cpuidle 的调试首启；屏幕、存储、网络、
充电服务、DSP 等未开启/未验证。继承的固定供电占位不能当作实际拓扑证明。
日志有 Kernel image misaligned at boot 警告、与禁用 cpuidle 相符的注册失败，
需要后续修正，但不否定已实际读取的 kernel/init/root shell。
旧 PMIC/稳压器根因断言仍不足：关闭 cmd-db 时部分驱动根本不能 probe，
也发现一个早期 usb-narrow 镜像 DTB/BSS 重叠。不要把先前试验的现象
强行统一为已定位的电气根因。Android 两槽恢复仍未解决。

当前优先保存这个可用实例/成功镜像，再根据真实日志修问题；不立即重启
或顺手启用外设。主机串口 ACL 可能在 USB 重新枚举后失效，需要重新授予。
