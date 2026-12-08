# DISPLAY-RESET-TELEMETRY-AUDIT-01

> **更正 01（2026-11-24，`build/display-reset-inventory-live-01`）**：本文原写
> console 记录 39,941 字节；该值是 capture wrapper 文本的长度，包含 `cat /proc/uptime`
> 的 12 字节（`43.27 42.96\n`）。实际 pstore `console-ramoops-0` 为 **39,929 字节**。
> inventory 已确认 pstore 目录只有 `console-ramoops-0`，无 dmesg；`running.config`
> 与 host config 字节一致；`chosen` 只有 bootargs/name；无 watchdog/nvmem/resetreason
> 接口；无新 modeset。39,929 仍远小于 512 KiB console zone，**原“未回卷、末行完整”
> 结论不变**。历史正文保留，相关数字见本条更正。详见
> `build/display-reset-telemetry-audit-01/CORRECTION-01.md`。

日期：2026-11-24  
范围：只读审计既有 host captures、本地 kernel config、boot/initramfs cmdline、ramoops/pstore 日志与主线源码。  
未改 kernel/工具/config/DT；未编译；未联网；未 sudo；未访问手机/串口/adb/fastboot；未派代理。  
主智能体仍是唯一硬件操作者。本文不产生可部署改动。

## 0. 结论摘要

1. 最新 UBWC-skip 实机仍是负结果：marker 真实、default core reset before/after 存在、regbus 74000 ret0，末行仍为
   `[ 1136.182844] M2181_CTL: trigger_pending CTL_PREPARE write before idx=1 caps_id=1 base=0x15000 len=0x1e8 off=0xd0`，无 `write after`、无 panic。
2. 该次 pstore console 记录 39,929 字节（原 39,941 为 capture wrapper 文本，见更正 01），ramoops console zone 为 512 KiB，记录以换行结束，**没有回卷**。ramoops console 是 legacy console；当前 `CONFIG_PREEMPT=y`（非 RT），正常进程上下文的 legacy 打印是 direct 的，完成的 `pr_info()` 会在调用者上下文写入 pstore。因此缺 `write after` **不是**普通的 console 环形缓冲回卷。
3. 既有 post-test pstore 目录列表都只有 `console-ramoops-0`，没有 `dmesg-ramoops-*`。DT 有 3 个 512 KiB dmesg zone，`max_reason` 默认 `KMSG_DUMP_OOPS`；panic/oops 本应留下 dmesg record。原 capture 没有 `ls` 目录，只读取了 `console-ramoops-0`；`build/display-reset-inventory-live-01` 已完成 `ls`：仍只有 `console-ramoops-0`（39929 字节），无 dmesg。本条由待确认变为已确认（见更正 01）。
4. 当前 Image 没有 hardlockup、softlockup、hung task、pseudo-NMI；`maxcpus=1`；`panic=0`。没有 CPU trace、没有 panic text、没有 SError text。
5. 没有主线支持的 reset-reason 驱动/sysfs：stock 的 `qcom,reboot-reason`、`qcom,pmic-pon-log`、`qcom,msm-watchdog` 在本树没有匹配驱动；`qcom-pon` 只写 reboot-mode；`qcom_stats` 没有 reset reason。原始 PMIC/TCSR/IMEM 读取属于任意 PMIC/MMIO，不在本轮范围。
6. 现有软件证据最一致的描述是：CPU 在本次 `atomic_begin`/kickoff 路径中、软件-only `clear_pending_flush` 之后的**第一个 CTL MMIO**（`0xae160d0`）附近停止，未到达下一条 `pr_info()`。更早的 `mode_set` 路径没有逐寄存器日志，不能排除它已访问过 CTL。`writel_relaxed()` 是 relaxed store，不能假设它一定阻塞；机制仍可能是阻塞的 store、即时的 fault/reset、或未被记录的打印。**不能据此证明 bus stall、ownership 或根因。**
7. 唯一有界下一方案：在已经恢复的 Linux 上做**纯用户态 pstore/reset inventory**，不点屏、不重建 Image、不改 boot/DT、不加载新模块、不新增 MMIO。它能确认/否定“没有 dmesg record”“console 是否回卷”“是否有现有驱动暴露 reset reason”；它不能单独区分 bus stall 与未记录的 external reset。

## 1. 当前失败与最后证据

`build/mdss-ubwc-skip-live-01/result.json`：

```
ubwc_skip_marker_present: true
default_core_reset_before_after_present: true
regbus_default74000_present: true
last_marker: [ 1136.182844] M2181_CTL: trigger_pending CTL_PREPARE write before
             idx=1 caps_id=1 base=0x15000 len=0x1e8 off=0xd0
ctl_prepare_write_after_seen: false
root_cause_established: false
boot_flash_performed: false
```

`build/mdss-ubwc-skip-live-01/post-test-ramoops.txt:485-499` 的末段：

