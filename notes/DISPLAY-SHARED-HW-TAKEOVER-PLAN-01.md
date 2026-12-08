# DISPLAY-SHARED-HW-TAKEOVER-PLAN-01

日期：2026-11-24  
范围：只读本地 vendor 参考 + mainline 源码 + 既有实机日志。未改 kernel/工具/DT/config；未编译；未访问手机/串口/adb/fastboot；未 sudo；未联网；未派代理。  
主智能体仍是所有硬件操作者。

## 0. 结论摘要

- 最新 skip-core-reset 单变量实机为**负结果**：skip marker 真实存在，regbus 74000 ret0，仍停在 `CTL_PREPARE write before idx=1 ... off=0xd0`，无 after/panic。reset skip、regbus high、GDSC 不再作为“下一未测方案”。
- 下一最有依据的独立共享 HW A/B 是 **M2181 显式跳过 mainline MDSS UBWC decoder setup**，默认关闭；不是 VBIF memtype。
- 理由：vendor 的 `sde_kms_init_shared_hw()` 最终只有 `sde_hw_reset_ubwc()`，其寄存器组在本地 vendor 源中完整可见；mainline `msm_mdss_setup_ubwc_dec_*` 的物理寄存器组可精确对上。vendor 的 `sde_vbif_init_memtypes()` **函数体不在本地参考**，不能把 mainline 的 VBIF 写与 vendor 的同名调用当等效。
- 推荐实验参数（尚未实现）：`m2181_skip_mdss_ubwc`，bool，0400，默认 false；只在 `of_machine_is_compatible("meizu,m2181")` 且显式 true 时，在 `msm_mdss_enable()` 中跳过 `msm_mdss_setup_ubwc_dec_*` switch。regbus、clock、VBIF、CTL 功能写全部保持原样。
- 该实验不是 complete splash handoff；不保证安全，不解决根因。失败时设 false 并干净重启恢复 default；不要在运行时 toggle 或依赖 unload 活跃 pipeline。

## 1. 最新负结果与时间线

`build/mdss-reset-ab-live-01/result.json`：

```
skip_reset_marker_present: true
regbus_default74000_present: true
test_enable_success_seen: false
root_cause_established: false
last_marker: CTL_PREPARE write before idx=1 caps_id=1
             base=0x15000 len=0x1e8 off=0xd0
```

`post-test-ramoops.txt` 时间线：

- `:346`：`M2181_MDSS: EXPERIMENT skip core BCR reset`
- `:352-356`：MDSS mdp/regbus votes、`clk_enable ret=0`
- `:363-374`：后续 MDSS enable 也完成
- `:391-396`：DPU `runtime_resume enter`、clock ret0、`vbif_init before/after`、done
- `:404-413`：第二次 DPU runtime resume，VBIF 再次 before/after
- `:451-455`：commit 前 MDSS mdp/regbus/clock ret0
- `:456-465`：commit 前 DPU runtime resume、VBIF before/after、done
- `:479-494`：CRTC/encoder/CTL 到 `CTL_PREPARE write before`，无 after。

事实：

1. MDSS reset skip 已在实机生效；CTL_PREPARE 前失败未改变。reset 不是充分原因。
2. MDSS regbus/clock 在 commit 前成功返回。
3. `dpu_vbif_init_memtypes()` 在两次 DPU runtime resume 中都打印 before/after；其调用已返回。
4. `msm_mdss_enable()` 在 commit 前也返回（后续 DPU runtime resume 和 CTL 日志存在）；其中 UBWC 写入组至少没有让函数在时钟后停住。
5. 首次 runtime resume 发生在 2460.569–2460.577，commit 在 2489.71；两者之间约 29 秒。真正失败在 commit 的 CTL 写前。

注意：这些只证明“调用返回/日志继续”，不证明对应寄存器写值正确，也不证明后续 CTL 访问不受其状态影响。

## 2. Vendor splash 时跳过的两组：精确到函数体

`build/stock-takeover-reference-01/sde_kms.c:4072-4078`：

```c
if (sde_kms->splash_data.num_splash_displays ||
        sde_in_trusted_vm(sde_kms))
    return;

sde_vbif_init_memtypes(sde_kms);
sde_kms_init_shared_hw(sde_kms);
_sde_kms_set_lutdma_vbif_remap(sde_kms);
```

`return` 还跳过了 `_sde_kms_set_lutdma_vbif_remap`，但本计划只讨论前两组，且只选其中一组；第三组不纳入本实验。

### 2.1 `sde_kms_init_shared_hw()` → `reset_ubwc()`

`sde_kms.c:3909-3917`：

