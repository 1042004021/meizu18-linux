# DISPLAY-CTL-MAPPING-AUDIT-01

日期：2026-11-24  
范围：只读源码/本地构建物/既有日志分析。未改 kernel、工具或构建物；未访问手机；未联网；未 sudo；未编译。 
主智能体仍是唯一实机操作者。

## 0. 结论摘要

- 最新 pstore 确实停在 `M2181_CTL: trigger_pending CTL_PREPARE write before idx=1`，没有 `write after`，也没有 panic。当前证据只能说明“before 已打印”，**不能**断言 `writel_relaxed()` 一定挂在总线或一定没有返回。
- trace guard 已按设计生效：`clear_pending_flush` 的 `trace_read skip` 后仍完成软件 mask 清理并打印 `done`；`trigger_pending` 的 trace read 也被跳过；随后才进入功能写 `CTL_PREPARE`。
- 本地源码的 DPU mmio 映射链是自洽的：`mdp` resource 起点 `0x0ae01000`、长度 `0x8f000`；`CTL_0` catalog 偏移 `0x15000` 是相对该 `mdp` 起点，不是相对 `mdss` 的 `0x0ae00000`。`idx=1` 是枚举 `CTL_0`，不是物理 `CTL_1`。
- 由此计算的 `CTL_0 + CTL_PREPARE` 为 `0x0ae160d0`；`CTL_0 + CTL_FLUSH` 为 `0x0ae16018`。没有在源码中发现“重复加偏移”“把 `mdss` 基址当 `mdp` 基址”或“catalog 偏移超出 resource 长度”的证据。
- 这只排除了“源码算术明显错误”这一小类原因；**不能**排除实际 booted DTB 与本地 DTB 不一致、时钟/复位/interconnect/安全访问条件、vendor register map 与 mainline catalog 不一致，或硬件/固件状态问题。
- `MDSS_GDSC=on` 与 MDSS/DPU runtime active 已由主智能体验证；因此不能继续把“GDSC off”当作已证明原因，但也不能把“GDSC on”当成 CTL 块一定可访问的证明。
- 建议的下一步是**不碰失效 MMIO 的 metadata-only 日志**：打印 DT resource 起点/长度、catalog `ctl id/base/len`、`mdss_ver`、`ctx->idx` 和 `CTL_PREPARE` 偏移。不要做 read probe，不要跳过 functional write，不要换 catalog 来“试”。
- `fastboot set_active` 的同槽尝试数恢复属于 ABL/Android boot-control 元数据操作，与 Linux rootfs 安装无关；详见第 8 节。

## 1. 最新实机证据

文件：`build/pstore-gdsc-on-02.txt`（31 行）。

关键行（行号为该文件行号）：

```
10  M2181_ENC: mode_set enter id=33
11  M2181_ENC: mode_set resources id=33 pp=2 ctl=1 dsc=2
12  M2181_ENC: mode_set phys idx=0 phys=1
13  M2181_ENC: mode_set phys idx=0 pp=1 ctl=1 ctl_id=1
14  M2181_ENC: mode_set done id=33
20  M2181_CRTC: encoder_trigger before id=89 encoder=33
21  M2181_ENC: trigger_kickoff enter id=33 num_phys=1 cmd=1
22  M2181_ENC: trigger_kickoff idx=0 phys=1 ctl=1 clear_op=1 trigger_op=1 ctl_id=1
23  M2181_ENC: trigger_kickoff clear before idx=0 ctl=1 ctl_id=1
24  M2181_CTL: clear_pending_flush begin idx=1
25  M2181_CTL: clear_pending_flush trace_read skip idx=1
26  M2181_CTL: clear_pending_flush done idx=1
27  M2181_ENC: trigger_kickoff clear after idx=0 ctl=1 ctl_id=1
28  M2181_ENC: trigger_kickoff trigger before idx=0 ctl_id=1
29  M2181_CTL: trigger_pending begin idx=1
30  M2181_CTL: trigger_pending trace_read skip idx=1
31  M2181_CTL: trigger_pending CTL_PREPARE write before idx=1
```

事实：
- `mode_set` 资源为 `pp=2 ctl=1 dsc=2`；phys `ctl=1`、`ctl_id=1`；未显示 NULL 资源路径。
- `clear_pending_flush` 在 trace disabled 时没有读 `CTL_FLUSH`，但软件 mask 清理完成（`done`）。
- `trigger_pending` 同样跳过 trace read，随后打印了功能写 `CTL_PREPARE` 的 `before`。
- 没有 `CTL_PREPARE write after`，也没有 panic 行。
- 这份 pstore 是 31 行的过滤/截取日志；不能据此断言 `CTL_PREPARE` 是本次 commit
  的第一笔 MMIO，只能说是这条可见日志链中最后一个已打印的操作。

对照上一轮（guard 之前）：

`build/kms-encoder-pending-live-01/post-test-ramoops.txt:504-505`

```
504  M2181_CTL: clear_pending_flush begin idx=1
505  M2181_CTL: clear_pending_flush flush_read before idx=1
```

上一轮停在 trace 参数中的 `CTL_FLUSH` 读之前；本轮跳过该读后停在功能写 `CTL_PREPARE` 之前。两轮的“最后一个 before”对应不同寄存器，因此不能用“某一个寄存器偏移写错”解释全部现象；也不能反过来说两个访问都一定挂住。

已确认的硬件版本：

`build/kms-ctl-trace-guard-live-01/pstore-full.txt:377`

```
[drm:dpu_kms_hw_init:1183] dpu hardware revision:0x70000000
```

这与本地 catalog `core_major_ver=7, core_minor_ver=0` 一致（见第 4 节）。

主智能体已取得的 MDSS/DPU/GDSC 证据：
- `build/mdss-order-01/setup5-result.txt:1-3`：MDSS runtime `active`、DPU runtime `active`、`mdss_gdsc` 输出 `on`。
- `build/mdss-order-01/binding-check.txt:1`：`ae00000.display-subsystem` 绑定到 `msm-mdss`。

注意：这些是“已启用/已绑定”的证据，不等于“CTL_0 的 AHB/AXI/MDP core clock、reset、interconnect、安全域在写瞬间一定满足”。

## 2. DPU mmio 映射链

### 2.1 设备树 resource

上游节点：`sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2782-2786`

```
2782  mdss_mdp: display-controller@ae01000 {
2783      compatible = "qcom,sm8350-dpu";
2784      reg = <0 0x0ae01000 0 0x8f000>,
2785            <0 0x0aeb0000 0 0x3000>;
2786      reg-names = "mdp", "vbif";
```

父节点：同文件 `:2748-2768`

```
2748  mdss: display-subsystem@ae00000 {
2749      compatible = "qcom,sm8350-mdss";
2750      reg = <0 0x0ae00000 0 0x1000>;
2751      reg-names = "mdss";
...
2761      power-domains = <&dispcc MDSS_GDSC>;
2762      resets = <&dispcc DISP_CC_MDSS_CORE_BCR>;
2764      clocks = ...;
2768      clock-names = "iface", "bus", "nrt_bus", "core";
```

本地已构建的 inert DTB 源：`build/display-staging-02/inert-final.pre.dts:2370-2374`

```
2370  mdss_mdp: display-controller@ae01000 {
2371      compatible = "qcom,sm8350-dpu";
2372      reg = <0 0x0ae01000 0 0x8f000>,
2373            <0 0x0aeb0000 0 0x3000>;
2374      reg-names = "mdp", "vbif";
```

