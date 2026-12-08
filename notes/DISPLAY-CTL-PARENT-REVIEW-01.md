# M2181：首帧 CTL 访问，主智能体独立源码复核

## 主线：本次路径不只是停在某个任意标记

对照 `build/mdss-ubwc-skip-live-01/post-test-ramoops.txt`：起始 CRTC 89/90 均无模式和 FB；提交选择 CRTC 89、encoder 33，单个 command-mode 物理 encoder，日志 `pp=2 ctl=1 dsc=2` 是资源**数量**，后续 `ctl_id=1` 才是 CTL_0 的枚举值。

- `msm_atomic.c:253–290`：等待先前提交，执行 modeset-disables 和 mode-set，再提交 planes，最后才执行 modeset-enables。`dpu_kms_wait_for_commit_done()` 在 CRTC 未启用/未有效激活时提前返回；不能把这个阶段的 before/after 当 CTL 读取成功。对已激活的 command-mode 管线，`dpu_encoder_phys_cmd_wait_for_commit_done()` 可以经 `is_started` 读取 `CTL_START`，所以这里的结论不适用于后续帧。
- `dpu_encoder.c:1202–1300` 绑定软件资源与模式；`dpu_encoder_phys_cmd.c:149–164` 只从 catalog 缓存 IRQ 编号。`dpu_encoder_virt_runtime_resume()` 在尚未启用时也跳过 encoder restore。
- `dpu_crtc.c:759–788,850–913`：先计算两路 mixer 的矩形，接着调用 encoder kickoff pending；实际清 blend stage、fetch-pipe 等动作在后面的 `_dpu_crtc_blend_setup()`，本轮未到达。
- `dpu_encoder.c:1895–1927`：先清软件 pending mask，再由 command-mode 主 encoder 执行 `trigger_pending`。`dpu_hw_ctl.c:124–196` 的两处 trace 读在本轮均明确打印 `skip`，故这段路径上第一个实际 CTL MMIO 是 `CTL_PREPARE=1`。这不是声称整个启动和所有并发路径均已动态追踪。DPU 7.0 选 v1 FLUSH/interface-config ops，但 `trigger_pending` 本身并不是该版本专属，不能以此推定 PREPARE 不适用。
- 更早的未加 trace guard 的测试最后停在 `CTL_FLUSH` 读前（`notes/DISPLAY-CTL-MAPPING-AUDIT-01.md:48–61`）；guard 后才停在 PREPARE 写前。两处都没有访问后的记录：问题与**首个 CTL 访问附近**更相符，不支持特指 `0xd0` 或只怪写操作。不能从缺失标记证明总线挂死、禁止访问或固件复位机制。

## 厂商参考：触发点类似，首次访问上下文不同

新取固定 OnePlusOSS 提交 `13ca08fdf0979fdd61d5e8991661874bb2d19150` 的四份公开参考文件，保存在 `build/ctl-parent-review-01/`（来源与 SHA256 随文件保存；GitHub blob SHA 也已核对）。这不是精确的魅族内核源码。

1. `msm_atomic.c:495–504` 同样先 planes 后 modeset-enables；其 `prepare_commit` 在 planes 前。`sde_crtc.c:3598–3649` 在 `atomic_begin` 调用 `sde_encoder_trigger_kickoff_pending()`；`sde_encoder.c:3798–3823` 也只在当前为 command mode 且是主物理 encoder 时触发。参考驱动 Lahaina 设 CTL rev 1.0（`sde_hw_catalog.c:4737–4749`），解析 CTL 时设置 ACTIVE_CFG（`:1927–1928`）。该 `atomic_begin` 的所谓 power-enabled 检查实际只是 `pm_runtime_enabled()`（`sde_kms.h:353–359`），不要将其误报为额外电源硬件握手。
2. **未预建 mixer 的路径**：`sde_crtc.c:3636–3641` 在 `num_mixers==0` 时先 setup mixer，再调用 `:3580–3595` 的 `_sde_crtc_clear_all_blend_stages()`，后者走 CTL ops；`sde_hw_ctl.c:813–830` 确实写 `CTL_LAYER*` 和 `CTL_FETCH_PIPE_ACTIVE`。因此参考实现的 PREPARE **不一定是该提交的第一个 CTL 访问**；不是说这些前置写是所有路径通用的解锁序列。
3. **continuous splash 路径**更早就在做硬件状态接管：`sde_kms.c:4389–4411` 在有 splash 区时尝试 `sde_rm_cont_splash_res_init()`；新取的 `sde_rm.c:1962–1985` 先读 CTL interface state（ACTIVE_CFG 下为 `CTL_INTF_ACTIVE`），再按已配置的 CTL 查询 LM/SSPP/DSC 状态（`:1880–1917`）。之后 `sde_kms.c:3278–3292` 可建立已激活 CRTC 状态，预建 mixer（`sde_crtc.c:7486–7513`），这也解释为何其首次提交未必走上面第 2 条。公开 M2181 的 stock 内核日志实际有 `cont_splash enabled in 1 of 1 display(s)`（`build/github-m2181-dtb-los-research-01/refs/phh/display-evidence.txt:19`），但不能用该日志证明当前主线启动仍有可接管的 CTL 状态。

