# DISPLAY-TAKEOVER-AUDIT-01

日期：2026-11-24  
范围：只读分析 + 公开 OnePlusOSS 参考下载。未改 kernel/工具/DT/config；未编译；未访问手机；未 sudo；未做 MMIO。  
主智能体仍是唯一实机操作者。

## 0. 结论摘要（有限）

- 最新真机 metadata 已证明：mdp0/mdp1/reg_bus present；400000/74000 ret0；clk ret0；OPP 460MHz ret0；mdp `0xae01000/0x8f000`；CTL id1 base `0x15000` len `0x1e8` rev7.0；DRM 正常注册但 panel N。这些不再作为建议重复项。
- `sm8350_dpu=1073741823` 是 `of_device_is_compatible()` 的正匹配 score（`INT_MAX/2 - index*4`），不是 bool、不是内存损坏；mainline log 用 `%d` 打出了 score。见 `drivers/of/base.c:338-356`。
- Mainline 在 MDSS probe 阶段确实做了 **MDSS/MDP core reset**（`msm_mdss_reset()` assert 20ms/deassert），并启用了 MDSS GDSC / DPU rpmhpd MMCX；但 mainline **没有**调用 `qcom_scm_restore_sec_cfg(QCOM_SCM_MDSS_DEV_ID, 0)`，也没有 vendor 的 secure VMID/trusted-VM 路径。
- 公开 OnePlusOSS vendor 参考的 **正常非安全首帧路径** 也没有 `qcom_scm_restore_sec_cfg`；它只在 secure VMID transition 中使用 `qcom_scm_mem_protect_sd_ctrl(MDP_DEVICE_ID=0x1A, ...)`。因此“缺 restore_sec_cfg”不是已证实的 vendor/mainline 差异，更不能直接当根因。
- Vendor 的 continuous-splash/trusted-VM 逻辑会在 splash 活跃时 **跳过** shared HW reset（`sde_vbif_init_memtypes`、`sde_kms_init_shared_hw` 的 UBWC reset、LUTDMA VBIF remap）；mainline 没有 splash handoff，会照常做 VBIF/UBWC 初始化。这是明确的 takeover/ownership 差异，但没有源码证据表明它 lock 了 CTL0。
- Vendor first kickoff 把 reg_bus 从 LOW 74000 升到 HIGH 265000；mainline 固定 74000。Vendor 有 RSC v4 更新；mainline 没有 RSC。两者都没有在 `trigger_pending` 里检查 RSC/secure 后才写 `CTL_PREPARE`。
- 当前最值得核实的“takeover”假设是：mainline 的 MDSS core reset/GDSC/rpmhpd 序列与 stock boot chain 的 display ownership/secure 配置是否兼容；不是“缺一个 SCM 调用”这么简单。没有官方 vendor/QC 证据前，不应调用任何 SCM，也不应换 CTL/跳过 functional write。

## 1. 最新真机事实（不重复建议）

`build/display-vote-metadata-live-01/setup-result.txt` / `binding-status.txt`：

- `M2181_MDSS: icc mdp0 present=1, mdp1 present=1, reg_bus present=1`
- enable mdp idx0/idx1 `bw=400000 ret=0`；reg_bus `bw=74000 ret=0`
- `clk_enable ret=0`
- `M2181_DPU: init opp_set_rate max_freq=460000000 ret=0`
- `M2181_MAP: mdp present=1 start=0xae01000 size=0x8f000 sm8350_dpu=1073741823`
- `dpu hardware revision:0x70000000`
- `M2181_CTL: init id=1..6 base=0x15000..0x1a000 len=0x1e8 rev=7.0`
- DRM `card0`/`card0-DSI-1`/`card0-Writeback-1` 注册；panel N（未点屏）。

`sm8350_dpu` 的解释：

- `of_device_is_compatible()` 返回 int score，不是 bool；
  `__of_device_is_compatible()` 在 compatible index 0 匹配时给
  `INT_MAX/2 - (index << 2)` = `1073741823`。
