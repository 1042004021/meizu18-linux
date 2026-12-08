# DSI PHY 独立绑定阶段（2026-11-26）

## 当前结果与停止点

**只启用 PHY 节点的实机操作已完成一次，驱动已绑定，无新增 Oops；用户随后回复
“还在”，确认 MEIZU logo 仍可见。** 本阶段的启动画面保留检查通过，但不等于主线
自绘成功。后续 DSI/panel、DPU reprobe 和 connector/KMS 仍需分阶段审查，不把
PHY 初始化通过当作整条显示链路成功。首次黑屏即保留现场，不进入下一硬件阶段。

证据目录：`build/display-phy-stage-01/`。

## 继承基线

- boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`，与此前 guarded MDSS/DPU
  阶段相同；用户此前确认 logo 仍可见。
- 激活前十九个模块、taint4096（仅 OOT），完整 dmesg 27894 字节，无
  Oops/NULL dereference/panic/BUG 等内核错误标记。
- MDSS 已绑定，DPU 因空组件列表正常返回 `-ENODEV` 且未绑定；不期待它自动重试。
- PHY、DSI、panel 的 DT status 原为 disabled；PHY/DSI platform device 不存在，
  panel 模块未加载；DRM 仅 `version`，deferred 列表空。
- 既有 PM8350 L5 (`pm8350_l5_display`) supplier 已就绪，本阶段不需要额外
  加载 REFGEN；`m2181_phy_probe_stage=2`、`m2181_auto_client=N`。

## 主机准备与审计

续接时目录只有 `prepare.py`、`activate.sh` 和 `plan.json`。本轮执行原准备脚本，
没有修改通用激活 C 源码或运行中的 MSM：

- 新 helper 名称 `m2181_step_phy`，唯一设备树修改为
  `/soc@0/display-subsystem@ae00000/phy@ae94400/status`：disabled → okay。
- 完整 FDT 属性树差异 allowlist 和 reservation map 不变检查通过。
- ARM64 构建、vermagic、导出符号闭包检查通过；未定义符号集合与已验证的 VCI
  helper 相同。Image/config/Module.symvers 哈希在构建前后均与冻结基线一致。
- 显示 activation/dependency 十二项 Python 测试通过；实际 PHY clock-registration
  helper 的十五项 ASan/UBSan 场景通过，包含 PM/iface 引用配平与失败路径。
- 去 debug 的 `phy-status.ko` SHA256：
  `fb82c19379ae21ec07ab7703e5a16599c19d7835d7a884b3613a1a76c8aa04bf`。
- `phy-stage-ram.tar`：20480 字节，SHA256：
  `fd5f5308940c709c07b9068450676609a5da61ce10d7e6e8e6c75a8e459c3aa3`。

这不是零副作用的“注册”：原 probe 会唤醒父设备、检查并开启 iface clock、
注册 PLL 时钟，执行已有 PLL bias 操作及保存/重算状态读取。本阶段没有调用
PHY high-speed enable 或设定新链路速率，没有新增 MMIO 诊断读取。

## 实机操作与观察

只将阶段包传入 `/run/client/phy-stage-01/`；手机端归档、脚本与模块 SHA256
全部通过。激活脚本有 boot-ID、十九模块、taint、参数、设备不存在条件和一次性
`activation.attempted` 门控。仅执行一次 `insmod phy-status.ko allow_hardware=1`。

- uptime1458.998653 秒开始；1459.003747 秒进入 PHY stage2 probe。
- 1459.005436 秒记录 `PLL initialized, publishing clocks`。
- 1459.005571 秒记录 `PLL init result 0, PM release 0`。
- overlay9/apply0；`ae94400.phy` driver symlink 指向 `msm_dsi_phy`。
- PHY 与 MDSS 均为 auto/suspended；DISPCC 在 PLL 时钟注册后实读为 auto/active，
  **不能沿用此前“全部 suspended”的描述**。未强制改变其电源管理状态，也未读取
  `clk_summary` 来增加时钟重算/MMIO 副作用。
- boot ID 未变，共二十个模块，taint 仍4096，deferred 空；DSI device 不存在，
  DPU 仍无 driver，panel 模块仍不存在，DRM 仅 `version`。
- PHY status=okay，DSI 与 panel status 仍 disabled；没有启用输出接口或 KMS。
- 完整事后 dmesg 29751 字节已回传，无新增 Oops/NULL dereference/panic/BUG 标记。
  正常保留的 OF overlay removal leak 提示不表示已尝试移除 overlay。
- `power/runtime_usage` 未由该内核暴露，可选只读查询返回 ENOENT；不据此推断引用
  数值，也不主动改变 PM 来“修复”此缺失接口。

未重启、刷写、切槽、卸载永久 helper 或操作手机数据文件系统；挂载仍仅 RAM/
虚拟文件系统。下次续接先读取本阶段 `status.json` 与当前 boot ID，不重复激活。
