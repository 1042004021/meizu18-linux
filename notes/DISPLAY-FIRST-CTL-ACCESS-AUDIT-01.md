# DISPLAY-FIRST-CTL-ACCESS-AUDIT-01

日期：2026-11-24  
范围：只读 host 审计。使用既有 `build/display-reset-inventory-live-01`、最后实机负结果、本地 mainline 源码、本地 vendor reference 和 captured stock FDT。  
未改 kernel/工具/构建/config/DT；未新增 probe/MMIO/SCM/skip CTL；未访问手机/串口/adb/fastboot；未联网；未 sudo；未编译；未派代理。  
主智能体仍是唯一硬件操作者。

## 0. 结论摘要

1. **在本次观察到的 first-enable commit 中，`CTL_PREPARE` 是第一个实际 kernel CTL MMIO**，地址 `0xae160d0`。这不是因为“before 日志在最后”，而是因为前面的 `mode_set`、`atomic_mode_set`、`clear_pending_flush` 都是 metadata-only，且 `wait_flush_pre` 的潜在 `CTL_START` read 在本次 first commit 被 `encoder->crtc == NULL` 跳过。
2. `mode_set` 没有访问 CTL：`dpu_encoder_virt_atomic_mode_set()` 只做资源查询、`phys->hw_pp`/`hw_ctl` 赋值、cached mode 和 IRQ index；`dpu_encoder_phys_cmd_atomic_mode_set()` 只写 `phys_enc->irq[]`。
3. `clear_pending_flush` 是纯软件 `memset`，不是寄存器访问。`trigger_pending()` 的 `CTL_PREPARE` 写是本次 kickoff 路径的第一个实际 CTL MMIO；trace read 被跳过。
4. **这不是对所有 commit/所有 boot 的通用结论**：后续 commit 的 `wait_flush_pre` 会在 `CTL_START` 上做真实 read；若 encoder 已 enable，runtime resume 的 `restore` 会先走 `setup_intf_cfg_v1` 的 CTL reads/writes。
5. mainline SM8350 rev7 的 `sm8350_ctl[].features = 0`，只存在 `DPU_CTL_SPLIT_DISPLAY` 这一 CTL feature 且 SM8350 未设置；mainline **没有** `DPU_CTL_ACTIVE_CFG`，v1 ops 由 `core_major_ver >= 5` 选择；`trigger_pending` 无条件赋值，不受 feature/ACTIVE_CFG 门控。
6. vendor LAHAINA/SM8350 reference 的 `ctl_rev = SDE_CTL_CFG_VERSION_1_0_0`，因此 parser 会给 CTL 设置 `SDE_CTL_ACTIVE_CFG`；`trigger_pending` 在 `_setup_ctl_ops()` 中同样无条件赋值。但 vendor **call condition 与 mainline 不文本等价**：vendor 用动态 `curr_panel_mode`，mainline 用静态 `is_cmd_mode`；本地 vendor 的 `sde_encoder_virt_mode_switch()` 映射看起来还是反向的，且 `MSM_DISPLAY_*` 定义缺失。**不能仅凭常量相同宣称对等。**
7. 物理地址不是猜的：mainline `mdp=0xae01000` + catalog `0x15000` = `0xae16000`；vendor `mdp_phys=0xae00000` + FDT `0x16000` = `0xae16000`；`CTL_PREPARE=0xd0` -> `0xae160d0`。vendor `SDE_REG_WRITE` 宏缺失，所以“寄存器宏展开”本身仍未被本地源码证明。
8. inventory 纠正了上一份 telemetry note 的 console 大小：pstore 实际 **39,929 字节**；39,941 是 capture wrapper 文本，包含 12 字节 uptime。结论（未回卷、末行完整）不变。
9. 本轮**没有**重跑任何负实验，也没有把“无 panic”当作“没有 fault”。本审计只回答“第一次 CTL MMIO 在哪里”；它不证明 CTL 可访问、不证明 bus stall、不证明没有 SError。

## 1. inventory 纠错与收口

`build/display-reset-inventory-live-01`：

- `pstore-records.txt:5-6`：`console-ramoops-0` 为 **39929** 字节；目录无 `dmesg-ramoops-*`。
- `config-report.json`：`running_config_sha256=d8a5dfd1...`，`matches_host_config=true`，`new_modeset=false`，`raw_hardware_access=false`。
- `inventory.txt:7-11`：`chosen` 只有 `bootargs` 和 `name`。
- `inventory.txt:12-22`：无 watchdog class、无 nvmem、无 reset-reason 接口；`/sys/kernel/debug/qcom_stats` 不存在。
- `cmp` 结果：`running.config` 与 `build/kernel-display-light-diagnostic-01/.config` 字节一致。

上一份 `notes/DISPLAY-RESET-TELEMETRY-AUDIT-01.md` 已加“更正 01”：39,941 是 wrapper transcript，实际 pstore 39929；39,929 仍远小于 512 KiB console zone，原“未回卷、末行完整”结论不变。