```c
static void sde_kms_init_shared_hw(struct sde_kms *sde_kms)
{
    ...
    if (sde_kms->hw_mdp->ops.reset_ubwc)
        sde_kms->hw_mdp->ops.reset_ubwc(sde_kms->hw_mdp,
                                        sde_kms->catalog);
}
```

`reset_ubwc` 实现在 `build/stock-takeover-reference-01/sde_hw_top.c:416-462`：

- 先读 `UBWC_DEC_HW_VERSION` offset `0x058`（`:427`）。
- UBWC 4.0 分支：
  - `UBWC_STATIC` offset `0x144`（`:442`）
  - `UBWC_CTRL_2` offset `0x150`（`:443`）
  - `UBWC_PREDICTION_MODE` offset `0x154`（`:444`）
- vendor 把这些相对 `mdp->hw.base_off`；vendor `sde_kms.c:4216` map 的是 `mdp_phys`（0xae00000），且 `:425-426` 把 `blk_off` 强制为 0。因此物理地址是 `0xae00144/0xae00150/0xae00154`。

### 2.2 Mainline 对应组

mainline `msm_mdss.c:246-269` `msm_mdss_setup_ubwc_dec_40()`：

- `writel_relaxed(value, mmio + REG_MDSS_UBWC_STATIC)` → `REG_MDSS_UBWC_STATIC 0x144`
- `writel_relaxed(2/3, mmio + REG_MDSS_UBWC_CTRL_2)` → `0x150`
- `writel_relaxed(1, mmio + REG_MDSS_UBWC_PREDICTION_MODE)` → `0x154`

mainline MDSS `mmio` map 的是 `mdss` resource 0xae00000/0x1000
（`sm8350.dtsi:2748-2751`；`msm_mdss.c:530`）。因此物理地址同样是
`0xae00144/0xae00150/0xae00154`。

**这是地址组级别的精确对应，不是名字相似。**

### 2.3 值是否等价：需要分开看

mainline `ubwc_config.c:178-187` `sm8350_data`：

- `ubwc_enc_version=UBWC_4_0`, `ubwc_dec_version=UBWC_4_0`
- `ubwc_swizzle=LVL2|LVL3=0x6`
- `ubwc_bank_spread=true`
- `highest_bank_bit=16`
- `macrotile_mode=true`

按 mainline `msm_mdss_setup_ubwc_dec_40()` 计算：

```
value = 0x6 | ((16-13)<<4) | 0x8 | 0x1000 = 0x103e
CTRL_2 = 2
PREDICTION_MODE = 1
```

stock FDT（`stock-live-fdt.dts:23750-23755`）：

```
qcom,sde-highest-bank-bit = <0x08 0x03 0x07 0x02>;
qcom,sde-ubwc-version = <0x400>;
qcom,sde-ubwc-swizzle = <0x06>;
qcom,sde-ubwc-static = <0x01>;
qcom,sde-macrotile-mode = <0x01>;
```

vendor `sde_hw_reset_ubwc()` 4.0 分支：

```
reg = (swizzle & 0x7) | ((ubwc_static & 1) << 3) |
      ((highest_bank_bit & 0x7) << 4) | ((macrotile & 1) << 12)
```

如果本机选中的 `highest_bank_bit` 是 `0x3`，则
`reg=0x6|0x8|0x30|0x1000=0x103e`，`ver=2`，`mode=1`，与 mainline 相同。
stock 的 HBB 是四值数组（8/3/7/2），具体按 DDR 类型选择；本机选哪个**未在本地参考中证明**。因此：

- **地址组确定相同**。
- **值“很可能相同”，但对本机 HBB 选择未证实**。
- vendor 先读 `UBWC_DEC_HW_VERSION 0x58`；mainline 不读，使用 `sm8350_data` 的 4.0。若硬件不是 4.0，vendor 可能走别的分支；本地 stock FDT 写 `0x400`，所以 4.0 是最可能。
- mainline `msm_mdss_setup_ubwc_dec_40()` 的 `ubwc_bank_spread` 映射到 bit3，vendor 用 `ubwc_static &1 <<3`；stock `ubwc-static=1`，对应主线的 bank_spread true。看起来等价，但不是读回证据。

### 2.4 `sde_vbif_init_memtypes()`：本地参考不足

