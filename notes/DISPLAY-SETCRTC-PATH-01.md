# DISPLAY-SETCRTC-PATH-01

只读源码分析。未改源码、未编译、未运行设备、未访问手机/网络/sudo。
分析对象：`sources/linux-6.18`，运行 Image `f6615f48`；持久片段来自
`build/kms-light-live-02/post-test-ramoops.txt`。

## 0. 结论边界

持久日志最后一条：

```text
3670.254374 M2181_KMS stage SETCRTC enable crtc89 connector34 fb91 mode1080x2400@60
```

这条是**用户态在调用 `DRM_IOCTL_MODE_SETCRTC` 之前**写下的 stage 标记，不是
内核 SETCRTC 完成标记，也不能证明 ioctl 已经进入 `drm_mode_setcrtc()`。

没有后续 `M2181_DSI_HOST`、`M2181_DSI_PHY: enable` 或 `M2181_PANEL: prepare`
标记，只能说明：在现有日志未丢失的前提下，没有记录到这些路径的入口/阶段。
它不能单独证明：

- DPU/DSI 硬件已经损坏；
- SETCRTC ioctl 已经进入内核；
- atomic check 或 atomic commit 已经开始；
- 面板 `allow_power`、DSI bridge、PHY 或 panel prepare 已被执行；
- 重启由某个具体 CCF/RPMh/IOMMU/MMIO 操作触发；
- 最后一条日志就是重启前实际最后一条（kmsg 可能丢失/截断）。

无 panic 只能说明本次持久片段中没有 panic 记录；重启机制、watchdog、热/
电源事件或 uninterruptible 等待都未被这份片段证明。

## 1. 调用链与顺序

### 1.1 SETCRTC 用户态入口到 atomic commit

| 顺序 | 源码位置 | 作用 |
|---|---|---|
| 1 | `drivers/gpu/drm/drm_crtc.c:692` `drm_mode_setcrtc()` | ioctl 处理入口；查找 CRTC/connector/fb、转换 mode |
| 2 | `drivers/gpu/drm/drm_crtc.c:730` `DRM_MODESET_LOCK_ALL_BEGIN` | 获取 modeset 锁；可能与其它 DRM client 竞争 |
| 3 | `drivers/gpu/drm/drm_crtc.c:868-869` | atomic 驱动调用 `crtc->funcs->set_config(&set, &ctx)` |
| 4 | `drivers/gpu/drm/drm_atomic_helper.c:3413` `drm_atomic_helper_set_config()` | 分配 state，`__drm_atomic_helper_set_config()`，处理 conflicting encoders |
| 5 | `drivers/gpu/drm/drm_atomic_helper.c:3433` | 调用 `drm_atomic_commit(state)` |
| 6 | `drivers/gpu/drm/drm_atomic.c:1562` `drm_atomic_commit()` | 先 `drm_atomic_check_only()`，再 `config->funcs->atomic_commit()` |
| 7 | `drivers/gpu/drm/msm/msm_kms.c:30-33` | MSM 的 `atomic_check = msm_atomic_check`，`atomic_commit = drm_atomic_helper_commit` |
| 8 | `drivers/gpu/drm/msm/msm_atomic.c:184` `msm_atomic_check()` | MSM atomic check；最后进入 `drm_atomic_helper_check()` |
| 9 | `drivers/gpu/drm/drm_atomic_helper.c:822` `mode_valid()` | 检查路径会调用 encoder/bridge/CRTC `mode_valid` |
| 10 | `drivers/gpu/drm/msm/dsi/dsi_manager.c:405` `dsi_mgr_bridge_mode_valid()` | DSI bridge mode_valid；含 `dev_pm_opp_find_freq_ceil()`（OPP/CCF 查询） |

### 1.2 prepare planes 与 IOMMU