`build/display-staging-02/inert-final.dtb` 的 SHA-256 为
`75b14350864bc837459ef9d479bd8003bfbfcf43a9b8b790065071049e7ac6f5`，与
`build/mdss-order-01/pipeline-tail-01/report.json:3` 的 `base_sha256` 一致。
这是 host overlay review 的 base；**没有**设备端读取证明当前 booted DTB 就是这一份。
但 live 节点名 `ae01000.display-controller`、`reg-names` 能被 `msm_ioremap("mdp")`
成功解析（否则 DPU probe 不会继续），与上述值一致。

### 2.2 从 probe 到 mmio 指针

1. `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:1448-1451`
   判断不是 `qcom,mdp5`，走 `dpu_kms_mmap_dpu()`。本地 DT 的
   `compatible = "qcom,sm8350-dpu"` 正是该路径。
2. 同文件 `:1386`
   `dpu_kms->mmio = msm_ioremap(pdev, "mdp");`
3. `sources/linux-6.18/drivers/gpu/drm/msm/msm_io_utils.c:74`
   `platform_get_resource_byname(pdev, IORESOURCE_MEM, name)`；
   `:84` `size = resource_size(res)`；
   `:86` `devm_ioremap(&pdev->dev, res->start, size)`。
4. `dpu_kms.c:1215`
   `dpu_rm_init(dev, &dpu_kms->rm, dpu_kms->catalog, dpu_kms->mdss, dpu_kms->mmio);`
5. `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c:145`
   `dpu_hw_ctl_init(dev, ctl, mmio, cat->mdss_ver, cat->mixer_count, cat->mixer);`

因此 `dpu_hw_ctl_init()` 的 `addr` 是 `mdp` resource 的虚拟映射，不是 `mdss`
resource，也不是 `mdp + 0x1000`。

### 2.3 `dpu_hw_ctl_init()` 与写路径

`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.c:891`

```
c->hw.blk_addr = addr + cfg->base;
```

同文件 `:948`

```
c->idx = cfg->id;
```

`DPU_REG_WRITE` 定义在
`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_util.h:339`：

```
#define DPU_REG_WRITE(c, off, val) dpu_reg_write(c, off, val, #off)
```

`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_util.c:90-100`

```
void dpu_reg_write(struct dpu_hw_blk_reg_map *c, u32 reg_off, u32 val,
                   const char *name)
{
    ...
    writel_relaxed(val, c->blk_addr + reg_off);
}
```

即：

```
物理地址 = resource("mdp").start
         + cfg->base
         + reg_off
```

`addr`/`blk_addr` 都是 `void __iomem *`；内核使用的 GNU C 把 `void *` 算术
按字节处理，不存在 ×4 的元素缩放。`devm_ioremap()` 的映射长度就是
`resource_size(res)`，但它本身不会在每次 `writel_relaxed()` 时再做边界检查；
因此“catalog offset 是否落在 resource 内”仍需静态核对（见 2.6）。

`cfg->base` 只在 `dpu_hw_ctl_init()` 加一次；`reg_off` 只在 `dpu_reg_write()`
加一次。没有发现第二条对 CTL `blk_addr` 再加 `cfg->base` 的路径。所有
`blk_addr = addr + cfg->base` 的块（CTL/LM/SSPP/PP/INTF/DSPP/...）都采用同一模式。

### 2.4 枚举 `idx=1` 是 `CTL_0`，不是物理 `CTL_1`

`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h:155-163`

```
enum dpu_ctl {
    CTL_0 = 1,
    CTL_1,
    ...
};
```

`dpu_hw_ctl_init()` 用 `c->idx = cfg->id`。所以 `dpu_ctl` 日志里的
`idx=1` 对应 catalog 的 `ctl_0`，base `0x15000`；不是 `ctl_1` 的 `0x16000`。

`notes/RECOVERY-CURRENT-STATE.md:42` 也已记录同一结论：
“ctl_id=1是枚举CTL_0（不是物理CTL1）”。

### 2.5 物理地址表

`mdp` resource：start `0x0ae01000`，size `0x8f000`，end `0x0ae90000`。
`ctl_0`：base `0x15000`，len `0x1e8`（`catalog/dpu_7_0_sm8350.h:40-42`）。

| 项目 | 偏移/计算 | 物理地址 |
| --- | --- | --- |
| `CTL_0` block start | `0x0ae01000 + 0x15000` | `0x0ae16000` |
| `CTL_FLUSH` | `+0x18` | `0x0ae16018` |
| `CTL_START` | `+0x1c` | `0x0ae1601c` |
| `CTL_PREPARE` | `+0xd0` | `0x0ae160d0` |
| `CTL_0` block end | `+0x1e8` | `0x0ae161e8` |
| 若误用 `ctl_1` base `0x16000` | `0x0ae01000 + 0x16000 + 0xd0` | `0x0ae170d0` |
| 若误用 `mdss` base `0x0ae00000` | `0x0ae00000 + 0x15000 + 0xd0` | `0x0ae150d0` |

后两行只是“错基准/错枚举”的对照，不是当前代码的计算结果。当前代码应打印/访问
`0x0ae160d0`（`CTL_PREPARE`）与 `0x0ae16018`（`CTL_FLUSH`）。

补充证据：`dpu_kms.c:1181-1183` 在 `dpu_kms->mmio + 0x0` 读取并打印
`dpu hardware revision:0x70000000`（实机见
`build/kms-ctl-trace-guard-live-01/pstore-full.txt:377`）。这与 catalog 的
major 7/minor 0 匹配，降低了“mmio 基址完全指错”的可能性；但它仍不能替代
resource start/size 日志，也不能证明 CTL 子块可访问。

### 2.6 偏移重复/错基准/长度不匹配

源码事实：

- `dpu_hw_ctl_init()` 只做一次 `addr + cfg->base`。
- `dpu_reg_write()` 只做一次 `c->blk_addr + reg_off`。
- `dpu_kms->mmio` 来自 `mdp` resource，不是 `mdss` resource。
- `vbif` resource `0x0aeb0000/0x3000` 由 `msm_ioremap(pdev, "vbif")` 单独映射，
  不参与 CTL 偏移。

长度：

- `CTL_0` end `0x0ae161e8`，在 `mdp` resource end `0x0ae90000` 内。
- 对 `dpu_7_0_sm8350.h` 的 catalog 做本地静态计算，最大 `base+len` 为
  `0x81004`（`dce_1_0`/`dce_1_1` 一类 DSC 条目），仍小于 `0x8f000`。
- LM_0 `0x44000/0x320`、SSPP_VIG0 `0x4000/0x1f8`、SSPP_DMA0 `0x24000/0x1f8`
  也都在同一 resource 内。

结论：**没有找到“偏移重复、把 `mdss` 基址当 `mdp` 基址、resource 长度不足”
的源码证据。** 这不能证明硬件实际按该地址解码，也不能证明 DT 在设备上就是这份；
但把当前 failure 直接归因于“catalog 偏移重复/错基准”缺乏依据。

## 3. LM/SSPP 同类核对

- `dpu_hw_lm_init()`：`dpu_hw_lm.c:366`，`c->hw.blk_addr = addr + cfg->base;`
- `dpu_hw_sspp_init()`：`dpu_hw_sspp.c:699`，`hw_pipe->hw.blk_addr = addr + cfg->base;`
- catalog：`dpu_7_0_sm8350.h:66-99`（SSPP VIG0..VIG3/DMA0），`:134-165`（LM_0..LM_3）。