```
[ 1136.182632] M2181_CRTC: encoder_trigger before id=89 encoder=33
[ 1136.182654] M2181_ENC: trigger_kickoff enter id=33 num_phys=1 cmd=1
[ 1136.182677] M2181_ENC: trigger_kickoff idx=0 phys=1 ctl=1 clear_op=1 trigger_op=1 ctl_id=1
[ 1136.182702] M2181_ENC: trigger_kickoff clear before idx=0 ctl=1 ctl_id=1
[ 1136.182725] M2181_CTL: clear_pending_flush begin idx=1
[ 1136.182740] M2181_CTL: clear_pending_flush trace_read skip idx=1
[ 1136.182755] M2181_CTL: clear_pending_flush done idx=1
[ 1136.182771] M2181_ENC: trigger_kickoff clear after idx=0 ctl=1 ctl_id=1
[ 1136.182793] M2181_ENC: trigger_kickoff trigger before idx=0 ctl_id=1
[ 1136.182814] M2181_CTL: trigger_pending begin idx=1
[ 1136.182829] M2181_CTL: trigger_pending trace_read skip idx=1
[ 1136.182844] M2181_CTL: trigger_pending CTL_PREPARE write before idx=1 caps_id=1 base=0x15000 len=0x1e8 off=0xd0
```

关键源码顺序：

- `dpu_crtc_atomic_begin()` 先调用 `dpu_encoder_trigger_kickoff_pending()`，再做 `_dpu_crtc_blend_setup()`
  （`sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c:850,890`）。
- `dpu_encoder_trigger_kickoff_pending()` 先 `dpu_hw_ctl_clear_pending_flush()`，再 `dpu_hw_ctl_trigger_pending()`
  （`.../dpu_encoder.c:1871,1891-1936`）。
- `dpu_hw_ctl_clear_pending_flush()` 只清软件 mask，**不写寄存器**
  （`.../dpu_hw_ctl.c:160-196`；函数体没有 `DPU_REG_WRITE`）。
- `dpu_hw_ctl_trigger_pending()` 打印 before，然后：
  ```c
  DPU_REG_WRITE(&ctx->hw, CTL_PREPARE, 0x1);
  if (m2181)
      pr_info("M2181_CTL: trigger_pending CTL_PREPARE write after idx=%d\n", ctx->idx);
  ```
  （`.../dpu_hw_ctl.c:149-158`；`CTL_PREPARE` 为 `0x0d0`，见 `:29`）。
- `DPU_REG_WRITE` 最终是 `dpu_reg_write()`，内部为 `writel_relaxed(val, c->blk_addr + reg_off)`
  （`.../dpu_hw_util.c:90-100`）。
- DPU 的 `mmio` 由 `msm_ioremap()` → `devm_ioremap()` 建立
  （`.../dpu_kms.c:1410`；`.../msm_io_utils.c:86`），arm64 `ioremap` 使用 `MT_DEVICE_nGnRE`
  （`arch/arm64/include/asm/io.h:270`；`arch/arm64/include/asm/pgtable-prot.h:42`）。

因此，本次 commit 中：

- `clear_pending_flush` 的 before/done 是软件日志，**不代表任何 CTL 寄存器访问成功**。
- `trace_read skip` 表示 `dpu_hw_ctl_get_flush_register()`（会 `readl_relaxed(CTL_FLUSH)`）被跳过；
  没有先前的 CTL read 可证明该块可访问。
- `CTL_PREPARE` 的 `0x0d0` 写是**该 kickoff 路径中**第一次 CTL MMIO；`_dpu_crtc_blend_setup()`
  还在它之后。更早的 `mode_set` 路径没有逐寄存器日志，不能排除它已经访问过 CTL。
- `writel_relaxed()` 是 relaxed store，不能假设它一定 hang。缺少 `write after` 只能说明 CPU
  没有完成/到达下一条 `pr_info()`；机制仍需另行区分。

## 2. 实际 kernel config 与 boot cmdline

构建配置：`build/kernel-display-light-diagnostic-01/.config`（与 `build/kernel-cpu-init-01/.config` 这些项一致）。  
最新 UBWC-skip bundle 没有携带 `.config`；运行内核 `uname` 为 `6.18.0-m2181-bringup`。
现有两份最接近的实际构建配置在表中这些 telemetry 项上完全一致，但无法仅凭 capture 证明
运行 Image 由哪一份构建。`CONFIG_IKCONFIG_PROC=y`（`:158`）意味着下一步可以在已恢复的
Linux 上直接读 `/proc/config.gz` 确认运行配置，无需重建或访问设备。

| 项 | 值 | 行 |
|---|---|---|
| `CONFIG_PREEMPT` | `y`（非 RT） | 116 |
| `CONFIG_PANIC_ON_OOPS` | not set | 11591 |
| `CONFIG_PANIC_TIMEOUT` | `0` | 11592 |
| `CONFIG_SOFTLOCKUP_DETECTOR` | not set | 11593 |
| `CONFIG_HAVE_HARDLOCKUP_DETECTOR_BUDDY` | `y`（仅能力） | 11594 |
| `CONFIG_HARDLOCKUP_DETECTOR` | not set | 11595 |
| `CONFIG_DETECT_HUNG_TASK` | not set | 11596 |
| `CONFIG_ARM64_PSEUDO_NMI` | not set | 579 |
| `CONFIG_ARM_PMU` / `ARM_PMUV3` | `y` / `y` | 10455, 10458 |
| `CONFIG_PSTORE` / `PSTORE_CONSOLE` / `PSTORE_RAM` | `y` / `y` / `y` | 10822, 10825, 10827 |
| `CONFIG_PSTORE_DEFAULT_KMSG_BYTES` | `10240` | 10823 |
| `CONFIG_PSTORE_COMPRESS` | `y` | 10824 |
| `CONFIG_PSTORE_PMSG` | not set | 10826 |
| `CONFIG_PSTORE_FTRACE` | 不出现/未启用 | — |
| `CONFIG_FTRACE` | not set | 11675 |
| `CONFIG_QCOM_WDT` | `y` | 5003 |
| `CONFIG_M2181_HAVEN_HANDOFF` | `y` | 5004 |
| `CONFIG_POWER_RESET_QCOM_PON` | `m` | 4594 |
| `CONFIG_QCOM_STATS` | `m` | 9274 |
| `CONFIG_CMDLINE_FORCE` | `y` | 594 |
| `CONFIG_IKCONFIG_PROC` | `y`（可读 `/proc/config.gz`） | 158 |

