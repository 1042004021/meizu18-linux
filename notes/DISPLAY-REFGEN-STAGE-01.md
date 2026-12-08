# REFGEN 供应者独立绑定（2026-11-26）

## 当前结果

用户确认上一 PHY 阶段后 logo“还在”。本轮只加载原冻结包里的 REFGEN 模块，
`88e7000.regulator` 已绑定 `qcom-refgen-regulator`，新增 `regulator.9/name=refgen`。
启动 ID 未变、共二十一个模块、taint4096、deferred 空，完整前后 dmesg 均为29789
字节且逐字节相同，无新增 Oops/panic。

**用户随后回复“在”，确认 REFGEN 阶段后 logo 仍可见。** 这只是启动画面保留，
不是主线自绘成功。后续 DSI/panel、DPU reprobe 和 KMS 继续分阶段审查；首次黑屏
即保留现场。证据目录：`build/display-refgen-stage-01/`。

## 为什么把 REFGEN 单列

PHY 仅引用现有 PM8350 L5，因此上一阶段不需要 REFGEN；DSI 控制器则有独立的
`refgen-supply`，指向 `/soc@0/regulator@88e7000`。该节点在冻结 base FDT 中已是
okay，但此前未加载 driver，platform device 实读无 driver symlink。

原完整 setup 在 suppliers 后、DISPCC/MSM 前加载 REFGEN。本轮继续拆分既有流程，
不把缺失供应者注册与控制器 probe 合并成一个可能打断画面的阶段。

## 主机包与边界

- 仅从冻结 stock-link bundle（SHA256
  `976223527e299c339c88c5c64045e6ab4014c0c91d916d5b651a994aac788df9`）中的原
  `modules.tar.gz` 读取 REFGEN ko；没有重建、strip 或修改其字节。
- `refgen.ko` SHA256：
  `36ce93d178676fec2ef21cea4a4936fbf7423d6f9208ab59f3c09e93f2b437ee`。
- ARM64、vermagic、无外部模块依赖及内核导出闭包检查通过。完整 base FDT 中只
  有目标节点可匹配该 driver；节点全部属性与冻结值核对，无 DT 修改。
- Image/config/Module.symvers 前后哈希不变。
- `refgen-stage-ram.tar` 327680 字节，SHA256：
  `72708fed348cf4f91bea2415278cb9461b0be402962a7bb28f561ecf5f761f2a`。
- 仅传入 `/run/client/refgen-stage-01/`，手机端归档与全部成员 SHA256 通过。
- 激活脚本有 boot-ID、二十模块、taint4096、既有 PHY overlay9/apply0、供应者未
  绑定、DSI/panel disabled、DPU 未绑定及一次性 attempt 门控；只执行一次 insmod。

源码 `drivers/regulator/qcom-refgen-regulator.c` 的 SM8350 节点使用 SM8250 fallback
descriptor，probe 建立 MMIO regmap 并注册 regulator。目标节点没有 boot-on/
always-on、GPIO 或电压约束；没有主动调用 regulator enable/disable，也没有添加
保留供电或修改电压的 DT 属性。regulator core 注册可能检查硬件状态，因此不将此
描述为绝无硬件副作用。实机 cmdline 保留 `regulator_ignore_unused`。

## 事后边界

- 同一 boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`；其他二十个模块未重载。
- PHY 和 MDSS auto/suspended，DISPCC 仍 auto/active，未强制改变 PM。
- DSI platform device 不存在，DPU 仍无 driver，panel 模块不存在；DRM 仅 version。
- 不读取 regulator `state` 或 `clk_summary` 增加 MMIO 观察，也不因供应者已注册
  推断物理供电、电压或主线显示已成功。
- 未重启、刷写、切槽、加载面板、connector probe/KMS 或操作手机数据文件系统。

## 后续 DSI 阶段的主机审查线索（尚未执行）

控制器设备绑定路径包括默认 pinctrl/assigned-clock 配置；`msm_dsi_host_init()`
会使用 runtime PM/iface clock 读取控制器版本、获取供电和时钟、注册 OPP/IRQ/
workqueue；不能把
控制器绑定称为零硬件操作。IRQ 通过 `IRQF_NO_AUTOEN` 注册，正常绑定不等于
已经 high-speed enable、发送 DCS 或提交 framebuffer。

MIPI host 注册只枚举当时 available 且有 reg 的子节点；单独稍后把 panel status
改为 okay，不能未经核实就认为它会自动补建 MIPI device。下一阶段需要在保持
panel driver 未加载、自动客户端关闭和 DPU 不重试的条件下审查设备枚举顺序，
再决定控制器/面板登记的独立边界。本轮未创建或加载 DSI 激活 helper。