- vendor 只有调用点 `sde_kms.c:4076`；`sde_vbif_init_memtypes` 的函数体**不在** `build/stock-takeover-reference-01` 或 `build/stock-ctl-reference-01` 中。
- 不能仅凭函数名把它等同于 mainline `dpu_vbif_init_memtypes()`。
- mainline 组可以精确枚举：
  - `dpu_vbif.c:278-291`：遍历 `hw_vbif`，按 `vbif->cap->memtype_count` 调 `set_mem_type`。
  - `dpu_hw_vbif.c:57-85`：对 xin 0..7 读改写 `VBIF_OUT_AXI_AMEMTYPE_CONF0 0x160`；对 xin 8..15 读改写 `VBIF_OUT_AXI_AMEMTYPE_CONF1 0x164`。
  - `dpu_hw_catalog.c:538-555`：SM8350 使用 `sdm845_vbif`，`memtype_count=14`，每个值 3。
  - VBIF 物理基址 0xaeb0000（`sm8350.dtsi:2784-2786`），所以 mainline 写 `0xaeb0160/0xaeb0164`。
- 但 vendor 的 VBIF 写偏移/值/是否读改写无法从本地参考确认。**因此本轮不选 VBIF 实验。**

## 3. 为什么选 MDSS UBWC，而不是 VBIF

1. **有 vendor 函数体**：`sde_hw_reset_ubwc()` 的 0x144/0x150/0x154 写组在本地参考完整可见。
2. **主线和 vendor 物理地址组可精确对上**：两边都是 0xae00xxx，不是“同名不同实现”的猜测。
3. **值差异有可核对来源**：mainline `sm8350_data`、stock FDT UBWC 字段、vendor 4.0 公式都可列出；虽然 HBB 选择未证实，但至少能判断实验是否在测“相同值”。
4. **VBIF 的 vendor 函数体缺失**：本地无法精确枚举 vendor 写组，不能把 mainline VBIF 组当等效；贸然 skip 会变成“猜”。

前提：实验只跳过 MDSS UBWC switch，不跳 VBIF，不跳 CTL，不换地址，不调 SCM。

## 4. 建议的下一单变量实验（仅方案，不实现）

### 4.1 参数

```c
static bool m2181_skip_mdss_ubwc;
module_param(m2181_skip_mdss_ubwc, bool, 0400);
MODULE_PARM_DESC(m2181_skip_mdss_ubwc,
    "M2181: skip mainline MDSS UBWC decoder setup (EXPERIMENT; default false)");
```

- bool，0400 只读，默认 false。
- 只对 `meizu,m2181` 且显式 true 生效。
- 需 reload `msm` 前选择；不能在运行时 toggle。

### 4.2 插入点

只改 `msm_mdss_enable()` 中现有的 UBWC switch：

- 在 `if (msm_mdss->is_mdp5 || !msm_mdss->mdss_data) return 0;` 之后、
  `switch (msm_mdss->mdss_data->ubwc_dec_version)` 之前/内部做条件：
  - M2181 + true：打印
    `M2181_MDSS: EXPERIMENT skip MDSS UBWC dec=<...> static=0x... ctrl2=... pred=...`
    然后不进入 `msm_mdss_setup_ubwc_dec_*`。
  - 其他情况：原 switch 不变。
- 仍保留 mdp/regbus vote、clock enable、UBWC 之后的返回。
- 不改 `msm_mdss_setup_ubwc_dec_*` 函数本身；default 路径完全不变。
- 不改 `dpu_vbif_init_memtypes`；不 skip VBIF。
- 不改 CTL writes/地址/SCM/GDSC/reset/OPP/RSC。

### 4.3 Baseline

- `m2181_skip_core_reset=0`（reset 默认；reset skip 已负）。
- `m2181_regbus_high=0`（74000 默认；high 已负）。
- `m2181_skip_mdss_ubwc=1` 仅本实验。
- VBIF/CTL/SCM/DT/catalog 全部 default。
- 只点屏一次、固定模式、单次 commit；失败自动恢复；测试前后记录 uptime/DRM 注册。

### 4.4 混合状态风险

- 跳过 global MDSS UBWC 写会保留 bootloader/上一次 runtime 的 0x144/0x150/0x154 值。
- mainline 仍然会在 SSPP 路径写每-pipe `SSPP_UBWC_STATIC_CTRL`，其值来自 `dpu_kms->mdss`（`sm8350_data`），不是从被跳过的 MDSS 寄存器读回。若 bootloader global 值与 mainline per-pipe 值不一致，可能出现“global/per-pipe 混合”。
- VBIF memtype 仍按 mainline 写；它是另一组，不能与本实验同时跳过，否则无法归因。
- 如果 bootloader UBWC 值本来就等于 mainline（HBB=3 的情形），skip 只减少三笔写/时序，可能没有可观察差异；这也是“值很可能相同”假设的直接后果。

### 4.5 能/不能判断什么

- 能判断：在 reset/regbus/VBIF/CTL 都保持默认时，去掉 MDSS UBWC 三笔写是否改变 `CTL_PREPARE before` 的结果/位置。
- 不能判断：
  - 不能证明 bootloader/secure ownership；
  - 不能证明 UBWC 是根因；
  - 若失败，不能反证 UBWC 无关（bootloader 值未知、per-pipe 写仍存在、可能需另一组）；
  - 若通过，也不能说“修好了”，只是该单变量下 CTL 写路径改变。