- 这是正匹配，不是内存损坏；后续若只想显示 0/1，应在 log 处用
  `!!of_device_is_compatible(...)`，但这不是当前故障点。

## 2. Mainline 的 reset / SCM / secure / ownership 现状

### 2.1 MDSS/MDP core reset

`drivers/gpu/drm/msm/msm_mdss.c:389-413`：

```
msm_mdss_reset():
  reset = reset_control_get_optional_exclusive(dev, NULL);
  reset_control_assert(reset);
  msleep(20);
  reset_control_deassert(reset);
  reset_control_put(reset);
```

`msm_mdss.c:452` 在 `msm_mdss_probe()` 一开始调用它。对应 DT：

`sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2761-2762`

```
power-domains = <&dispcc MDSS_GDSC>;
resets = <&dispcc DISP_CC_MDSS_CORE_BCR>;
```

事实：mainline 在 DPU probe/CTL init 之前已经做过一次 MDSS core reset。
这不是“没有 reset 序”。它是否会清掉 bootloader/TZ 的 secure/ownership 配置，
需要官方硬件/安全文档确认。

### 2.2 MDSS SCM restore API 存在但无调用

`include/linux/firmware/qcom/qcom_scm.h:39-47`：

```
QCOM_SCM_MDSS_DEV_ID = 1,
QCOM_SCM_OCMEM_DEV_ID = 5,
...
```

同文件 `:86-87`：

```
bool qcom_scm_restore_sec_cfg_available(void);
int qcom_scm_restore_sec_cfg(u32 device_id, u32 spare);
```

实现：`drivers/firmware/qcom/qcom_scm.c:891-907`，走
`QCOM_SCM_SVC_MP` / `QCOM_SCM_MP_RESTORE_SEC_CFG`，参数
`device_id` + `spare`。

调用者：mainline 全树只有 `drivers/soc/qcom/ocmem.c:346-353`
调用 `qcom_scm_restore_sec_cfg(QCOM_SCM_OCMEM_DEV_ID, 0)`。
**没有任何 MSM/DPU 调用 `QCOM_SCM_MDSS_DEV_ID` 的 restore_sec_cfg。**

事实：mainline 没有 display/MDSS secure-config restore 调用。
但“是否存在这样的调用”与“是否必须调用”是两件事；vendor 参考也没有在正常路径调用它（见 3.2）。

### 2.3 Mainline secure SMMU/trusted VM

- `sm8350.dtsi:2774`：MDSS `iommus = <&apps_smmu 0x820 0x402>`，只有 unsecure domain。
- `dpu_kms.c:1119-1130` `_dpu_kms_mmu_init()` 只通过
  `msm_kms_init_vm()` 建一个 VM；没有 vendor 的 secure SID mask /
  trusted VM / `qcom_scm_mem_protect_sd_ctrl` 路径。
- mainline 没有 `sde_kms` 的 `sec_sid_mask` / `max_trusted_vm_displays`
  处理；本地 mainline DT 也没有 stock 的 secure SID/secure SMMU 节点。

这是 mainline 与 stock vendor 的真实功能差异，但 secure/trusted VM 是可选显示安全路径，不等于普通非安全首帧必须走它。

### 2.4 Mainline splash/RSC/reg-bus

- 本地 mainline DT 没有 `splash_region`/`cont_splash_region`；DPU 也没有
  continuous-splash handoff 代码。
- mainline 没有 RSC client；`dpu_crtc.h` 只有“voting through apps rsc”的注释。
- `msm_mdss_enable()`（`msm_mdss.c:269-303`）vote mdp0/mdp1 400MB、
  reg_bus 74000，然后 enable clocks。
- `dpu_runtime_resume()`（`dpu_kms.c:1508-1538`）每次 enable DPU clocks，
  并调用 `dpu_vbif_init_memtypes()`（`:1536`）。
