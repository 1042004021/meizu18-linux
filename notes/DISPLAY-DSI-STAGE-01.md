# DSI 控制器登记阶段：已创建设备，暂缓于 DPU supplier（2026-11-26）

## 当前停止点

上一 REFGEN 阶段后用户回复“在”，确认 logo 仍可见。本轮单次应用 DSI/panel
status overlay，overlay10/apply0，`ae94000.dsi` platform device 已创建。
**控制器没有绑定**：deferred 列表明确为
`ae94000.dsi  platform: supplier ae01000.display-controller not ready`。

DPU 此前因输出全部 disabled 正常返回 `-ENODEV`，目前仍无 driver；它不是已经
排入自动重试的 deferred probe。新增 DSI 设备依赖该 DPU supplier，因此不能把
本轮 overlay apply0 记成 DSI host 初始化成功。MIPI panel device 尚未创建，panel
模块与 driver 均未加载。**用户随后回复“在”，确认本阶段后 logo 仍可见。**
本阶段没有自动越界 reprobe DPU；下一步仍作为独立、单次操作审查。

证据目录：`build/display-dsi-stage-01/`。不要重复加载永久 overlay helper；下一
硬件步骤须明确、单次地审查 DPU reprobe，不重跑 setup、不盲重试 DSI。

## 两个 status 修改的理由与边界

唯一 DT 变化：

1. `/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0/status`：disabled → okay；
2. `/soc@0/display-subsystem@ae00000/dsi@ae94000/status`：disabled → okay。

MIPI host 注册只枚举当时 available 且有 reg 的子节点。提前开放 panel **描述
节点**，是为了 host 成功后可以登记一个未绑定的 MIPI device，避免日后重绑
控制器或新增手工 MIPI 注册 helper。它不是加载/运行 panel driver。本阶段包
没有 panel ko，内核 config 确认该 driver 为 module 而非 built-in；实机 MIPI
driver 列表空、`/lib/modules` 不存在、CONFIG_UEVENT_HELPER 关闭。

正常的控制器 probe 路径会配置 TE82 默认 pinctrl、assigned-clock parent、PM
domain/父设备和 iface clock，读取 DSI 版本，并获取供电、时钟、OPP、IRQ 与
workqueue；IRQ 以 `IRQF_NO_AUTOEN` 注册。不能笼统称为零硬件副作用。本次依赖
检查已提前暂缓，不能声称这些控制器内部步骤都执行了。实际新日志只观察到
MDSS parent runtime resume/disable，没有 DSI host/PHY enable 或 panel 命令记录。

## 主机验证与 RAM 部署

- 复用 SHA256 `97bc0ff3caabeacae9ee2140e8c1ee7fc87e161f8597963dfd3e6d15ab9a6ee7`
  的原通用 activation C 源码；只生成两个目标的 header 和新 `m2181_step_dsi`。
- 整棵合并 FDT 的精确 allowlist、reservation map 不变、ARM64/vermagic/符号导出
  闭包检查通过，未定义符号集合与已验证 PHY helper 一致。
- 十二项显示 Python 测试通过；五项本阶段负对照均拒绝：额外属性、额外 target、
  retarget、缺少 fragment overlay 与错误 status。
- Image/config/Module.symvers 哈希前后未变，未修改或重载运行中的 MSM。
- `dsi-status.ko` SHA256：
  `f2f8c556cb9f355bd49e1d408f38aaacb1819f5bf193098753c6d56a2602ae20`。
- 首包仅因 shell 的 hotplug 检查与当前 CONFIG_UEVENT_HELPER=n 接口不符而在主机
  修正；模块字节未变。首包保留且未发送，实际发送的是 `dsi-stage-ram-v2.tar`。
- 实际包30720字节，SHA256：
  `b7354c5c9d8c9be421fc6da8a014f70bdd437618cf0610bacde67d5d1ac757b4`。
  报告为 `host-report-v2.json`，手机端归档和全部成员 SHA256 通过。
- 只传入 `/run/client/dsi-stage-01/`，脚本有 boot-ID、二十一个模块、taint、PHY/
  REFGEN 已绑定、DSI/面板不存在、panel driver 缺席和一次性 attempt 文件门控。

## 实机证据

- uptime2244.933425秒开始；2244.940065秒 overlay10 返回，apply0。
- boot ID 仍 `241319c7-3158-48bb-b291-d742c1ab7d9c`，二十二个模块，taint4096。
- 完整前后 dmesg 连续：29789 → 31418字节，无新增 Oops/NULL dereference/panic/BUG。
- 两个 DT status 都为 okay，但 DSI/DPU 均无 driver，MIPI device 列表空；DRM 仅
  version。实际 sysfs supplier link 包含 DSI → `ae01000.display-controller`。
- PHY/MDSS auto/suspended，DISPCC auto/active；DSI auto/unsupported（未绑定）。
- 未 reprobe DPU/PHY，未加载 panel、发送 DCS、connector probe/KMS；未重启、
  刷写、切槽或操作手机数据文件系统，挂载仍仅 RAM/虚拟文件系统。

## 下一步仅主机审查结论，尚未实机执行

`msm_drv_probe()` 的 `add_mdp_components()` 现在应能看到 available 的 DSI，获得
非空 match；原 guard 不再需要走无输出的 `-ENODEV` 分支。component 框架在 match
有效但组件尚未注册时保留 aggregate 并返回0，不会立即调用 master bind。
DSI component_add 则由 panel driver 的 mipi_dsi_attach 触发；panel driver 继续
缺席时，预期可先注册 DPU master 以解除 DSI 的 supplier 阻塞，而不完成 DRM/KMS。

这是源码推导，不是实机结果。下一步如继续，应先确认本轮 logo 和健康状态，
准备仅对 `ae01000.display-controller` 写一次 `drivers_probe` 的 boot-ID/模块数/
一次性门控，观察 deferred DSI 是否随后自行绑定及未绑定 MIPI panel 是否登记。
不能循环重试，不能用驱动 symlink 或 aggregate 注册代替完整 DRM/可见输出证据。
