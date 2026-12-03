# 魅族 18 Mobian 文件读取复位排查

测试日期为 2026-12-03（北京时间）。设备运行 Linux 6.18 Stage A1。用户观察到空闲时稳定，持续逐文件读取可触发复位。复位以启动 ID 变化确认，SSH 超时包含断连检测延迟。下表的复位时间取最后一条读取进度。GB 为十进制，GiB 为二进制。

**本轮更新：仅恢复 SMEM 的 2 MiB 分配器保留，已跨 2 次正常启动通过全部 7 项已知复现回归测试，累计普通读取 105.46 GB，无意外复位。** 这是有效修正的实测证据，不是长期稳定性保证；仍保留日用内存规避与原镜像回滚，不据此开始 `userdata.img` 构建或刷写。

## 测试记录

| 测试 | 观测结果 |
| --- | --- |
| 普通逐文件 buffered 读，4 核，停止 Phosh/Phoc | 11.51 秒、5.36 GB、4,677 个已打开文件时最后报告进度，随后复位 |
| 同上，文件以 `O_NOATIME` 打开 | 11.01 秒、5.28 GB 时最后报告进度，随后复位 |
| `O_NOATIME` 加逐文件 `POSIX_FADV_DONTNEED` | 20 秒、9.22 GB、6,379 个已打开文件，无复位 |
| 文件级 `O_DIRECT`，保留逐文件打开和 extent 查找 | 20 秒、5.62 GB、4,742 个已打开文件，无复位。跳过未对齐尾部 |
| 普通 buffered 短测，`O_NOATIME` | 8 秒、3.43 GB，无复位。`Cached` 从 373,352 增至 3,717,396 kB |
| 分区原始顺序 `O_DIRECT`，8 核 | 52 秒限时，最后报告 53.4 GB，无复位 |
| 分区原始顺序 `O_DIRECT`，4 核，停止 Phosh | 18 秒限时，最后报告 13.78 GB，无复位。ADC 最低 3.821 V |
| 分区原始随机 `O_DIRECT`，128 KiB，单路 | 15 秒、28,188 次、3.69 GB，无复位 |
| 分区原始随机 `O_DIRECT`，128 KiB，4、8、16 路 | 各 15 秒，分别 69,038、77,523、72,359 次，9.05、10.16、9.48 GB。均无复位，UFS 错误计数无增量 |
| `read_ahead_kb=0`，buffered 读 | 20 秒、0.65 GB，无复位。约 33 MB/s，未达到常见复位读量 |
| `read_ahead_kb=32`，buffered 读 | 12.01 秒、5.33 GB 时最后报告进度，随后复位 |
| `nr_requests=8`，buffered 读 | 11.50 秒、5.35 GB 时最后报告进度，随后复位 |
| UFS `power/control=on`，关闭时钟门控、自动 hibern8、时钟调频 | 11.52 秒、5.37 GB 时最后报告进度，随后复位 |
| 早期 hibern8 补丁及 MCQ 关闭试验 | hibern8 补丁消除了退出超时，但本地读取仍复位；关闭 MCQ 也仍复位，日用配置恢复 `mcq=Y` |
| buffered 读限速到约 150 MB/s | **37.5 秒、5.48 GB** 才复位；若由时间触发应在约 11.5 秒、1.7 GB 时复位 |
| 先占住 1 GiB 私有匿名内存，再 buffered 读 | 复位点前移到 **4.38 GB 读取 / `Cached` 4.66 GB** |
| `mmap` 页错误填充，不走 `read()`/预读 | **5.44 GB 时复位**，与 buffered `read()` 行为一致 |
| `MADV_PAGEOUT` 回收 1.61 GB 已缓存文件页（空闲约 4.9 GB） | 无复位，`Cached` 1.95→0.38 GB |
| cgroup `memory.reclaim` 回收约 1.5 GB（空闲约 4.9 GB） | 无复位，返回 `EAGAIN`（部分回收），`Cached` 1.95→0.39 GB |
| `watermark_scale_factor=500`（Normal low≈337 MB） | 在空闲约 337 MB、刚跌破 low 时复位 |
| `watermark_scale_factor=2000`（Normal low≈1.21 GB） | 在空闲约 1.21 GB、刚跌破 low 时复位 |
| 临时 session cgroup `memory.high=4G`，4 核，停止 Phosh | 45 秒、10.92 GB、9,378 个文件，无复位，缓存稳定在约 4.65 GB |
| `user.slice` 3.5G + `system.slice` 1G，8 核，Phosh 运行 | 完整遍历 **41,696 个文件、13.04 GB、32.6 秒**，无复位；缓存 3.95 GB，Normal 空闲约 1.58 GB |
| 私有匿名内存填充 6.5 GB，页缓存约 0.35 GB | `MemFree` 87 MB、`MemAvailable` 158 MB，direct reclaim 启动（`allocstall` 3、`pgscan_direct` 4708），**无复位** |
| 预读 `/usr` 中 1 GiB 文件，停止持续读取，再分配 6 GiB 私有匿名内存并保持 30 秒 | **无复位**；`Cached` 1,304,264→347,820 KiB；`pgscan_kswapd` 增加 300,160、`pgsteal_kswapd` 增加 244,447；最低 `MemFree` 64,108 KiB；无 OOM |
| 持有 6 GiB 私有匿名内存，以固定 128 KiB 缓冲区对根分区执行 `O_DIRECT` 读取 30 秒 | **无复位**；读取 9.76 GB、74,474 次；最低 `MemFree` 88,120 KiB；UFS 错误计数无增量 |
| 持有 5.5 GiB 私有匿名内存，再循环普通读取 `/usr` 系统文件 | **两次均复位**；诊断重测最后成功读进度约 128 MB、17 个文件；开始读取时 `Cached` 约 0.37 GB，尚未取得故障瞬间的缓存量和回收栈 |
| 同上，限速 40 MB/s，全程 50 ms 采样 | 约 135 MB 最后有效读进度后失联；最后 Normal 空闲约 107 MiB、low 约 49 MiB，所有扫描/回收计数仍为 0。用户进入 fastboot 后刷回日用并激活 A，核验恢复正常 |
| 独立 ftrace/kprobes 内核及匹配模块，单核，5.5 GiB 匿名内存 + 40 MB/s 普通读取 | **仍复位**；主机保留约 9.6 MB 跟踪。最后有效内存采样累计读约 81 MB，Normal free/low 约 159/47 MiB，回收计数仍为 0；已捕获末段读请求的完成路径 |
| 日用内核不变，仅以 FDT `/memreserve/` 保留 SMEM 2 MiB，8 核，5.5 GiB 匿名内存 + 40 MB/s 普通读取 | 跨 2 次启动，各 **30 秒、约 1.20 GB，均无复位**；最低 `MemFree` 分别为 `79,312/79,700 KiB`；回收启动，无 OOM，UFS 错误为 0 |
| 同一 SMEM 候选，5.5 GiB 匿名内存 + 不限速普通读取 | 跨 2 次启动，**30 秒、21.27 GB / 60 秒、41.49 GB，均无复位**；完成 19/38 个 1 GiB 工作集循环；最低 `MemFree=62,976 KiB`；回收正常发生，无 OOM，UFS 错误为 0 |
| 同一 SMEM 候选，原始逐文件完整遍历，独立无上限 cgroup，8 核、Phosh | **3 次均完成 43,112 文件、约 13.43 GB，耗时 28.23/29.72/32.54 秒，无复位或读取错误**；最终缓存约 6.66–6.70 GB；测试 cgroup 峰值约 6.65–6.68 GB，无 high/max/OOM 事件 |