- `dpu_kms_enable_commit()`（`:439-451`）在 atomic begin 前
  `pm_runtime_get_sync()`；之后才进入 `CTL_PREPARE` 写。

## 3. 公开 OnePlusOSS vendor 参考的 reset / SCM / ownership

参考目录：`build/stock-takeover-reference-01/`  
Repo：`OnePlusOSS/android_kernel_oneplus_sm8350`  
Branch：`oneplus/SM8350_R_11.0`  
Commit：`13ca08fdf0979fdd61d5e8991661874bb2d19150`  
**不是精确 Meizu 源，只作语义/顺序对照。**

### 3.1 Vendor 的 SCM 只有 secure VMID switch

`sde_kms.c:73`：

```
#define MDP_DEVICE_ID 0x1A
```

`sde_kms.c:313-390` `_sde_kms_scm_call()`：
- 从 catalog 取 `sec_sid_mask`；
- 把 SID mask 放到 DMA buffer；
- 调 `qcom_scm_mem_protect_sd_ctrl(MDP_DEVICE_ID, mem_addr, mem_size, vmid)`
  （`:381`）；
- 该函数只从 `_sde_kms_detach_all_cb/_attach_all_cb/_detach_sec_cb/_attach_sec_cb`
  调用（`:415,438,474,497`），即 secure VMID transition。

`sde_kms.c:663-715` `sde_kms_prepare_secure_transition()` 对每个 active CRTC
取 `sde_crtc_get_secure_transition_ops()`；`ops == 0` 时直接 `goto no_ops`
（`:713-715`）。只有 `SDE_KMS_OPS_SECURE_STATE_CHANGE` 才调
`_sde_kms_secure_ctrl()`（`:734-736`）。

事实：vendor 的 normal non-secure first commit 不调用 SCM；只有 secure
session/VMID transition 才调用 `mem_protect_sd_ctrl`。**vendor 没有在正常路径
调用 `qcom_scm_restore_sec_cfg`。**

注意：`qcom_scm_mem_protect_sd_ctrl()` 不在 mainline
`include/linux/firmware/qcom/qcom_scm.h` 的已导出 API 中（该头只有
`restore_sec_cfg` 等）；这是 vendor/downstream secure display 接口，不能
直接照搬或猜测 device ID/VMID。

### 3.2 Vendor 的 reset/ownership

- `sde_kms.c:3909-3917` `sde_kms_init_shared_hw()` 调
  `hw_mdp->ops.reset_ubwc()`；`sde_hw_top.c:416-460` 实现 UBWC reset
  （MDP top 0x144/0x150/0x154），不是 CTL reset。
- `sde_kms.c:4051-4088` `sde_kms_handle_power_event()`：
  - POST_ENABLE：`first_kickoff = true`；`sde_kms_init_rot_sid_hw()` 编
    rotator SID（注释说 UEFI 在 continuous splash 不配置它）；
  - 如果 `splash_data.num_splash_displays || sde_in_trusted_vm()`，直接
    `return`（`:4072-4074`），**跳过** `sde_vbif_init_memtypes`、
    `sde_kms_init_shared_hw`（UBWC reset）、LUTDMA VBIF remap；
  - 否则才做 `sde_vbif_init_memtypes`、`sde_kms_init_shared_hw`、
    `_sde_kms_set_lutdma_vbif_remap`（`:4076-4078`）。
- 在已下载的 vendor 文件里没有 `reset_control_assert/deassert`；不能据此说
  vendor 永远不 reset（可能在其他 `msm_dss`/bootloader 路径），但至少这批文件
  里没有 mainline 那样的 MDSS core BCR reset。

### 3.3 Vendor continuous splash

- `sde_kms.c:4394-4412`：有 splash region 时调
  `sde_rm_cont_splash_res_init()`；失败/未启用则释放 splash display。