## 2. 最新实际分支

`build/mdss-ubwc-skip-live-01/post-test-ramoops.txt`：

```
401  dpu hardware revision:0x70000000
402  M2181_CTL: init id=1 base=0x15000 len=0x1e8 rev=7.0
...
479  M2181_ENC: mode_set resources id=33 pp=2 ctl=1 dsc=2
480  M2181_ENC: mode_set phys idx=0 phys=1
481  M2181_ENC: mode_set phys idx=0 pp=1 ctl=1 ctl_id=1
...
485  M2181_CRTC: atomic_begin enter id=89 enable=1 num_mixers=2
489  M2181_ENC: trigger_kickoff enter id=33 num_phys=1 cmd=1
490  M2181_ENC: trigger_kickoff idx=0 phys=1 ctl=1 clear_op=1 trigger_op=1 ctl_id=1
...
499  M2181_CTL: trigger_pending CTL_PREPARE write before idx=1 caps_id=1 base=0x15000 len=0x1e8 off=0xd0
```

分支事实：

- `num_pp=2`、`num_ctl=1`、`num_dsc=2`；`num_phys=1`；`is_cmd_mode=1`；`crtc=89`；`num_mixers=2`。
- `ctl_id=1` 是 mainline enum 的 `CTL_0`。`dpu_hw_mdss.h:155-163` 定义 `CTL_0 = 1`，所以日志里的 `id=1` 不是“第二个 CTL”。
- `num_pp=2`/`num_dsc=2` 是 resource 数量，不等于 2 个 phys encoder；`num_phys=1` 表示只有一个 physical encoder。`dpu_encoder_virt_atomic_mode_set()` 的循环只到 `num_phys_encs=1`，所以只有 `phys->hw_pp=hw_pp[0]`、`phys->hw_ctl=hw_ctl[0]`；第二个 PP/DSC 没有分配给该 phys 指针。
- `M2181_CTL: init id=1 base=0x15000` 对应 catalog `ctl_0`（`dpu_7_0_sm8350.h:40-42`）。
- `ctl->ops.trigger_pending` 存在（日志 `trigger_op=1`）。

### 2.1 物理地址算术

mainline：

- `mdp` resource 为 `0xae01000`（`arch/arm64/boot/dts/qcom/sm8350.dtsi:2784`）。
- catalog `ctl_0.base = 0x15000`（`dpu_7_0_sm8350.h:41`）。
- `c->hw.blk_addr = addr + cfg->base`（`dpu_hw_ctl.c:896`）→ `0xae16000`。
- `CTL_PREPARE = 0x0d0`（`dpu_hw_ctl.c:29`）→ `0xae160d0`。

vendor：

- stock FDT `reg = <0xae00000 0x84000 ...>`，`reg-names = "mdp_phys"`（`stock-mdss-node.txt:3-4`）。
- vendor `sde_kms->mmio = msm_ioremap(..., "mdp_phys")`（`sde_kms.c:4216`）。
- stock FDT `qcom,sde-ctl-off = <0x16000 ...>`，`qcom,sde-ctl-size = <0x1e8>`（`stock-live-fdt.dts:23670-23671`）。
- `_ctl_offset()` 设置 `b->base_off = addr`、`b->blk_off = m->ctl[i].base`（`sde_hw_ctl.c:276-293`）。
- 因此 vendor CTL0 也是 `0xae00000 + 0x16000 = 0xae16000`，`CTL_PREPARE=0xd0` 也是 `0xae160d0`。

注意：vendor `sde_hwio.h` 缺失，`SDE_REG_WRITE` 的精确宏展开无法本地核实；上面的物理等价是从 `_ctl_offset()` 的 `base_off`/`blk_off` 字段和常规寄存器映射推出的，不是从 vendor 宏源码证明的。这里没有猜地址；但也没有把 vendor 宏写成已知事实。

## 3. 为什么 `CTL_PREPARE` 是本次 first-enable commit 的第一个实际 CTL MMIO

调用顺序（mainline）：

```
msm_atomic_commit_tail
  enable_commit
  wait_flush_pre
  drm_atomic_helper_commit_modeset_disables
    disable_outputs
    update_legacy_modeset_state
    crtc_set_mode -> encoder->atomic_mode_set
  drm_atomic_helper_commit_planes
    crtc->atomic_begin -> dpu_crtc_atomic_begin
      _dpu_crtc_check_and_setup_lm_bounds
      dpu_encoder_trigger_kickoff_pending
        clear_pending_flush (metadata)
        trigger_pending -> CTL_PREPARE write
      _dpu_crtc_blend_setup (not reached)
  drm_atomic_helper_commit_modeset_enables (not reached)
  flush_commit (not reached)
```

证据：

