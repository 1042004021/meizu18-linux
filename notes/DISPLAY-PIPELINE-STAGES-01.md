# 三路供电保留后的显示链路分阶段验证（2026-11-26）

## 基线与边界

boot ID `a251a469-5f52-48bd-a94f-6ab1e0d117f6`，用户已逐阶段确认 TLMM、
MMSS/NoC、RPMh、VDDIO/VDDR/VCI + regulator-boot-on 后 MEIZU logo 仍可见。
供电阶段详见 `notes/DISPLAY-VCI-PRESERVE-01.md`。这只是固件画面保留，不是
主线自绘输出；实际 GPIO/rail 电压未测量。

继续时不执行旧 setup.sh，不重复加载已完成的 helper，不卸载永久 overlay。
沿用原冻结模块字节和原默认 reset/UBWC/regbus 行为，每个硬件阶段后停下收取
目视反馈。首次黑屏即保留现场，不继续下一硬件阶段或 KMS。

## DISPCC 独立阶段

证据目录：`build/display-dispcc-stage-01/`。

- 从冻结 stock-link bundle（SHA256 `976223527e299c339c88c5c64045e6ab4014c0c91d916d5b651a994aac788df9`）
  仅复制原 `dispcc-sm8250.ko` 与 `dispcc_only.ko`，未重建或修改模块。
- 单节点 helper 只把 `/soc@0/clock-controller@af00000` 的 status 从 disabled
  改为 okay；完整合并 FDT、reservation map、AArch64/vermagic、导出符号闭包
  均重新核对，两个模块均无其他模块依赖。
- 阶段包 SHA256：`337caba101d3190db7abe47857eb15a65b012f0b343b8e12c968c1a0e3842c58`。
  仅传入 `/run/client/dispcc-stage-01/`，手机端归档/模块 SHA256 全部通过。
- 先注册 DISPCC driver，读回确认 platform device 仍不存在、没有 DISPCC probe
  日志；随后单次加载 `dispcc_only.ko allow_hardware=1`。
- uptime 1915.119275 秒开始 overlay，1915.123837 秒进入 DISPCC probe，
  1915.131436 秒 overlay 返回；overlay7/apply0，driver `disp_cc-sm8250` 已绑定，
  power 为 auto/suspended，deferred 列表空，不需要额外 drivers_probe。
- 源码 probe 会执行 runtime resume、PLL 配置、clock/gdsc/reset provider 注册
  及已有 clock-gating 写操作，因此不能描述成零硬件副作用。

**用户已确认 DISPCC 后 logo 仍可见。**
boot ID 未变，共八个模块（七个 helper + DISPCC driver），DRM 仅 version。
MSM、DSI/PHY、panel 尚未加载/激活，未 connector probe/KMS，未重启/刷写/切槽或
操作手机数据文件系统。

## 下一阶段边界修正：MDSS/DPU，不是纯 MDSS

主机及实机只读核对发现：DPU 节点
`/soc@0/display-subsystem@ae00000/display-controller@ae01000` 没有 status 属性，
即隐式可用；此前仅因 MDSS 父节点禁用而未创建。只启用 MDSS 父节点后，
`mdss_probe()` 会通过 of_platform_populate 连带创建 DPU，因此不能把此操作
描述成 DPU 仍禁用或 core-reset-only 试验。

下一独立阶段只把 MDSS 父节点 status 改为 okay，允许其原有 DPU 子节点绑定；
DSI/PHY/panel 仍 disabled，不添加屏蔽 DPU 或 skip reset 等额外变量。沿用冻结
MSM 模块和依赖，skip_gpu=1、fbdev=0、auto_client=0，保留原 core reset、UBWC、
regbus 默认行为及已验证的 resume-init-OPP 开关；不加载 panel、不执行 KMS。
阶段结果只能归于 MDSS/DPU 绑定整体，不能单独归因 core BCR。

## MDSS/DPU 实机结果：空组件列表触发 Oops，立即停止

证据目录：`build/display-mdss-dpu-stage-01/`。新 helper 复用原通用激活源码，
只改变 MDSS status；DPU 隐式可用，DSI/PHY/panel 仍 disabled。构建后 Image、
config、Module.symvers 哈希未变。冻结 MSM 及九个依赖原字节复用，导出闭包、
加载顺序、AArch64/vermagic、主机/手机端 SHA256 均通过；依赖名的连字符与下划线
按 Linux 模块名规则归一化。display activation 六项测试通过。

driver-only 脚本完成且 MDSS/DPU device 仍不存在。随后单次激活 MDSS parent，
overlay8/apply0，但这不代表后续异步 probe 成功：

- core BCR reset before/after：uptime 2275.545119 / 2275.568189 秒；
- MDSS 的 mdp0/mdp1/默认 regbus=74000 及 clock enable 返回均为 0；
- DPU map 元数据输出后，2275.573879 秒发生 NULL dereference Oops；
- PC `component_master_add_with_match+0x18/0x1d4`，调用者
  `msm_drv_probe+0x184/0x1ec`，第三个参数寄存器 x2=0；
- DSI/PHY/panel 未激活，GPU 被跳过，`msm_drv_probe()` 中 match 可保持 NULL；
  component 框架直接访问 match->num，调用者缺少空列表保护。

这是拆分所有输出接口均禁用后暴露的确定软件边界，不是先前完整链路 KMS
黑屏根因的证明。DPU driver symlink 虽存在，但 probe 已 Oops，不能视作完整绑定
成功。USB 仍响应，完整只读现场已回传为 `live/dmesg-after-oops-01.txt`（32712
字节）；同一 boot ID，共十九个模块，DRM 仅 version。

**当前内核已 Oops；禁止在本启动继续 probe/模块加载/卸载/KMS。** 先收取用户
画面观察，再在主机审查 NULL match 保护。后续实机验证必须使用干净启动，不能
用串口仍响应或 overlay apply0 声称内核健康。本轮未重启/刷写/切槽/访问数据盘。

用户随后确认 MDSS/DPU 阶段后 logo 仍可见。在保留三路供电的条件下，本次原有
core BCR reset 和已执行的 MDSS/DPU probe 没有造成目视画面消失；这不是完整
主线显示或 KMS 成功。主机端开始修复空组件列表保护，手机不再推进硬件阶段。
