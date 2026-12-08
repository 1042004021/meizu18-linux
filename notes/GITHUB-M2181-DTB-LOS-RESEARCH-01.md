# GITHUB-M2181-DTB-LOS-RESEARCH-01

日期：2026-11-24  
范围：公开、只读网络研究 + 本地只读解析。未改现有 kernel/DT/tools；未访问手机/adb/fastboot/串口；未 sudo；未刷写；未执行任何下载来的 loader/脚本。主智能体仍是唯一实机操作者。

产物目录：`build/github-m2181-dtb-los-research-01/`  
产物清单与哈希：该目录 `README.md`、`SHA256SUMS`、`refs/meta/sources.json`。

## 0. 结论摘要

1. **确实有人提取了 M2181 官方固件的 DTB/DTBO，但不是 Meizu 官方 GitHub**。来源是第三方仓库 `baizhi958216/android_device_meizu_prebuilt_m2181` 的 `Flyme9.3.0.0A` 分支：`dtb` 1,419,704 B、`dtbo.img` 25,165,824 B、`kernel` 44,001,792 B。提交 `c46192af...` 明确写的是 “Update from Flyme9.3.0.0A”，并带官方指纹 `meizu/meizu_18_CN/meizu18:11/RKQ1.210715.001/1652413568:user/release-keys`。
2. 这个 `dtb` 是 **4 个 FDT 的拼接包**：lahaina v1、v2、v2.1、以及 173 B 空树；`dtbo.img` 有 **8 个 overlay**（board 3/0、1/1..1/6、1/f）。本机是 **v2.1 + meizu,board-id 1/f**。把 `base v2.1 + overlay 1/f` 在本地合并后，和 `build/phone-root-readback-01/live-fdt.dtb` 的全部显示相关节点 **逐属性完全一致**（MDSS/MDP 165 项、DSI ctrl 13 项、DSI PHY 15 项、dsi-display 18 项、面板 65 项、dispcc/RSC/secure 保留内存均 0 diff）。这不是“某个节点存在”，是按实际 board-id 选中的结果。
3. 两个公开的 M2181 LineageOS/类 AOSP device tree（`baizhi...lineage-20.0`、`together08...lineage-19.1`）都 **不编译 kernel/DTB**：`TARGET_FORCE_PREBUILT_KERNEL := true`，DTB/DTBO 也直接指向 `device/meizu/prebuilt/m2181/{dtb,dtbo.img}`。它们用的是 **stock 5.4.148-qgki 内核 + stock DTB/DTBO**。没有找到 M2181 的公开 kernel source、设备专用 LOS release，或 mainline 6.x 的 M2181 DTB。
4. 真实 M2181 运行证据是有的，但属于 **stock kernel + stock DTB + phh Treble GSI**：issue #1891 的完整启动日志显示 `qcom,mdss_dsi_meizu_amoled_3k_cmd` 绑定成功、`cont_splash enabled`、`sde_rsc` probe 成功、显示 ON 后又 DPMS OFF、panel id `0X32B601`。issue #1919 还记录了 M2181 在 GSI 下 **约 50% 卡 splash**，升级底包到 9.2.5.0 后消失。两者都不是 mainline 6.18，也不是设备专用 LOS 构建。
5. 与 captured stock 相比，**CTL0 物理地址不是差异**：stock `0xae00000 + 0x16000`，mainline `0xae01000 + 0x15000`，交集都是 `0xae16000`；`live` 的 `CTL_0 physical 0xae160d0` 与此一致。真正还值得当作“显示接管”候选的是 splash/ownership、无条件 MDSS core reset/shared-HW init、缺 SDE RSC、缺 secure display 配置；这些都不能被本报告升级为“根因已定”。

## 1. 实际找到的材料与型号确认

### 1.1 官方固件提取的 DTB/DTBO/kernel（第三方仓库，二进制来自官方包）