| 顺序 | 源码位置 | 作用 |
|---|---|---|
| 11 | `drivers/gpu/drm/drm_atomic_helper.c:2166` `drm_atomic_helper_commit()` | 同步 commit 准备 |
| 12 | `drivers/gpu/drm/drm_atomic_helper.c:2189` `drm_atomic_helper_prepare_planes()` | 在 commit tail 之前准备 plane/fb |
| 13 | `drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c:646` `dpu_plane_prepare_fb()` | fence prepare，然后准备 MSM framebuffer |
| 14 | `drivers/gpu/drm/msm/msm_fb.c:79/94` `msm_framebuffer_prepare()` | 调用 `msm_gem_get_and_pin_iova()` |
| 15 | `drivers/gpu/drm/msm/msm_gem.c:593` / `:499-511` | IOMMU/VMA pin + map；可能分配/固定 pages，触发 IOMMU 映射 |
| 16 | `drivers/gpu/drm/drm_atomic_helper.c:2194` | 等 fence |
| 17 | `drivers/gpu/drm/drm_atomic_helper.c:2205` | swap state |
| 18 | `drivers/gpu/drm/drm_atomic_helper.c:2233` | 同步进入 `commit_tail()` |

这里的 IOMMU pin/map 发生在 commit tail 和 DSI bridge **之前**。ADDFB2 完成
不代表这次提交所需的 IOVA 已经成功 pin；不能把 ADDFB2 成功当作 commit 的
IOMMU 阶段已验证。

### 1.3 MSM commit tail：PM resume 与 DPU planes

`drivers/gpu/drm/msm/msm_atomic.c:213` `msm_atomic_commit_tail()`：

| 顺序 | 源码位置 | 作用/可能的副作用 |
|---|---|---|
| 19 | `:224` `kms->funcs->enable_commit(kms)` | DPU 的 `dpu_kms_enable_commit()` |
| 20 | `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:438-442` | `pm_runtime_get_sync(&dpu_kms->pdev->dev)`；可能触发 DPU runtime resume |
| 21 | `dpu_kms.c:1474` `dpu_runtime_resume()` | `:1485` `clk_bulk_prepare_enable()`（CCF）；`:1491` `dpu_vbif_init_memtypes()`（MMIO）；`:1493` encoder runtime resume |
| 22 | `msm_atomic.c:232` `wait_flush` | 等前一次 commit/flush；可能有硬件等待 |
| 23 | `msm_atomic.c:241-242` | `prepare_commit` 若存在；当前 DPU `msm_kms_funcs` 未见 `.prepare_commit` |
| 24 | `msm_atomic.c:247` | `drm_atomic_helper_commit_modeset_disables()`；首次 enable 通常无旧输出，但仍是路径 |
| 25 | `msm_atomic.c:248` | `drm_atomic_helper_commit_planes()`，**早于 DSI bridge pre_enable** |
| 26 | `drm_atomic_helper.c:2894-2981` | 依次调用 CRTC `atomic_begin`、plane `atomic_update`、CRTC `atomic_flush` |
| 27 | `dpu_crtc.c:849` `dpu_crtc_atomic_begin()` | mixer/blend/CP blocks 设置；MMIO |
| 28 | `dpu_plane.c:1511` `dpu_plane_atomic_update()` / `:1437` `dpu_plane_sspp_atomic_update()` | SSPP/source address/format/QoS 设置；MMIO，使用已 pin 的 IOVA |
| 29 | `dpu_crtc.c:890` `dpu_crtc_atomic_flush()` | `:933` `dpu_core_perf_crtc_update()`；`:940-944` `dpu_plane_flush()` |
| 30 | `dpu_core_perf.c:315` | `:377-383` `icc_set_bw()`（interconnect/RPMh 类投票）；`:390-402` `dev_pm_opp_set_rate()`（CCF） |

因此，**DPU 的 CCF/RPMh/IOMMU/MMIO 相关动作可以在 DSI bridge 之前发生**。
如果卡在任何这些阶段，当前日志不会出现 DSI marker。