它们和 CTL 使用同一个 `mmio` 参数、同一个 `dpu_reg_write()`，且 offset 均落在
`0x8f000` 内。因此 catalog 的“相对 `mdp` resource 起点”约定在整个 DPU 块内是
一致的；没有出现“CTL 特殊、LM/SSPP 另一套基准”的迹象。

## 4. `CTL_PREPARE` / `CTL_FLUSH` 的版本与功能

常量：`dpu_hw_ctl.c:27-29`

```
#define CTL_FLUSH    0x018
#define CTL_START    0x01C
#define CTL_PREPARE  0x0d0
```

这些不是每个 catalog 单独覆盖的字段，而是 `dpu_hw_ctl.c` 的全局常量。

版本选择：`dpu_hw_ctl.c:897-921`

```
if (mdss_ver->core_major_ver >= 5) {
    c->ops.trigger_flush = dpu_hw_ctl_trigger_flush_v1;
    ...
} else {
    c->ops.trigger_flush = dpu_hw_ctl_trigger_flush;
    ...
}
```

- SM8350 catalog：`dpu_7_0_sm8350.h:367-370`，`core_major_ver=7`，
  `core_minor_ver=0`。
- 实机 `dpu hardware revision:0x70000000`（`build/kms-ctl-trace-guard-live-01/pstore-full.txt:377`）
  与 major 7/minor 0 一致。
- 因此 SM8350 走 `_v1` 的 `trigger_flush`；`_v1` 在 `dpu_hw_ctl.c:245` 写
  `CTL_FLUSH`，它本身没有 trace read。我们上一轮 guard 的
  `dpu_hw_ctl_trigger_flush()`（`:248-270`）是 `<5` 的旧路径，不在本次 SM8350
  的 `trigger_flush` 路径上。
- `trigger_pending` 在 `dpu_hw_ctl.c:928` 无条件赋值，所有版本都使用；本次
  `CTL_PREPARE` 写就是该路径（`:124-155`，写点在 `:151`）。
- `clear_pending_flush`、`trigger_start` 也不按 catalog 改变偏移。

同 generation 对照：

- SM8450（DPU 8.1）：`catalog/dpu_8_1_sm8450.h:38-46`，`ctl_0` base `0x15000`，
  len `0x204`。
- SC8280XP（DPU 8.0）：`catalog/dpu_8_0_sc8280xp.h:37-45`，同样 `0x15000/0x204`。
- SM8350（DPU 7.0）：`0x15000/0x1e8`。
- 三者 `0x18/0x1c/0xd0` 都在 `len` 内；没有看到同 generation 中 `CTL_PREPARE`
  被改到别的偏移。

功能支持：
- mainline 代码对 DPU 7.0 使用 `trigger_pending` + `CTL_PREPARE`，没有 feature
  flag 关闭它；这是 mainline 的既定用法。
- 但这只是“mainline 认为该寄存器存在且可写”，不是“M2181 这块硅一定在 GDSC on
  之后允许 CPU 访问”的硬件证明。仍需要 vendor 寄存器文档/stock DT 核对。

## 5. 目前能排除与不能排除

### 能较有把握排除（源码/本地构建物范围内）

- `idx=1` 被误当成物理 `CTL_1`：已确认是枚举 `CTL_0`。
- `cfg->base` 被加两次、`reg_off` 被加两次：未发现这样的路径。
- CTL/LM/SSPP offset 超出 `mdp` resource `0x8f000`：未发现；最大 catalog end
  约 `0x81004`。
- `vbif` 地址被混入 CTL 计算：`vbif` 单独映射，未参与。
- `CTL_PREPARE`/`CTL_FLUSH` 没有 per-catalog 覆盖：它们是全局常量，SM8350 7.0
  与同 generation 的 8.x 共用同一组偏移。

### 不能排除

- 设备实际 booted DTB 的 `reg`/`reg-names` 是否与本地 `inert-final` 完全一致；
  当前只有 host review 的 base hash 和 live 节点名/成功 ioremap，不是设备端
  `/proc/iomem` 或 DT 读取。
- MDP core clock、AHB/iface clock、AXI/NRT bus clock 的实际频率/开关状态；
  `clk_enable ret=0` 只说明 CCF 调用成功，不等于时钟在写瞬间一定在翻转。
- `DISP_CC_MDSS_CORE_BCR` reset 是否已正确 deassert；MDSS/DPU runtime active
  不等于 reset 已释放。
- interconnect `cpu-cfg`/`mdp0-mem`/`mdp1-mem` 的 vote 与到达状态；DPU 只解析
  `mdp0-mem`/`mdp1-mem`（`dpu_kms.c:407-426`），`cpu-cfg` 未由该路径显式投票。
- 安全/XPU/firewall、continuous splash/ABL 显示所有权、或 vendor 与 mainline
  register map 差异。
- `writel_relaxed()` 是否真的没有返回；也可能是 console/pstore 在写后立即丢失、
  CPU 被 watchdog 复位、SError 等。当前只能确认“before 已打印，after 未出现”。

## 6. 最小“不碰失效 MMIO”日志检查

可以做，而且不需要任何 read probe。建议未来单独一轮、只加 metadata 日志：

1. **probe/resource 侧**
   - 在 `dpu_kms_mmap_dpu()`（`dpu_kms.c:1381` 附近）用
     `platform_get_resource_byname(pdev, IORESOURCE_MEM, "mdp")` 读取 resource
     元数据（不访问 MMIO），打印：
     `start`、`end`、`resource_size`、`of_node` 名称/compatible。
   - 同样打印 `vbif` resource 的 start/size，确认没有混用。
   - 若要计算物理 CTL 地址，可在 `struct dpu_kms` 增加 `phys_addr_t mdp_phys;
     resource_size_t mdp_size;` 仅在 ioremap 前保存；这是日志支撑字段，不改变
     ioremap/时钟/电源顺序。

2. **catalog/ctl 侧**
   - 在 `dpu_rm_init()` 的 CTL 循环（`dpu_rm.c:141-152`）或
     `dpu_hw_ctl_init()`（`dpu_hw_ctl.c:878`）打印：
     `cfg->name`、`cfg->id`、`cfg->base`、`cfg->len`、
     `mdss_ver->core_major_ver`、`core_minor_ver`，以及 `ctl_count`。
   - 这些值来自 catalog，不访问寄存器。

3. **trigger 侧**
   - 在 `dpu_hw_ctl_trigger_pending()` 的 `CTL_PREPARE` before 日志旁增加：
     `ctx->idx`、`ctx->caps->id`、`ctx->caps->base`、`ctx->caps->len`、
     `CTL_PREPARE` 的常量偏移。
   - 若已有 `mdp_phys`，可打印
     `mdp_phys + caps->base + 0xd0` 的物理地址（这是 DT resource 物理地址，
     不是内核虚拟指针）；不要打印 `ctx->hw.blk_addr` 指针。
   - 同样可打印 `CTL_FLUSH`/`CTL_START` 的物理地址，便于与 0xae16018/
     0xae1601c 对照。

4. **不做**
   - 不增加 `readl()`/`readl_relaxed()` probe。
   - 不跳过 functional `CTL_PREPARE`/`CTL_START`/`CTL_FLUSH` 写。
   - 不换 catalog、不改 CTL 分配、不把 `mdp`/`mdss` 基址“试”来试去。
   - 不在未查 vendor 文档前访问任何新寄存器。