## 结论

- **未观察到 UFS 传输层错误。** 原始块顺序读、随机读、4/8/16 路并发都稳定，UFS 传输/复位/中止错误计数全程为 0。MCQ、hibern8、时钟门控、UFS runtime PM 的相关开关试验未消除复位；但这些证据不能排除主机侧 DMA、SMMU 或 I/O 完成路径。
- **未观察到固定时间或测得的电池电压阈值。** 限速后复位推迟到 37.5 秒；复位时的 IIO 电压与稳定的原始读取相当。该观测不能排除未捕获的瞬态硬件问题。
- **暂不支持固定坏物理页假说。** 预占 1 GiB 内存后，复位点随可用内存前移，大容量匿名内存写入也稳定；但这不是完整的 RAM 数据完整性测试。
- **低空闲内存本身、以及绝对缓存量达到 5 GB，都不是必要的触发解释。** 匿名内存独占大部分 RAM 可以稳定；持有 5.5 GiB 匿名内存后，普通读取仅前进约 128 MB 即再次复位。此前调整 low 水位会移动复位点，说明内存压力与分配/回收的交互仍值得关注，但不能把相关性当成已定位的根因。
- **已有缓存的全局回收也能成功。** 除空闲充足时的 `MADV_PAGEOUT` / cgroup `memory.reclaim` 外，停止持续读盘后再以匿名内存施压，也能触发 `kswapd` 和 direct reclaim，回收约 1 GB 文件页并在极低空闲下稳定保持 30 秒。因此不能再概括为“进入全局页缓存回收就必然复位”。本机 `zone_reclaim_mode=0`；全局 `kswapd` 回收与可选的 NUMA zone reclaim 不是同一机制。
- 复位未在 pstore 留下 panic/Oops，更像硬复位或固件复位；根因仍需内核侧进一步定位。
- **确认一个固件保留内存配置缺陷，且单变量修正已通过跨启动已知复现验证。** 禁用 `/reserved-memory/smem@80900000` 不只禁用驱动，也让早期扫描跳过该区域，原先的 2 MiB SMEM 被分配器当成 RAM。仅恢复分配器保留、保持驱动禁用后，2 次正常启动中的 4 次限速/不限速压力读取、3 次无上限完整遍历全部通过。尚未直接捕获到 SMEM 被覆盖及具体复位来源，也未排除保留内存改变分配布局的间接作用，不能把机制推测或长期稳定性写成已证实事实。

