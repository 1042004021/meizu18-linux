# USB 枚举接续（2026-11-22）

## 最新实机观察与工作方向

用户明确要求优先开机，接受用受控现象判断方向继续迭代；同时明确拒绝
主机端长时间等待/轮询脚本。后续 flash/reboot 返回后立即交还观察，不能
把用户手动进入 fastboot 记录为自动回退或复位。

最后实际写入 `build/firstboot-usbctrl-mininit-01/boot_b.img`，SHA256
`be0c75d7890f68aad8805978f6397a54b2de7dfa5370e118259b21cf22144215`。
它沿用 USB fixedrail DTB、改回 tiny native-init kernel。用户两次报告
“出现充电图标、拔线后黑屏”。这与启动至 init 的关机路径相符，支持继续
USB 枚举方向；没有读取到 mainline uname/日志，不宣称 shell/用户态已验证。
USB-debug-init 版停在第一屏不能等同于 kernel hang：它本来就保持 PID1。
PHY-only 注册节点的试验也不证明实际 PHY init/USB 数据传输成功。

## 源码核对后确认的软件依赖缺口

既有 fixedrail DTB 把以下已被 USB 引用的供应者关闭：

- `/reserved-memory/memory@80860000`：Command DB。`rpmh_rsc_probe()` 在
  `drivers/soc/qcom/rpmh-rsc.c:1044` 先检查 `cmd_db_ready()`；数据库不可用
  时不继续 probe。`clk-rpmh.c` 也需要其中的实际资源地址，不能由 enabled
  status 推断旧 RPMh/稳压器 driver 已运行，更不能直接断言稳压器电压错误。
- `/soc@0/interconnect@9100000`：parent 的 `apps-usb` 路径使用 gem-noc。
- `/soc@0/interrupt-controller@b220000`：parent 的 DP/DM/SS 唤醒中断使用 PDC。
- `/soc@0/iommu@15000000`：DWC3 child 的 `iommus` 仍引用它。禁用供应者
  不能当作已有 DMA 保护；新候选保留 stream IDs 并恢复实际驱动，不删引用。
- `/firmware/scm`：Qualcomm SMMU implementation 需要 `qcom_scm_is_available()`。
  SCM 的既有 `qcom,dload-mode` 又引用 `/soc@0/syscon@1fc0000`。

Qualcomm legacy wrapper 并非缺少配置：`CONFIG_USB_DWC3_QCOM=y` 同时链接
`dwc3-qcom.o` 和 `dwc3-qcom-legacy.o`；本树的 generic `qcom,dwc3` 由 legacy
driver 匹配。新 Image 也核对了其 built-in initcall，不增加不存在的配置项。
仅 USB2 PHY 时，legacy wrapper 文档要求的
`qcom,select-utmi-as-pipe-clk` 也一并加入。

## 一个旧打包错误：保留反例，不能再使用

`build/firstboot-usb-narrow-01/` 曾硬填内核运行大小 41222144，但其 Image
实际需要 41877504；DTB 在 `0x2950000`，内核运行末尾为 `0x29f0000`，
整棵 70987 字节 DTB 落在内核 BSS/运行范围内。该版观察不能用于可靠地
归因 USB/power driver。旧文件不删除、不重跑。
后来的 fixedrail 与最后 min-init 对照布局均无此重叠。
新候选按实际 Image header 计算；审计在新目录
`prior-image-placement-audit.json`，不是新的手机操作。

## 新候选：USB 依赖修复 + ACM 日志 init

目录 `build/firstboot-usb-deps-01/`，源码
`dts/sm8350-meizu-m2181-usb-deps-01.dts` 和 `initramfs/init-usb-log`。
仅恢复上述六个节点 status、添加 documented USB2 clock property；原有
根身份、RAM、reserved-memory、供电数值与 stream IDs 逐语义比较不变。
继承的 fixed-regulator 是先前实验占位，不是物理上游电源/保留电压的证明；
本轮未再添加/改动假电源，不宣称电气安全或生产可用。
GPU/display/DSP/UFS/SSPHY 等非必要设备仍关闭。

新 init 只建 ACM，VID:PID `1d6b:0104`、serial `m2181-mainline-debug`。
打印 init/UDC/bind 阶段标记，保存 `/run/dmesg.txt`、
`/run/devices-deferred.txt`、`/run/udc.txt`；失败时保持 PID1/RAM 日志，
不靠主动关机作为成功判据。不挂载/写入手机存储，不加载 vendor firmware。
电话内部等待真实 UDC 最多10秒；主机无睡眠/枚举轮询。

独立构建 `build/kernel-usb-deps-01/` 成功34.337秒，仅 INITRAMFS_SOURCE
配置改变，实际 Image 内的 config/cpio 与输入一致。runtime=41877504，
DTB offset=`0x29f0000`，恰在内核 runtime 之后，AOSP 解包一致。
待刷 `boot_b-usb-deps-01.img` SHA256：
`67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424`。
本文创建时尚未刷入。继续只写 boot_b，必要时按既有授权选择 b；不得
扩大到 vbmeta/DTBO/引导程序或用户数据，也不再尝试 A 槽恢复来代替本任务。

此前引导日志开关曾被设为 true，未获得 USB 导出的日志；该状态不是 Linux
枚举证明。Android 两槽无法正常启动的原因仍未确定，不采用 PMIC 损坏假说
作为确定结论，不再重复已失败的冷/热恢复测试。