- `sde_kms.c:3152-3307` `sde_kms_cont_splash_config()`：map splash memory、
  找 encoder/resource、更新 cont-splash caps、更新 planes、通知 connector。
- `sde_encoder.c:5247-5460`：`_sde_encoder_cache_hw_res_cont_splash()`、
  `sde_encoder_update_caps_for_cont_splash()`；设置
  `cont_splash_enabled`，不涉及 SCM 或 CTL lock。
- 结论：vendor 的 splash 是 **memory/pipe takeover**，不是显式的 CTL0
  secure lock。它通过“跳过 shared HW reset”来避免打扰 bootloader display。
  没有函数在这个路径里写“CTL secure/ownership”寄存器。

### 3.4 Vendor RSC / reg-bus first kickoff 顺序

`sde_power_handle.c:714-750`（resource enable）：

```
data bus quota
sde_power_scale_reg_bus(VOTE_INDEX_LOW)
sde_power_rsc_update(true)
msm_dss_enable_clk()
```

`sde_power_handle.c:393-430` 解析 `qcom,sde-reg-bus,vectors-KBps`：

```
VOTE_INDEX_DISABLE  = 0/0
VOTE_INDEX_LOW      = 0/0x12110 (74000)
VOTE_INDEX_MEDIUM   = 0/0x24220 (148000)
VOTE_INDEX_HIGH     = 0/0x40b28 (265000)
```

`sde_power_handle.c:670-690` `sde_power_scale_reg_bus()` 更新 reg-bus；
`:522-543` 用 `icc_set_bw()`，失败只打 `pr_err`，返回 `rc`。

`sde_kms.c:1146-1157` `sde_kms_prepare_commit()`：

```
pm_runtime_get_sync()
if first_kickoff:
    sde_power_scale_reg_bus(VOTE_INDEX_HIGH)   // 265000
    first_kickoff = false
sde_encoder_prepare_commit()  // clears pending flush
sde_kms_prepare_secure_transition() // only secure ops
vm_ops->vm_prepare_commit() // if any
```

`sde_encoder.c:4055-4135` `sde_encoder_prepare_for_kickoff()` 调
`sde_encoder_resource_control(SDE_ENC_RC_EVENT_KICKOFF)`；
`:2038-2100` 的 KICKOFF 分支调
`_sde_encoder_resource_control_helper(true)`（`:1488-1540`：pm_runtime_get、
DSI clocks）并 `_sde_encoder_update_rsc_client(true)`。
之后 `sde_encoder_trigger_kickoff_pending()`（`:3798-3823`）才调
`trigger_pending()`。Vendor 的 `clear_pending_flush()` 在
`sde_encoder_prepare_commit()`（`:4394-4432`），mainline 的在
`dpu_encoder_trigger_kickoff_pending()` 内；两者都是 RAM-only，不是
functional 寄存器写。

事实：vendor 在第一次 kickoff 把 reg_bus 升到 HIGH 265000，并在 trigger
之前做 RSC/clock resource control。mainline 没有 first-kickoff high 档，
也没有 RSC client。

## 4. 第一次 CTL CPU 访问前的顺序对照

| 阶段 | mainline | vendor 参考 |
| --- | --- | --- |
| 早期 reset | `msm_mdss_reset()` assert/deassert MDSS_CORE_BCR（`msm_mdss.c:389-413,452`） | 已下载文件无 `reset_control_*`；可能由 bootloader/其他层处理 |
| power/clock | MDSS: data bus + reg_bus 74000 + clocks；DPU: 6 clocks | data bus + reg_bus LOW 74000 + RSC + clocks |
| first kickoff | 无 reg_bus high 档；无 RSC | `sde_power_scale_reg_bus(HIGH=265000)`；RSC KICKOFF |
| secure/SCM | 无 MDSS restore_sec_cfg；无 secure VMID | normal path 无 restore_sec_cfg；secure VMID 才有 `mem_protect_sd_ctrl(0x1A)` |
| splash | 无 splash handoff；总是 VBIF/UBWC 初始化 | splash/trusted VM 时跳过 shared HW reset |
| CTL write | `dpu_hw_ctl_trigger_pending()` 写 `CTL_PREPARE` | `sde_hw_ctl_trigger_pending()` 写 `CTL_PREPARE`（`:341-347`） |