预期收益：若 metadata 日志打印
`mdp start=0xae01000 size=0x8f000`、`ctl_0 id=1 base=0x15000 len=0x1e8`、
`CTL_PREPARE phys=0xae160d0`，就能在设备上确认源码算术与本地 DTB 一致。
它仍不能证明该地址可写；若 metadata 正确而写仍停在 before，下一步才应转向
时钟/复位/interconnect/安全访问，而不是继续猜偏移。

## 7. 需官方 vendor 源或 stock DT 核实的具体项

以下按“具体字段/值”列出，不是泛泛可能性。没有这些材料前不应做新的 MMIO 访问。

### 7.1 Vendor DPU register map / catalog

- 确认 DPU core `0x70000000` 的 `CTL_0`、`CTL_1` 在 **哪个基址** 上的偏移：
  - 是 `mdp` resource `0x0ae01000 + 0x15000`，还是 `mdss` resource
    `0x0ae00000 + 0x15000`，或其它。
  - 明确 catalog offset 的基准是 `mdp` 还是 `mdss`；这是本次最关键的“错基准”核对。
- 确认 `CTL_0` block 的 exact length（本地 `0x1e8`，同 generation `0x204`），
  以及 `CTL_FLUSH=0x18`、`CTL_START=0x1c`、`CTL_PREPARE=0xd0` 的 exact offset
  和访问宽度。
- 确认 `MDP_HW_VERSION`/core revision 寄存器偏移 `0x0` 与 `0x70000000` 的对应关系。
- 确认 `LM_0=0x44000`、`SSPP_VIG0=0x4000`、`SSPP_DMA0=0x24000` 等 catalog
  offset 同样以 `mdp` 为基准，避免“只有 CTL 错”或“全 catalog 错”的假设。
- 确认 `CTL_PREPARE` 在 command mode 下的功能定义、触发条件、是否需要先有
  `CTL_START`/`CTL_FLUSH` 或特定 active pipeline 配置。
- 确认是否有 DPU 7.0 的 errata/限制：例如某 revision 的 `CTL_PREPARE` 不可用、
  需要先写 `CTL_TOP`/`CTL_SW_RESET`、或只能在特定 clock 状态下访问。

### 7.2 Stock DT / boot DTB

- stock `soc/qcom,mdss_mdp@ae00000`（vendor 命名）及其子节点的：
  - `compatible`（例如 `qcom,mdss_mdp` / `qcom,mdss-dpu` / `qcom,sm8350-dpu` 的实际值）；
  - `reg`/`reg-names` 的 exact start/size，特别是 `mdp` 是否为 `0x0ae01000/0x8f000`；
  - 父 `mdss` 的 `reg` 是否为 `0x0ae00000/0x1000`；
  - `qcom,board-id`、`qcom,msm-id`、`qcom,pmic-id`、DPU revision 属性。
- stock `clocks`/`clock-names`/`assigned-clocks`/`assigned-clock-rates`：
  MDP core、AHB/iface、AXI/NRT bus、LUT、VSYNC 的实际 clock ID、parent、rate。
- stock `power-domains`：MDSS_GDSC、MMCX/MMCX_AO 等；确认 CTL 访问前需要哪些
  power domain 处于 on。
- stock `resets`：`DISP_CC_MDSS_CORE_BCR` 的 deassert 条件/顺序；是否有额外
  MDP/CTL reset。
- stock `interconnects`/`interconnect-names`：`mdp0-mem`、`mdp1-mem`、`cpu-cfg`
  的 path、avg/peak vote；确认 CPU 访问 CTL 是否需要 `cpu-cfg` 或其它配置路径。
- stock `iommus`/SMMU stream：确认 CPU 访问寄存器不经过 IOMMU，避免把 MMIO
  与 DMA 地址混淆。
- stock continuous splash / ABL 显示所有权：`qcom,mdss-fb-map`、
  `qcom,mdss-prefill`、`qcom,mdss-dsi-*`、panel timing/command mode，确认
  Linux 接管前是否需要停止 bootloader 的 MDP/CTL 使用。
- stock `status` 与 vendor bootloader 传给 kernel 的 DT：确认 mdss/mdp/dsi/panel
  的实际启用状态，而不是只看本地 overlay review。

### 7.3 安全访问 / 硬件行为

- 官方文档中“CTL 寄存器在 MDP core clock/AHB clock/AXI clock off、reset
  asserted、GDSC off 时的访问行为”：是返回 0、RAZ/WI、bus stall、SError，
  还是不可预测。
- `writel_relaxed()` 对 clock-gated/未上电块的同步/异步行为；是否会锁死 CPU
  或只丢写。
- 是否存在 XPU/firewall/secure register 保护；HLOS 是否需要 TZ 授权才能访问
  CTL/MDP。
- 是否有“首次访问前必须完成的 power-up sequence”（GDSC → MMCX → core clock
  → AHB/AXI → reset deassert → interconnect vote）；Linux 当前顺序是否满足。
- 是否允许在 continuous splash 仍拥有 CTL 时由 HLOS 写 `CTL_PREPARE`；是否
  必须先 `CTL_SW_RESET` 或停止 ABL 的显示管线。

## 8. `set_active` 同槽尝试数恢复与 Linux rootfs 安装

事实/既有记录：

- `notes/MOBIAN-USERSPACE-STAGING-01.md:46-49`：
  “RAM-only Linux 不会经 Android boot control 将 A/B slot 标为 successful。多轮
  硬件诊断重启会耗尽启动尝试数，表现为 fastboot；本次已通过只读查询确认这一
  机制，并用 `set_active a` 重置同槽启动元数据恢复。这不是 UFS 格式化，也不能
  被描述为完全只读操作。”
- `notes/RECOVERY-CURRENT-STATE.md:39-44`：`set_active a` 重置用尽的 A 槽尝试数
  后，同一诊断镜像成功回到 Linux；并明确 `ctl_id=1` 是 CTL_0。
- `notes/RECOVERY-CURRENT-STATE.md:919-922`：此前的写入范围仅 B 槽
  boot/vendor_boot/dtbo；没有写 A 槽、vbmeta、ABL/XBL、super、userdata，
  没有格式化/擦除；`set_active` 是单独的 boot-control 元数据操作。
- `notes/BRINGUP.md:346-348`：fastboot 查询到 `current-slot=b`、`unlocked=yes`、
  `secure=yes`，两个槽的 successful/unbootable 状态；这些是 bootloader 元数据，
  不是 rootfs 状态。

分析：

- `set_active` 作用于 ABL/Android boot-control 的 slot 元数据（active slot、
  retry/unbootable/successful 等）。它不等于写 UFS userdata，也不等于安装
  Linux rootfs。
- Linux/Mobian rootfs 安装是文件系统/分区内容操作；它不会自动更新 ABL 的
  retry 计数，也不会把 A/B slot 标为 successful（除非显式使用 Android
  boot-control 接口，而 Mobian 运行路径没有这个步骤）。
- 反过来，`set_active` 不能安装 rootfs，不能把 RAM-only Linux 变成持久根文件
  系统，也不能替代 UFS 驱动/分区工作。
- 本次“需要 set_active 恢复”的原因是重复诊断启动耗尽了 ABL 尝试数，而不是
  rootfs 安装导致的。两者是不同层面的状态：ABL boot control vs Linux rootfs。
- 需要保留的细微差别：`set_active` 会改变 boot-control 元数据，甚至可能切换
  active slot；它不是纯只读操作。应在记录中单独标注为 boot-control 操作，
  不要与“格式化 userdata/安装 rootfs”混为一谈。

## 9. 事实 / 假设 / 下一步

### 事实

