# 单次 DPU reprobe：DSI 已绑定，面板仍未绑定（2026-11-26）

## 当前结果与停止点

用户确认前一 DSI status-overlay 阶段后 logo“在”。本轮只向
`/sys/bus/platform/drivers_probe` 写一次 `ae01000.display-controller`：

- DPU 已绑定 `msm_dpu`，其非空 DSI match/aggregate 已登记；
- deferred DSI 随后自动重试并绑定 `msm_dsi`，deferred 列表已空；
- MIPI panel device `ae94000.dsi.0` 已登记，of_node 正确指向 panel@0，但无 driver；
- panel 模块与 MIPI driver 列表仍为空；component debugfs 显示 aggregate **not
  bound**，匹配项为 `(unknown) not registered`；DRM 仍仅 version，没有 card。

这区分了 platform driver 绑定、MIPI 设备登记和完整 DRM aggregate 绑定；不能把
前两者记成 KMS 初始化或可见输出成功。**用户随后回复“在”，确认本次操作后
logo 仍可见。** 下一步 panel/aggregate 绑定继续独立审查，不直接跑 connector/
用户态 KMS；首次黑屏即保留现场。

证据目录：`build/display-dpu-reprobe-stage-01/`。

## 操作前审查与防重试

此前 DPU 是空 match 正常 `-ENODEV`，不是 deferred probe，故未自动重新绑定。
DSI status 已为 okay 后，`add_mdp_components()` 可以生成非空 match；component
框架在缺少已注册组件时保存 aggregate 并正常返回0，而不调用 master bind。
DSI 的 component_add 要等 panel driver 的 `mipi_dsi_attach()`；保持 panel driver
缺席可以先解除 supplier 阻塞，停在完整 DRM/KMS 初始化之前。

- 再次运行当前实际 `msm_drv_probe()` 的十五项 ASan/UBSan 测试，以及实际自动
  客户端 gate 的四项测试，全部通过。mock 测试不代替本节实机结果。
- 核对当前 DPU supplier links 不依赖 DSI，DSI deferred 原因为 DPU 未绑定；
  boot ID、二十二模块、taint4096、auto_client=N、skip_gpu=Y、fbdev=N 均符合。
- 新包只有 `reprobe.sh` 与 SHA256SUMS，不包含任何模块或 DT overlay。Image/
  config/Module.symvers 仍与冻结基线一致，没有重建或重载 MSM。
- 脚本检查既有 overlay10/apply0、DSI/panel status=okay、DPU/DSI 均未绑定、
  PHY/REFGEN 已绑定、panel 模块/driver 缺席、deferred 原因和无内核错误。
- boot-ID、模块数与一次性 `reprobe.attempted` 门控之后，仅对准确 DPU 名称写
  一次 drivers_probe。没有显式 DSI/PHY probe，不重跑 setup，也不循环重试。

脚本 SHA256：`9bdeeb0aacd4005a785124a48edd3da68ac75fed5aa95cd5bd990f71f8284133`。
RAM 包10240字节，SHA256：
`b5f63adc56b7158cb5fbbcb7681b3b69a7daf95591ea77f565bc660fde7f6483`。
仅传入 `/run/client/dpu-reprobe-stage-01/`，手机端归档与成员哈希通过。

## 实机时间与健康状态

- 串口记录2558.07秒开始，单次 sysfs 写返回；异步 probe 后续日志在
  2558.086416秒开始，2558.090914秒出现 DPU resource map，2558.100653秒父设备
  disable 完成。写入返回不是异步绑定成功证据，随后独立读取 driver/component。
- boot ID 仍 `241319c7-3158-48bb-b291-d742c1ab7d9c`，模块仍22，taint4096。
- 完整前后 dmesg 连续：31418 → 32508字节，无新 Oops/NULL dereference/panic/BUG。
- DSI/PHY/MDSS auto/suspended，DISPCC auto/active；DPU auto/unsupported，是尚未
  进入 aggregate KMS 初始化阶段的实读状态，不误写为 DPU suspended。
- 命令没有加载模块、改变 DT、启用 panel、发送 DCS、connector probe/KMS、
  重启、刷写、切槽或操作手机数据文件系统；挂载仍只有 RAM/虚拟文件系统。

本阶段允许原 DPU probe 资源获取和父 PM，以及解阻后的 DSI pinctrl/assigned
clock parents/PM/版本读取等既有操作；不是零硬件副作用，也未测量物理供电。

## 下一阶段边界

确认本次 logo 后，下一步可审查原冻结 panel driver 的 `allow_power=0` 登记。
它不仅登记 panel：其 mipi_dsi_attach 会注册 DSI component，继而触发已经等待的
DPU aggregate bind 和 DRM/KMS 对象初始化。因此必须将下一阶段明确称为
**panel 登记 + DRM aggregate 绑定**，不能承诺 DPU/KMS 初始化仍未执行。

继续保持自动客户端关闭和 panel 供电门控关闭，不执行 connector probe 或用户态
SETCRTC，阶段后再问画面。本轮没有传入或加载 panel driver，不预记下一阶段结果。