## 5. “continuous splash / secure ownership 是否保护 CTL0”的证据评估

支持“有 ownership 差异”的事实：

- Stock FDT 有 `splash_region`/`cont_splash_region`
  （`build/stock-ctl-reference-01/stock-live-fdt.dts:300-304`、`:29722`）；
  mainline 本地 DT 没有 splash region。
- Stock FDT 有 `qcom,sde-max-trusted-vm-displays=1`（`:23763`）、
  `qcom,sde-secure-sid-mask=0x4000821`（`:23810`）、secure SMMU
  `iommus=<0x29 0x821 0x400>`、`qcom,iommu-vmid=<0x0a>`（`:27497-27503`）；
  mainline 只有 unsecure `iommus=<&apps_smmu 0x820 0x402>`
  （`sm8350.dtsi:2774`）。
- Vendor `sde_kms_handle_power_event()` 在 splash/trusted VM 时跳过 shared
  HW reset（`:4072-4078`）；mainline 没有这个分支，`dpu_runtime_resume()`
  总是 `dpu_vbif_init_memtypes()`。

不支持“已经证明 CTL0 被 secure lock”的事实：

- `qcom,sde-secure-sid-mask` 在 vendor 代码里只用于
  `qcom_scm_mem_protect_sd_ctrl()` 的 SID mask（`sde_kms.c:332-381`），
  是 SMMU/VMID 内存保护，不是 CTL 寄存器 aperture lock。
- `qcom,sde-reg-bus,vectors-KBps` 只是 bandwidth；`interconnect-names` 是
  data/reg bus，不是 enable/lock。
- `qcom,sde-max-trusted-vm-displays` 是 trusted VM 显示数量限制，不是普通
  HLOS 的 CTL 锁。
- Vendor `sde_hw_ctl_trigger_pending()` 本身只写 `CTL_PREPARE`
  （`sde_hw_ctl.c:341-347`），没有 secure/RSC/ownership 检查。
- Vendor splash handoff 没有调用 SCM，也没有写 CTL secure 寄存器；它只是
  跳过 shared HW reset。
- 最新 metadata setup 中 MDSS enable/disable、DPU core revision read、
  CTL object init 都完成；至少 MDSS/MDP 的普通访问不是全局死掉。CTL 写是
  更后面的单独步骤，但不能据此断定某个 CTL lock。

因此：“continuous splash 造成 CTL0 被保护”目前是 **合理但未证实的假设**，
不是源码事实。需要在 stock boot chain/官方安全文档中找 ownership/secure
mode 证据，不能靠猜。

## 6. 具体假设与验证方式

### H1：mainline MDSS core reset 清掉了 bootloader/TZ 的 secure/ownership 配置

- 事实：mainline `msm_mdss_reset()` 在 probe 时 assert/deassert
  `DISP_CC_MDSS_CORE_BCR`（`msm_mdss.c:389-413,452`）。
- 事实：mainline 没有 `qcom_scm_restore_sec_cfg(QCOM_SCM_MDSS_DEV_ID,0)`
  调用；vendor 正常路径也没有（3.1）。
- 假设：该 reset 清掉某个 TZ/secure 配置，mainline 未 restore；vendor 可能
  不 reset 或由 bootloader 保持。
- 验证：官方 MDSS reset/secure 文档；stock kernel 的 `msm_dss`/reset 调用；
  stock boot chain 是否在 HLOS 前做 restore。不能仅凭“mainline 没有 SCM”下结论。

### H2：mainline GDSC/rpmhpd vs stock mmcx-supply/no-GDSC 的电源拓扑差异