仓库：<https://github.com/baizhi958216/android_device_meizu_prebuilt_m2181>  
分支：`Flyme9.3.0.0A`  
HEAD：`288a075cb31001891c53a37029b9d66f0382f96d`（`m2181: Include firmware`，2022-07-27T08:42:43Z）  
DTB 更新提交：`c46192af9482fa25185f1268a283b4c7d07fa51e`（2022-07-27T08:42:39Z）  
提交信息：

```
m2181: Update from Flyme9.3.0.0A
* meizu/meizu_18_CN/meizu18:11/RKQ1.210715.001/1652413568:user/release-keys
```

该 commit 同时更新 `dtbo.img`、`dtb`、`kernel`、`modules/`、`vendor_boot`；这不是从第三方 LOS 构建里“反推”的 DTB，而是从官方 Flyme 9.3.0.0A 的 boot/vendor_boot/dtbo 材料中提取的二进制。

已保存/核对：

| 文件 | Bytes | SHA256 |
| --- | ---: | --- |
| `dtb/prebuilt_m2181_Flyme9.3.0.0A_dtb` | 1,419,704 | `332d12e9a8e06833ded22c44f240b21b11e93bcc6e04c8c7cce9cba9153b1ef5` |
| `dtbo/prebuilt_m2181_Flyme9.3.0.0A_dtbo.img` | 25,165,824 | `62f0efcf59ae4fdc8a0d3e568b3ab0642bff91ffeb55e85c4b44c044f6ebb562` |
| `kernel`（未保留，见 `refs/kernel-version.txt`） | 44,001,792 | `70e5cc8e77c8316ec128986f4080539dea7acb6ada79ab0d4928669a690325fd` |

kernel 版本（只读 `strings`，未执行）：

```
Linux version 5.4.148-qgki-g1c2525547c05 (flyme@Mz-Builder-L15)
#1 SMP PREEMPT Tue Jun 28 17:50:30 CST 2022
```

注意：本报告/产物中的 `.dts` 都是本地用已有 `dtc` 从 DTB/DTBO **反编译**得到的审计文本，不是厂商 DTS 源码；官方材料本身只有二进制。

**型号确认（多重证据）：**

- 官方指纹明确 `meizu_18_CN / meizu18`，不是 18s/18s Pro/18 Pro。
- `dtb` 的三个真实 FDT 根节点都有 `qcom,msm-id` 的 `0x19f/0x1c8/0x1f5`（SM8350 lahaina）和 `meizu,board-id = <0x3 0x0>`；`meizu,chip-version` 分别为 lahaina v1/v2/v2.1。
- `dtbo` 的 8 个 overlay 根 model 都是 `Meizu M2181 (lahaina MTP) meizu,board-id = <...>`；`qcom,board-id = <0x10008 0x0>`。
- 本机 `live-fdt.dtb` 根 model 是 `Meizu M2181 (lahaina MTP) meizu,board-id = <0x1 0xf>`，`meizu,board-id = <0x1 0xf>`，`qcom,msm-id` 为 v2.1（`0x20001`）。
- 选中的是 **overlay 6（1/f）**；overlay 中 2k 和 3k 两个面板节点都存在，但 live 的 `qcom,dsi-default-panel = <0x5a1>` 指向 **3k** 面板，2k 没有被选中。不能因为“节点存在”就当成实际面板。

### 1.2 DTB bundle 的界限解析（关键）

`dtb` 不是单个 FDT。按 `totalsize` 连续切分得到 4 个 FDT：

| index | offset | Bytes | 内容 |
| ---: | ---: | ---: | --- |
| 0 | 0 | 467,159 | lahaina v1 SoC |
| 1 | 467,159 | 476,188 | lahaina v2 SoC |
| 2 | 943,347 | 476,184 | lahaina v2.1 SoC |
| 3 | 1,419,531 | 173 | 空树 |

本机是 v2.1，只能取 index 2；不能把 base 根节点的 `meizu,board-id = <0x3 0x0>` 当成最终 M2181 选择，也不能把 3 个 base 都当“可用”。