- `msm_atomic.c:276-290` 明确按 `modeset_disables` → `commit_planes` → `modeset_enables` 调用。
- `drm_atomic_helper_commit_modeset_disables()` 内是 `disable_outputs` → `update_legacy_modeset_state` → `crtc_set_mode`（`drm_atomic_helper.c:1526-1535`）。
- `crtc_set_mode()` 调 encoder `atomic_mode_set`（`drm_atomic_helper.c:1499-1504`）。
- `dpu_crtc_atomic_begin()` 先 `_dpu_crtc_check_and_setup_lm_bounds`，再 `dpu_encoder_trigger_kickoff_pending`，最后 `_dpu_crtc_blend_setup`（`dpu_crtc.c:850-937`）。
- `dpu_encoder_trigger_kickoff_pending()` 先 `clear_pending_flush`，再在 `phys == cur_master && is_cmd_mode && trigger_pending` 时调 `trigger_pending`（`dpu_encoder.c:1912,1918-1926`）。

### 3.1 `mode_set` 是 metadata-only

`dpu_encoder_virt_atomic_mode_set()`：

- 取 `num_pp`、`num_ctl`、`num_dsc`（`dpu_encoder.c:1202-1245`）；
- `phys->hw_pp` 赋值；
- `num_ctl == 1` 时 `phys->hw_ctl = to_dpu_hw_ctl(hw_ctl[0])`（`:1276-1280`）；
- `phys->cached_mode = crtc_state->adjusted_mode`（`:1298`）；
- 调 `phys->ops.atomic_mode_set`（`:1299-1300`）。

`dpu_encoder_phys_cmd_atomic_mode_set()` 只做：

```c
phys_enc->irq[INTR_IDX_CTL_START] = phys_enc->hw_ctl->caps->intr_start;
phys_enc->irq[INTR_IDX_PINGPONG] = phys_enc->hw_pp->caps->intr_done;
...
phys_enc->irq[INTR_IDX_UNDERRUN] = phys_enc->hw_intf->cap->intr_underrun;
```

（`dpu_encoder_phys_cmd.c:149-164`）。没有 `DPU_REG_READ/WRITE`。

`num_ctl=1` 的分支依据：

- `dpu_rm` 的 `has_legacy_ctls = core_major < 5`（`dpu_rm.c:56`）；SM8350 是 7.0，所以 false。
- `_dpu_rm_reserve_ctls()` 在 `!has_legacy_ctls` 时使用 single CTL，`needs_split_display=false`（`dpu_rm.c:439-451`）。
- CTL 匹配要求 `has_split_display == needs_split_display`；SM8350 `ctl[].features=0`，所以 `has_split_display=false`，第一个 CTL 匹配（`:463-470`）。
- 因此 `num_ctl=1`，`phys->hw_ctl=hw_ctl[0]`，日志 `ctl_id=1`（enum `CTL_0`）。

`num_phys=1` 的依据：

- 单 tile 时 `split_role = ENC_ROLE_SOLO`（`dpu_encoder.c:2740-2747`）；
- `dpu_encoder_virt_add_phys_encs` 对非 SLAVE 设置 `cur_master = enc`（`:2663-2666`）；
- 日志 `num_phys=1`。
- `is_cmd_mode=1` 来自 `msm_dsi_is_cmd_mode()`，即 `!(host_flags & MIPI_DSI_MODE_VIDEO)`（`dsi.c:8-12`）。

### 3.2 `wait_flush_pre` 的潜在 CTL read 为什么本次没发生

`wait_flush_pre` 调 `dpu_kms_wait_flush` → `dpu_encoder_wait_for_commit_done` → `dpu_encoder_phys_cmd_wait_for_commit_done`。后者会：

```c
if (phys_enc->hw_ctl->ops.is_started(phys_enc->hw_ctl))
    return dpu_encoder_phys_cmd_wait_for_tx_complete(phys_enc);
return _dpu_encoder_phys_cmd_wait_for_ctl_start(phys_enc);
```

`is_started()` 是 `DPU_REG_READ(CTL_START)`（`dpu_hw_ctl.c:119-122`）。如果它在 first commit 被调用，`CTL_PREPARE` 就不是第一个 CTL MMIO。

但本次 first commit：

- `dpu_kms_wait_for_commit_done()` 在遍历 encoder 时先检查 `encoder->crtc != crtc` 就 `continue`（`dpu_kms.c:524-533`）。
- 这里检查的是 **drm_encoder 的 legacy `encoder->crtc`**，它由
  `drm_atomic_helper_update_legacy_modeset_state()` 设置
  （`drm_atomic_helper.c:1406`；该函数在 `commit_modeset_disables()` 内、
  `drm_atomic_helper.c:1531` 调用），位于本次 `wait_flush_pre` 之后。
- `dpu_crtc_enable()`/`dpu_encoder_assign_crtc()` 设置的是 DPU 自己的
  `dpu_enc->crtc` 字段（`dpu_encoder.c:1547-1556`），不是上面 checked 的
  `drm_encoder->crtc`；而且 `dpu_crtc_enable()` 在 `modeset_enables`，更晚。