### 4.6 恢复

- 实验失败或结束后：设 `m2181_skip_mdss_ubwc=0`，**干净重启**（让 bootloader/下一次 probe 重新走 default），不要依赖运行时切换或热 unload 活跃 pipeline。
- 该参数不写持久存储；没有 flash/DT/config 变化。
- 不在同一 boot 里 A/B toggle，避免残留混合状态。

## 5. 更安全的 fault telemetry（可选，先于/伴随实验）

不增加任何寄存器读；只打印软件已持有的 metadata：

1. `msm_mdss_setup_ubwc_dec_40()` 入口/选择处打印：
   - `ubwc_enc_version`, `ubwc_dec_version`, `ubwc_swizzle`,
     `ubwc_bank_spread`, `highest_bank_bit`, `macrotile_mode`
   - 计算出的 `static=0x...`, `ctrl2=...`, `pred=...`（软件计算，不读寄存器）
2. `dpu_vbif_init_memtypes()` 入口打印 `vbif->idx`, `memtype_count`，
   以及每个 `memtype[j]`（来自 catalog，不读寄存器）。
3. `msm_mdss_enable()`/`dpu_runtime_resume()` 已有 before/after 日志保留。

用途：

- 若 mainline 计算值已与 stock FDT 推导值一致（如 0x103e/2/1），则 skip 实验主要是在测“写这三笔的时序/side effect”，不是值差异；可据此判断是否值得做。
- 若不一致（尤其 HBB 选择），skip 实验会保留 bootloader 值，风险更高；应先确认 stock 实际 HBB/DDR 类型。
- 这些日志仍不能证明寄存器实际值；只是软件意图，不替代 readback。

## 6. 事实 / 假设 / 局限

### 事实

- 最新 reset skip 实机负结果：skip marker、regbus 74000 ret0、仍 CTL_PREPARE before，无 after/panic。
- mainline MDSS UBWC 写 0xae00144/0xae00150/0xae00154；vendor reset_ubwc 写同一物理地址组。
- mainline VBIF memtype 写 0xaeb0160/0xaeb0164（0x160/0x164），14 个 xin，值 3。
- vendor `sde_vbif_init_memtypes` 函数体不在本地参考；不能精确枚举其写组。
- vendor splash 时跳过 `sde_vbif_init_memtypes`、`sde_kms_init_shared_hw`（reset_ubwc）和 LUTDMA VBIF remap；mainline 没有 splash 分支。
- 当前 mainline 的 UBWC 写和 VBIF 写都在 CTL 前返回；失败点仍在 CTL_PREPARE before。

### 假设

- stock 本机 HBB 选择为 3，因而 UBWC static/ctrl2/pred 与 mainline 相同；未证实。
- bootloader 保留的 UBWC 值可被跳过；实际 boot chain 的 continuous splash 状态未知。
- 跳过 global UBWC 不会立即破坏 SSPP/CTL 访问；但可能产生混合状态。
- mainline `sm8350_data` 与 M2181 stock 的 UBWC 配置足够接近；未逐项读回验证。

### 局限

- vendor 参考不是精确 Meizu 源；`sde_vbif_init_memtypes` 缺失。
- 没有硬件 readback，没有 UBWC_DEC_HW_VERSION 读取，没有 SCM。
- 本计划不能认定根因；reset skip/regbus high/GDSC 已负，但 UBWC 实验也可能负。
- 不建议将 skip UBWC 与 skip VBIF、skip reset、regbus high 同时执行。

## 7. 参考

- 最新负结果：
  `build/mdss-reset-ab-live-01/result.json`,
  `post-test-ramoops.txt:346,451-465,479-494`
- Vendor：
  `build/stock-takeover-reference-01/sde_kms.c:4072-4078,3909-3917,4216`
  `build/stock-takeover-reference-01/sde_hw_top.c:14-17,416-462`
- Mainline：
  `sources/linux-6.18/drivers/gpu/drm/msm/msm_mdss.c:246-269,290-395,530`
  `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_vbif.c:278-291`
  `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_vbif.c:27-28,57-85`
  `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_catalog.c:538-555`
  `sources/linux-6.18/drivers/soc/qcom/ubwc_config.c:178-187,268`
  `sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2748-2751,2782-2786`
- Stock FDT：
  `build/stock-ctl-reference-01/stock-live-fdt.dts:23750-23755`
- Evidence bundle：
  `build/shared-hw-takeover-plan-01/evidence.md`
  `build/shared-hw-takeover-plan-01/plan.json`