boot cmdline（`CONFIG_CMDLINE`，`:592`；`CONFIG_CMDLINE_FORCE=y` 表示 bootloader cmdline 被忽略）：

```
rdinit=/init clk_ignore_unused pd_ignore_unused regulator_ignore_unused maxcpus=1
cpuidle.off=1 nokaslr loglevel=8 ignore_loglevel printk.time=1 log_buf_len=2M panic=0
```

后果：

- `panic=0` / `PANIC_TIMEOUT=0`：kernel panic 不会按 `panic_timeout` 自动重启；panic 会停在 panic loop。
  本次观察到自动重启，说明重启源在 `panic_timeout` 之外（外部 watchdog/PMIC/firmware/power 或直接 reboot）。
  本轮检查的 `initramfs/init`、`setup.sh` 和 `tools/m2181_kms_test.c` 没有直接 reboot/alarm 逻辑，
  所以“外部 reset”比“测试脚本主动 reboot”更可能；但这不是证明。
- `maxcpus=1`：只有一个 CPU；没有第二个 CPU 做 buddy 检测或观察者。
- `CONFIG_CMDLINE_FORCE=y`：任何 cmdline telemetry 开关都需要重建 Image；只有运行时 sysctl
  可在不重建的情况下改。
- 没有 `console=ttyMSM0`；实际 console 为 `tty0` 与 `ramoops-1`（`post-test-ramoops.txt:159`）。

## 3. ramoops / pstore 布局与持久化

DT：`dts/sm8350-meizu-m2181-usb.dts:75-81`

```
ramoops@9f800000 {
    compatible = "ramoops";
    reg = <0 0x9f800000 0 0x200000>;   /* 2 MiB */
    record-size = <0x80000>;           /* 512 KiB */
    console-size = <0x80000>;          /* 512 KiB */
    no-map;
};
```

布局（`fs/pstore/ram.c:787-796`）：

- `dump_mem_sz = 0x200000 - 0x80000 = 0x180000`
- `record_size = 0x80000` → **3 个 dmesg zone**（`dmesg-ramoops-0..2`）
- console zone = `0x80000` = 512 KiB
- pmsg/ftrace zone = 0

`max_reason` 默认（`fs/pstore/ram.c:676-679`）：没有 `no-dump-oops` 时为 `KMSG_DUMP_OOPS`，
即 OOPS 和 PANIC 都会被 dump。`PSTORE_DEFAULT_KMSG_BYTES=10240` 是每次 dump 的 kmsg 上限。

启动日志（`post-test-ramoops.txt:158-161`）：

```
pstore: Using crash dump compression: deflate
printk: legacy console [ramoops-1] enabled
pstore: Registered ramoops as persistent store backend
ramoops: using 0x200000@0x9f800000, ecc: 0
```

console 记录大小与内容：

- `wc -c build/mdss-ubwc-skip-live-01/post-test-ramoops.txt` = **39941 字节**（capture wrapper 文本，含 12 字节 uptime；pstore 实际 **39929** 字节，见更正 01）。
- 512 KiB = 524288 字节；39,929 << 524,288（wrapper 39941 见更正 01），**不可能发生 zone 回卷**。
- 末行以换行结束（raw base64 解码后最后字符为 `\n`），不是被截断的半行。
- 文件从 `[ 0.000000] Booting Linux...` 开始，到 `1136.182844` 的 CTL 行结束，是完整的一次启动 console。

legacy console 的 direct 性：

- `printk: legacy console [ramoops-1] enabled`（`:159`）。
- `CONFIG_PREEMPT=y`，不是 `CONFIG_PREEMPT_RT`；`force_legacy_kthread()` 为 false
  （`kernel/printk/internal.h:31-35`）。
- 正常进程上下文的 `vprintk_emit()` 走 `ft.legacy_direct`，调用
  `console_trylock_spinning()` / `console_unlock()`（`kernel/printk/printk.c:2388-2425`）。
- `is_printk_legacy_deferred()` 在非 RT、非 NMI、非 printk_cpu_sync owner、`printk_context==0`
  时为 false（`kernel/printk/printk_safe.c:59-73`），所以是 direct。
- pstore console 的写回调 `pstore_console_write()` 直接把该行写入 pstore
  （`fs/pstore/platform.c:394-407`）。