- 本次是首次 SETCRTC，之前没有 `update_legacy_modeset_state()`，所以
  `wait_flush_pre` 时 `encoder->crtc` 仍为 NULL，`dpu_kms_wait_for_commit_done()`
  跳过该 encoder，不读 `CTL_START`。
- 后续 commit 时，`encoder->crtc` 已经由前一次 `update_legacy_modeset_state()`
  设置，`wait_flush_pre` 才会通过 `is_started()` 读 `CTL_START`。
- 日志也显示 `wait_flush_pre` 在 `modeset_disables` 之前（`:475-477`）。

因此本次 `wait_flush_pre` 不读 CTL。**后续 commit 则会**：一旦 `encoder->crtc` 已设置，`wait_flush_pre` 会先读 `CTL_START`。这是本结论的边界。

### 3.3 runtime resume 的潜在 CTL read 为什么本次没发生

`dpu_kms_runtime_resume()` 调 `dpu_encoder_virt_runtime_resume()`（`dpu_kms.c:1540-1548`）。后者：

```c
if (!dpu_enc->enabled)
    goto out;
...
cur_master->ops.restore(...);  // dpu_encoder_phys_cmd_enable_helper -> setup_intf_cfg read/write
```

（`dpu_encoder.c:1349-1367`）。本次是 first enable，`dpu_enc->enabled=false`（`dpu_encoder_init` 里设为 false，`:2850`），且 `dpu_enc->enabled=true` 只在 `dpu_encoder_virt_atomic_enable()`（`modeset_enables`，`:1408-1410`）设置。日志在 `commit_planes` 前就停住，所以 `restore` 没跑，`setup_intf_cfg_v1` 的 CTL reads/writes 没发生。

### 3.4 verdict

**本次 first-enable commit 中，`CTL_PREPARE` 是第一个实际 kernel CTL MMIO。**  
它还是 **write**，不是 read：在该 commit 中没有先前的成功 CTL read 可作为“CTL 块可访问”的证据（`wait_flush_pre` 的 `is_started` read 被跳过，`clear_pending_flush` 无 read，trace read 被 skip）。

限定：

- 不是“boot 以来第一次硬件 CTL 访问”；bootloader/secure firmware 不在审计范围。
- 不是“所有 commit 都如此”；后续 commit 的 `wait_flush_pre` 会读 `CTL_START`。
- 若 encoder 已 enabled，runtime resume restore 会先做 `setup_intf_cfg_v1` 的 CTL reads/writes。
- vendor `sde_crtc.c` 缺失，不能证明 vendor 的 `trigger_kickoff_pending` 在完全相同的 atomic phase 被调用。

## 4. CTL ops：metadata vs actual MMIO

mainline `struct dpu_hw_ctl_ops` 见 `dpu_hw_ctl.h:65-278`。

| op | 类型 | 在本次 `CTL_PREPARE` 之前？ |
|---|---|---|
| `trigger_start` | write `CTL_START=0x1`；trace 时读 `CTL_FLUSH` | 否（在 `flush_commit` 的 kickoff） |
| `is_started` | read `CTL_START` | 首次 commit 否；后续 `wait_flush_pre` 会 |
| `trigger_pending` | write `CTL_PREPARE=0x1`；trace 时读 | **就是本次失败 op** |
| `clear_pending_flush` | metadata-only `memset` | 是（纯软件） |
| `get_pending_flush` | metadata-only | 否 |
| `update_pending_flush*`（wb/cwb/intf/periph/merge3d/sspp/mixer/dspp/dsc/cdm） | metadata-only | 否 |
| `trigger_flush`（v1） | 写 per-block flush + `CTL_FLUSH`；trace 时读 | 否（`flush_commit`） |
| `get_flush_register` | read `CTL_FLUSH` | 否（trace 被 skip） |
| `setup_intf_cfg`（v1） | 读 `CTL_INTF/WB/CWB/DSC/MERGE3D_ACTIVE`；写 `CTL_TOP` 和 active regs | 否（encoder enable / runtime restore） |
| `reset_intf_cfg`（v1） | 读/写 CTL active regs；清 blendstage/fetch | 否（disable/cleanup） |
| `reset` | 写 `CTL_SW_RESET`，poll 读 `CTL_SW_RESET` | 否（disable/error） |
| `wait_reset_status` | read `CTL_SW_RESET` | 否 |
| `clear_all_blendstages` | 写 `CTL_LAYER/EXT/EXT2/EXT3` + `CTL_FETCH_PIPE_ACTIVE` | 否（`_dpu_crtc_blend_setup`，在 trigger 之后） |
| `setup_blendstage` | 写 `CTL_LAYER/EXT/EXT2/EXT3/EXT4` | 否（同上） |
| `set_active_fetch_pipes` | 写 `CTL_FETCH_PIPE_ACTIVE` | 否（同上） |
| `set_active_pipes` | 写 `CTL_PIPE_ACTIVE` | 否（同上） |
| `set_active_lms` | 写 `CTL_LAYER_ACTIVE` | 否（同上） |