### 1.4 modeset enables：DSI bridge 与 DPU 的真正 enable 顺序

`drivers/gpu/drm/msm/msm_atomic.c:249` 进入
`drm_atomic_helper_commit_modeset_enables()`（`drm_atomic_helper.c:1682`）：

```text
encoder_bridge_pre_enable()   // :1685
crtc_enable()                 // :1687
encoder_bridge_enable()       // :1689
```

- `encoder_bridge_pre_enable()`（`drm_atomic_helper.c:1560`）调用
  `drm_atomic_bridge_chain_pre_enable()`（`drm_bridge.c:823`）。
- panel bridge 设置了 `pre_enable_prev_first`：
  - `panel-meizu-m2181.c:326` `ctx->panel.prepare_prev_first = true`
  - `bridge/panel.c:302` 把它映射到 panel bridge 的
    `pre_enable_prev_first`
  - 因此 DSI bridge 的 pre_enable 在 panel bridge 的
    `panel_bridge_atomic_pre_enable()`（`bridge/panel.c:113`）之前，
    而后者才调用 `drm_panel_prepare()`（`:129`）。
- `crtc_enable()`（`drm_atomic_helper.c:1593`）之后才调用
  `dpu_crtc_enable()`（`dpu_crtc.c:1217`）。
- `encoder_bridge_enable()`（`drm_atomic_helper.c:1624`）之后才调用
  `dpu_encoder_virt_atomic_enable()`（`dpu_encoder.c:1330`）。

DSI bridge pre_enable 内部顺序：

| 顺序 | 源码位置 | 阶段 |
|---|---|---|
| 31 | `dsi_manager.c:278` `dsi_mgr_bridge_pre_enable()` | bridge 入口（当前只有 DBG，无 dev_info 标记） |
| 32 | `dsi_manager.c:293` -> `:211` `dsi_mgr_bridge_power_on()` | 先 PHY，后 host |
| 33 | `dsi_manager.c:223` -> `:136` `dsi_mgr_phy_enable()` | `:166` `msm_dsi_host_reset_phy()`，然后 `:167` `enable_phy()` |
| 34 | `dsi_host.c:2320` `msm_dsi_host_reset_phy()` | 现有 `M2181_DSI_HOST: reset_phy attempt...` 之前 |
| 35 | `dsi_manager.c:132` -> `phy/dsi_phy.c:802` `msm_dsi_phy_enable()` | 现有 PM/supplies/PHY HW/PLL restore 日志 |
| 36 | `dsi_manager.c:227` -> `dsi_host.c:2433` `msm_dsi_host_power_on()` | 现有 supplies/runtime/link clocks/timing/reset/control 日志 |
| 37 | `dsi_manager.c:299` -> `dsi_host.c:2382` `msm_dsi_host_enable()` | DSI op mode 设置 |
| 38 | `dsi_manager.c:313` | bridge pre_enable 返回 |
| 39 | `bridge/panel.c:113/129` -> `panel-meizu-m2181.c:145` `meizu_prepare()` | 只有 DSI pre_enable 返回后，panel bridge 才 prepare |

注意：当前 `dsi_mgr_bridge_pre_enable()` 只有 `DBG()`，没有 `dev_info`。
所以“没有 DSI marker”并不能区分“从未进入 bridge”与“进入 bridge 后卡在
PHY/host 内第一个现有 dev_info 之前”。

## 2. 建议的 M2181 日志插入点

要求：只加 `dev_info`，M2181 限定，记录 id/ret/阶段，不打印指针/像素/大块
数据，不改任何控制流、返回值、延迟、电源或清理。

### 2.1 最小高价值集合（优先）