## 卡死栈定位

在解除缓存上限、全速遍历并复现后，用 50 ms 采样 `/proc/<pid>/stack`、每秒 SysRq `l` 和 `/dev/kmsg` 直写磁盘，抓到卡死瞬间：

- 遍历进程处于 D 状态，栈为 `folio_wait_bit_common → filemap_get_pages → filemap_read → ext4_file_read_iter`，说明在等待文件页状态/锁；此时 `Cached` 约 5.4 GB、`MemFree` 约 1.2 GB。仅凭等待栈，不能证明锁循环、遗漏解锁或永久死锁。
- 同一时刻 UFS 完成线程在 `ufshcd_compl_one_cqe → scsi_dma_unmap → iommu_unmap → arm_smmu_tlb_inv_range_s1`。
- 随后写盘日志停止，约 6 秒后复位。复核同一份旧记录，UFS 中断线程在较晚的采样中还出现过 `scsi_done → blk_mq_complete_request`；没有请求 ID 关联，不能断言同一请求的 SMMU unmap 永久没有返回。约 6 秒的延迟符合看门狗类复位，但仍需独立复位原因证据。

禁用 ext4 large folio 未能防止复位：把 `ext4_should_enable_large_folio()` 改为恒定 `false` 的开发内核仍在 5.55 GB 复位，不能将禁用 large folio 作为修复。

SMMU 方向也做了两项运行验证：