因此，完成的 `pr_info()` 行在正常进程上下文会被同步写入 ramoops console。缺 `write after`
更可能是“这一行根本没有发生”，而不是“发生了但被环形缓冲挤掉”。但这不是绝对保证：
若 CPU 在 `console_unlock()` 中途死亡，仍可能丢半行；本次末行是完整行，且 `after` 行从未出现。
另一种可能是 `console_lock` 恰被同一 CPU 的中断上下文占用，legacy 输出被 defer；`maxcpus=1`
且该路径不在中断上下文，这种竞争概率低，但现有日志不能完全排除。无论哪种情况，
`after` 都不是“被 512 KiB zone 回卷挤掉”。

panic / oops 的独立记录路径：

- `panic()` 调用 `printk_legacy_allow_panic_sync()`（`kernel/panic.c:513`）和
  `kmsg_dump_desc(KMSG_DUMP_PANIC, buf)`（`:523`）。
- `oops_exit()` 调用 `kmsg_dump(KMSG_DUMP_OOPS)`（`:861`）。
- `kmsg_dump` 会经 pstore dumper 写 `dmesg-ramoops-*`；`pstore_dump` 在 PANIC 路径使用
  `raw_spin_trylock_irqsave`，若并发 dump 失败会打印 “dump skipped ...”（`fs/pstore/platform.c:150-171,291-298`）。
  本次没有该文本。
- 因此，**如果 Linux 处理了 panic/oops，dmesg record 应独立于 console 存在**；console 可能因
  nbcon/legacy 顺序丢一部分，但 dmesg 不会因此消失。

既有目录列表（见 `build/display-reset-telemetry-audit-01/evidence.md` 第 3 节）：

- `build/kms-commit-live-01/post-test-ramoops.txt:3-4`：`total 0`，只有 `console-ramoops-0`（37580 字节）。
- `build/kms-light-live-02/post-test-ramoops.txt:3-4`：只有 `console-ramoops-0`（30496 字节）。
- `build/kms-encoder-pending-live-01/post-test-ramoops.txt:2-3`：只有 `console-ramoops-0`（38909 字节）。
- `build/kms-plane-live-01/post-test-ramoops.txt:2-3`：只有 `console-ramoops-0`（34938 字节）。
- `build/kms-ctl-trace-guard-live-01/post-test-ramoops.txt:2-3`：只有 `console-ramoops-0`（19288 字节）。
- `build/reconnect-20261124-01/linux-state.txt:7-8`：只有 `console-ramoops-0`（36543 字节）。

没有一次列表出现 `dmesg-ramoops-*`、`ftrace-ramoops-*` 或 `pmsg-ramoops-*`。

限制：原 `build/mdss-ubwc-skip-live-01` 的 capture 命令只 `cat /sys/fs/pstore/console-ramoops-0`
（见 `setup-result.txt.raw` 中的 base64 命令），没有 `ls` 目录。随后
`build/display-reset-inventory-live-01` 已完成 `ls`，确认只有 `console-ramoops-0`（39929 字节），
无 dmesg；同时“console 没有回卷、末行完整”已由 39929/524288（wrapper 39941，见更正 01）和换行证明。

## 4. 五个假设的证据对照

| 假设 | 若有该机制，现有软件应留下什么 | 本次实际 | 判断 |
|---|---|---|---|
| synchronous fault（translation/external abort） | `Unable to handle ...` / `Synchronous External Abort`，`die()` → `oops_exit()` → `kmsg_dump(KMSG_DUMP_OOPS)` → `dmesg-ramoops-*` | 无 fault 文本；earlier 列表无 dmesg record | **Linux-handled 的 synchronous fault 不太可能**；路由到 EL3/firmware 的直接 reset 仍可能 |
| asynchronous SError | `arm64_serror_panic()` 打印 `SError Interrupt on CPU...`，`nmi_panic()` → `panic()` → `kmsg_dump(KMSG_DUMP_PANIC)` → `dmesg-ramoops-*` | 无 SError 文本；无 dmesg record；无 panic | **没有 Linux 取到并处理的 SError**；不能排除 firmware/EL3 处理的 silent SError |
| watchdog | kernel hard/soft lockup 文本，或 qcom_wdt/reset-reason sysfs | 无 lockup detector；无 pseudo-NMI；`qcom_wdt` 不匹配 stock 节点；stock 节点 disabled；HH WDT `status=0 control=0x0`；无 watchdog class 证据 | **没有 kernel watchdog 证据**；外部/firmware/PMIC watchdog 仍可能，未证实 |
| bus stall | CPU 停在 CTL MMIO；最后完成行是 `write before`；无 after/panic | 符合；`CTL_PREPARE 0xd0` 是 kickoff 路径第一个 CTL MMIO，更早的 mode_set 未逐寄存器记录 | **软件证据最一致**，但 `writel_relaxed` 是 relaxed store，不能据此证明阻塞；仍可能是即时 fault/reset 或丢失打印 |
| pstore tail loss | console 记录达到 512 KiB 或从半行开始；或 legacy 打印被 defer/丢失 | 39929/524288（wrapper 39941，见更正 01），完整换行；legacy direct；panic 路径有 `printk_legacy_allow_panic_sync` + 独立 `kmsg_dump` | **不足以解释缺失的 after**；也不解释缺失的 dmesg record |

### 4.1 关于 `writel_relaxed()` 的谨慎说明