几个关键实现：

- `trigger_pending`: `dpu_hw_ctl.c:124-158`；`DPU_REG_WRITE(&ctx->hw, CTL_PREPARE, 0x1)`。
- `clear_pending_flush`: `:160-196`，只有 `memset` / mask 清零，没有 `DPU_REG_WRITE`。
- `trigger_start`: `:95-117`，写 `CTL_START`；trace read 被 skip 时没有 read。
- `trigger_flush` v1: `:212-250`，写 per-block flush + `CTL_FLUSH`。
- `setup_intf_cfg_v1`: `:654-708`，5 个 `DPU_REG_READ` + 多个 `DPU_REG_WRITE`。
- `setup_blendstage`: `:591-651`，写 `CTL_LAYER/EXT*`。
- `reset`: `:518-528`，写 `CTL_SW_RESET` 后 poll read。
- `dpu_reg_write`/`dpu_reg_read`: `dpu_hw_util.c:90-105`，分别是 `writel_relaxed` / `readl_relaxed`。

`_dpu_crtc_blend_setup()` 在 `dpu_crtc_atomic_begin()` 的 `trigger_kickoff_pending` 之后才执行（`dpu_crtc.c:884-916`），所以 `clear_all_blendstages`/`setup_blendstage`/`set_active_*` 不可能在 `CTL_PREPARE` 之前。

`dpu_encoder_phys_cmd_enable()` 的 `setup_intf_cfg` 在 `modeset_enables` 的 encoder enable，晚于 `commit_planes`（`dpu_encoder.c:1369-1414`；`dpu_encoder_phys_cmd.c:446-462`）。本次没到。

## 5. mainline SM8350 rev7 capability mask / `DPU_CTL_ACTIVE_CFG`

- `sm8350_mdss_ver = 7.0`（`dpu_7_0_sm8350.h:367-370`）；实机日志 `rev=7.0`。
- `sm8350_ctl[]` 的 6 个 entry 都没有 `.features` 初始化（`dpu_7_0_sm8350.h:38-64`），所以 `features = 0`。
- mainline `dpu_hw_catalog.h:88-93` 只定义 `DPU_CTL_SPLIT_DISPLAY = 0x1`；SM8350 未设置。
- `dpu_rm.c:56`：`has_legacy_ctls = core_major < 5`；7.0 → false。
- `dpu_rm.c:439-451`：非 legacy 时 `num_ctls=1`，`needs_split_display=false`。
- `dpu_rm.c:463-470`：`has_split_display = features & DPU_CTL_SPLIT_DISPLAY`；features=0 → false，匹配 single CTL。
- mainline **没有 `DPU_CTL_ACTIVE_CFG`**；grep 只在 vendor 找到 `SDE_CTL_ACTIVE_CFG`。mainline 用 `core_major_ver >= 5` 选择 v1 的 `trigger_flush`/`setup_intf_cfg`/`reset_intf_cfg`/update masks（`dpu_hw_ctl.c:908-932`）。
- `trigger_pending` 在 `dpu_hw_ctl_init()` 中无条件赋值（`:939`），不依赖 `features` 或 ACTIVE_CFG。
- `is_started`、`clear_pending_flush`、`trigger_start`、`trigger_flush`、`setup_intf_cfg` 也都无条件/按 major 赋值；rev7 上都有。
- `struct dpu_hw_ctl` 自己没有 feature 字段；`caps->features` 只在 `dpu_rm` 用于 split-display 匹配（`dpu_rm.c:464-470`）。`mixer_hw_caps->features` 只在 `setup_blendstage` 里用于 `DPU_MIXER_SOURCESPLIT` 的 pipes-per-stage 判断（`dpu_hw_ctl.c:605-609`），不是 CTL 的 ACTIVE_CFG。

因此：**mainline rev7 的 CTL feature mask 是 0；`trigger_pending` 对 rev7 适用；ACTIVE_CFG 不是 mainline 的判据。**

## 6. vendor reference 的 caps / trigger_pending 是否真正对等

vendor reference 是 OnePlusOSS SM8350 公开文件，不是 Meizu 精确源码。必须区分“常量相同”和“调用条件等价”。

### 6.1 caps

stock FDT（本地 captured Meizu）：

- `qcom,sde-ctl-off = <0x16000 0x17000 0x18000 0x19000 0x1a000 0x1b000>`（`stock-live-fdt.dts:23670`）。
- `qcom,sde-ctl-size = <0x1e8>`（`:23671`）。
- `qcom,sde-ctl-display-pref = "primary", "none", ...`（`:23672`）。

vendor parser（`sde_hw_catalog.c:1906-1934`）：