- `iommu.passthrough=1`：该实验镜像未能启动至 USB 枚举，需要手动 fastboot 恢复；没有取得早期故障栈。只能确认此绕过方案在当前组合下不可用，不能仅据此确定失败部件或故障机制。
- `iommu.strict=0`（请求惰性 TLB 失效）：正常启动，但仍在 5.62 GB 复位。该设置未解决问题；未对每条实际失效路径的行为逐一确认，不能据此排除全部 SMMU/TLB 问题。

以上是早期采样及其局限；后续独立跟踪已捕获到末段 I/O 完成返回，不能继续以“回收已经阻塞 I/O”作为前提。SMMU/DMA 路径仍不能仅凭这些采样全部排除。

## 进一步对照：回收、直接 I/O 与普通文件读取

本轮使用独立、临时的 `m2181pressure.slice` 承载测试服务，`memory.high=max`；日用 `user.slice=3500M` / `system.slice=1G` **全程保留**。服务有运行时限，分配进程 `oom_score_adj=1000`，无 swap；日志经 SSH 直接保存在主机，未将诊断日志写回被测 UFS。只读取 `/usr` 系统文件或以只读方式打开根分区，不读取私人文件、不刷写分区或修改启动策略。全程使用日用镜像、8 核、Phosh、MCQ=Y。

1. **停止持续读盘后的回收：稳定。** 预读 1 GiB 后等待设备空闲，再分配并实际写入 6 GiB 私有匿名内存，保持 30 秒；`kswapd` 扫描和回收计数明显增长。压力阶段仍有系统后台 I/O（约 22 MB 读取、17 MB 写入），所以应称“无持续测试读取”，而不是“完全没有 I/O”。
2. **低空闲下固定缓冲区直接读盘：稳定。** 持有同样大小的匿名内存，连续 `O_DIRECT` 读取 30 秒、9.76 GB。此结果支持继续聚焦文件页读入与内存压力的交互，但固定缓冲区不覆盖持续更换 DMA 物理页的所有情况，不能排除整个 DMA/SMMU 子系统。
3. **低空闲下普通读取：复位。** 持有 5.5 GiB 匿名内存，拟循环读取约 1 GiB 的系统文件工作集，两次都未完成首轮。诊断重测从开始读取到最后成功进度约 0.26 秒，累计约 128 MB；开始读取时 `Cached=357,376 KiB`，Normal 空闲约 199 MiB、low 约 47 MiB。该数值不是故障瞬间的缓存量。最后有效采样还没有证明回收在故障前进入哪条具体路径。

随后将同一普通读取限速到 40 MB/s，并修正采样器：在匿名内存分配阶段也保持 50 ms 间隔，避免阶段切换后仍睡眠 0.5 秒而错过短故障。最后有效采样累计读入 `135,035,368` 字节，`Cached=433,812 KiB`、`MemFree=507,868 KiB`；Normal `free=27,327` 页、`low=12,613` 页（约 107/49 MiB），`pgscan_kswapd`、`pgscan_direct`、`pgsteal_*`、`allocstall_normal`、`oom_kill` 均为 0，`kswapd` 仍在睡眠。采样不是故障瞬间的同步快照，但它进一步削弱了“已进入全局回收死锁”的解释。下一步必须同时观察文件页分配、DMA/SMMU 和 I/O 完成，而不能预设回收已经发生。SSH 失联后用户手动进入 fastboot，仅刷回已验证的 `boot_a` 并激活 A，日用镜像、8 核、Phosh、MCQ 和内存上限均已重新核验。

由此得到更小的复现条件：**匿名内存高占用 + 普通文件读取**，无需先累计读取 5 GB 或保留 5 GB 缓存。不能据此宣布 folio 锁死锁。随后已用内核与模块 ABI 一致的独立调试构建，关联请求提交、UFS 完成、DMA unmap、块层完成与文件页完成，并同时观察分配/回收事件，结果见下文。

各次复位恢复后均已核验日用镜像、8 核、Phosh、MCQ 与原有内存上限；需要刷回镜像时只操作 `boot_a`，未修改 B 槽或 GPT。原始日志留在私有主机工作区，本文只记录汇总数据。