## 结论与边界

对比应从「这条写指令或偏移是否特殊」转向「首个 CTL 访问时，已知上电和提交前置条件有何区别」。厂商启动读取的是已配置硬件，不是有证据的解锁动作；预先搬入那些写或读取，会把未解决的首个 CTL 访问移到别处。本轮没有改内核、加载模块、点屏或写手机。下一步优先静态核实已负结果的电源/时钟检查覆盖的是哪些 provider、父时钟和实际路径；只在出现可单独验证的新差异时安排实机。不改地址、不重跑原设置、不移植裸寄存器读写。

## 后续时钟核对与仅绑定的 PM 实机结果

- stock MDP 的 `gcc_iface=<&gcc 0x1d>` 是厂商 `GCC_DISP_AHB_CLK`；不是 mainline clock ID 0x1d。厂商 provider 用 GCC `0x27004` bit 0，主线 `gcc_sm8350_probe()` 在同一位置开启该门。主线 SM8350 fixup 后 DISPCC AHB branch/source 是 `0x207c/0x22a0`，MDP branch/source 是 `0x200c/0x20c4`，与公开 Lahaina provider 相同。两路 GCC AXI branch 偏移与 `BRANCH_HALT_SKIP` 也相同。不是 DT 少了一个名字就能推出缺时钟；上述为源码核对，不是现场寄存器回读。参考 provider 留在 `build/ctl-parent-review-01/vendor-*`。
- 可验证差异在 **OPP 生命周期**：`dpu_kms.c:1323–1327` 初始化请求最大 OPP；`:1491–1505` runtime suspend 用 `dev_pm_opp_set_rate(dev, 0)` 撤掉投票；`:1508–1552` runtime resume 没有对等请求。OPP core `_disable_opp_table()` 清 required OPP，不把 core clock 改为 0；genpd 之后只保存当时剩下的性能状态。SM8350 460 MHz required OPP 是 MMCX NOM（256）；正常 commit 内 `dpu_core_perf_crtc_update()` 在 `atomic_flush`，晚于目前故障位置。
- `build/ctl-pm-bind-live-01/`：已校验 RAM 包、全部实验 skip/high 为 0，panel allow_power=N、auto_client=N，两个 CRTC 均 off。初始化 460 MHz 返回 0；idle 时 MDSS/DPU 都 suspended。仅用已有 `power/control` 临时唤醒：两者 active，`mdss_gdsc=on`，但 `pm_genpd_summary` 显示 MMCX 聚合和 DPU 设备性能状态均为 0，DISPCC active、DSI suspended。该 0 是 **Linux genpd 投票**，不是电压读数，也不代表物理域掉电（域仍 on）。独立验证已读回两者 `auto/suspended`，panel=N，未模式设置、未重启或刷写。
- 这解释了为什么先前仅强制 active/GDSC on 的对照没有覆盖此变量；日志仍不能证明 MMCX 投票缺口导致 CTL 失败。下一步先在 panel=N、无 KMS 情况下验证有界 OPP 恢复的实际性能状态，不叠加其他实验。

## 对并行审计的两点澄清

- `sde_encoder_virt_mode_switch()` 的 `intf_mode` 不能直接当作切换后的模式：同一分支把 `curr_panel_mode` 设为 VIDEO，同时选入 `phys_vid_encs`，另一分支同时设 CMD 并选入 `phys_cmd_encs`（参考 `sde_encoder.c:2109–2136`）。不能仅凭入参名与目标不同就推断厂商不会对 command encoder 触发 PREPARE；这也不代表两边动态模式切换完全等价。
- 不改源码的独立探针会受 KPROBES/FTRACE 配置限制，但直接修改 DPU 函数后重建匹配的 `msm.ko` 不受此限；这些函数在当前配置属于模块。能否保持 Image 不变以实测哈希为准。本轮不为重复确认已知分支额外加日志。
