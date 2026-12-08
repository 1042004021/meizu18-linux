# 点屏持久诊断版（2026-11-23）

## 已完成：更可定位的诊断，不是已证实的故障修复

首次手动 KMS 测试中，用户看到一次闪屏，随后 USB 消失；用户手动回到
fastboot，重启现有 A 槽诊断镜像后已取回 29349 字节 console-ramoops。
日志没有 panic，也没有用户态 KMS 阶段记录，不能认定测试图显示成功，
或认定故障发生在某一路电源、DSI 命令或 CRTC 关闭。原 stdout 位于 RAM，
重启后已丢失。证据：`build/kms-test-cross-01/post-test-ramoops.txt`。

按照用户指定分工，WorkBuddy DeepSeek-V4.1-Flash 编码，主智能体审查、
独立测试和构建。代理未访问手机、网络到手机或 sudo。

## 代码及审核边界

- `tools/m2181_kms_test.c` 增加显式 `--kmsg`。未授权时不打开设备；只有
  `--allow-modeset --kmsg` 才只读检查 `/proc/sys/kernel/printk_devkmsg`，严格
  接受 `on`/`on\n`。程序不自行更改日志策略。
- 默认 `ratelimit` 或 `off` 会让内核丢弃记录却仍返回成功长度，不能仅靠
  `write()` 返回值判断是否实际入日志；主机测试新增对应拒绝路径。
- 写入格式 `<6>M2181_KMS [stage] ...`，单条小于 512 字节，有限 EINTR 重试，
  短写和错误拒绝后续测试操作。成功/失败及 SETCRTC 前后均有标记。
- 不新增 modeset 重试。清理已知自身 CRTC 仍会执行；对不确定状态不额外
  发送 RMFB/DESTROY，但 `close()` 本身会触发 DRM framebuffer teardown，
  不能宣称关闭文件后 framebuffer 一定保留或原厂显示状态一定恢复。
- DSI host reset/power-on、PHY enable、Meizu panel prepare/commands/power-off
  仅增加阶段日志，未更改供电参数、包内容、GPIO 电平或延时。
- 低有效复位明确记录逻辑与物理值：逻辑1=物理0=assert，逻辑0=物理1=deassert。
  不再将逻辑高低误称为物理电平高低。

## 验证及产物

- 主智能体独立 32 个 KMS mock 场景 ASan/UBSan 通过：
  `build/kms-test-kmsg-policy-review-01/report.json`。
- 实际 C panel power、transport、PHY helper 回归通过：
  `build/display-light-panel-power-review-02/`、
  `build/display-light-panel-transport-review-02/`、
  `build/display-light-phy-guard-review-01/`。Panel checkpatch 0 errors/0 warnings。
- 内核分段日志初次构建成功 15.344s；复位日志措辞更新后增量构建成功 10.035s。
  当前有效缓存是 `build/kernel-display-light-diagnostic-01/`。
- 新缓存 `build/kernel-display-light-diagnostic-02/` 的复制在进入 make 前超时，
  部分产物保留但**不是已验证构建**。未删除旧失败记录或旧模块归档。
- 配套 Image 与已实机启动的诊断版字节相同：
  `f6615f48be3cb645ffc4a9d89e40b34f333df82efc45d87c878f7bc42873e4e2`。
- 最终模块包：`build/display-light-diagnostic-modules-02/`，13 模块、1302 个
  required export references，归档提取哈希校验通过。Archive SHA256：
  `001dcf4d6de78104b995d6ab4144e602bbecd0424f7a61a3411a5eaad1c108d0`。
- 新 KMS 工具：`build/kms-test-kmsg-cross-01/kms-test-kmsg`，AArch64 动态 musl，
  需要 RAM 中 `/run/client/libc.musl-aarch64.so.1`，**不是静态二进制**。
  Binary SHA256：
  `e0daa423fb01f41ffbe686381d21e88f7fe887326ddc26b8ad584f9117405cbb`。

## 尚未进行的工作

这一轮仅主机诊断代码、审核和构建，未部署新模块，未执行第二次点屏，未
刷写或重启。下一次实机必须重新确认 USB/内核状态，在 RAM 加载配套模块，
明确设置并检查日志策略后才授权一次 KMS 测试；不能自动复用旧测试脚本。
模式依然限定 1080x2400@60，不能由本说明推导出 120Hz/1440 模式授权。

启动时日志策略检查是快照；后续策略可能变化，pstore 最终留存也依赖重启
路径和内核状态。诊断标记增加取证机会，不是最终持久化保证或根因结论。