## 独立内核跟踪：不能据页等待栈认定死锁

构建 `6.18.0-m2181-trace01`，启用 ftrace/kprobes，重新编译并检查匹配的 initramfs、UFS 模块及 1,398 个运行时模块；依赖检查无告警，模块安装在单独目录，不覆盖日用模块。低压力校验无 trace buffer overrun、dropped events 或 kretprobe misses。`folio_wait_bit_common` 的直接探针注册返回 `EINVAL`，等待侧仍由任务栈观测。

单核、持有 5.5 GiB 匿名内存、40 MB/s 普通读取仍触发复位，主机保存约 9.6 MB 跟踪。最后有效内存采样累计读入 `81,334,936` 字节，Normal free/low 为 `40,609/12,108` 页，所有扫描/回收计数仍为 0。已收到的跟踪包含末段读请求的 UFS 完成、DMA unmap 返回及 folio 完成事件；截断时剩余 3 个未配对 UFS 请求均为后台写入，不是未完成的测试读请求。复位切断了后续传输，不能用已收到的记录证明最后一瞬间不存在其他故障。

文件页分配跟踪中，最后两个低于 4 GiB 的 folio 引出了低地址区域审计，其中一个分配在 `0x80600000`。但原厂 DT 也未保留 `0x80600000–0x806fffff`，因此不能将这块空隙直接判为非法内存。真正明确的配置问题是相邻 SMEM 区域的保留失效。跟踪没有直接证明已写入 SMEM，也未确认具体复位来源。测试后先刷回并核验原日用镜像，再构建下一节的独立候选。

## SMEM 保留区：单变量验证

原厂 DT 将 `0x80900000–0x80afffff` 的 2 MiB 定义为 SMEM `no-map` 保留区。当前日用 DT 的 `/reserved-memory/smem@80900000` 同时带有 `no-map` 和 `status="disabled"`。Linux 6.18 的 `drivers/of/of_reserved_mem.c:fdt_scan_reserved_mem()` 在调用保留函数前先检查 `of_fdt_device_is_available()`，因此 disabled 节点的 `reg` 和 `no-map` 都不会生效。

原日用镜像在线确认：

```text
80894000-80afffff : System RAM
```

首个候选仅在 FDT 保留表增加：

```dts
/memreserve/ 0x0000000080900000 0x0000000000200000;
```

可审阅补丁为 [`dts/experiments/smem-reservation-only.patch`](../dts/experiments/smem-reservation-only.patch)。它尚未替换仓库的日用 DTS 或 `boot/daily-lock.json`；公开 DTS 加这一条保留声明已重编译验证，可逐字节复现下表的候选 DTB。候选保留原日用内核、initramfs、模块和所有 DT 节点/属性，不启用 SMEM 驱动，不增加 SMMU 参数。`/memreserve/` 阻止页分配器使用这段物理内存，**不等同于恢复原 `no-map` 语义**；本轮只检验恢复分配器保留是否足以避免已知复位条件。

离线校验和：

| 项目 | SHA-256 |
| --- | --- |
| 未改变的日用内核 | `4a80a7bfd5f59ec0b4c0d082858d419f48685be11f0ccd06a23d9ef2e9d4745a` |
| SMEM 候选 DTB | `f259626343f26d47797094183a7fe40c36ea43e7db5f91780bb890fee9f3ce46` |
| SMEM 候选 boot_a | `e004471f60f6506fe7a78a35da7cac1f2dde49a10e6be9d4480faa9c3450cabd` |
| 原日用回滚 boot_a | `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b` |

只写入 `boot_a`，读回核验完整分区哈希后正常重启。在线 FDT 保留表含有新增条目，`smem` 状态仍为 disabled；内存总量减少恰好 `2,048 KiB`，`/proc/iomem` 显示：

