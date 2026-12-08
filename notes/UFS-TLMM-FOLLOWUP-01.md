# UFS 后续与新 TLMM 证据（2026-11-24，主机审核）

## 已知事实

旧 `dts/sm8350-meizu-m2181-ufs-probe-01.dts` 在启用 UFS host/PHY 时，同时
无保留范围地启用了 TLMM。此前 UFS 和 held-host-probe 都在很早期失去 USB，
但没有进入可定位的 UFS 日志，不能仅凭那次现象判定 UFS 硬件或 LDO 故障。

新显示诊断已实机确认：无 GPIO consumer 也会在 GPIO controller 注册阶段
逐个读取 direction，日志停在 GPIO8 读之前，随后复位。显示专用实验用标准
`gpio-reserved-ranges` 只保留 GPIO24–27 和 GPIO82 后，TLMM 注册成功。
这些证据保存于 `build/tlmm-diagnostic-boot-01/` 和
`build/tlmm-display-only-01/`，不代表已识别所有受限引脚。

UFS 的 stock-backed reset GPIO 为203，当前显示专用 mask 不包含它。
新证据说明旧 UFS 测试仍有 **TLMM 全引脚探测这个前置混杂因素**，需要在
下一次实验前拆开验证，不能简单把过去重启归因到 UFS probe 或供电。

## 后续计划（尚未执行）

1. 保持工作 Linux USB 基线及 display 路径状态，先在惰性 DT / 显式运行时
   activation 中描述独立 UFS 供应者，不能开机自动 probe。
2. 使用有界 GPIO 可用范围仅包含 UFS 所需203（与显示组合时保留显示五脚），
   先确认 TLMM 对该 pin 的 access；不扫描未知 GPIO8 或复制其他机型 reserved 列表。
3. RPMh L5/L6 可能与显示共享资源，不能创建第二个同名 active vote provider。
   电气 parent wiring 仍须核对，不能把 fixed USB rail placeholder 当实证。
4. 单独对 UFS 供应者/domain/PHY probe 加阶段日志，再使 host 初始化。
5. 保持只读 block policy，不挂载、格式化或写 userdata。仍须说明标准 UFS
   管理/初始化命令不是 wire-level 只读，`sd_mod.force_ro=1` 不限制任意 passthrough。
6. 先解决显示当前模式设置路径，不混在同一个未经证实的硬件实验中。

本说明仅基于本地 DTS 和已保存证据，未进行新 UFS 操作或修改其驱动。
