# VDDR startup-state 对照与分阶段显示验证

## 动机和对照设计

上一轮 `notes/DISPLAY-VDDIO-PRESERVE-01.md` 的新启动对照中，用户确认 logo 在 TLMM、MMSS/NoC、RPMh 和 VDDIO+`regulator-boot-on` 后仍可见；随后单独启用 VDDR（GPIO27）状态节点后用户报告黑屏。VDDR overlay5/apply0，`reg-fixed-voltage` 绑定，日志记录 direction read gpio27。实际 GPIO27 电压没有测量。

本轮唯一新增变量是在 VDDR 节点加空布尔 `regulator-boot-on`，保留 VDDIO 的既有 `regulator-boot-on`。不改 GPIO、rail 电压、其他供电、显示驱动或内核 Image。Linux 6.18 `drivers/regulator/fixed.c` 对 boot-on regulator 使用 `GPIOD_OUT_HIGH`，但其 GPIO 逻辑状态不替代物理电压测量。

## 主机侧产物

- 生成脚本：`build/display-vddr-preserve-01/prepare.py`
- 审计报告：`build/display-vddr-preserve-01/report.json`
- 新 RAM 包：`build/display-vddr-preserve-01/vddr-preserve-ram.tar`
- 包 SHA256：`08a40193442379cd31a3e09d16b8380d9bc8ac1395c0117ee5ca4913063fb57d`
- overlay 唯一目标 `/regulator-panel-vddr`；只包含 `status=okay` 与新增 `regulator-boot-on`。完整合并 FDT allowlist 与 reservation map 检查通过。
- VDDIO `vddio-preserve.ko` 与前轮包原字节相同；TLMM/MMSS/RPMh/VCI helper 也从前轮包原样复制；旧 status-only VDDR helper 排除，替换成 `vddr-preserve.ko`。内核 Image、`.config`、`Module.symvers` 哈希未变；新模块 AArch64/vermagic/export closure 检查通过。
- 宿主侧及包内 SHA256 检查全部通过；`tests/test_display_activation.py` 6 项通过。构建不访问手机。

## 执行阶段

本轮将从干净启动开始，每个阶段都需用户确认画面后才继续：logo baseline → TLMM → MMSS → RPMh → VDDIO preserve → VDDR preserve。若 VDDR 后仍亮，可再单独启用 VCI；任意首个黑屏立即停止，不运行 DISPCC/MSM/DSI/panel、connector probe 或 KMS。只传 RAM，不刷写、不切槽、不访问手机数据文件系统。

## 2026-11-26 实机结果

- 前轮 VDDR status-only 黑屏后的干净重启 ID：`a251a469-5f52-48bd-a94f-6ab1e0d117f6`；模块空、`/run/client` 不存在，用户确认 logo 可见。
- 对照包手机端 SHA 校验通过；TLMM、MMSS、RPMh、VDDIO-preserve 阶段均成功，用户逐阶段确认 logo 可见。
- VDDR-preserve overlay5/apply0，boot-on 属性存在且 `reg-fixed-voltage` 绑定；用户确认 logo 仍可见。与前轮 VDDR status-only 黑屏的对照支持“接管时保留 VDDR enable 启动状态”的假设；GPIO27 实际电压未测量。
- 因 VDDR 保持可见，继续验证 VCI。为避免同类 default-low takeover，采用只给 VCI 增加 `regulator-boot-on` 的独立 helper；保留已经通过的 VDDIO/VDDR-preserve helper，不加载旧 VCI status-only helper。后续结论以 VCI 实机阶段日志与用户目视反馈为准。