`dtbo.img` 头：magic `0xd7b7ab1e`，`total_size=1,995,175`，`header_size=32`，`entry_size=32`，`entries=8`，`page_size=4096`，`version=0`。8 个 entry 的 `meizu,board-id` 依次为：

```
0: 3/0   1: 1/1   2: 1/2   3: 1/3
4: 1/5   5: 1/4   6: 1/f   7: 1/6
```

本机是 entry 6（`1/f`），大小 256,084 B，SHA256 `b0c96283f72883e0c84edadccbb14aaa744c51b6993b6572d432b42fbe9037e7`。

### 1.3 与 captured stock 的合并验证

本地用已有的 `tools/src/dtc/fdtoverlay`（不是下载的脚本）合并：

```
base v2.1 (9.3.0.0A) + overlay 1/f -> 687,465 B, 3,966 nodes
live-fdt.dtb                       -> 661,200 B, 3,974 nodes
```

- live 只比合并树多 8 个 bootloader/hypervisor/thermal 节点：`/bootinfo`、`/hypervisor`、`/hypervisor/qcom,haven-vm`、`/hypervisor/qcom,hh-watchdog`、`/hypervisor/qcom,resource-manager-rpc@...`、`/soc/thermal-zones/battery-user` 及其子节点。
- **所有显示相关节点 0 属性差异**：`/soc/qcom,mdss_mdp@ae00000`（165 项）、`qcom,mdss_dsi_ctrl0@ae94000`（13）、`qcom,mdss_dsi_phy0@ae94900`（15）、`qcom,dsi-display-primary`（18）、`qcom,mdss_dsi_meizu_amoled_3k_cmd`（65）、`qcom,dispcc@af00000`（9）、`rsc@af20000`（9）、secure/non-secure display reserved-memory（各 6）。
- 本机 Flyme 10.5.0.1A 的 `base-02.dtb` 与 9.3 的 base v2.1 **SHA256 完全相同**（`2808df...`）；10.5 的 overlay 1/f 与 9.3 的 overlay 1/f 在非显示 fragment（camera/USB 编号等）有差异，但显示节点逐属性一致。也就是说：**9.3 提取件对本机 10.5 的显示部分仍然精确可比**，但不要把非显示差异当成本机配置。

### 1.4 LineageOS / 类 AOSP 材料

| 仓库 | 分支/HEAD | 性质 | 型号/成功证据 |
| --- | --- | --- | --- |
| `baizhi958216/android_device_meizu_m2181` | `lineage-20.0` / `d4b179883ad9b5e39c0d766aedcb28c6067f0362`（2022-10-22） | 设备树，LineageOS 20 | README 明确 M2181；`BoardConfig` 强制 prebuilt stock kernel/dtb/dtbo；有真实启动时 linker/servicemanager 日志的提交，但 0 release/tag，无公开“display 成功/首帧”声明 |
| `together08/device_meizu_m2181` | `lineage-19.1` / `0626fc02b0d0634b8059ca7cf17d9af9666e6c57`（2022-08-03） | 设备树，Arrow/Lineage 12.1 | README 明确 M2181；同样强制 prebuilt kernel/dtb/dtbo；0 release/tag，无构建产物 |
| `gonggonggnog/meizu18-dt` | `master` / `b9fd043ac9f62dc6fd36a8edbc547efdb6bec952` | twrpdtgen 生成的 TWRP 设备树 | 只有 `prebuilt/kernel`（45 MB），**没有 DTB/DTBO**；不是 LOS |
| `LMWYY/android_device_meizu_meizu18_twrp` | `main` / `76c9f3339414d720b97a2544772fcf6f24c4dc54`（2025） | TWRP 设备树 | 只有 prebuilt kernel，**没有 DTB/DTBO**；不是 LOS |

`baizhi` 设备树的关键事实（`refs/los/baizhi-m2181-lineage-20.0-BoardConfig.mk`）：