- `ctl->base`/`len` 来自 DT；
- `id = CTL_0 + i`；
- `primary` 设置 `SDE_CTL_PRIMARY_PREF`；
- 对 `!IS_SDE_CTL_REV_100` 设置 `SDE_CTL_SPLIT_DISPLAY`；
- 对 `IS_SDE_CTL_REV_100` 设置 `SDE_CTL_ACTIVE_CFG`；
- 对 `i < MAX_PP_SPLIT_DISPLAY_CTL` 设置 `SDE_CTL_PINGPONG_SPLIT`；
- `hwversion major >= 700` 设置 `SDE_CTL_UNIFIED_DSPP_FLUSH`。

vendor LAHAINA 分支（`sde_hw_catalog.c:4737-4749`）设置 `ctl_rev = SDE_CTL_CFG_VERSION_1_0_0`。如果 stock SM8350 使用该分支（这是 vendor 文件的 target 分支名；本地文件没有把 marketing name 写成字符串），则 parser 对 `IS_SDE_CTL_REV_100` 设置 `SDE_CTL_ACTIVE_CFG`。注意 `SDE_CTL_SPLIT_DISPLAY` 的 set 条件是 `!IS_SDE_CTL_REV_100`，所以 REV_100 反而**不**设置 split-display。mainline SM8350 的 CTL `features=0`，没有 ACTIVE_CFG 符号，只按 `mdss_ver` 选择 ops；两者在 CTL feature mask 上不能逐 bit 对齐，但在“trigger_pending 无条件可用”这一点上一致。  
注意：`sde_hw_catalog.h` 缺失，`IS_SDE_CTL_REV_100` 和 `SDE_CTL_CFG_VERSION_1_0_0` 的具体数值不能本地核实；这里只按 vendor 代码的命名/分支关系描述，不把 bit 值当成已证明事实。

结论：vendor caps 与 mainline **不是 bit-for-bit 相同**：

- vendor 有 `SDE_CTL_ACTIVE_CFG`、`SDE_CTL_PRIMARY_PREF`、`SDE_CTL_PINGPONG_SPLIT`、可能 `SDE_CTL_UNIFIED_DSPP_FLUSH`；
- mainline `dpu_ctl_cfg` 没有 primary-pref 字段，只按 catalog 顺序取第一个 CTL；SM8350 的 CTL `features=0`，没有 ACTIVE_CFG 这个符号，只按 `mdss_ver` 选择 ops；
- 但 `trigger_pending` 的赋值和 `CTL_PREPARE` 写入本身不受这些差异影响。

### 6.2 `trigger_pending` 赋值与写入

vendor：

- `_setup_ctl_ops()` 在 `if (cap & BIT(SDE_CTL_ACTIVE_CFG))` 之外无条件设置 `ops->trigger_pending = sde_hw_ctl_trigger_pending`（`sde_hw_ctl.c:1367-1371`）。
- `sde_hw_ctl_trigger_pending()`：`SDE_REG_WRITE(&ctx->hw, CTL_PREPARE, 0x1)`（`:341-348`）。
- `CTL_PREPARE` 偏移 `0x0d0`（`:24`）。

mainline：

- `c->ops.trigger_pending = dpu_hw_ctl_trigger_pending` 无条件（`dpu_hw_ctl.c:939`）。
- `DPU_REG_WRITE(&ctx->hw, CTL_PREPARE, 0x1)`（`:149-158`）。
- `CTL_PREPARE` 偏移 `0x0d0`（`:29`）。

所以“写入的 offset/value”相同，“ops 存在性”也都不依赖 ACTIVE_CFG。但 vendor `SDE_REG_WRITE` 宏缺失，不能证明 store 语义完全相同。

### 6.3 调用条件：不等价

mainline caller：

```c
if ((phys == dpu_enc->cur_master) &&
    disp_info->is_cmd_mode &&
    ctl->ops.trigger_pending)
    ctl->ops.trigger_pending(ctl);
```

（`dpu_encoder.c:1918-1926`）

vendor caller：

```c
if (phys && phys->hw_ctl && (phys == sde_enc->cur_master) &&
    sde_encoder_check_curr_mode(drm_enc, MSM_DISPLAY_CMD_MODE)) {
    ctl = phys->hw_ctl;
    if (ctl->ops.trigger_pending)
        ctl->ops.trigger_pending(ctl);
}
```

（`sde_encoder.c:3814-3821`）

本次日志 `cmd=1`、`num_phys=1`，且唯一的 phys 就是 `cur_master`，所以 mainline 条件为 true，`trigger_pending` 确实被调用（`trigger before` 后接 `CTL_PREPARE write before`）。这只是 mainline 侧的事实，不是 vendor 等价证明。

差异：