- Stock mdp 节点：`mmcx-supply=<0x22>`，没有 mainline 的
  `power-domains=<&dispcc MDSS_GDSC>` / `resets`（
  `stock-live-fdt.dts:23816`；`sm8350.dtsi:2761-2762,2804-2805`）。
- mainline 多了 MDSS GDSC、DPU rpmhpd MMCX、MDSS core reset。
- 事实：GDSC on 已验证；但“on”不等于 reset/secure 状态正确。
- 验证：stock power/reset 初始化顺序；GDSC/BCR reset 对 secure 配置的影响。

### H3：continuous splash/trusted VM ownership

- Vendor 在 splash/trusted VM 时跳过 shared HW reset（`:4072-4078`）；
  mainline 无 splash handoff，照常 VBIF/UBWC reset。
- 假设：mainline 在 bootloader splash 仍拥有 display 时重置/重配 shared HW，
  导致后续 CTL 写异常。
- 验证：ABL/bootloader 是否保持 display ownership；stock kernel 的
  splash handoff 是否要求 delay 到 first commit；官方文档是否说明 CTL
  访问必须等待 splash release。不能直接写 SCM/换 CTL。

### H4：reg_bus LOW 74k vs HIGH 265k

- Vendor first kickoff 用 HIGH 265000；mainline 固定 74000（3.4）。
- 事实：两者都非零；没有源码证据表明 74k 会 gate CTL。
- 假设：首次 CTL 访问需要更高 reg-bus vote；需要官方 bus 文档/测量验证。
  不能因此随便升压/调频。

### H5：RSC 缺失

- Vendor RSC v4 在 KICKOFF 更新；mainline 无 RSC。
- 事实：vendor `sde_hw_ctl_trigger_pending()` 没有 RSC check；RSC 是
  command-mode timing/power resource。
- 假设：RSC 缺失影响首帧 timing，不是 CTL 寄存器 gate；需官方文档确认。

## 7. boot chain / hypervisor 兼容性

- Stock FDT 的 secure SID/VMID/trusted VM 字段表明 vendor boot chain 支持
  secure display；但 vendor 只在 secure session 用 SCM 切换 VMID。
- Mainline 只有 unsecure SMMU domain，没有 secure/trusted VM 代码。
- 如果 M2181 boot chain 在 HLOS 启动时把 display 留给 secure/trusted VM，
  mainline 缺少 handoff；如果 boot chain 已切到非安全 HLOS（正常开机常见），
  则不需要该 SCM。
- 目前没有设备端证据表明 M2181 启动时处于 secure/trusted VM；也没有证据
  表明 XBL/ABL 在 HLOS 前调用了 MDSS restore_sec_cfg。
- 不能直接调用 `qcom_scm_restore_sec_cfg` 或 `qcom_scm_mem_protect_sd_ctrl`：
  错误 device ID/VMID/secure 状态可能更危险；也不能换 CTL 绕锁。

## 8. 建议（有引用，不主动跳过 functional）

1. **先查官方/vendor 安全文档**：MDSS core BCR reset 对 secure/ownership
   配置的影响；MDSS device ID 1 的 restore_sec_cfg 是否要求 HLOS 调用；
   `qcom_scm_mem_protect_sd_ctrl` 的 MDP_DEVICE_ID 0x1A 语义。
2. **查 stock boot chain/stock kernel 的其他文件**（不在本轮已下载范围）：
   `msm_dss`/reset/secure init、`sde_vm`/`sde_power` 是否在 probe/首次
   commit 前做 restore/ownership；确认 vendor 是否真的不 reset MDSS。
3. **只读比对 stock ABL/DT**：display ownership、splash handoff、secure
   mode；不要用未核实 vendor 数据直接改 mainline。
4. 若未来需要新的安全诊断，只考虑 **metadata/return 日志**（例如
   `msm_mdss_reset()` 的 reset 控制返回、GDSC/MMCX 状态、splash/secure
   mode 选择），不要读 CTL、不要调用 SCM、不要改 reset/power 顺序。