- `DPU_REG_WRITE` → `dpu_reg_write()` → `writel_relaxed()`（`dpu_hw_util.c:90-100`）。
- DPU `mmio` 是 `devm_ioremap()`，arm64 为 `MT_DEVICE_nGnRE`（`arch/arm64/include/asm/io.h:270`）。
  nGnRE 允许 early write acknowledgement，store 可以是 posted 的。
- 所以不能从“缺 after”直接推出“store 一定阻塞”。它只能说明 CPU 没有完成/到达下一条 `pr_info()`。
- 若 store 被 posted、CPU 继续执行，理论上应先看到 `write after`，随后才可能发生异步 SError；
  本次没有 `write after`，说明要么 store 在实际互连上没有 early ack/被阻塞，要么在 store 附近发生了
  即时的 fault/reset，要么下一行打印没有发生/没有被记录。
- 现有证据无法在这三者之间选择；这正是 telemetry 缺口。

## 5. 最后 CPU trace / panic 是否缺失

最新 console 中：

- 没有 `Call trace`、`CPU: N`、`pc :`、`lr :`、`Kernel panic`、`SError Interrupt`、
  `Unable to handle`、`Internal error`、`Oops`、`BUG:`。
- 唯一的 “panic” 文本是 cmdline 里的 `panic=0`（`:78,:285`）。
- `trace_read skip` 明确说明 CTL trace read 被跳过（`:493,:498`），所以没有 CTL trace 数据。
- 没有 ftrace（`CONFIG_FTRACE` not set）、没有 hardlockup/softlockup、没有 pseudo-NMI；
  没有 `crashkernel=` 预留，当前也没有加载 kdump；`maxcpus=1`。因此当前 Image 没有能力在
  CPU 停住时产生 CPU trace。
- 结论：**最后 CPU trace 和 panic 都是缺失的**；这不是“有 trace 但没贴出来”，而是当前配置下
  没有产生它们的机制。

## 6. telemetry 选项评估

完整矩阵见 `build/display-reset-telemetry-audit-01/options.md`；这里给结论。

### 6.1 `panic_on_warn=1`

- 支持：`panic_on_warn` 是 kernel/panic.c 的运行时变量，sysctl `/proc/sys/kernel/panic_on_warn`
  模式 0644；cmdline 也接受。没有独立 config symbol。
- 适用性：只在该路径发出 `WARN()` 时有用。最新 console 没有任何 WARN；CTL 写路径也没有 WARN。
- 证据增益：对 silent store stop 很低。
- 副作用：任何无关 WARN 都会 panic；`panic=0` 时 panic 会挂住，直到外部 reset；会改变测试行为。
- 结论：**不是第一步，不预期有帮助**。可在不重建 Image 的情况下运行时设置，但没有理由先开。

### 6.2 `panic_on_oops=1` / `oops=panic`

- 支持：`panic_on_oops` sysctl 0644；cmdline `oops=panic`。
- 适用性：只在 oops 时有用。
- 证据增益：**没有**。`oops_exit()` 已经调用 `kmsg_dump(KMSG_DUMP_OOPS)`，即使不 panic 也会写
  `dmesg-ramoops-*`。没有 oops record 说明没有走到 oops，而不是“因为没有 panic 所以没记录”。
- 副作用：panic 代替杀任务；`panic=0` 时挂住。
- 结论：**不增加证据**。

### 6.3 hardlockup detector + PMU/NMI

- 支持：当前 `CONFIG_HARDLOCKUP_DETECTOR` not set，`CONFIG_ARM64_PSEUDO_NMI` not set；
  `CONFIG_ARM_PMU=y`、`ARM_PMUV3=y`，PMU 硬件在，但没有 detector 使用它。
- 要启用需要重建 Image（`HARDLOCKUP_DETECTOR`、`ARM64_PSEUDO_NMI`，可能还要 GICv3
  pseudo-NMI cmdline）。不是 module-only。
- 适用性：如果 CPU 在关中断状态下停住，PMU overflow + pseudo-NMI 可能给 backtrace。
- 风险/不确定：`writel_relaxed` 附近的 bus stall 可能阻止 NMI 被取；`maxcpus=1` 没有 buddy CPU；
  pseudo-NMI 需要 GICv3 支持；可能误报。
- 结论：**唯一有希望从 kernel 侧区分 hard stall 的选项，但不是低风险，也不保证**。不作为本轮下一步。

### 6.4 softlockup / hung task

- 都没有编译。需要 Image。
- softlockup 是 per-CPU kthread；唯一 CPU 若停在 kernel 里，kthread 跑不了。
- hung task 检测 D-state 任务，不是 CPU 停住。
- 结论：**不适用**。

### 6.5 `panic_sys_info=all_cpu_bt` / `panic_print`

- 支持：运行时 sysctl，`panic_print` 是 deprecated alias；`panic_sys_info` 是 cmdline。
- 只在 panic 时执行；`maxcpus=1` 时 all-CPU backtrace 只有 panic CPU。
- 没有 panic 就没有输出。
- 结论：**不是第一步**；除非先人为触发 panic，但这会改变测试。

### 6.6 ramoops `max_reason` / `kmsg_bytes`

