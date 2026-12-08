# VCI startup-state 分阶段验证（2026-11-26）

## 续接基线

- 承接 `notes/DISPLAY-VDDR-PRESERVE-01.md`。同一启动 ID
  `a251a469-5f52-48bd-a94f-6ab1e0d117f6` 中，用户此前逐阶段确认 TLMM、
  MMSS/NoC、RPMh、VDDIO-preserve 和 VDDR-preserve 后 logo 仍可见。
- 本轮只读复查 `build/display-vci-preserve-01/live/preflight-continue-01.txt`
  确认仍是该启动，只有上述五个 helper，VCI platform device 不存在，VCI DT
  status 为 disabled，DRM 仅 version，挂载均为 RAM/虚拟文件系统。

## 主机和 RAM 包校验

- 包：`build/display-vci-preserve-01/vci-preserve-ram.tar`，SHA256
  `f4535a43679060586e4f9c6e45ba2269f26ac8a45900cd3c9b32a39756a4d724`。
- VCI 模块 SHA256：
  `b6b60717adec8b211e924a3fd2befe90e9561e20fe930c38eaf9fc16ab5bea84`。
- 独立复核包内成员及所有哈希；完整合并 FDT 只改变
  `/regulator-panel-vci` 的 status 和空布尔 `regulator-boot-on`，reservation map
  未变，Image/config/Module.symvers 哈希未变；display activation 六项测试通过。
- 包只传入 `/run/client/vci-preserve-01/`，手机端归档及全部模块 SHA256 校验
  通过。新目录内没有旧 status-only `vci.ko`，未覆盖此前的 RAM 文件。

## 单次激活与串口记录

首次长串口命令被截断，`live/vci-preserve-load-01.txt.raw` 只显示 base64 文本
被 echo，没有解码执行结果。未盲目重发 insmod。随后单独只读查询取得完整唯一
标记响应，但开始标记紧随 shell prompt，旧 capture 正则未接受；原始数据保留在
`live/after-incomplete-command-readonly-01.txt.raw`，离线严格 base64 解码结果另存为
`live/after-incomplete-command-readonly-01.recovered.txt`。该查询明确确认 boot ID
未变、VCI 模块和 platform device 均不存在，内核日志仍止于 VDDR 阶段。

确认未激活后，以短命令执行一次 VCI insmod，证据为
`live/vci-preserve-load-02.txt`：BEGIN 和 RETURNED 均已取得。
`live/post-vci-state-01.txt` 实读：

- uptime 1186.915256–1186.919869 秒为本次 VCI overlay/绑定日志；
- `overlay_id=6`、`apply_result=0`；
- VCI `regulator-boot-on` 属性存在，`reg-fixed-voltage` 已绑定；
- TLMM 日志记录 GPIO26 direction read；实际 GPIO 电压未测量；
- boot ID 未变，模块共六个 helper，DRM 仅 version，deferred 列表为空。

## 当前停止点

**用户已确认 VCI 激活后 logo 仍可见。** 三路 fixed regulator 均使用 boot-on，
在同一启动中逐阶段保留了启动画面；这不证明主线自绘成功或实际 GPIO 电压。
未运行 DISPCC/MSM/DSI/panel、connector probe 或 KMS。没有重启、刷写、切槽或
手机数据文件系统操作。不要再次加载 VCI 或卸载这些永久 helper。

下一步仅审查并独立启用 DISPCC，继续沿用冻结旧包中的原字节模块，不重跑整套
setup、不重复 TLMM/suppliers 或三路 regulator。每个硬件阶段仍独立目视确认，
首次黑屏立即停止。后续阶段证据单独保存在 `build/display-dispcc-stage-01/`。