1. mainline 用静态 `disp_info->is_cmd_mode`（在 encoder init 时由 `msm_dsi_is_cmd_mode()` 设置，`dsi.c:8-12`）。
2. vendor 用动态 `disp_info->curr_panel_mode == MSM_DISPLAY_CMD_MODE`（`sde_encoder_check_curr_mode()`，`sde_encoder.c:3782-3796`）。
3. vendor 在 `sde_encoder_virt_mode_switch()` 里设置 `curr_panel_mode`（`sde_encoder.c:2115-2118`），但本地代码看起来把 `INTF_MODE_CMD` 映射成 `MSM_DISPLAY_VIDEO_MODE`、把 `INTF_MODE_VIDEO` 映射成 `MSM_DISPLAY_CMD_MODE`。如果按字面理解，`INTF_MODE_CMD` 会让
   `sde_encoder_check_curr_mode(..., MSM_DISPLAY_CMD_MODE)` 为 false，vendor 在该路径就**不会**调用 `trigger_pending`；但若 `MSM_DISPLAY_*` 枚举与 `INTF_MODE_*` 名称相反，结论又不同。本地没有 `MSM_DISPLAY_*` 定义，无法判断是反转还是名称不同。不能选边。
4. vendor 没有在 `sde_encoder_trigger_kickoff_pending()` 内调 `clear_pending_flush`；它在 `sde_encoder_prepare_commit()` 里清，而且有 `idle_pc_restore` guard（`sde_encoder.c:4420-4429`）。mainline 在 `trigger_kickoff_pending()` 内无条件清（`dpu_encoder.c:1912`）。两者都是 metadata-only，但时机/guard 不同。
5. vendor 的 `sde_crtc.c` 不在本地，无法证明 `sde_encoder_trigger_kickoff_pending()` 在 atomic_begin 的同一位置被调用。

因此：**不能宣称 vendor 与 mainline 的 `trigger_pending` 调用条件“真正对等”**。常量、offset、写入值相同；call-site 语义未证明等价，且 vendor 的动态 `curr_panel_mode` 映射在本地看起来可疑。这是一个明确的“不足/未证明”，不是“已对等”。

## 7. 缺失文件

本地 vendor reference 缺：

- `sde_hw_catalog.h`（`sde_ctl_cfg`、`SDE_CTL_*`、`SDE_CTL_CFG_VERSION_1_0_0` 定义）；
- `sde_hw_mdss.h`（vendor enum）；
- `sde_hwio.h`（`SDE_REG_WRITE`/`SDE_REG_READ` 宏）；
- `sde_dbg.h`、`sde_reg_dma.h`；
- `sde_crtc.c`（`sde_encoder_trigger_kickoff_pending` 的调用点）；
- vendor `msm_display.h`/uapi（`MSM_DISPLAY_CMD_MODE` / `MSM_DISPLAY_VIDEO_MODE`）。

`build/stock-takeover-reference-01/sde_encoder.h` 存在，但 `struct msm_display_info` 的定义不在本地。  
这些缺失意味着：vendor `SDE_REG_WRITE` 的精确语义、vendor feature bit 数值、vendor call-site 上下文和 `curr_panel_mode` 枚举值都不能本地核实。**不编造。**

## 8. module-only instrumentation（先报告不能实现）

本轮不能实现纯 module instrumentation：

- 这些函数是 DPU 静态函数；当前 Image `CONFIG_KPROBES` not set、`CONFIG_FTRACE` not set，没有可用的 kprobe/ftrace hook。
- 没有 exported hook 可以直接包住 `dpu_encoder_trigger_kickoff_pending()` / `dpu_hw_ctl_trigger_pending()` / `dpu_encoder_phys_cmd_atomic_mode_set()`。
- 因此 loadable module 无法在不重建 Image/不加 kprobe 的前提下插入这些 metadata 日志。

如果后续允许改 Image（或允许 kprobe），推荐的**仅 metadata、无寄存器 read** 位置：

1. `dpu_encoder_virt_atomic_mode_set()`：
   - `drm_enc->base.id`、`num_pp/num_ctl/num_dsc`；
   - 每个 phys 的 index、`hw_pp->idx`、`hw_ctl->idx`、`hw_ctl->caps->base/len`；
   - `disp_info->is_cmd_mode`、`cur_master == phys`、`split_role`、`enable_state`。
2. `dpu_encoder_phys_cmd_atomic_mode_set()`：
   - `hw_ctl->idx`、`caps->intr_start`、`hw_pp->idx`。
3. `dpu_encoder_trigger_kickoff_pending()`：
   - `phys == cur_master`、`is_cmd_mode`、`split_role`、`enable_state`；
   - `ctl->ops.trigger_pending` 是否存在、`ctl->idx`、`caps->base/len`。
4. `dpu_hw_ctl_trigger_pending()`：
   - `ctx->idx`、`ctx->caps->base/len`、`ctx->mdss_ver`、`pending_flush_mask`；
   - `ops.trigger_pending` 存在性。
5. `dpu_crtc_atomic_begin()`：
   - `cstate->num_mixers`、`crtc->state->encoder_mask`、`crtc->state->enable`。

这些都不需要新增寄存器 read，也不会把“无 after”变成“有 after”。它们只能确认分支是否如本审计推断。