- 当前 `max_reason` 默认 `KMSG_DUMP_OOPS`，已经覆盖 OOPS 和 PANIC；`kmsg_bytes=10240`。
- 10 KiB 足够容纳 panic 行和部分 stack；不够完整所有 CPU 的 stack，但 `maxcpus=1`。
- `CONFIG_CMDLINE_FORCE=y`，改 cmdline 要重建 Image；改 DT `max_reason` 要改 DTB。
- 没有 panic/oops 时，调大不会产生新 record。
- 结论：**当前不需要**；不是本轮瓶颈。

### 6.7 ftrace / pstore ftrace

- `CONFIG_FTRACE` not set；`CONFIG_PSTORE_FTRACE` 未启用；DT 没有 `ftrace-size`。
- 要启用需要重建 Image（FTRACE/PSTORE_FTRACE）并改 DT（ftrace zone）。
- 可能看到 stall 前最后进入的函数；但 tracing 本身有开销，且 stall 时 trace 是否 flush 不保证。
- 结论：**不是低风险/有界方案**。

### 6.8 console 同步屏障

- 当前完成行已经 direct 写 ramoops；panic 路径还调用 `printk_legacy_allow_panic_sync()`。
- 加 `wmb()`/readback/flush 不能保证异步 fault 被持久化；readback 还是新的寄存器读，违反约束。
- 副作用：时序改变、重入风险、可能把问题从 CTL 写移到屏障。
- 结论：**不建议**；没有证据表明它能增加有效信息。

### 6.9 kdump / kexec

- `CONFIG_KEXEC=y`、`CRASH_DUMP=y`，但没有 `crashkernel=` 保留内存，也没有加载 kexec。
- 只在 panic 时工作；bus stall 可能不 panic。
- 结论：**当前不可用**；需要 boot/Image 改变。

### 6.10 reset reason readback

见第 7 节。结论：**当前没有支持的驱动/sysfs**；原始 PMIC/TCSR/IMEM 读取不可用。

### 6.11 纯用户态 pstore/reset inventory

- 不需要 Image/boot/module/MMIO；在已恢复的 Linux 上只读。
- 能确认：是否有 `dmesg-ramoops-*`、`ftrace-ramoops-*`、`pmsg-ramoops-*`；console 是否回卷；
  现有 `chosen`/watchdog/nvmem/SPMI/debugfs 是否暴露 reset reason；当前 dmesg 是否健康。
- 不能确认：bus stall vs silent external reset；ownership/根因。
- 结论：**推荐的唯一有界下一步**。

## 7. 复位原因：现有支持与缺口

stock FDT 中的相关节点（`build/stock-ctl-reference-01/stock-live-fdt.dts`）：

- `qcom,wdt@17c10000`，compatible `qcom,msm-watchdog`，`status = "disabled"`
  （`:12031-12040`）。
- `reboot_reason`，compatible `qcom,reboot-reason`，nvmem cell `restart_reason`
  （`:29315-29319`）。
- `pmic-pon-log`，compatible `qcom,pmic-pon-log`，nvmem `pon_log`
  （`:29321-29325`）。
- `qcom,hh-watchdog`，compatible `qcom,hh-watchdog`（`:31147-31150`）。
- `pon_pbs@800` / `pon_hlos@1300`，compatible `qcom,qpnp-power-on`，带
  `qcom,system-reset`、`qcom,store-hard-reset-reason`（`:10251-10260`）。

主线本树的支持情况：

- `qcom-wdt.c` 的 match table 只有 `qcom,apss-wdt-ipq5424`、`qcom,kpss-timer`、
  `qcom,scss-timer`、`qcom,kpss-wdt`（`drivers/watchdog/qcom-wdt.c:329-338`），
  **不匹配** `qcom,msm-watchdog`。
- `qcom-pon.c` 只注册 reboot-mode 写回调，写 `PON_SOFT_RB_SPARE`；它不读 last reset reason
  （`drivers/power/reset/qcom-pon.c:30-45,88-95`）。
- 本树 `drivers` 中没有 `qcom,reboot-reason`、`qcom,pmic-pon-log`、`qcom,msm-watchdog`
  的匹配驱动（`grep` 无结果）。
- `qcom_stats.c` 只暴露 DDR/subsystem stats，没有 restart/reason（grep 无 restart/reason）。
- `m2181_haven_handoff.c` 只是已有 timer 的 keepalive shim：只有 `control & 1` 才 pet，
  不 enable/disable/改 timeout（`drivers/watchdog/m2181_haven_handoff.c:52-68`）。
  本次启动 `M2181_HH_WDT: status=0 control=0x0`（`post-test-ramoops.txt:120`），
  说明该 boot 没有 pet，也不能据此证明/否定外部 watchdog。
- 因此没有现成的 `/sys/class/watchdog/*/bootstatus` 或 reset-reason sysfs 可用。
  原始 PMIC PON / TCSR / IMEM 读取属于任意 PMIC/MMIO，按约束不可用。

结论：**复位原因在当前主线上不可观测**。这既是“watchdog 假设”无法确认的原因，也是
“bus stall vs external reset”无法区分的原因。

## 8. 唯一有界下一方案：纯用户态 pstore/reset inventory

### 8.1 性质