```
TARGET_PREBUILT_KERNEL := $(M2181_PREBUILT)/kernel
TARGET_PREBUILT_DTB := $(M2181_PREBUILT)/dtb
BOARD_MKBOOTIMG_ARGS += --dtb $(TARGET_PREBUILT_DTB)
BOARD_PREBUILT_DTBOIMAGE := $(M2181_PREBUILT)/dtbo.img
TARGET_FORCE_PREBUILT_KERNEL := true
TARGET_KERNEL_CONFIG := vendor/lahaina_GKI
TARGET_KERNEL_SOURCE := kernel/qcom/sm8350
```

`lineage.dependencies` 只声明通用的 `android_kernel_qcom_sm8350`，但 `TARGET_FORCE_PREBUILT_KERNEL := true` 使最终 boot 使用 `prebuilt/m2181/kernel`。历史提交 `3c007eb` “Using the kernel from LineageOS repository” 也只是把 `TARGET_KERNEL_SOURCE` 从 `kernel/meizu/sm8350` 改成 `kernel/qcom/sm8350`，**没有**取消 `TARGET_FORCE_PREBUILT_KERNEL := true`。因此不能把“依赖里有 kernel repo”解读成“实际编译了 M2181 kernel”。

`together08` 的 `BoardConfig` 同样有 `TARGET_PREBUILT_DTB`、`BOARD_PREBUILT_DTBOIMAGE`、`TARGET_FORCE_PREBUILT_KERNEL := true`。它和 baizhi 都只是 **stock kernel/DTB 的 LOS userspace 移植**。

### 1.5 真实 M2181 运行证据（stock kernel + stock DTB，非 mainline）

phhusson Treble GSI issue #1891 的 `log-since-boot.txt`（4,082,538 B，SHA256 `b225de...`）记录了：

- `Machine model: Meizu M2181 (lahaina MTP) meizu,board-id = <0x1 0xf>`
- `Linux version 5.4.61-qgki-g90933e5`（官方 Flyme 内核）
- `cont_splash enabled in 1 of 1 display(s)`
- `Successfully bind display panel 'qcom,mdss_dsi_meizu_amoled_3k_cmd'`
- `sde hardware revision:0x70000000`，`sde rsc ... probed successfully`
- `Created domain mdp_ns, secure=0` / `mdp_s, secure=1`
- DisplayManager `Built-in Screen` 支持 1080x2400 60/90/120 与 1440x3200 60/90/120，实际 ON，之后 DPMS OFF
- `MEIZU: Panel id 0X32B601`

这说明 **stock 5.4 + stock DTB 的显示栈在 M2181 上确实能工作**，包括 panel 命令、背光和关机。它不能证明 mainline 6.18 能工作。

另：issue #1919 “[Meizu 18] Hangs at splash sometimes” 记录了同一机型在 GSI 下 **约 50% 卡 splash**，作者把底包升级到 9.2.5.0 后不再复现。这与“splash/显示接管会失败”症状相似，但仍是 stock 5.4 内核 + GSI，不是 mainline；不能直接当根因证据。

## 2. 源码 vs 二进制 / 对应 kernel 版本

| 材料 | 源码？ | kernel | DTB/DTBO 来源 |
| --- | --- | --- | --- |
| `android_device_meizu_prebuilt_m2181` 的 `dtb`/`dtbo.img`/`kernel` | 二进制，无 DTS | 5.4.148-qgki stock | 官方 Flyme 9.3.0.0A 提取 |
| `baizhi...android_device_meizu_m2181` | 设备树/BoardConfig 源码 | 不编译；强制 prebuilt 5.4.148 | 直接使用上面的 stock `dtb`/`dtbo.img` |
| `together08...device_meizu_m2181` | 设备树源码 | 不编译；强制 prebuilt 5.4.148 | 同上 |
| phh Treble GSI 日志 | 无设备源码 | stock 5.4.61 | stock DTB；GSI 只替换 system |
| 我们 mainline 6.18 | 源码 + 自建 DTB | 6.18 | 自建 `sm8350-meizu-m2181-*`，不是公开 M2181 DTB |

