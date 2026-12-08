# 面板登记 + DRM aggregate 绑定（2026-11-26）

## 当前结果与停止点

用户确认前一 DPU reprobe/DSI 绑定阶段后 logo“在”。本轮只加载一次原冻结面板
驱动，显式 `allow_power=0 init_brightness_test=1 dcs_power_mode_test=0`：

- `ae94000.dsi.0` 已绑定 `panel-meizu-m2181`；
- component debugfs 中 DPU aggregate 和 `ae94000.dsi` component 均为 bound；
- DRM 已注册，存在 card0、DSI-1、Writeback-1 和 renderD128；
- 两个 CRTC（89/90）均 enable0/active0，八个 plane 的 fb 都为0；
- panel allow_power=N、auto_client=N，旧面板不存在 post_on_pps_test 参数；
- deferred 空，完整新日志没有 panel prepare/复位/命令执行标记，也没有新 Oops。

**用户随后回复“在”，确认本次绑定后的 logo 仍可见。** DRM 注册和关闭的 CRTC
仍不证明主线自绘。下一步 connector/mode 查询独立进行，继续不开放供电、不提交
用户态 modeset，不重复加载或卸载模块。

证据目录：`build/display-panel-bind-stage-01/`。

## 不能把本阶段称为纯面板登记

原 `meizu_probe()` 获取三路 supplies、以 GPIOD_ASIS 获取 active-low GPIO24 reset、
登记 backlight/panel，并调用 mipi_dsi_attach。DSI attach 会 component_add，触发
已经等待的 DPU aggregate bind，随后完成 DRM/KMS 对象和硬件初始化。

因此本阶段确实会执行既有 DPU OPP/PM/clock、硬件版本读取、VBIF/IRQ 等初始化，
不是“没有 KMS 初始化”，也不是零硬件副作用。仅没有用户态 SETCRTC/atomic
framebuffer 提交、面板 prepare 或 DCS 初始化。GPIO 请求可涉及既有 pinctrl/
方向读取；GPIOD_ASIS 不等于实测电平不变或物理供电已验证。

## 使用的是原冻结面板，不是当前源码中的新 PPS 版

- 原 stock-link bundle SHA256：
  `976223527e299c339c88c5c64045e6ab4014c0c91d916d5b651a994aac788df9`。
- 只从原 modules.tar.gz 读取 panel ko，未重建/strip；SHA256：
  `8f9d9889bdce914ade5b71edec6e461866ff97bb0b0c5c66482ca17472ae41f5`。
- 与先前保存的 panel-baseline.ko 逐字节相同，没有加载新 post-on PPS 模块或
  启用 GET_POWER_MODE 回读。本轮也没有实际发送初始化亮度命令。
- 对照审查的 pre-PPS 源码为
  `build/m2181-post-on-pps-source-review-01/panel-before.c`，SHA256
  `692d7af22a8fa75901bd2c7e6c20ad60dc7feee8ec0a1b5a0c1e054a579c7906`。
- 复用原 host harness，先核实嵌入的 power/prepare 函数与冻结源码完全相同，
  再重新编译并运行 ASan/UBSan 回归，供电 gate/失败清理/默认关闭回读均通过。
  实际自动客户端 gate 的四项 ASan/UBSan 回归也通过。
- ARM64/vermagic、导出闭包检查通过；所有 undefined symbol provider 仅为
  vmlinux 与已加载的 drm_kms_helper/drm_display_helper，没有缺少的依赖。
- Image/config/Module.symvers 哈希不变，未修改或重载运行中的 guarded MSM。

## RAM 部署与防重复

`panel-bind-stage-ram.tar`：399360字节，SHA256
`7656daf7a4e39ee639e7bbb696cbd409e7f3ff1730605758d207897415eb8a5d`。
包只有原面板 ko、activate.sh 和 SHA256SUMS，没有 KMS 工具、PPS 模块或 DT overlay。
仅传入 `/run/client/panel-bind-stage-01/`，手机端归档和全部成员 SHA256 通过。

脚本检查 boot ID、22模块、taint4096、auto_client=N、skip_gpu=Y、fbdev=N、
resume-init-OPP=Y、high/skip 参数全N、DPU/DSI/PHY/REFGEN 已绑定、MIPI panel 未
绑定、aggregate 等待、deferred 空及三路 regulator-boot-on 仍在；一次性 attempt
文件之后只执行一次 insmod。没有重跑 setup，没有新增 DT 变化或 reprobe。

## 实机时间与健康状态

- 串口记录2965.84秒开始；2965.859516秒记录 GPIO24 direction read（不是 reset
  pulse），2965.859867秒 DSI component bound。
- 2965.860344秒 init OPP460MHz ret0，随后 runtime resume/clock enable 成功；
  硬件版本0x70000000。
- 2965.863187秒 DRM minor0注册，2965.863219秒明确 automatic client setup gated。
- boot ID 仍 `241319c7-3158-48bb-b291-d742c1ab7d9c`，模块23，taint4096。
- 完整前后 dmesg 连续：32508 → 34977字节，无新 Oops/NULL dereference/panic/BUG。
- DPU/DSI/PHY/MDSS 均 auto/suspended，DISPCC auto/active。
- `drm-state-01.txt` 为软件 atomic state 的只读快照，不是 connector probe 或
  新增寄存器读取；八个 fb=0、两个 CRTC 关闭。

未重启、刷写、切槽、操作手机数据文件系统或运行用户态 modeset。后续先取得
本阶段画面反馈，再独立审查 connector/mode 查询；继续保持 panel power gate=N。