- 在已经恢复的 Linux 上执行；**不点屏、不 KMS、不重启**。
- 不改 kernel/工具/config/DT；不编译；不加载新模块；不联网；不 sudo；不新增 MMIO/SCM。
- 只读 `/sys`、`/proc`、`/sys/fs/pstore`、`/sys/firmware/devicetree`。
- 目的：补齐“是否有其他 pstore record”“console 是否回卷”“是否有现有驱动暴露 reset reason”
  这三个事实缺口。

### 8.2 命令

```sh
mount -t pstore pstore /sys/fs/pstore 2>/dev/null || true
ls -la /sys/fs/pstore
wc -c /sys/fs/pstore/* 2>/dev/null
for f in /sys/fs/pstore/*; do echo "=== $f"; cat "$f"; done

cat /proc/cmdline
zcat /proc/config.gz 2>/dev/null | grep -E 'CONFIG_(PANIC|LOCKUP|PSTORE|FTRACE|ARM64_PSEUDO_NMI|CMDLINE|QCOM_WDT|M2181_HAVEN)'
cat /proc/device-tree/chosen/bootargs 2>/dev/null
cat /proc/device-tree/chosen/bootreason 2>/dev/null
ls -la /sys/firmware/devicetree/base/chosen 2>/dev/null
for f in /sys/firmware/devicetree/base/chosen/*; do echo "=== $f"; cat "$f" 2>/dev/null; done

ls -la /sys/class/watchdog 2>/dev/null
for d in /sys/class/watchdog/*; do
    echo "=== $d"
    cat "$d/identity" "$d/state" "$d/bootstatus" 2>/dev/null
done

ls -la /sys/bus/nvmem/devices 2>/dev/null
ls -la /sys/bus/spmi/devices 2>/dev/null
ls -la /sys/kernel/debug/qcom_stats 2>/dev/null

dmesg | grep -iE 'pstore|ramoops|watchdog|SError|panic|reset' || true
cat /proc/uptime
cat /proc/modules
```

### 8.3 判定规则

- `/proc/config.gz` 与 host 构建配置不一致：先以运行配置为准重新判断 hardlockup/pstore/
  cmdline 能力，避免把 host `.config` 当成运行 Image。
- 出现 `dmesg-ramoops-*`：说明有 panic/oops 被记录；读取其文本，按 `SError Interrupt` /
  `Unable to handle` / `Kernel panic` 分类。这是强证据。
- 只有 `console-ramoops-0`，且大小 < 512 KiB、末行是 CTL 行：确认没有 panic/oops dump；
  console 没有回卷；`write after` 不是被 zone 回卷挤掉。
- `console-ramoops-0` 正好 512 KiB 或从半行开始：说明 console 回卷；tail 不能当权威最后一行。
- `/sys/class/watchdog/*/bootstatus` 或 `chosen/bootreason` 有值：可用于区分 watchdog/PMIC/bootloader reset。
- 这些路径都不存在：reset reason 在当前主线不可观测，保持“外部 reset 未知”的结论。

### 8.4 能/不能证明

- 能证明/否定：是否有其他 pstore record；console 是否回卷；当前 Image 的 pstore 是否健康；
  是否存在现有驱动暴露的 reset reason。
- 不能证明：bus stall 与 silent external reset 的二选一；CTL 是否 unclocked；ownership；根因。
- 若 inventory 仍只有 console 且无 reset reason，下一步要提高区分能力就只能在 Image 层加
  hardlockup/PMU/NMI 或 reset-reason 驱动；那不再是本轮“低风险/有界”方案，且收益不确定。
  本文不把它作为第二个方案提出。

## 9. Image / boot / module / 不可用分类

| 方案 | 需要重建 Image | 需要 boot/DT 改动 | 纯 module 可做 | 结论 |
|---|---|---|---|---|
| 用户态 pstore/reset inventory | 否 | 否 | 否（不需要 module） | **唯一有界下一步** |
| `panic_on_warn` / `panic_on_oops` 运行时 sysctl | 否 | 否 | 否 | 可做但不增加关键证据 |
| `panic_on_warn` / `panic_on_oops` 作为 cmdline | 是（`CMDLINE_FORCE=y`） | 否 | 否 | 无必要 |
| hardlockup + PMU/NMI | 是 | 是 | 否 | 有潜力但非低风险 |
| softlockup / hung task | 是 | 是 | 否 | 不适用 |
| `PSTORE_FTRACE` / `FTRACE` + `ftrace-size` | 是 | 是 | 否 | 非有界 |
| ramoops `max_reason` / `kmsg_bytes` | 是（cmdline）或 DT | 是 | 否 | 当前不需要 |
| console 屏障/readback | 是 | 否 | 否 | 不可取（新 MMIO、无保证） |
| kdump/kexec | 是 | 是（crashkernel） | 否 | 当前不可用 |
| reset-reason 驱动 | 是 | 是 | 否 | 当前不支持；原始 PMIC 读取禁止 |
| 任意 SCM/MMIO/skip CTL/catalog 更换 | — | — | — | **不可用** |

## 10. 事实 / 假设 / 局限

### 事实