1. 最新日志停在 `CTL_PREPARE write before idx=1`，没有 after，也没有 panic。
2. `clear_pending_flush` 在 trace disabled 时未读 `CTL_FLUSH`，但软件 mask
   清理完成；`trigger_pending` 未读 trace，随后进入功能写。
3. `mode_set` 资源 `pp=2 ctl=1 dsc=2`，phys `ctl=1`、`ctl_id=1`，不是 NULL 资源。
4. `idx=1` 是枚举 `CTL_0`，catalog base `0x15000`。
5. `mdp` resource `0x0ae01000/0x8f000`；`CTL_0+CTL_PREPARE` 计算为 `0x0ae160d0`。
6. 源码没有发现重复加 base/offset、`mdss` 与 `mdp` 混用、或 catalog 超出
   resource 长度的证据。
7. 硬件 revision `0x70000000` 与 catalog 7.0 一致；SM8350 的 `trigger_flush`
   走 `_v1`，本次实际停在 `trigger_pending` 的 `CTL_PREPARE`。
8. MDSS/DPU runtime active、`mdss_gdsc=on`、`msm-mdss` 已绑定；这些不等于 CTL
   访问条件全部满足。

### 假设（未证实）

- 设备实际 booted DTB 与本地 `build/display-staging-02/inert-final.dtb` 的
  `mdp` reg/reg-names 一致。
- `mdp`/`mdss` catalog offset 基准是 mainline 的 `mdp` 基址，而不是 vendor
  私有的 `mdss` 基址。
- `CTL_PREPARE=0xd0` 对 DPU 7.0 的功能和访问宽度与 mainline 一致。
- `writel_relaxed` 没有返回是当前停止点的一个可能解释，但不是唯一解释。

### 下一步（建议顺序）

1. 先做第 6 节的 metadata-only 日志（不碰 MMIO），确认 resource 起点/长度、
   `ctl id/base/len`、`mdss_ver`、`CTL_PREPARE` 物理地址。
2. 同时从官方 vendor 源/stock DT 核对第 7 节的 exact 地址、clock/power/reset/
   interconnect、安全访问条件；不要用未核实 vendor 数据直接改 catalog。
3. 若 metadata 与本地一致，下一步应围绕“CTL 块访问条件”做有文档依据的检查，
   而不是随机扫 MMIO、read probe、跳过 functional write 或换 catalog。
4. 若 metadata 与本地不一致，优先修 DT/catalog 的“输入”，再谈硬件；但仍需
   官方资料确认正确值，不能猜。
5. 任何实机操作前由主智能体审查；本笔记不授权新的 MMIO 访问。

## 10. 参考路径汇总

- 最新日志：`build/pstore-gdsc-on-02.txt:20-31`
- 上一轮日志：`build/kms-encoder-pending-live-01/post-test-ramoops.txt:504-505`
- 硬件 revision：`build/kms-ctl-trace-guard-live-01/pstore-full.txt:377`
- MDSS/DPU/GDSC：`build/mdss-order-01/setup5-result.txt:1-3`，
  `build/mdss-order-01/binding-check.txt:1`
- DT：`sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2748-2786`
- 本地 DTB 源：`build/display-staging-02/inert-final.pre.dts:2344-2374`
- overlay review base：`build/mdss-order-01/pipeline-tail-01/report.json:3`
- probe/mmap：`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:1215,1381-1396,1448-1451`
- ioremap：`sources/linux-6.18/drivers/gpu/drm/msm/msm_io_utils.c:66-96`
- rm/ctl init：`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c:141-152`，
  `.../dpu_hw_ctl.c:878-952`
- reg write：`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_util.c:90-100`，
  `.../dpu_hw_util.h:339`
- catalog：`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_7_0_sm8350.h:38-63,66-99,134-165,367-378`
- 同 generation：`.../catalog/dpu_8_1_sm8450.h:38-46`，
  `.../catalog/dpu_8_0_sc8280xp.h:37-45`
- 枚举：`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_mdss.h:155-163`
- set_active/rootfs：`notes/MOBIAN-USERSPACE-STAGING-01.md:46-49`，
  `notes/RECOVERY-CURRENT-STATE.md:39-44,919-922`，`notes/BRINGUP.md:346-348`

---

## 11. 追加：captured stock FDT 交叉核对（2026-11-24）

本节只追加，不修改第 0-10 节的历史记录。第 2.5 节把
`mdp` 基址与 `mdss` 基址的 ±0x1000 差异列为待核对项；本节用 captured
stock FDT 和公开 OnePlusOSS vendor 参考代码把这个具体问题关闭。

状态说明：第 0 节开头的“未联网”是上一轮记录，不适用于本次追加。本轮
按授权通过 **host** 公开 GitHub API 只读下载了五个 OnePlusOSS 文件到
`build/stock-ctl-reference-01/`；未使用手机网络，未访问设备，未 sudo，
未编译，未改 kernel/工具。

## 11.1 captured stock FDT 的精确字段

来源：`build/phone-root-readback-01/live-fdt.dtb`
（SHA-256 `2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446`），
已用本地 `tools/src/dtc/dtc -I dtb -O dts` 解码；完整解码树在
`build/stock-ctl-reference-01/stock-live-fdt.dts`，节点摘录在
`build/stock-ctl-reference-01/stock-mdss-node.txt`。

节点（`build/stock-ctl-reference-01/stock-live-fdt.dts:23659-23818`）：

```
qcom,mdss_mdp@ae00000 {
    compatible = "qcom,sde-kms";
    reg = <0xae00000 0x84000 0xaeb0000 0x2008 0xaeac000 0x800>;
    reg-names = "mdp_phys", "vbif_phys", "regdma_phys";
    qcom,sde-off = <0x1000>;
    qcom,sde-len = <0x494>;
    qcom,sde-ctl-off = <0x16000 0x17000 0x18000 0x19000 0x1a000 0x1b000>;
    qcom,sde-ctl-size = <0x1e8>;
    ...
}
```

准确字段行：

- `build/stock-ctl-reference-01/stock-live-fdt.dts:23661-23662`：`reg`/`reg-names`
- `:23668-23670`：`qcom,sde-off` / `qcom,sde-len` / `qcom,sde-ctl-off`
- `:23671`：`qcom,sde-ctl-size = <0x1e8>`
- `:23673`：`qcom,sde-mixer-off = <0x45000 ...>`
- `:23699`：`qcom,sde-pp-off = <0x6a000 ...>`
- `:23728`：`qcom,sde-sspp-off = <0x5000 ...>`
- `:23763`：`qcom,sde-max-trusted-vm-displays = <0x01>`
- `:23810`：`qcom,sde-secure-sid-mask = <0x4000821>`
- `:23813`：`qcom,sde-reg-bus,vectors-KBps = <0x00 0x00 0x00 0x12110 0x00 0x24220 0x00 0x40b28>`
- `:23814-23815`：`clocks` / `clock-names`
- `:23816`：`mmcx-supply = <0x22>`
- `:23817-23818`：`interconnects` / `interconnect-names`

### 11.1.1 vendor absolute 与 mainline absolute 的等式

captured stock 使用 vendor 命名和 `qcom,sde-kms`；mainline 使用
`qcom,sm8350-dpu` 和 `mdp` resource。两者地址关系是：

```
stock vendor absolute CTL0
  = mdp_phys 0xae00000 + qcom,sde-ctl-off[0] 0x16000
  = 0xae16000

mainline absolute CTL0
  = mainline mdp resource 0xae01000 + ctl_0.base 0x15000
  = 0xae16000
```