结论：**没有公开的 M2181 Android kernel source 或 mainline DTS**。所谓 “LOS DTB” 实际上就是 **stock DTB/DTBO 二进制**，配 stock 5.4 vendor kernel；LOS 只换 userspace。它无法作为 mainline 6.18 的 DTB 参考实现，但可以作为 **官方硬件配置/面板参数的权威数据源**。

## 3. 与 captured stock 的可比差异，以及“显示接管”解释力

完整表格见 `analysis/mainline-vs-stock.md`。要点：

### 3.1 不是差异的项（避免再走错路）

| 项 | stock DTB | mainline 6.18 | 结论 |
| --- | --- | --- | --- |
| MDP top | `mdss_mdp@ae00000 + sde-off 0x1000` | `display-controller@ae01000`，catalog base 0 | 都是 `0xae01000` |
| CTL0 | `ctl-off[0] = 0x16000` | catalog `ctl_0 .base = 0x15000` | 都是 `0xae16000` |
| CTL len | `0x1e8` | `0x1e8` | 相同 |
| max low/high BW | `0xb40dc0` / `0xec82e0` | 11,800,000 / 15,500,000 | 相同 |
| CTL0 physical `0xae160d0` | 一致 | 一致 | **不是地址 bug** |

GDSC 强制 on 无改善、reg_bus 265000 ret0 仍同处重启，和本 DTB 对照一致：这些不是充分根因。

从 DTB 解析到的供电/时钟/复位补充：stock MDP 节点 **没有** `resets`/`power-domains` 属性，mainline `mdss` 才有 `DISP_CC_MDSS_CORE_BCR` 和 MDSS GDSC；stock MDSS clocks 为 `gcc_iface,gcc_bus,gcc_nrt_bus,iface_clk,core_clk,vsync_clk,lut_clk,rot_clk`，DSI ctrl0 为 `byte_clk,byte_clk_rcg,byte_intf_clk,pixel_clk,pixel_clk_rcg,esc_clk`；DSI ctrl0 的 `vdda-1p2` 指向 ldob6，PHY0 的 `vdda-0p9` 指向 ldob5。root 没有 `qcom,pmic-id`，PMIC 仲裁在 MDP 的 `qcom,pmic-arb` / `qcom,pmic-arb-address`（`0x298`、`0x3f800/0x3f900/0x3fa00`）。这些是结构性差异，和 reset/ownership 假设一致；时钟名不同本身不是地址 bug。

### 3.2 真正的差异（按“显示接管”解释力排序，不是根因定论）

1. **Splash / ownership（最强候选）**
   - stock 有 `splash_region`（label `cont_splash_region`），地址由 bootloader 决定：本机 live 是 `0xe9600000`，大小 `0x2300000`；还有 `dfps_data_region`（1 MiB）；`demura_region_0/1` 节点存在，但 live 中 size 为 0。此前 `notes/DISPLAY-TAKEOVER-AUDIT-01.md` 已核对 vendor 路径。
   - mainline DT 没有 splash/dfps/demura，也没有 continuous-splash handoff；`msm_mdss_reset()` 在 probe 时 assert/deassert MDSS core BCR，`dpu_runtime_resume()` 还会做 VBIF/UBWC 初始化。
   - stock vendor 在 splash/trusted VM 活跃时明确 **跳过 shared HW reset**。这是“mainline 在 bootloader 仍持有显示时重置/接管”的最直接差异。
   - 但这是 takeover 假设，不是已证根因；需要 A/B 验证。

2. **RSC 缺失（中等）**
   - stock 有 `rsc@af20000` + `qcom,sde_rscc`，`qcom,sde-reg-bus,vectors-KBps` 为 74k/148k/265k；vendor 首次 kickoff 升到 265k，并在 trigger 前做 RSC/clock resource control。
   - mainline 没有 SDE RSC client；`msm_mdss_enable()` 固定 reg_bus 74000。
   - 但把 reg_bus 强制到 265000 实测 ret0、仍同处重启，所以“缺 high 档”不是充分解释。RSC 对 kickoff/ack 时序的影响仍未验证。