- 最新失败仍是 `CTL_PREPARE write before`，无 after、无 panic、自动恢复 Linux uptime 43.27。
- pstore console 记录 39,929 字节（capture wrapper 文本 39,941，见更正 01）/ 512 KiB zone，末行完整换行；没有回卷。
- ramoops console 是 legacy；`CONFIG_PREEMPT=y`，非 RT，正常上下文 legacy 打印 direct。
- 最新 console 无 panic/SError/oops/CPU trace 文本；唯一 `panic` 文本是 cmdline `panic=0`。
- 既有 post-test 目录列表只有 `console-ramoops-0`，无 `dmesg-ramoops-*`；inventory live 01 再次确认 39929 字节、无 dmesg。
- 当前 Image 无 hardlockup/softlockup/hung task/pseudo-NMI；`maxcpus=1`。
- `CONFIG_QCOM_WDT` 不匹配 stock `qcom,msm-watchdog`；stock 节点 disabled。
- 没有主线 reset-reason 驱动；`qcom-pon` 只写 reboot-mode；`qcom_stats` 无 reason。
- `CTL_PREPARE 0xd0` 是本次 kickoff 路径的第一个 CTL MMIO；`clear_pending_flush` 是软件-only，
  更早的 mode_set 路径未逐寄存器记录。
- `writel_relaxed` 是 relaxed store 到 `MT_DEVICE_nGnRE`；不能假设一定阻塞。

### 假设

- 既有 pstore 的“只有 console”在最新一次也成立（尚未 ls 确认）。
- 缺少 `write after` 是因为 CPU 未到达下一条 `pr_info()`，而不是 console 缓冲丢失。
- 外部 reset 源可能是 firmware/HH watchdog/PMIC/电源，未能观测。
- stock reset-reason 节点即使存在，也未必真的在本次 reset 写了有效值。

### 局限

- 最新 capture 没有 `ls /sys/fs/pstore`；只有更早的列表。
- 最新 UBWC-skip bundle 没有 `.config`；运行配置需下一次从 `/proc/config.gz` 确认。
- 没有硬件访问；没有 readback；没有 SCM；没有 reset-reason 读取。
- 没有 lockup/NMI/ftrace，因此无法在 CPU 停住时取 backtrace。
- 不能区分 bus stall 与未记录的 external reset；不能证明 ownership 或根因。
- `panic=0` 意味着 panic 会挂住而不是自动重启；观察到的重启在 `panic_timeout` 之外。
- 本审计不提出第二个硬件实验，也不建议组合 skip/reset/high regbus。

## 11. 参考

最新实机：

- `build/mdss-ubwc-skip-live-01/result.json`
- `build/mdss-ubwc-skip-live-01/post-test-ramoops.txt:120,158-161,485-499`
- `build/mdss-ubwc-skip-live-01/setup-result.txt`（`Y/N/N`：skip_mdss_ubwc=Y、skip_core_reset=N、regbus_high=N）
- `build/mdss-ubwc-skip-live-01/setup-result.txt.raw`（capture 命令只读 `console-ramoops-0`）

既有 pstore 列表：

- `build/kms-commit-live-01/post-test-ramoops.txt:3-4`
- `build/kms-light-live-02/post-test-ramoops.txt:3-4`
- `build/kms-encoder-pending-live-01/post-test-ramoops.txt:2-3`
- `build/kms-plane-live-01/post-test-ramoops.txt:2-3`
- `build/kms-ctl-trace-guard-live-01/post-test-ramoops.txt:2-3`
- `build/reconnect-20261124-01/linux-state.txt:7-8`

config / DT：

- `build/kernel-display-light-diagnostic-01/.config:116,579,592-594,4594,5003-5004,9274,10455-10458,10822-10828,11591-11596,11675`
- `dts/sm8350-meizu-m2181-usb.dts:75-81`

源码：

- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.c:29,149-158,160-196`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_util.c:90-100`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c:850,890`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c:1871,1891-1936`
- `sources/linux-6.18/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c:1410`
- `sources/linux-6.18/drivers/gpu/drm/msm/msm_io_utils.c:86`
- `sources/linux-6.18/arch/arm64/include/asm/io.h:270`
- `sources/linux-6.18/arch/arm64/include/asm/pgtable-prot.h:42`
- `sources/linux-6.18/kernel/printk/internal.h:31-35`
- `sources/linux-6.18/kernel/printk/printk.c:2388-2425`
- `sources/linux-6.18/kernel/printk/printk_safe.c:59-73`
- `sources/linux-6.18/fs/pstore/platform.c:150-171,291-298,394-407`
- `sources/linux-6.18/fs/pstore/ram.c:29-46,676-679,787-796`
- `sources/linux-6.18/kernel/panic.c:56,63,72,513,523,557,861`
- `sources/linux-6.18/arch/arm64/kernel/traps.c:932-945,979-984`
- `sources/linux-6.18/drivers/watchdog/qcom-wdt.c:329-338`
- `sources/linux-6.18/drivers/watchdog/m2181_haven_handoff.c:52-68`
- `sources/linux-6.18/drivers/power/reset/qcom-pon.c:30-45,88-95`
- `sources/linux-6.18/drivers/soc/qcom/qcom_stats.c`（无 restart/reason）

stock FDT：

- `build/stock-ctl-reference-01/stock-live-fdt.dts:10251-10260,12031-12040,29315-29325,31147-31150`

本审计产物：

- `build/display-reset-telemetry-audit-01/evidence.md`
- `build/display-reset-telemetry-audit-01/summary.json`
- `build/display-reset-telemetry-audit-01/options.md`
- `build/display-reset-telemetry-audit-01/README.md`