```text
80894000-80afffff : System RAM
  80900000-80afffff : reserved
```

完成首轮后正常重启一次，再重复测试。全部 7 项结果如下；“启动 1/2”代表两次已核验的正常启动，不是意外复位。

| 启动 | 测试 | 普通读取字节数 | 读取耗时 | 最低 MemFree（KiB） | 结果 |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | 5.5 GiB 匿名内存 + 40 MB/s | 1,199,340,008 | 30.018 s | 79,312 | 通过 |
| 1 | 5.5 GiB 匿名内存 + 不限速 | 21,272,068,736 | 30.001 s | 73,148 | 通过 |
| 1 | 原始完整遍历，43,112 文件 | 13,426,807,208 | 28.23 s | 82,028 | 通过 |
| 2 | 5.5 GiB 匿名内存 + 40 MB/s | 1,200,388,584 | 30.016 s | 79,700 | 通过 |
| 2 | 5.5 GiB 匿名内存 + 不限速 | 41,487,677,280 | 59.999 s | 62,976 | 通过 |
| 2 | 原始完整遍历，43,112 文件 | 13,434,893,908 | 29.72 s | 77,912 | 通过 |
| 2 | 再次原始完整遍历，43,112 文件 | 13,434,893,908 | 32.54 s | 73,152 | 通过 |

累计普通读取 `105,456,069,632` 字节。这里统计 `read()` 返回字节，包括命中缓存的读取，不等于 UFS 实际介质读取量。4 次匿名内存压力测试均达到完整 `5,905,580,032` 字节分配目标；完整遍历保留原脚本、逐文件普通读取及 `O_NOATIME`，未增加 `DONTNEED` 或改用 `O_DIRECT`。每次测试前执行相同的 `sync` / `drop_caches` 准备。

独立测试服务和父 `m2181pressure.slice` 的 `memory.high` / `memory.max` 均为 `max`，所有测试的 high/max/OOM 事件均为 0；3 次完整遍历的测试 cgroup 峰值分别为 `6,649,438,208`、`6,657,445,888`、`6,678,806,528` 字节，不是日用上限掩盖了故障。最后缓存分别为 `6,506,508`、`6,530,232`、`6,545,324 KiB`。文件数比早先增加，主要包括新增的独立调试模块，测试算法未变；跨启动读量有少量后台文件大小变化。

各测试前后启动 ID 一致；两次启动内没有意外重启、读取错误或 OOM，UFS 错误计数均为 0。最长压力读取中 `pgscan_direct` 增加 123,294、`pgscan_kswapd` 增加 6,691,796，说明本次成功并非因为始终没有触发回收。两次启动的内核日志均未检出 BUG/Oops/panic、I/O error、EXT4 error、SError 或 soft/hard lockup 关键字，最终 pstore 为空；这些检查不能替代长期稳定性测试。

结束后清理测试缓存并停止空的专用测试 slice；确认手机仍运行已测试的 `e004471f…` SMEM 候选，8 核、Phosh、MCQ=Y、日用上限和 boot-success timer 正常，SMEM 保留仍生效且驱动仍禁用。当前保留该候选继续观察，但不据此将仓库的原日用锁文件替换为新默认，也不撤销日用规避。

原日用回滚镜像保留，日用 `user.slice=3500M` / `system.slice=1G` 全程不改。B 槽、GPT、recovery 和启动成功策略未改；未构建或刷写 `userdata.img`。原始跟踪、日志和构建镜像只保留在私有工作区，公开材料仅包括源代码、补丁、说明及校验和。

## 公开资料对照