`0xae01000 = 0xae00000 + qcom,sde-off 0x1000`；`0x15000 = 0x16000 - 0x1000`。
**两者完全相等。**

这不是“mainline 少加了 0x1000”，而是 stock 的 `qcom,sde-off=0x1000`
把 vendor 的 `mdp_phys` 起点和 catalog 偏移分开了。`qcom,sde-len=0x494`
也与 mainline `sm8350_mdp.len=0x494` 一致；`qcom,sde-ctl-size=0x1e8`
与 mainline `ctl_0.len=0x1e8` 一致。

长度差异：stock `mdp_phys` size `0x84000`（end `0xae84000`），mainline
`mdp` size `0x8f000`（end `0xae90000`）。本路径涉及的 CTL/LM/SSPP offset
都小于 `0x84000`（catalog 最大 `base+len` 约 `0x81004`），所以两种 resource
长度都覆盖它们；这不是 CTL 长度不匹配。stock 的 `vbif_phys`/`regdma_phys`
是另外的 resource，mainline 的 `vbif` resource 也单独映射。

同一减 0x1000 关系也出现在其他块：

| 块 | stock vendor offset | mainline catalog offset | 差值 |
| --- | --- | --- | --- |
| CTL_0 | `0x16000` | `0x15000` | `-0x1000` |
| SSPP_VIG0 | `0x5000` | `0x4000` | `-0x1000` |
| mixer/LM_0 | `0x45000` | `0x44000` | `-0x1000` |
| DSPP_0 | `0x55000` | `0x54000` | `-0x1000` |
| pingpong_0 | `0x6a000` | `0x69000` | `-0x1000` |
| INTF_0 | `0x35000` | `0x34000` | `-0x1000` |

因此第 2.5 节的“若误用 mdss base = 0xae150d0”与“若误用 ctl_1 base =
0xae170d0”只是对照值；captured evidence 表明当前 mainline 的
`0xae160d0` 才是与 stock 一致的 CTL0 `CTL_PREPARE` 地址。**±0x1000 的
“基准未核对”状态到此关闭。**

### 11.1.2 vendor 参考代码的映射路径

公开 OnePlusOSS 参考（**不是精确 Meizu 源**）：

- `build/stock-ctl-reference-01/sde_kms.c:4216-4227`：
  `sde_kms->mmio = msm_ioremap(..., "mdp_phys", ...)`；
  `sde_kms->mmio_len = msm_iomap_size(..., "mdp_phys")`。
- `build/stock-ctl-reference-01/sde_hw_catalog.c:1888-1930`：
  `sde_ctl_parse_dt()` 直接读取 `qcom,sde-ctl-off`、`qcom,sde-ctl-size`，
  赋给 `ctl->base` / `ctl->len`。
- `build/stock-ctl-reference-01/sde_hw_ctl.c:276-294`：
  `_ctl_offset()` 设置 `b->base_off = addr; b->blk_off = m->ctl[i].base;`。
- `build/stock-ctl-reference-01/sde_hw_ctl.c:22-24`：
  `CTL_FLUSH 0x018`、`CTL_START 0x01C`、`CTL_PREPARE 0x0d0`。
- `build/stock-ctl-reference-01/sde_hw_ctl.c:324-347`：
  `sde_hw_ctl_trigger_start()` 写 `CTL_START`；
  `sde_hw_ctl_trigger_pending()` 写 `CTL_PREPARE`。
- `build/stock-ctl-reference-01/sde_hw_ctl.c:354-362`：
  `sde_hw_ctl_clear_pending_flush()` 只清软件 mask，无 MMIO。

这与 mainline `dpu_hw_ctl_init()` / `dpu_reg_write()` 的
`addr + cfg->base + reg_off` 语义同构；vendor 的 `base_off + blk_off + reg`
只是把 `base_off` 和 `blk_off` 分开存。

## 11.2 stock clocks/clock-names 与 mainline 对照

stock（`stock-live-fdt.dts:23814-23815`）：

```
clocks = <0x2e 0x1d 0x2e 0x1e 0x2e 0x1f
          0x30 0x00 0x30 0x28 0x30 0x34
          0x30 0x2a 0x30 0x30>;
clock-names = "gcc_iface", "gcc_bus", "gcc_nrt_bus",
              "iface_clk", "core_clk", "vsync_clk",
              "lut_clk", "rot_clk";
```

phandle：

- `0x2e` = `qcom,gcc@100000`（`compatible = "qcom,lahaina-gcc"`），
  `stock-live-fdt.dts:6505-6513`
- `0x30` = `qcom,dispcc@af00000`（`compatible = "qcom,lahaina-dispcc"`），
  `stock-live-fdt.dts:6541-6550`；其 `clocks = <0x2e 0x1d>`，
  `clock-names = "iface"`，所以 stock 的 `gcc_iface` 是 dispcc 的父时钟。

stock `clock-rate`（`:23663`）：

```
clock-rate = <0 0 0 0 0x1b6b0b00 0x124f800 0x1b6b0b00 0x124f800>;
clock-max-rate = <0 0 0 0 0x1b6b0b00 0x124f800 0x1b6b0b00 0x1b6b0b00>;
```

按数组顺序：`gcc_iface=0`、`gcc_bus=0`、`gcc_nrt_bus=0`、`iface_clk=0`、
`core_clk=460000000`、`vsync_clk=19200000`、`lut_clk=460000000`、
`rot_clk=19200000`。

mainline：

- DPU（`sources/linux-6.18/arch/arm64/boot/dts/qcom/sm8350.dtsi:2788-2799`）：
  `bus`, `nrt_bus`, `iface`, `lut`, `core`, `vsync`。
- MDSS（同文件 `:2764-2768`）：
  `iface`, `bus`, `nrt_bus`, `core`。
- DPU runtime resume：`dpu_kms.c:1484-1501` 的
  `clk_bulk_prepare_enable(dpu_kms->num_clocks, dpu_kms->clocks)`。
- MDSS runtime resume：`msm_mdss.c:469-475` → `msm_mdss_enable()`；
  `msm_mdss.c:246-265` 先 vote interconnect，再 `clk_bulk_prepare_enable`。

按角色对照：

| stock | 角色 | mainline 对应 |
| --- | --- | --- |
| `gcc_iface` | dispcc 父时钟 | 不在 DPU/MDSS clock-names；由 dispcc 父链/CCF 处理 |
| `gcc_bus` | AXI bus | DPU/MDSS `bus` |
| `gcc_nrt_bus` | NRT AXI | DPU/MDSS `nrt_bus` |
| `iface_clk` | dispcc AHB | DPU/MDSS `iface` |
| `core_clk` | MDP core | DPU/MDSS `core` |
| `vsync_clk` | VSYNC | DPU `vsync` |
| `lut_clk` | MDP LUT | DPU `lut` |
| `rot_clk` | rotation | mainline DPU node 无对应项 |

注：vendor clock ID 的具体宏名不在本轮允许的五份参考文件中；上表是按
phandle、clock-name 和角色对照，不是把 vendor numeric ID 当作 mainline ID。

差异：

- mainline 没有在 DPU node 列 `rot_clk`。SM8350 mainline DPU 只用 inline
  SSPP/写回路径时，这可能不是 CTL 访问前置条件；但没有设备证据证明。
- mainline 只给 `vsync` 设 `assigned-clock-rates=19200000`
  （`sm8350.dtsi:2801-2802`）；stock 还显式给 `core_clk`/`lut_clk` 460MHz。
  mainline 的 `core` 由 OPP 表最高档 460MHz 覆盖（见 11.3），`lut` 没有显式
  assigned rate。`lut` 是否是 CTL 访问必需，源码没有说明。