| # | 文件:行 | 建议标记（核心内容） | 理由 |
|---|---|---|---|
| 1 | `drm_crtc.c:692` | `M2181_KMS: SETCRTC enter` | 证明 ioctl 已进入，而不是只到用户态 stage |
| 2 | `drm_crtc.c:730` 后 | `M2181_KMS: SETCRTC locks acquired` | 区分 modeset 锁等待 |
| 3 | `drm_crtc.c:868` 前 / `:873` out | `M2181_KMS: set_config call` / `ret=%d` | 证明进入/返回 atomic set_config |
| 4 | `msm_atomic.c:184` / `:210` | `M2181_KMS: atomic_check enter` / `ret=%d` | 证明进入 MSM atomic check 并返回 |
| 5 | `msm_atomic.c:213` | `M2181_KMS: commit_tail enter` | 证明到达 MSM commit tail |
| 6 | `msm_atomic.c:224` 后 | `M2181_KMS: enable_commit done` | 跨过 DPU PM resume |
| 7 | `msm_atomic.c:248` 前/后 | `M2181_KMS: commit_planes begin/done` | 跨过 DPU plane/mixer/perf/MMIO |
| 8 | `msm_atomic.c:249` 前/后 | `M2181_KMS: modeset_enables begin/done` | 跨过 DSI bridge/DPU enable |
| 9 | `dpu_kms.c:441` 前/后 | `M2181_KMS: dpu pm_get begin/ret=%d` | PM resume/RPMh/CCF/MMIO 边界 |
| 10 | `msm_fb.c:94` 前/后 | `M2181_KMS: fb iova pin begin/ret=%d` | IOMMU pin/map 边界 |
| 11 | `dsi_manager.c:278` | `M2181_KMS: dsi bridge pre_enable enter` | 首个 DSI bridge 入口标记 |
| 12 | `dsi_manager.c:293` 后 | `M2181_KMS: dsi bridge power_on done` | 跨过 PHY + host power_on |
| 13 | `dsi_manager.c:299` 后 | `M2181_KMS: dsi host enable done` | 跨过 host enable |
| 14 | `dsi_manager.c:313` | `M2181_KMS: dsi bridge pre_enable done` | 证明 DSI 完成，下一步 panel prepare |

这组日志能回答：

- SETCRTC ioctl 是否进入；
- 是否卡在 modeset 锁；
- 是否进入 atomic check/commit；
- 是否跨过 IOMMU pin、DPU PM、DPU planes；
- 是否到达 DSI bridge、PHY/host、panel prepare。

### 2.2 若最小集合把问题定位到某一区段，再按需增加

| 区域 | 文件:行 | 建议标记 | 用途 |
|---|---|---|---|
| DPU runtime resume | `dpu_kms.c:1485/1491/1493` | `clk_enable done` / `vbif_init done` / `encoder_resume done` | 区分 CCF、VBIF MMIO、encoder restore |
| DPU plane/mixer | `dpu_crtc.c:849`；`dpu_crtc.c:890`；`dpu_plane.c:1511` | begin/enter, flush/enter, plane update/enter 及 done | 区分 mixer、SSPP、flush/perf |
| DPU perf | `dpu_core_perf.c:378/398` | `icc_set_bw ret=%d` / `opp_set_rate ret=%d` | 区分 interconnect/RPMh 与 CCF/OPP |
| DSI bridge/PHY 拆分 | `dsi_manager.c:223/227` | before/after `dsi_mgr_phy_enable` / `msm_dsi_host_power_on` ret | 区分 PHY 与 host |
| DSI mode_valid/OPP | `dsi_manager.c:405` | enter/ret | 原子 check 的 OPP/CCF 查询 |
| framebuffer fence | `dpu_plane.c:646/664` | before/after `drm_gem_plane_helper_prepare_fb` | 区分 fence 等待与 IOMMU |
| panel bridge | `bridge/panel.c:113/129` | enter / before `drm_panel_prepare` | 如果 DSI bridge 已完成但无 panel prepare |

## 3. 现有日志能证明/不能证明什么

现有 M2181 日志：