3. **Secure display / trusted VM（中等偏低）**
   - stock 有 `secure_display_region`（164 MiB）、`non_secure_display_region`（100 MiB）、`smmu_sde_sec_cb`（`qcom,iommu-vmid = 0xa`）、`qcom,sde-max-trusted-vm-displays = 1`、`sde-secure-sid-mask = 0x4000821`。
   - mainline 只有 unsecure `iommus = <&apps_smmu 0x820 0x402>`，没有 secure SMMU/trusted VM/secure carveout。
   - 这是真实功能差异；但之前审计已确认 vendor 正常非安全首帧路径不调用 `restore_sec_cfg`，所以不能直接说“缺一个 SCM 调用”。不要盲调 SCM。

4. **面板/DSC 配置（当前不是根因）**
   - stock 3k 面板：DSC、6 个 timing、on/off/AOD 命令、reset/TE GPIO、3 路供电。
   - **默认 timing 是 1080x2400 @120 Hz，不是 1440x3200**；1440 模式是 60/90/120 Hz。详见 `analysis/stock-panel-timings.json`。
   - mainline 本地 `panel-meizu-m2181.c` 已包含 stock 派生的 1080x2400@60 mode、DSC 540x40/2 slices、PPS 校验、on/off 命令表、reset GPIO 和 3 路供电；执行受 `allow_power=false` 门控。它不是只有 compatible/supplies/reset GPIO 的占位实现；也不是全部 stock 多 timing/AOD 模式都已移植。
   - 但当前日志停在 CTL_PREPARE 写前，panel prepare 尚未发生；面板配置不能解释当前这一步，只能解释“如果 CTL 修好后点不亮/花屏”。

5. **其他**
   - stock 的 `qcom,sde-ctl-display-pref = primary`、downstream `qcom,dsi-display-primary` 图；mainline 用 OF graph + DRM。属于绑定/图差异，没有证据表明选错 CTL。
   - stock 的 `qcom,sde-danger-lut/safe-lut/QoS` 里只核对了低/高 BW 与 CTL len 等大项；LUT/QoS 未逐项全比（少量 LUT 差异不足以解释写前挂死）。

## 4. 可安全提取/应用的配置

**可以安全提取为“硬件事实/数据”，但不能直接当 mainline binding 使用：**

- 面板参数：默认 1080x2400@120、1440x3200@60/90/120、porch、clockrate、DSC slice 540x40 / 720x40、`qcom,mdss-mdp-transfer-time-us`、topology 2/2/1。
- 面板供电：vddio 1.8 V、vddr 1.8 V、vci 3.0 V，以及 enable load / pre-post sleep。
- GPIO：reset GPIO 24、TE GPIO 82；reset 序列 1/10ms、0/10ms、1/10ms。
- 面板命令：on/off/DSC/PPS 序列已经在 `panel-meizu-m2181-data.h` / `panel-meizu-m2181.c` 中（受 `allow_power=false` 门控）；stock 的 AOD/timing-switch 与全部 6 个 timing 尚未全部移植。不要直接把 `qcom,mdss-dsi-*` 属性塞进 mainline 节点。
- 亮度/ESD/HDR：`bl_ctrl_dcs`、1..4095、ESD reg_read 0x9f、HDR primaries、peak/blackness。
- board 选择元数据：base v2.1 + overlay 1/f，用于验证 dump/测试矩阵；**不要对所有 M2181 硬编码 1/f**（还有 1/1..1/6）。
- stock 的 max BW/CTL len 值可用于校验 mainline catalog；实际上低/高 BW、CTL len 已经一致。QoS/LUT 未逐项全比。
- `splash_region`/secure display 的地址/大小只作为“bootloader 可能仍在用”的证据；不要未经驱动支持就静态添加 secure carveout/VMID。

**明确不能做：**