- `gcc_iface` 不在 mainline DPU/MDSS clock list，但它是 dispcc 的父时钟；
  只要 CCF 正常 enable dispcc 子时钟，父链会一起 enable。不能仅凭名字缺失
  判定 mainline 少时钟。

## 11.3 mainline OPP/MMCX 与 stock clock-rate/mmcx-supply

mainline：

- `dpu_kms.c:1428`：`devm_pm_opp_set_clkname(dev, "core")`。
- `sm8350.dtsi:2810-2837`：`dpu_opp_table` 有 200/300/345/460MHz；
  `required-opps` 为 200/300→`rpmhpd_opp_svs`、345→`svs_l1`、
  460→`nom`。
- `sm8350.dtsi:2804-2805`：`operating-points-v2` +
  `power-domains = <&rpmhpd RPMHPD_MMCX>`。
- `dpu_kms.c:1321-1325`：初始化时
  `dev_pm_opp_find_freq_floor(dev, &max_freq)` 后
  `dev_pm_opp_set_rate(dev, max_freq)`；**返回值没有检查**。
- `dpu_runtime_suspend()` `dpu_kms.c:1474-1476`：
  `dev_pm_opp_set_rate(dev, 0)`，然后禁用 bulk clocks。
- `dpu_core_perf.c:429`：per-commit 的 `dev_pm_opp_set_rate()` 有返回值检查
  （本次 M2181 日志也会打印 ret）。

stock：

- `stock-live-fdt.dts:23663-23664`：`clock-rate`/`clock-max-rate` 直接给
  core/lut 460MHz、vsync/rot 19.2MHz。
- `:23816`：`mmcx-supply = <0x22>`；`0x22` 是
  `rpmh-regulator-mmcxlvl` 的 `pm8350c_s8_level` proxy（
  `stock-live-fdt.dts:1095-1111`）。stock 节点没有 mainline 风格的
  `operating-points-v2` / `power-domains`。
- 公开 OnePlusOSS `sde_kms.c:4466-4467`：
  `sde_core_perf_init(..., "core_clk")`；其 perf 路径使用 clock/regulator
  体系，未见 mainline OPP 表。

这是真实的控制路径差异：mainline 通过 OPP + rpmhpd MMCX 设 core clock；
stock 通过 `clock-rate` + `mmcx-supply`。mainline 的 OPP 最高档 460MHz
与 stock `core_clk=460MHz` 数值一致，但：
- `dev_pm_opp_set_rate(dev, max_freq)` 的返回值在 init 被忽略；
- `lut` 没有被显式 assigned 到 460MHz；
- RPMh MMCX 的 required-opps 是否真的到达 `nom`，当前日志没有打印。

这些都是“可能影响 core/MMCX 状态”的具体差异，但**不是**已证明的 CTL 写阻断原因。
安全的下一步是打印 OPP rate/返回值和 `clk_get_rate(core)`（时钟框架查询，
不是 MMIO），而不是读 CTL。

## 11.4 reg_bus / interconnect 对照

stock（`stock-live-fdt.dts:23813-23818`）：

```
qcom,sde-reg-bus,vectors-KBps =
    <0x00 0x00 0x00 0x12110 0x00 0x24220 0x00 0x40b28>;
interconnects = <0xc4 0x27 0x8a 0x200
                 0xc4 0x28 0x8a 0x200
                 0x8e 0x02 0x8f 0x20e>;
interconnect-names = "qcom,sde-data-bus0",
                     "qcom,sde-data-bus1",
                     "qcom,sde-reg-bus";
```

向量值：

- `0x12110` = 74000
- `0x24220` = 148000
- `0x40b28` = 265000

captured stock 节点中**没有**名为 `qcom,sde-reg-access` 或等价的
“寄存器访问使能/lock”属性。与本主题相关的只有：
- `qcom,sde-reg-bus,vectors-KBps`（interconnect 带宽向量）；
- `interconnect-names` 中的 `qcom,sde-reg-bus`；
- `qcom,sde-reg-dma-*`（register-DMA 引擎的 offset/trigger，不是 CPU 写
  `CTL_PREPARE` 的 gate）；
- `qcom,sde-off/len`、`qcom,sde-ctl-*`（地址/长度）。

没有看到显式的“禁止 HLOS 访问 CTL”字段。

phandle：

- `0xc4` = `mmss_noc`（`stock-live-fdt.dts:9942-9951`）
- `0x8a` = `mc_virt`（`:9933-9941`）
- `0x8e` = `gem_noc`（`:9915-9923`）
- `0x8f` = `config_noc`（`:9897-9905`）

mainline：

- `sm8350.dtsi:2753-2759`：`interconnect-names = "mdp0-mem",
  "mdp1-mem", "cpu-cfg"`。
- `msm_mdss.c:69-71`：`of_icc_get(dev, "cpu-cfg")` 存为
  `reg_bus_path`；失败时**静默**保持 NULL。
- `msm_mdss.c:246-265`：`msm_mdss_enable()` 先给 mdp paths 最小 400MB，
  再 `icc_set_bw(reg_bus_path, 0, reg_bus_bw)`，然后才
  `clk_bulk_prepare_enable()`。
- `msm_mdss.c:542-544`：`data_74k.reg_bus_bw = 74000`；
  `msm_mdss.c:574`：`qcom,sm8350-mdss` 使用 `data_74k`。
- `icc_set_bw(NULL,...)` 在 `drivers/interconnect/core.c:701-702` 直接返回 0，
  所以 `cpu-cfg` 查找失败不会报错，只是不投票。

公开 OnePlusOSS：

- `sde_kms.c:1146-1157`：`sde_kms_prepare_commit()` 先
  `pm_runtime_get_sync()`，首次 kickoff 时
  `sde_power_scale_reg_bus(VOTE_INDEX_HIGH, false)`。
- `sde_encoder.c:3651` 附近：trigger_start 之后把 reg_bus 降回
  `VOTE_INDEX_LOW`。
- `sde_encoder.c:1488-1540`：`_sde_encoder_resource_control_helper(true)`
  先 `pm_runtime_get_sync(drm_enc->dev->dev)`，再开 DSI clocks。
- `sde_encoder.c:2038-2100`：KICKOFF 事件调用上述 helper 和 RSC 更新。
- 五份参考文件里没有 `sde_power_scale_reg_bus` 的实现，因此
  `VOTE_INDEX_HIGH` 具体取 148000 还是 265000 **不能**从这些文件断言。

结论：

- 两边都有 reg_bus vote；mainline 的 74000 恰好等于 stock 的
  `0x12110` 向量，说明 mainline 并非完全没有 reg_bus。
- stock 还提供 148000/265000 更高档，并在首次 kickoff 主动升到
  `VOTE_INDEX_HIGH`；mainline 在 MDSS enable 时固定 74000，之后不按
  kickoff 升档。两者时序/档位不同，但没有证据表明 74k 会阻断 CTL。
- mainline `reg_bus_path=NULL` 会被静默跳过；`icc_set_bw` 返回值也未被
  `msm_mdss_enable` 检查。这是一个具体的、可安全日志化的缺口：
  打印 `reg_bus_path != NULL`、`reg_bus_bw`、`icc_set_bw` 返回值
  （不是 MMIO）。
- 不能把“reg_bus 未投票”当成已证明原因；它只是需要核对的差异之一。

## 11.5 splash / secure / RSC 字段

### splash