- **CVE-2025-68821（fuse: fix readahead reclaim deadlock）** 展示了 `folio_wait_bit_common` → `truncate_inode_pages_range` → `*_evict_inode` → `shrink_dentry_list` 的回收死锁机制，但本机抓到的读者栈是 `filemap_get_pages`，没有证明经过该 CVE 的完整调用链。修复针对 fuse，公开记录标记 6.18.3 已修复，不能因为同样出现 `folio_wait_bit_common` 就视为命中。
- 本机是 ext4，且**保持所有文件描述符打开（钉住 inode）后仍在 5.66 GB 复位**，因此不是该 CVE 的简单 inode 驱逐路径。
- 2026-11 的 **Qualcomm SMMU-500 TLBIVA/TLBIVAL granule erratum** 补丁修改的正是本机栈里的 `arm_smmu_tlb_inv_range_s1`。公开说明列出的 SoC 未明确提及 SM8350，示例症状是 stale TLB 导致 use-after-free；这说明尚缺适用性证据，而不是证明本机不受影响。
- Qualcomm 文档对 UFS SMMU 故障给出的下游办法是 DT 里 `qcom,iommu-dma = "bypass"`；主线不实现该属性，通用 `iommu.passthrough=1` 的本机实验未能启动至 USB 枚举，尚无早期故障栈。
- 抽查了 6.18.3/10/30/51 的单次稳定版 changelog，未发现明确匹配项；这不是对全部 6.18.y 修复的完整审计，不能据此判定新稳定版没有相关修复。

目前没有找到完全匹配的公开问题。移植相关修改、模块来源/ABI、DT 与 6.18.0 基线都需要继续核对；构建记录已有新编译 UFS 模块的启动验证，不能不核对实际加载来源就假定此前实验全部使用旧模块。

## 规避方案

用 cgroup `memory.high` 对日用 slice 的总内存施加回收和节流压力，减少进入已知复位条件的机会。`user.slice` 与 `system.slice` 的 drop-in 见 `mobian/systemd/`：

```sh
sudo install -D -m 0644 mobian/systemd/user.slice.d/50-m2181-memory.conf \
  /etc/systemd/system/user.slice.d/50-m2181-memory.conf
sudo install -D -m 0644 mobian/systemd/system.slice.d/50-m2181-memory.conf \
  /etc/systemd/system/system.slice.d/50-m2181-memory.conf
sudo systemctl daemon-reload
```

配置为 `user.slice` 3500 MiB（约 3.42 GiB）、`system.slice` 1 GiB。`memory.high` 作用于对应 cgroup 的**总计费内存，包括匿名内存、文件缓存及部分内核内存**；不是专用页缓存上限，也不是硬性容量截断或预留。超过后会触发回收/节流，`memory.max=max` 不代表匿名内存完全不受影响。此前“只限制缓存、不影响匿名内存”的表述错误；6.5 GB 匿名内存对照临时解除了相关上限，不能用它证明日用配置下匿名大户不被节流。

该规避已在 8 核、Phosh 运行下通过一次完整文件遍历，但不是根因修复，不保证所有内存与 I/O 组合稳定；位于这些 slice 之外的进程也不受这两个设置约束。长期交互延迟与真实负载稳定性仍需观察。

## 后续

- SMEM 单变量候选已通过跨启动已知复现验证；接下来观察更长时间的真实使用稳定性，保留日用 slice 上限与原回滚镜像，暂不更改仓库默认日用锁文件。
- 验证更长时间、更多真实负载（浏览器、apt）下的稳定性，以及 3.5 GiB 上限对交互延迟的影响。
- 独立调试内核和同配置重编译模块已完成验证；启用 ftrace/kprobes 会改变模块布局，不能直接混用日用模块。如 SMEM 候选再次复位，先恢复原日用，再按证据审计其他固件保留区或开展独立的 DMA/SMMU、稳定版基线对照。
- 当前不建议因压力回归通过就立即移除上述上限；上限调整应作为单独、有回滚的实验。

本文使用脱敏汇总数据。SMEM 保留区修正已通过已知复现测试，内核本体未改；具体复位机制和长期稳定性仍未完全确认。当前还没有完整可刷写的 `userdata.img`，后续构建或刷写仍需用户单独明确授权。
