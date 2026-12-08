# MSM 空组件列表保护（2026-11-26）

## 实机触发条件

`notes/DISPLAY-PIPELINE-STAGES-01.md` 的 MDSS/DPU 分阶段试验中，DSI/PHY/panel
保持 disabled，GPU 被 skip，故 `msm_drv_probe()` 的组件 match 列表为 NULL。
旧代码无条件调用 `component_master_add_with_match()`，后者直接读取 match->num，
触发明确 NULL dereference Oops。完整现场已保存；用户随后确认 logo 仍可见。

这说明本次原 core reset 没有让保留画面消失，但不能证明完整主线显示/KMS 成功。
该软件错误由本轮独立禁用所有输出的测试边界暴露，不等于先前完整显示链路
黑屏的根因。发生 Oops 的启动不再用于后续 probe/重载/KMS。

## 最小代码修改

文件：`sources/linux-6.18/drivers/gpu/drm/msm/msm_drv.c`，仅在组件发现后、DMA
设置和 aggregate 注册前增加：

- ERR_PTR match 原样返回错误，保留分配失败语义；
- NULL match 通过 dev_err_probe 返回 `-ENODEV`，不进入组件框架；
- 有效 match 的正常路径不变，不修改 GPIO、电压、时钟、reset、UBWC、OPP 或 DSI。

失败 probe 的 private/match 资源继续由原 devm 生命周期管理，不添加手工释放，
避免重复释放。`-ENODEV` 是有意拒绝没有组件的设备，不是 deferred-probe；日后
启用 DSI 后若需再次绑定，必须明确审查并单次 reprobe，不期待空列表自动重试。

修改前完整源码快照与精确 diff 保存在 `build/msm-component-match-guard-01/`。

## 主机验证

- 新工具 `tools/check_msm_component_match.py` 抽取实际 `msm_drv_probe()`，用
  最小发现/分配/DMA/组件框架 mock 执行十五项 ASan/UBSan 场景：空输出、无 GPU、
  有效 display/GPU、两类 match 分配错误、发现错误、private 分配错误、DMA 错误
  和 aggregate 错误。十五项全部通过，空/错误 match 均不进入 DMA 或组件注册。
- 同一 harness 对修改前实际函数的负对照，按预期被组件框架的 non-NULL 断言
  拒绝；仅在主机子进程中运行并关闭 core dump，不是新的手机崩溃。
- 原自动客户端 gate 四项 ASan/UBSan 回归通过，显示 activation/dependency
  十二项 Python 测试通过。
- checkpatch 仅忽略没有正式提交说明/签名的元数据要求后，0 errors / 0 warnings。
  最初未正确忽略签名类型的检查日志保留，不据此修改或伪造签名。

## ARM64 构建和模块审计

在原 stock-link 的 `build/kernel-display-light-diagnostic-01/` 中增量构建。
最初单个 .ko 目标的 modpost 缺少其他模块的导出上下文而失败，没有忽略未定义
符号；改用正常 `make modules` 后退出 0，用时 14.66 秒。完整日志和两次报告均保留。

- 原 MSM SHA256：`269bcea1ddbbcb0f55b158294fc6c9cc3d5b6f812d8aef2e7051d3c448cd437c`。
- 新 MSM SHA256：`cd6a895b5cd3bac7ff637e807b9c1a23a6fab792f72f9550665b9ebe0215ff34`。
- 去 debug 的 RAM MSM SHA256：`4f228601e2ec0079a15ceda4e84e79143c30089e3b2966b7337c0a23be85192e`。
- 新旧 MSM 全局/未定义符号集合相同，AArch64、vermagic、完整导出闭包检查通过。
- 构建输出 Image/config/Module.symvers 的 SHA256 均未变化；运行手机的冻结
  Image/分区未操作。原 MSM 和原 msm_drv.o 已另存，不依赖覆盖后的构建目录恢复。

仅含新 MSM 与 SHA256SUMS 的 RAM 包：
`build/msm-component-match-guard-01/msm-match-guard-ram.tar.gz`，336779 字节，
SHA256 `92f27abeb8f871729e40223a2dca00fad70aca9b00f6a8bbed47b35f0208e8aa`。

## 当前设备边界

**修复尚未发送或加载手机。** 最后实查仍是 boot ID
`a251a469-5f52-48bd-a94f-6ab1e0d117f6` 的 Oops 启动，用户确认 logo 可见。
本修复阶段仅主机操作，没有新增手机命令、重启、刷写、切槽或数据文件系统操作。

下一步需一次干净重启，按原顺序恢复已验证的 boot-on suppliers 和 DISPCC 基线，
先确认 logo，再用新 MSM 重做同一个“输出全禁用”的 MDSS/DPU 阶段，预期明确
返回 -ENODEV 且无 Oops。该试验仍不加载 DSI/PHY/panel，不运行 connector/KMS。

## 续接：验证获授权，软件重启未确认完成

用户选择重启并验证。已准备含原基线模块及新 MSM 的分阶段比较包，路径
`build/msm-component-match-guard-live-01/guard-comparison-ram.tar.gz`，SHA256
`2e70edce2d6adfc03e3d65d8aa11a7f290bb84d47b44255139c65d31a1a6903f`，3972870 字节。
其余十八个模块均原字节复用，脚本不自动执行且要求明确 boot ID/预期模块数。

单次软件 reboot 发出后串口不再响应，USB 未重枚举，未取得新 boot ID。没有重复
reboot、未传包/加载新 MSM，也没有实机保护逻辑结果。已请求用户手动长按电源键
重启，恢复前保留阻塞状态。不能把这次通信/重启故障记作 guard 试验失败。

## 干净启动实机验证通过

用户手动重启后，新 boot ID 为 `241319c7-3158-48bb-b291-d742c1ab7d9c`，
初始 taint0、模块空、无 `/run/client`。只经主机认证窗口恢复当前 ACM ACL；没有
进入 fastboot、刷写或修改槽元数据。新比较包传入 RAM 后全部 SHA256 通过。

按原顺序恢复已验证的 suppliers/DISPCC 基线，用户再次确认 logo 仍可见。随后
新 MSM driver-only 脚本通过，MDSS/DPU 仍未创建；单次执行 MDSS stage：

- overlay8/apply0；
- core BCR reset before/after：uptime167.690840 / 167.711831；
- DPU 在 167.721196 秒报告 `-ENODEV: no available display or GPU components`；
- 无 DPU driver symlink，正常拒绝该无输出配置；
- 完整当前 dmesg 无 Oops/NULL dereference/panic，taint4096 仅 OOT；
- MDSS/DISPCC 均 auto/suspended，DRM 仅 version，DSI/PHY/panel 仍 disabled。

完整 29323 字节实机 capture 在
`build/msm-component-match-guard-live-01/complete-guard-state-01.txt`；新 MSM 与
原模块总共十九个仍在 RAM。**保护逻辑已实机通过，用户随后确认 logo 仍可见。**
这不是 KMS/可见主线输出测试，不继续启用 DSI/PHY/panel；后续接口启用与明确
单次 DPU reprobe 要单独审查。