- 不能把 stock `dtb` 直接替换 mainline 6.18 的 DTB。节点名（`qcom,mdss_mdp` vs `display-controller`）、`reg` 位宽/基址、时钟/电源/interconnect、下游 `qcom,sde-*` 属性、RSC/secure 节点都与 mainline 驱动不匹配。
- 不能把 stock `dtbo.img` 直接 overlay 到 mainline base 上。overlay 的 fragment 目标、phandle、保留内存和 downstream 节点假设都不同。
- 不能把 LOS 的 prebuilt 5.4 kernel 当 mainline 修复；那会退回 vendor 栈。
- 不要在未验证前调用 `qcom_scm_restore_sec_cfg` 或 `mem_protect_sd_ctrl`，也不要猜 VMID/device ID。
- 不要因为 stock 有 `splash_region` 就断定“必须实现 continuous splash”；它只是当前最强 takeover 候选。

## 5. 搜索范围与负结果

GitHub 公开 repository search（未认证；原始 JSON 在 `refs/search/`）：

| 查询 | 总数 | 结果 |
| --- | ---: | --- |
| `meizu18` | 8 | 仅 TWRP/18s/18s Pro 等；无 LOS kernel |
| `M2181` | 8 | 找到 baizhi prebuilt/device/vendor、together08 device、TWRP |
| `android_kernel_meizu` | 62 | 全部 62 个检查，无 M2181/SM8350/lahaina；只有旧 Meizu 机型 |
| `meizu sm8350` | 0 | 无 |
| `meizu lahaina` | 1 | 仅 18s Pro dump（排除） |
| `meizu18 dtb` | 0 | 无 |
| `m2181 dtb` | 0 | 无 |
| `meizu18 lineage` | 0 | 无 |
| `meizu18s` | 4 | 18s/18s Pro（排除） |
| `meizu 18 device` | 33 | 旧 Meizu 设备树为主；M218x 里有 18s 和已知的 baizhi M2181，未发现新 kernel/DTB |

**负结果：**

- 没有找到 M2181/SM8350 的公开 Android kernel source。
- 没有找到设备专用 LineageOS 的 release/tag/构建产物。
- 没有找到 mainline 6.x 的 M2181 DTS/DTB。
- 没有找到“从 LOS 构建中提取的 M2181 DTB”；唯一 M2181 专用 DTB/DTBO 材料就是官方 Flyme 9.3.0.0A 的 stock 提取件。
- 18s（M2182）、18s Pro、18 Pro 材料全部排除，未混入任何结论。
- 公开网页还出现第三方 Bilibili 教程/文章标题，但无法取得可核验的构建来源，未作为成功证据。

## 6. 下一步 3 个最有价值的验证点

> 下面是给主智能体的验证建议；本报告没有执行任何实机操作。

1. **A/B 跳过 `msm_mdss_reset()`，只观察 CTL 写是否前进。**
   - 目的：验证“mainline 在 bootloader splash 仍持有显示时做 MDSS core reset”是否是 takeover 失败点。
   - 判据：如果跳过 reset 后 `CTL_PREPARE` 写/后续 kickoff 能前进，ownership 假设显著增强；如果完全不变，reset 不是充分条件，转查 shared-HW/VBIF 或更底层总线/时钟。

2. **A/B 延后/跳过 `dpu_vbif_init_memtypes()`/shared-HW UBWC 初始化（splash 活跃时）。**
   - 目的：把“core reset”与“shared HW/VBIF 重新初始化”分开。vendor 在 splash/trusted VM 时两者都跳过；mainline 两者都做。
   - 判据：如果只跳过 VBIF/UBWC 就好转，说明是 shared-HW takeover；如果必须连 core reset 一起跳过，说明更靠前的 MDSS ownership 问题。

3. **在第一次 CTL 访问处加只读/回读 instrumentation，先判定“总线/电源挂死”还是“CTL 语义/kickoff 无 ack”。**
   - 在 `CTL_PREPARE` 写前/后读 `CTL_STATUS`、`MDP_INTR_STATUS`、相关 `DISP_CC`/GDSC 状态；记录写是否完成、读是否也挂。
   - 判据：如果读也挂，优先查 clock/power/interconnect/总线（而不是 panel/DSC）；如果写返回但 kickoff 无 ack，优先查 RSC/CTL trigger 语义。这个结果能避免继续在 DTB 静态值上打转。