## 9. 事实 / 假设 / 局限

### 事实

- inventory：pstore console 39929 字节，无 dmesg；running.config 与 host 一致；chosen 只有 bootargs/name；无 watchdog/nvmem/resetreason；无新 modeset。
- 最新分支：pp=2、ctl=1、dsc=2、num_phys=1、cmd=1、crtc89、num_mixers=2。
- 日志 `M2181_CTL: init id=1 base=0x15000 len=0x1e8 rev=7.0`；`CTL_0 = 1`。
- `mode_set` 与 `phys_cmd atomic_mode_set` 是 metadata-only。
- `clear_pending_flush` 是 metadata-only；`trigger_pending` 写 CTL_PREPARE=0x1。
- 本次 first-enable commit 的 `wait_flush_pre` 不读 CTL，因为 `encoder->crtc` 尚未由 `update_legacy_modeset_state()`（在 `modeset_disables` 内）赋值。
- mainline SM8350 CTL features=0；无 `DPU_CTL_ACTIVE_CFG`；`trigger_pending` 无条件赋值。
- vendor LAHAINA `ctl_rev=1.0.0` → ACTIVE_CFG；`trigger_pending` 无条件赋值；caller 用动态 `curr_panel_mode`，与 mainline 不文本等价。
- vendor `SDE_REG_WRITE` 宏和 `sde_crtc.c` 调用点缺失。

### 假设

- “首次 SETCRTC 前没有别的 encoder assign”是事实链推断，日志也支持；没有逐事件证明每个 DRM 内部指针。
- LAHAINA 分支对应 stock SM8350；vendor 文件没有写 marketing name。
- vendor `_ctl_offset()` 的 `base_off + blk_off` 是最终物理基址；`SDE_REG_WRITE` 宏缺失，不能 100% 证明。
- 后续 commit 的 `wait_flush_pre` 会读 CTL_START：这是从 `is_started()` 和 `encoder->crtc` 赋值路径推出，尚未在后续实机日志中直接观察。

### 局限

- 本审计只定位 first CTL MMIO；**不证明 CTL 可访问**，不证明 bus stall，不证明 SError，不证明根因。
- **无 panic 不等于没有 fault**；没有 log 只说明 kernel 没有留下可读记录。
- 没有硬件访问、没有 readback、没有 SCM、没有新 MMIO。
- vendor reference 不是 Meizu 精确源码；缺失文件不能靠猜补。
- 不重跑任何负实验，不建议组合 skip/reset/high regbus/GDSC/UBWC。

## 10. 参考

- `build/display-reset-inventory-live-01/pstore-records.txt:1-8`
- `build/display-reset-inventory-live-01/inventory.txt:1-30`
- `build/display-reset-inventory-live-01/config-report.json`
- `build/mdss-ubwc-skip-live-01/post-test-ramoops.txt:401-407,475-499`
- `build/mdss-ubwc-skip-live-01/setup-result.txt`
- `sources/linux-6.18/drivers/gpu/drm/msm/msm_atomic.c:276-290`
- `sources/linux-6.18/drivers/gpu/drm/drm_atomic_helper.c:1397-1407,1499-1504,1526-1535,1682-1692`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c:759-789,850-937,1120-1163,1306-1342,1547-1619`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c:1152-1306,1349-1367,1818-1864,1871-1932,2142-2176,2663-2666`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_cmd.c:49-85,149-164,446-462,677-688`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:505-548,1410,1508-1552`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.c:26-30,95-122,124-196,212-274,500-564,591-651,654-708,743-819,821-870,882-964`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.h:65-278,297-320`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_util.c:88-105`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.h:88-93,383-393`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h:155-163`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c:56,439-470`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_7_0_sm8350.h:38-64,367-370`
- `sources/linux-6.18/drivers/gpu/drm/msm/dsi/dsi.c:8-12`
- `sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2782-2786`
- `build/stock-ctl-reference-01/stock-live-fdt.dts:23668-23672`
- `build/stock-ctl-reference-01/stock-mdss-node.txt:1-12`
- `build/stock-ctl-reference-01/sde_encoder.c:2115-2118,3782-3796,3798-3824,4420-4429`
- `build/stock-ctl-reference-01/sde_hw_ctl.c:24,276-293,341-348,1340-1371,1405-1425`
- `build/stock-ctl-reference-01/sde_hw_catalog.c:1906-1934,4737-4749`
- `build/stock-takeover-reference-01/sde_kms.c:4211-4224`
- `build/stock-takeover-reference-01/sde_encoder.h:337-342`

本审计产物：

- `build/first-ctl-access-audit-01/README.md`
- `build/first-ctl-access-audit-01/branch-trace.md`
- `build/first-ctl-access-audit-01/summary.json`
- `build/first-ctl-access-audit-01/evidence.md`
- `build/first-ctl-access-audit-01/missing-files.txt`