- `dsi_host.c:2328` `reset_phy attempt`；
- `phy/dsi_phy.c:817` `enable attempt, PM`；
- `dsi_host.c:2453` `power_on attempt, supplies`；
- `panel-meizu-m2181.c:151` `prepare attempt`；
- panel 命令/供电/复位日志。

本次片段没有出现其中任何一条。可能解释：

1. 尚未到达 DSI bridge pre_enable / reset_phy；
2. 已到达 bridge，但在 reset_phy 之前卡住（当前 bridge 入口无 dev_info）；
3. 日志在重启/掉电前丢失或 kmsg 未持久化；
4. 更早的 SETCRTC/atomic check/IOMMU/DPU plane 阶段卡住。

不能仅凭“最后一条是 SETCRTC”就宣布 DPU 或 DSI 硬件故障。

## 4. 仍未证实的状态

- SETCRTC ioctl 是否已从用户态进入内核。
- modeset 锁是否获取成功。
- `msm_atomic_check()` 是否进入、是否通过。
- `dsi_mgr_bridge_mode_valid()` / OPP 查询是否被调用。
- `drm_atomic_helper_prepare_planes()` 是否完成；IOMMU pin/map 是否成功。
- DPU `pm_runtime_get_sync()` / `dpu_runtime_resume()` 是否完成。
- DPU `commit_planes`、CFF/MMIO、icc/OPP 投票是否完成。
- DSI bridge pre_enable 是否进入；PHY/host reset、power_on 是否开始。
- 本次运行 `allow_power` 的实际值；即使为 0，也只能在 panel prepare 到达后
  才会出现拒绝日志。
- 重启机制（watchdog/thermal/PMIC/panic/uninterruptible hang）与最后一条
  日志是否真的最后产生。
- pstore 是否完整保留了重启前所有 kmsg 记录。

## 5. 建议的下一步代码任务边界

- 只增加上表最小集合的 `dev_info`；不改变任何函数返回、错误处理、电源、
  delay、reset、clock、IOMMU 或 modeset 行为。
- 所有通用 DRM/DPU 路径日志必须 `of_machine_is_compatible("meizu,m2181")`
  限定；panel 驱动本身已限定于 Meizu panel。
- 日志使用固定短语 `M2181_KMS`/`M2181_DSI_*`，附 id/ret/阶段，不打印指针、
  framebuffer 内容或大块数据。
- 先跑 host 编译/现有 mock；不编译完整内核、不碰设备。
- 若最小集合仍无法定位，再按 2.2 增加局部日志，而不是一次性铺满所有函数。

## 6. 关键源码索引

```text
drivers/gpu/drm/drm_crtc.c:692,730,868-869
drivers/gpu/drm/drm_atomic_helper.c:1560,1562,1682-1692,2166,2189,2205,2233,
  2736,2894-2981,3413,3433
drivers/gpu/drm/drm_atomic.c:1562-1577
drivers/gpu/drm/drm_bridge.c:823-865
drivers/gpu/drm/bridge/panel.c:113-129,302
drivers/gpu/drm/msm/msm_atomic.c:184-210,213-249,304-323
drivers/gpu/drm/msm/msm_kms.c:30-33
drivers/gpu/drm/msm/msm_fb.c:79-99
drivers/gpu/drm/msm/msm_gem.c:499-511,593-597
drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:438-448,1079-1085,1474-1497
drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c:849-947,1217-1253
drivers/gpu/drm/msm/disp/dpu1/dpu_plane.c:646-673,1437-1527
drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c:1330-1375
drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c:315-408
drivers/gpu/drm/msm/dsi/dsi_manager.c:136-175,211-259,278-319,405-434
drivers/gpu/drm/msm/dsi/dsi_host.c:2320-2341,2382-2400,2433-2532
drivers/gpu/drm/msm/dsi/phy/dsi_phy.c:802-873
drivers/gpu/drm/panel/panel-meizu-m2181.c:145-230,326
```

未运行任何设备命令，未编译内核，未改任何现有源码。
