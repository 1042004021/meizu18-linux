# 魅族 18 Mobian 文件读取复位排查

测试日期为 2026-12-03（北京时间）。设备运行 Linux 6.18 Stage A1。用户观察到空闲时稳定，持续逐文件读取可触发复位。复位以启动 ID 变化确认，SSH 超时包含断连检测延迟。下表的复位时间取最后一条读取进度。GB 为十进制，GiB 为二进制。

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

## 结论

- **不是 UFS 问题。** 原始块顺序读、随机读、4/8/16 路并发都稳定，UFS 传输/复位/中止错误计数全程为 0。MCQ、hibern8、时钟门控、UFS runtime PM 均不是触发条件。
- **不是时间、温度或测得的电池电压。** 限速后复位推迟到 37.5 秒；复位时的 IIO 电压与稳定的原始读取相当。
- **不是固定坏物理页。** 预占 1 GiB 内存后，复位点随可用内存前移。
- **触发条件不是低空闲内存本身，而是低空闲内存下首次需要大量回收页缓存。** 6.5 GB 私有匿名内存把 `MemFree` 压到 87 MB 也没有复位；而页缓存填到 5.3–5.6 GB 时复位。把 low 水位从 48 MB 调到 337 MB、再到 1.21 GB，复位始终发生在刚跌破新 low 时。
- **页回收本身正常。** `MADV_PAGEOUT` 和 cgroup `memory.reclaim` 都能在空闲充足时回收 1.5 GB 以上而不复位。可疑的是水位触发的 **zone reclaim / kswapd 路径**，而不是通用的 folio 回收。
- 复位未在 pstore 留下 panic/Oops，更像硬复位或固件复位；根因仍需内核侧进一步定位。

## 卡死栈定位

在解除缓存上限、全速遍历并复现后，用 50 ms 采样 `/proc/<pid>/stack`、每秒 SysRq `l` 和 `/dev/kmsg` 直写磁盘，抓到卡死瞬间：

- 遍历进程处于 D 状态，栈为 `folio_wait_bit_common → filemap_get_pages → filemap_read → ext4_file_read_iter`，即在等一个不释放的页缓存 folio 锁；此时 `Cached` 约 5.4 GB、`MemFree` 约 1.2 GB。
- 同一时刻 UFS 完成线程在 `ufshcd_compl_one_cqe → scsi_dma_unmap → iommu_unmap → arm_smmu_tlb_inv_range_s1`。
- 随后所有需要写盘的日志也停止，说明 UFS 完成没有返回；约 6 秒后看门狗复位。

已排除 ext4 large folio：把 `ext4_should_enable_large_folio()` 改为恒定 `false` 的开发内核仍在 5.55 GB 复位。

SMMU 方向也做了两项运行验证：

- `iommu.passthrough=1`：UFS 在早期无法启动，USB 不枚举，说明该 UFS 配置依赖 SMMU 地址翻译，passthrough 不可用。
- `iommu.strict=0`（惰性 TLB 失效）：正常启动，但仍在 5.62 GB 复位。同步 TLB 失效不是触发点。

因此 SMMU 翻译模式被排除，问题仍在低水位页缓存回收与 UFS 完成/folio 解锁的交界处。

## 公开资料对照

- **CVE-2025-68821（fuse: fix readahead reclaim deadlock）** 的栈形状与本机最接近：`folio_wait_bit_common` → `truncate_inode_pages_range` → `*_evict_inode` → `shrink_dentry_list`。机制是 readahead 持 folio 锁时进入回收，回收又 evict 同一 inode，truncate 等锁形成死锁。该修复在 6.18.3 之后，且是 fuse 专用。
- 本机是 ext4，且**保持所有文件描述符打开（钉住 inode）后仍在 5.66 GB 复位**，因此不是该 CVE 的简单 inode 驱逐路径。
- 2026-11 的 **Qualcomm SMMU-500 TLBIVA/TLBIVAL granule erratum** 补丁修改的正是本机栈里的 `arm_smmu_tlb_inv_range_s1`，但受影响 SoC 列表不含 SM8350，症状是 stale TLB 导致 use-after-free，不是本机的等待/卡死。
- Qualcomm 文档对 UFS SMMU 故障给出的下游办法是 DT 里 `qcom,iommu-dma = "bypass"`；主线不实现该属性，通用 `iommu.passthrough=1` 会让本机 UFS 无法启动。
- 6.18.3/10/30/51 稳定版 changelog 中没有找到与本机页缓存回收死锁对应的修复。

目前没有找到完全匹配的公开问题，可能是本移植的 out-of-tree UFS 模块/stock DT 或 6.18.0 基线特有。

## 规避方案

在空闲充足时用 cgroup `memory.high` 提前回收页缓存，避免全局缓存把 `ZONE_NORMAL` 压到 low 水位。`user.slice` 与 `system.slice` 的 drop-in 见 `mobian/systemd/`：

```sh
sudo install -D -m 0644 mobian/systemd/user.slice.d/50-m2181-memory.conf \
  /etc/systemd/system/user.slice.d/50-m2181-memory.conf
sudo install -D -m 0644 mobian/systemd/system.slice.d/50-m2181-memory.conf \
  /etc/systemd/system/system.slice.d/50-m2181-memory.conf
sudo systemctl daemon-reload
```

配置为 `user.slice` 3.5 GiB、`system.slice` 1 GiB，总页缓存上限约 4.5 GiB，留出约 1 GiB 以上空闲余量。重启后已确认生效，并在 8 核、Phosh 运行下完成整盘遍历。限制的是页缓存上限，不影响匿名内存；代价是缓存容量变小，长期日常使用仍需观察。

## 后续

- 在关闭该规避时复现并抓取 zone reclaim / kswapd 路径的内核栈，确认具体缺陷。
- 验证更长时间、更多真实负载（浏览器、apt）下的稳定性，以及 3.5 GiB 上限对交互延迟的影响。
- SMMU 模式已验证为否定；下一步用 lockdep/ftrace 或 UFS 完成线程栈定位 folio 解锁与完成阻塞点。
- 在根因修复前，不建议移除上述上限。

本文使用脱敏汇总数据。当前尚无经过验证的内核根因修复，也还没有完整可刷写的 `userdata.img`。