5. 不把“缺 SCM”“splash 保护”“RSC 缺失”“74k reg_bus”单独定为根因；
   当前证据仍只到 CTL_PREPARE before。

## 9. 事实 / 假设 / 下一步

### 事实

- 最新真机 metadata setup 已证明 mdp/regbus/clk/OPP/CTL catalog 正常。
- `sm8350_dpu=1073741823` 是 of compatible match score，不是 bool/损坏。
- Mainline 有 MDSS core reset、GDSC/rpmhpd；无 MDSS restore_sec_cfg、
  无 secure VMID、无 RSC、无 splash handoff；reg_bus 固定 74000。
- Vendor normal path 无 restore_sec_cfg；secure VMID 才用
  `mem_protect_sd_ctrl(0x1A)`；splash/trusted VM 时跳过 shared HW reset；
  first kickoff reg_bus HIGH 265000；有 RSC v4。
- Vendor/mainline 的 `CTL_PREPARE` 偏移和 `trigger_pending` 写语义一致；
  vendor trigger 无 secure/RSC 检查。
- Stock FDT 有 splash region、secure SID mask、trusted VM、secure SMMU；
  mainline 本地 DT 没有这些。

### 假设

- H1 reset 清 secure 配置；H2 电源/reset 拓扑差异；H3 splash ownership；
  H4 reg_bus 档位；H5 RSC。均未证明，不能单选根因。
- Vendor 参考不是精确 Meizu 源；其 reset/SCM 可能在其他未下载文件。

### 下一步

1. 官方 vendor/QC 安全访问文档 + stock boot chain/stock kernel 的
   reset/secure/ownership 路径（只读）。
2. 确认 M2181 启动时 display 是否在 secure/trusted VM；若是，mainline
   需要什么 handoff；若不是，SCM 假设减弱。
3. 在官方依据前，不做 SCM 调用、不改 reset/GDSC/reg_bus/RSC、不换 CTL、
   不跳过 functional write、不做随机 MMIO。
4. 主智能体 review 后决定是否做受控的 reset/ownership metadata 日志或
   其他构建验证。

## 10. 参考

- 最新日志：`build/display-vote-metadata-live-01/setup-result.txt`，
  `binding-status.txt`
- Mainline reset/SCM：
  `sources/linux-6.18/drivers/gpu/drm/msm/msm_mdss.c:389-413,452`
  `sources/linux-6.18/include/linux/firmware/qcom/qcom_scm.h:39-47,86-87`
  `sources/linux-6.18/drivers/firmware/qcom/qcom_scm.c:891-907`
  `sources/linux-6.18/drivers/soc/qcom/ocmem.c:346-353`
- Mainline DPU：
  `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:439-451,1119-1130,1152-1215,1508-1538`
  `sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2761-2762,2774,2782-2805`
- Vendor：
  `build/stock-takeover-reference-01/sde_kms.c:73,313-390,381,663-715,734-737,1146-1157,1179,1185-1186,3909-3917,4051-4088,4394-4412`
  `build/stock-takeover-reference-01/sde_encoder.c:1488-1540,2038-2100,3798-3823,4055-4135,4394-4432`
  `build/stock-takeover-reference-01/sde_power_handle.c:393-430,522-543,670-690,714-750`
  `build/stock-takeover-reference-01/sde_hw_top.c:416-460,488-537`
  `build/stock-takeover-reference-01/sde_hw_ctl.c:341-347,761-787`
- Stock FDT：
  `build/stock-takeover-reference-01/stock-fdt-evidence.txt`
  （原树 `build/stock-ctl-reference-01/stock-live-fdt.dts:300-304,29722,23763,23810,23813-23818,27471-27485,27497-27503`）
- `build/stock-takeover-reference-01/README.md`（repo/branch/commit/URLs/hashes）