不建议现在把时间花在：再比 `0x16000` vs `0x15000`、再强制 GDSC、再单独拉 reg_bus 265000、或先移植完整 panel 命令。前三个已被现有事实/本次对照否定为“充分根因”；panel 还没到执行点。

## 7. 产物与关键哈希

目录：`build/github-m2181-dtb-los-research-01/`

| 产物 | 说明 |
| --- | --- |
| `dtb/prebuilt_m2181_Flyme9.3.0.0A_dtb` | 官方 Flyme 9.3.0.0A 的 4-FDT bundle |
| `dtb/split/flyme9300a-00..03.dtb` | 按 totalsize 切分的 4 个 FDT |
| `dtbo/prebuilt_m2181_Flyme9.3.0.0A_dtbo.img` | 8 overlay 的完整 DTBO |
| `dtbo/overlay-06-m2181-board-1-f.dtbo/.dts` | 本机 board 1/f 的实际选中 overlay |
| `refs/stock/*` | base v2.1、overlay 1/f（9.3 与 10.5）及 DTS |
| `refs/los/*` | 固定 commit 的 LOS/TWRP BoardConfig/README/dependency |
| `refs/phh/*` | 完整 M2181 GSI 启动日志、issue 摘录、显示证据 |
| `refs/search/*.json` | 10 个 GitHub repository search 原始结果 |
| `refs/meta/sources.json` | 机器可读来源/大小/SHA |
| `refs/kernel-version.txt` | 未保留的 44 MB kernel 的版本/大小/SHA |
| `analysis/stock-display-summary.json` | 解析后的显示/面板/RSC/secure 值 |
| `analysis/stock-panel-timings.json` | 6 个面板 timing |
| `analysis/mainline-vs-stock.md` | 详细对照与解释边界 |
| `analysis/commands.txt` | 只读复现命令 |
| `SHA256SUMS` | 全部保留文件哈希 |

关键哈希：

```
live FDT                 2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446
prebuilt dtb 9.3.0.0A    332d12e9a8e06833ded22c44f240b21b11e93bcc6e04c8c7cce9cba9153b1ef5
prebuilt dtbo 9.3.0.0A   62f0efcf59ae4fdc8a0d3e568b3ab0642bff91ffeb55e85c4b44c044f6ebb562
base v2.1 (9.3 & 10.5)   2808df8738c7acfcadd3454a2f0226de25c874a202a85feeab6f9aa6d5f58288
overlay 1/f (9.3)        b0c96283f72883e0c84edadccbb14aaa744c51b6993b6572d432b42fbe9037e7
overlay 1/f (10.5)       4275854bb76e3074ab220e5d31054decfce588730d9d5f4b395841ddf7def48d
prebuilt kernel 9.3.0.0A 70e5cc8e77c8316ec128986f4080539dea7acb6ada79ab0d4928669a690325fd
phh M2181 GSI log        b225de05811fd1461100e41e9491430048a9a9a2372fee304a45c72ec858812d
```

## 8. 主要参考 URL

- <https://github.com/baizhi958216/android_device_meizu_prebuilt_m2181/tree/Flyme9.3.0.0A>
- <https://github.com/baizhi958216/android_device_meizu_prebuilt_m2181/commit/c46192af9482fa25185f1268a283b4c7d07fa51e>
- <https://github.com/baizhi958216/android_device_meizu_m2181/tree/lineage-20.0>
- <https://github.com/together08/device_meizu_m2181/tree/lineage-19.1>
- <https://github.com/gonggonggnog/meizu18-dt>
- <https://github.com/LMWYY/android_device_meizu_meizu18_twrp>
- <https://github.com/phhusson/treble_experimentations/issues/1891>
- <https://github.com/phhusson/treble_experimentations/issues/1919>
- <https://github.com/phhusson/treble_experimentations/files/6631397/log-since-boot.txt>