- stock 有 `/reserved-memory/splash_region`，`label = "cont_splash_region"`
  （`stock-live-fdt.dts:300-302`），以及 `splash_memory` alias
  （`:29722`）。
- 公开 OnePlusOSS `sde_kms.c:770-900` 是 continuous splash 的 buffer
  map/free 路径；没有看到“splash 未释放就禁止 CTL 写”的检查。
- 这是显示 memory/首次 takeover 的 ownership 问题，不是 CTL 寄存器
  aperture 的 lock 字段。连续 splash 仍可能影响首帧/管线状态，但没有
  证据表明它会阻止 CPU 写 `CTL_PREPARE`。

### secure

- stock `qcom,sde-secure-sid-mask = <0x4000821>`
  （`stock-live-fdt.dts:23810`）、
  `qcom,sde-max-trusted-vm-displays = <0x01>`（`:23763`），以及
  `qcom,smmu_sde_sec_cb` 的 secure SMMU 节点（`:27497-27503`）。
- 公开 OnePlusOSS `sde_kms.c:282-332`、`:548-660` 的 secure 代码是
  SMMU VMID/SID 切换（`_sde_kms_secure_ctrl` /
  `_sde_kms_scm_call`），针对 secure/trusted VM 的显示内存，不是
  CTL 寄存器 aperture。
- 没有在 stock 节点找到类似 `qcom,sde-ctl-secure`、
  `qcom,sde-reg-access` 的显式 CTL lock 字段。
- 仍不能排除 hypervisor/XPU/firewall 或 secure VM 仍拥有显示；这需要
  官方安全访问文档/设备状态，不能从 FDT 字段单独断定。

### RSC

- stock `qcom,sde_rscc@af20000`（`stock-live-fdt.dts:27471-27485`）：
  `compatible = "qcom,sde-rsc"`、`qcom,sde-rsc-version = <4>`、
  clocks `vsync_clk/gdsc_clk/iface_clk`、interconnects。
- 公开 OnePlusOSS `sde_encoder.c:1270-1390` 更新 RSC client；
  `sde_encoder.c:2038-2100` 的 KICKOFF 分支在 resource control 中
  请求 RSC 状态。已下载文件中可见：
  `sde_encoder_prepare_commit` 清 pending flush；
  `sde_encoder_prepare_for_kickoff` 做 resource control/RSC。
  `sde_encoder_trigger_kickoff_pending` 的具体调用点不在本轮下载的五个
  文件里（应在未下载的 crtc 路径），所以“它一定在 resource control 之后”
  是从结构推断，不是五份文件的直接证据。
- vendor `sde_hw_ctl_trigger_pending()` 本身只写 `CTL_PREPARE`，
  没有 RSC/secure 检查（`sde_hw_ctl.c:341-347`）。这是直接证据：
  该写函数不检查 RSC/secure 状态。
- mainline DPU 没有 RSC client 实现；`dpu_crtc.h` 只有
  “voting through apps rsc”的注释。RSC 是 command-mode 时序/电源资源，
  没有源码证据表明它是 CPU CTL 写的前置 gate；但这是 mainline 与 vendor
  的真实差异，仍是未证实项。

## 11.6 vendor 的 trigger 顺序与 mainline 的差异

公开 OnePlusOSS：

- `sde_encoder.c:3798-3823`：`sde_encoder_trigger_kickoff_pending()` 只对
  `cur_master` + command mode 调 `trigger_pending()`；**不调用**
  `clear_pending_flush()`。
- `sde_encoder.c:4394-4432`：`sde_encoder_prepare_commit()` 对每个
  `phys->hw_ctl` 调 `clear_pending_flush()`（RAM-only）。
- `sde_encoder.c:4055-4135`：`sde_encoder_prepare_for_kickoff()` 在
  `trigger_start` 前调 `sde_encoder_resource_control(KICKOFF)`，其中
  `_sde_encoder_resource_control_helper()` 做 `pm_runtime_get_sync()` +
  DSI clock enable；`_sde_encoder_update_rsc_client(true)` 更新 RSC。
- `sde_kms.c:1146-1157`：`sde_kms_prepare_commit()` 的 `pm_runtime_get_sync`
  和首次 kickoff 的 reg_bus high vote，发生在上述 encoder 准备之前。

mainline：

- `dpu_kms_enable_commit()`（`dpu_kms.c:439-451`）在 atomic begin 前
  `pm_runtime_get_sync()`。
- `dpu_encoder_trigger_kickoff_pending()`（`dpu_encoder.c` 当前版本）先对
  每个 phys 调 `clear_pending_flush()`，再对 master 调 `trigger_pending()`。
- `dpu_runtime_resume()`（`dpu_kms.c:1484-1501`）enable DPU 6 个 clocks。
- MDSS 的 `msm_mdss_enable()`（`msm_mdss.c:246-265`）enable MDSS clocks
  并 vote reg_bus 74000。

结论：vendor 的 clear 在 prepare_commit，mainline 的 clear 在 trigger
函数里；两者 clear 都是 RAM-only，不是 functional 寄存器写，不能据此解释
CTL_PREPARE 失败。vendor 的 PM/clock/RSC/reg_bus 顺序比 mainline 多一层
RSC 和首次 kickoff 升档；mainline 仍有 PM + DPU/MDSS clocks + 74k reg_bus。
没有源码证据表明 vendor 在 `trigger_pending` 前还有额外的 CTL 寄存器门控。

## 11.7 追加后的有限结论

1. **已关闭**：stock `mdp_phys 0xae00000` + `qcom,sde-off 0x1000` +
   `qcom,sde-ctl-off[0] 0x16000` = mainline `0xae01000 + 0x15000`
   = `0xae16000`。`CTL_PREPARE 0xd0` = `0xae160d0`；`CTL_FLUSH 0x18`
   = `0xae16018`。不再是“±0x1000 未核对”。
2. **已确认**：公开 vendor `sde_hw_ctl.c` 的 `CTL_FLUSH=0x18`、
   `CTL_START=0x1c`、`CTL_PREPARE=0xd0` 与 mainline 一致；
   `trigger_pending()` 就是写 `CTL_PREPARE`。
3. **已确认差异**：mainline 用 OPP + rpmhpd MMCX + 6 个 DPU clocks +
   MDSS 的 74k reg_bus；stock 用 `clock-rate`/`clock-max-rate` +
   `mmcx-supply`，并在首次 kickoff 把 reg_bus 升到 `VOTE_INDEX_HIGH`。
   mainline 没有 RSC client；stock 有 RSC v4 更新。
4. **未证明**：上述差异中任何一项是否导致 CTL_PREPARE 写停在 before。
   当前日志仍只有 before，不能断言 bus hang；不能把 GDSC off、reg_bus
   低档、RSC 缺失、secure ownership 或 splash 单独定为根因。
5. **安全下一步**：只加 metadata 日志（resource start/size、ctl id/base/len、
   `mdss_ver`、`ctx->idx`、OPP rate 返回、`reg_bus_path`/`reg_bus_bw`/
   `icc_set_bw` 返回、`clk_get_rate(core)`），不读 CTL、不跳过 functional
   write、不换 catalog。官方 vendor/stock 安全文档仍是解决“为什么 CPU
   访问不返回”的必要材料。

新增参考材料目录：`build/stock-ctl-reference-01/`。其中 `sde_*.c/h`
来自公开 OnePlusOSS，**不是精确 Meizu 源**；stock FDT 解码来自本仓库
captured live FDT。所有新增内容均为只读分析，未改 kernel/工具、未编译、
未访问设备、未 sudo。
