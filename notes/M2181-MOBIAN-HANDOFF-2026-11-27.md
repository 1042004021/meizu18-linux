# 魅族 18（M2181）Mobian 交接 · 2026-11-27

工作目录 `/home/elder/satam2/meizu18-linux`。目标是在 Linux 6.18 上把 Mobian 做到日用。按用户顺序，先电源管理，再 Wi-Fi、蓝牙、实体按键、音频音量和亮度。显示和触摸必须内建、开机即用，保留 120 Hz。桌面更换和屏幕启动控制台暂缓。慢编译和刷机放后台，等完成通知，实机测试串行进行。

## 2026-11-27 最新续接：r6 已实刷失败，已恢复并完整核验原 bat1

用户明确要求科研模式：有希望就小步实测，崩溃后用日志定位，不要反复只做理论。
因此本轮已经执行一轮 r6 实刷＋诊断启动，不是停在草案。r6 相对 r5 仅删除 GPIO64
默认 output-low/bias-pull-down，保留其余内核、ramdisk、供电、时序及 30 MiB 隔离。
全分区候选哈希 `2a22d4428bdcac6cb4570e40d0ad63e941c60d666816e366f71f3a9e4ed68955`。
仍循环重启，用户进入 fastboot 后，已恢复原 bat1 并重启一次恢复系统。
当前 boot ID **25855e79-ed00-4cc5-92e6-c1bfa864bbff**，原 A 全量哈希匹配，B/policy
不变，主机独立校验 GPT 双份 CRC 及原始字节全部回到实测前。A successful/active/
bootable、retry **6**，原成功服务已在 90 秒正常确认；146 秒时核心服务 active、
零 failed units，普通 getty runtime stopped。不是停留在 fastboot 的旧断点。
临时早期 kmsg 采集实际救回两份 r6 内核日志，分别到 **17.396111 s / 13.095529 s**；
第一份已到 PCI 根端口/AER/GPIO64，随后 RTC/电池消息，无 WLAN 端点，也无已捕获
panic/异常栈，不能确定复位原因。归档 GPU/a6xx dmesg 哈希与测试前相同，不是新证据。
journalctl 需用 32 位十六进制 boot ID（带短横线的查询被拒绝），修正后恢复 856/753
条日志。证据在 `build/wifi-handoff-r6-20261127-01/`，看 `r6-postmortem.json`、
`recovered-kmsg/`、`r6-journals-fixed.json`、`recovery-independent-verified.json`。
临时采集服务/脚本/每秒同步 journald 配置已哈希核对后禁用并移入手机备份，日志保留；
journald 已按原配置重启，ath11k 仍禁止加载。日期修复和 retry-only reset 仍未执行。
下一步应做实用隔离实验：内置 PCIe host 不受模块黑名单控制，但 pwrseq-qcom-wcn 与
pci-pwrctrl-pwrseq 确实是模块；可先阻止它们自动加载，系统稳定后通过 SSH 分别加载，
区分 host/保留内存、PMU probe、真正 WLAN 上电阶段。尚未执行，勿声称已定位根因。

## 2026-11-27 较早续接：已构建默认关闭的诊断 DT 草案，未刷写

新增 `tools/m2181_prepare_wifi_dormant.py` 与 13 项回归，Wi-Fi 共 **47** 项通过。
草案目录 `build/wifi-dma-audit-20261127-01/dormant-draft-15567617555601/`，仅 DT
文件及 manifest，没有 boot 镜像/激活脚本；没有发送到手机或进行新手机读写。
七个实验入口（3 个供电 provider、PMU、PHY、PCIe、endpoint）默认 disabled，
WLAN_EN 不再强制方向/电平/偏置，原 RAM/保留区不变，不带 r5 隔离。仍释放四个
TLMM 引脚，早期 GPIO 方向读取未被门控，不能宣称绝对防重启。
关键限制：PCIE_QCOM=y（黑名单/晚期服务挡不住早期探测），CMDLINE_FORCE=y，
动态调试/ftrace/kprobes 关闭。OF_OVERLAY=y 不等于已经有运行时加载器。一次性
耐久许可、日志就绪握手、固定目标的运行时触发均未实现；无隔离草案也不能直接
启用 PCIe 重现已知 DMA 风险。详见 `notes/M2181-WIFI-DORMANT-DIAGNOSTIC-2026-11-27.md`。
原 bat1 本地恢复文件重哈希通过，仅证明文件完整，不是新的手机回读。
没有 kernel 重编译/boot 打包/刷写/重启/GPT 写入，日期与 retry 6→7 仍待处理。
新硬件测试仍须单独批准；不要把 47 项离线检查通过等同于可安全刷机或 Wi-Fi 修复。

## 2026-11-27 较早续接：完成供电/时序离线审计，未进行新硬件测试

详见 `notes/M2181-WIFI-SEQUENCE-AUDIT-2026-11-27.md`。新只读 SSH 回执确认同一
bat1 boot、全分区哈希、核心服务与 ath11k guard 正常；A successful/retry 6；日期
仍为 1970-01-01 且 NTP 未同步。本轮没有手机写入。
已确认原厂日志实际启用了 2.8 V PMR735A L7 天线开关，而 r5 没有对应显式控制，
不能因此断言物理断电或认定复位原因。五路主电源 RPMh ID 集合相同，但通用 PMU
输入/输出 AON 与 OEM WLAN AON 不能按名字直接互换。
修正先前时序结论：113.277 ms 是原厂校准后一次关断/再启用周期的日志间隔，
不是冷启动规约，也不能证明代码配置为 100 ms。通用驱动 bulk enable 异步执行并
等待完成，改数组排序不保证原厂顺序。静态 link-up IRQ/rescan 路径存在，但 r5
日志没有证明端点出现或复位原因。下一步需耐久日志和受控的分阶段取证设计，
不能直接重试 r5 或只改延时刷机。未准备新 boot 镜像，仍须另获刷写/重启批准。
新增离线审计工具及 13 项回归；现有与新增合计 34 项 Wi-Fi 测试通过。证据为
`build/wifi-dma-audit-20261127-01/sequence-audit-15034963140008.json` 及 tests 回执。
日期修复、retry 6→7 与 Wi-Fi 硬件实验仍是独立待办，不能声称已完成。

## 2026-11-27 较早续接：已通过 SSH 核验原 bat1 恢复成功

用户提供当前 SSH 凭据后，已实际登录 `root@192.168.77.2`，不要在笔记/回执记录密码。
后续优先使用 SSH，不要在可用时继续要求用户在手机敲命令。
经 SSH 临时停止抢读串口的普通 getty，回读 MainPID=0 / inactive；未更改持久配置。
当前 boot ID `fd0d79b3-bb20-48a7-9fb0-a3232f26d84f`，uptime 952 秒，原 bat1 启动分区
100663296 字节全量哈希已匹配，B 槽与启动成功策略哈希未变。PCIe disabled，无 r5
隔离节点。Phosh/SSH/UPower active，原受保护 baseline health check 通过。
A active/successful/bootable、retry **6**，GPT 双份有效且一致；主机核验仅 boot_a 属性
`0x57000000000000`→`0x77000000000000` 与对应 CRC 有变化，其他 GPT 原始字节一致。
启动成功服务已自动正常确认。不要再按“未确认/缺 ACL/SSH 不可用”的旧断点处理。
仍有一个旧 root `session-1.scope` failed，不能声称 failed units 为零。
已保全 pstore，并完成按明确 boot ID 的只读日志提取，不能用因时钟回拨错序的日志
直接归因。六份 r5 自动循环启动日志都确认 30 MiB no-map 隔离生效；第一份已到 PCI
host bridge/root port，但只有 `17cb:010c`，不是 WLAN ID，Wi-Fi 未恢复。后续日志不足
以确定复位原因，不能宣称是坏 RAM 或简单重复 r4 DMA 异常。只有一次主动实验重启，
后续为设备循环启动。结论及来源哈希在同目录 `r5-postmortem.json`。
证据 `build/wifi-dma-audit-20261127-01/r5-recovery-verified.json` 及同目录 inventory/log。
未再重启/刷写，未执行 retry helper 或日期修复；不再试启动 r5。

## 2026-11-27 较早续接：r5 循环重启，已用 fastboot 恢复原 bat1

恢复重启已返回 OKAY，8 秒后 ACM 返回，但 `/dev/ttyACM0` 无主机 rw ACL，等待用户
执行 `sudo setfacl -m u:$(id -un):rw /dev/ttyACM0`，不能再发重启。
**fastboot 刷 boot_a 有已观测的槽位元数据副作用：successful yes→no，retry 2→7；**
current-slot 仍 a、unbootable no。虽未独立执行 GPT 命令，不能声称本次恢复 GPT 不变。
需 Linux 可访问后全分区回读、校验 GPT 原始字节变化、检查原启动成功服务及 pstore。

用户报告 r5 一直循环重启并手动进入 fastboot。先前 USB 暂未枚举，随后已确认
序列号 `181QGFYJ226PW` / product `M2181` / current-slot `a` / boot_a 96 MiB。
重新核验原 `build/touch-06/boot_a-bat1.img` 的完整哈希和大小后，仅单次执行
`fastboot flash boot_a`；发送与写入均 OKAY，退出码 0。没有擦除、切槽或写 B。
已启动单独的恢复重启任务，须检查其回执和 USB 状态，不能重复发重启命令。
**尚未由 Linux 全分区回读验证恢复，也未确认桌面。** 需恢复串口权限/消除 getty
冲突后，核验原镜像全分区哈希、GPT、服务并保留 pstore/失败启动日志。
r5 失败原因及 PCI ID 都未读到；不能宣称为坏内存，也不能再次试启动 r5。
详情及回执见 `notes/M2181-WIFI-STAGING-2026-11-27.md` 顶部。

## 2026-11-27 较早续接：r5 已刷写且已请求一次重启，等待 ACM ACL

r5 在先前授权后已单次刷入；本次续接重新校验全分区哈希、原 bat1 备份、B 槽、
策略及 GPT 均一致，没有重复刷写。重启前 boot ID 仍为
`41ca59b6-cd60-4ef9-b072-a8af5519232c`，电量 95%，服务 active，A successful/retry 2。
已通过一次性 systemd timer 请求一次 r5 重启并保存回执。USB 曾消失，ACM 已重新出现，
但 `/dev/ttyACM0` 的主机 ACL 随枚举失效；`sudo -n` 需要密码。
等待用户在电脑执行 `sudo setfacl -m u:$(id -un):rw /dev/ttyACM0`。
**尚未读取重启后的 boot ID、内存保留、PCI ID、日志或桌面状态；不要声称启动成功。**
授权的一次实验重启已使用，不能重复请求；先读日志，失败则用原 bat1 恢复。
USB 保持连接，ath11k 仍应屏蔽；日期修复与重试次数重置尚未执行。
最新证据与完整恢复路径见 `notes/M2181-WIFI-STAGING-2026-11-27.md` 顶部。

## 2026-11-27 较早续接：清理释放 43.5 GiB，r5 诊断候选仅离线构建

按用户要求，仅删除 16 个过时内核输出目录内可重建的 `.o`、`.a` 和临时链接产物，
释放 **43.5 GiB**，剩余约 **46 GiB**。原 Images/模块/vmlinux/配置/日志保留；
当前 `kernel-display-light-diagnostic-01` 完整保留，受保护文件哈希前后相同。
清理清单与回执在 `build/cleanup-20261127-01/`。

故障寄存器按精确内核映射模型换算至物理页 `0xb9d00000`，位于独立的 30 MiB RAM
bank 起点。不能宣称整段坏内存或已证明 secure ownership；已构建一个只增加该 bank
`no-map` 保留节点的 r5 对比诊断候选，**没有刷写或重启、没有新的实机测试授权**。
内核/ramdisk/其他 r4 DT 内容完全相同。46 项测试通过。候选与证据在
`build/wifi-dma-audit-20261127-01/`，详见 Wi-Fi 记录顶部。

最新只读检查仍为原 `bat1` 恢复 boot `41ca59b6-cd60-4ef9-b072-a8af5519232c`，
Phosh/SSH/UPower active，A successful/active、retry 2；Wi-Fi 尚未恢复。后续编译和
长检查使用 `background=true`，实机操作仍串行。优先 Wi-Fi，未继续时钟或 GPT 写入。

## 2026-11-27 较早续接：一次 Wi-Fi 测试失败，已回退并恢复桌面

已用完用户批准的一次 `wcn6855-r4` 识别测试。写后全分区校验成功，但测试启动在
PCIe coherent MSI DMA 分配/缓存清理路径发生同步外部异常，未读到真实 PCI ID，
没有加载 ath11k。不能据此认定是电压或固件问题。已恢复并完整校验原 `bat1`，正常
恢复重启不再响应后由用户强制重启。当前 boot ID
`41ca59b6-cd60-4ef9-b072-a8af5519232c`，用户确认桌面/锁屏恢复；原镜像健康检查通过。
B、GPT、启动成功策略未改；A successful/active、retry 仍 **2**。临时 ath11k
识别保护文件已在确认原镜像和 PCIe disabled 后移除。不要再次自动试刷。

重试工具的传输被中断，最新检查手机 staging 目录为空、接收服务不存在；**没有做
重试重置或写 GPT**。日期仍未修复；日志已证明较晚注册的 RTC 把系统时间设回
1970。Wi-Fi 仍不可用，先保持 USB。详见
[Wi-Fi 最新实测与恢复记录](M2181-WIFI-STAGING-2026-11-27.md) 顶部及
`build/wifi-20261127-02/` 实测日志。串口 getty 再次仅在本 boot 停止。

用户要求耗时编译/检查尽量使用原生后台运行并及时汇报，不要让用户依靠 Ctrl+B。
当前没有编译或刷写运行。后续先离线定位 DMA 异常，不把一次试验授权扩展到第二次。

## 2026-11-27 较早续接：Wi-Fi 工具已安装，静态 DT 测试镜像待确认

详见 [Wi-Fi staging 与回退记录](M2181-WIFI-STAGING-2026-11-27.md)。当前仍运行 `bat1`，
boot ID `1cd85e3a-c8b2-43ba-941a-e1b4980f8365`；本轮没有刷镜像、写 GPT 或重启。
已安装并独立读回 `iw`、`wpasupplicant` 及两个依赖，APT 代理仍关闭、清华源和 USB
网络未变。无线接口仍未出现。用户临时停止抢占 ttyGS0 的 systemd getty 后 ACM 可稳定
执行，触控隔离服务在同一 boot 确认为不存在，没有重建隔离。

`build/wifi-20261127-02/wcn6855-r4/` 是最新离线识别候选，15 项 DT 测试通过；连同
串口和既有 GPT 保护测试共 40 项通过。**尚未批准实机启动**：原厂 S11 请求 1.012 V
不落在主线 8 mV 档位上，候选使用原厂物理范围内的 1.008 V，需要用户确认实验。
已新备份手机完整 boot_a 和两盘 GPT，并在主机独立校验。A 仍 successful/active、
retry **2**；日期持久化和重试重置仍待完成。不要误刷旧候选或自动放行新镜像成功策略。

## 2026-11-27 较早续接：APT 代理已关闭，清华源未改

用户更正“界面卡死”为“没有，手机有代理”，随后明确要求关闭 APT 代理并核对清华源。
经 USB 串口读回，`/etc/apt/sources.list` 确实已使用清华 TUNA 的 Debian bookworm、
bookworm-updates 和 bookworm-security，均保留 main/contrib/non-free/non-free-firmware。
本轮没有改动源文件，操作前后 SHA256 相同。

- 将仅含两条 HTTP/HTTPS `127.0.0.1:18080` 代理指令的
  `/etc/apt/apt.conf.d/99proxy` 移出 APT 配置目录，原文件保存在手机
  `/root/m2181-config-backups/apt-proxy-disabled-20261127-f722ed6c17/99proxy`。
  独立读回 `apt-config dump` 已无 proxy 设置。没有重启服务、重启手机或执行 apt 安装。
- 修改前手机仅监听 SSH 22，18080 连接返回 ECONNREFUSED；没有查到独立代理进程。
  主机 7890 有监听，但旧 SSH 反向转发未运行；**不要再按旧交接自动恢复 APT 代理**。
- 当前 boot ID `9f8f3580-6963-4e29-8e10-48f3c56d27c4`，不同于下方早前重启验证 ID；
  本轮未发重启命令。`phosh-test`/SSH/UPower active。USB 网络 TX 为 0、存在 TX drops，
  主机 ARP FAILED；手机当前只有 USB 直连路由、没有默认路由，尚未验证清华源在线访问。
  ACM 串口已获用户临时 ACL 授权且可用，SSH 仍不可达。
- 实机确认 PCIe0 与 PHY disabled，PCI 设备目录为空、无无线接口；运行内核模块目录
  未找到 ath11k、QMP PCIe PHY 或 WLAN 电源时序模块。Wi-Fi 尚未修复。
- 重试重置 C helper 已在主机静态交叉编译，并通过 QEMU 的 256 种属性字节自测，产物见
  `build/retry-reset-20261127-01/`；**没有部署或执行 GPT 写入**。最终 `--check` 仍为
  A active/successful、retry **2**，B 不变，主备 GPT 校验通过。计数重置仍待完成。

APT 修改与回读证据：`build/apt-proxy-disable-20261127-01/`。

## 2026-11-27 早前续接：A 槽成功标记与开机自动确认已通过一次正常重启验证

用户从中断截图要求继续，已在线写入成功标记；随后用户“做完了试试呗”允许一次正常
重启，已仅执行一次 `systemctl reboot`。当前 boot ID
`4b65f78f-15b3-40af-88e9-daaea334aafb`，旧 ID 为
`f307ff36-ee6f-4be4-871c-3aabe5e4301f`。`boot_a` 仍为下表 `bat1` 哈希，
GPT successful=true、active=true、unbootable=false，retry **保持 2，重启后未扣减**。
没有执行 `set_active`、切槽或刷写镜像。首轮上游 qbootctl 同时置位
`vbmeta_system_a` 成功位；其余条目和 B 槽不变。

已安装并启用 `m2181-boot-success.timer`，开机 uptime 90 秒后触发有严格机型、镜像
哈希、根分区和桌面/SSH/UPower 健康保护的 oneshot。新启动在 uptime 90.7 秒自动
运行成功，返回 `already-successful-no-write`，不是手动启动冒充自动触发。重启前、
timer 前与 timer 后的两盘原始 GPT/MBR 完全相同，主备 CRC/一致性通过。
实际桌面是 `phosh-test.service`，不是 disabled 的 `phosh.service`。当前三项服务
active，failed units=0；phoc/phosh/Squeekboard 进程存在。**屏幕、触摸和解锁仍待用户
实机确认，不由服务状态推断。**

GPT 写前/写后备份、安装路径、编译断点修复、13 项保护测试和后续限制见
[启动成功标记记录](M2181-BOOT-SUCCESS-2026-11-27.md)。更换 boot 镜像后须先复核更新
`/etc/m2181-boot-success.json`，未审查的新镜像不会自动标记。重启验证证据在
`build/boot-success-reboot-20261127-01/`。ADSP 实验未继续。

## 2026-11-27 早前续接：电池模块 0.2 与桌面电量已验证

本轮用户要求继续电源管理，并明确同意一次正常重启。只替换根文件系统电池模块并
安装 UPower，没有刷写镜像、切槽、热卸载旧模块或改变充电控制。新 boot ID
`fac43258-9626-4a5c-8816-9e06f3113f30`，`bat1` 镜像哈希未变，模块 `0.2` 自动加载。
电池约 4.296 V、估算 95%，用户明确确认桌面电量显示正常。真实 SoC/充电状态/
温度/电流/健康仍未知；UPower 汇总的 discharging/on-battery 是缺少 charger 对象时的
推断，不是实测。RTC 已验证 3 秒计数增加 3 秒，但日历时间仍是 1970 年，未校准。

旧模块 `.remove` 缺陷已用 devm 自动取消轮询修复，同时避免采样失败伪报 0 和硬编码
Good。16 项主机 ASan/UBSan、ARM64 W=1 构建及 checkpatch 均通过，没有验证整机睡眠。
完整过程、备份、哈希、限制与下一步见 [电源管理续接](M2181-POWER-MANAGEMENT-02.md)。

## 当前状态

- `perf1` 已实机验证可进 systemd 和 Phosh，USB SSH、显示、触摸、GPU 都工作。根文件系统是 `/dev/sda22` 上的 Debian bookworm arm64，ext4 已扩至约 219 GiB。Phosh 数字密码解锁和 Squeekboard 已验证。降频繁显示日志后，用户确认桌面和下拉动画流畅，锁屏动画依然偏慢。
- 显示基线为 1080×2400 @ 120 Hz，像素时钟 362400 kHz，DSI 1.46 Gb/s/lane。保留面板三路电源的 `regulator-boot-on`、`allow_power=0`、`skip_panel_init=1` 和 `m2181_auto_client=0`。GT9897 在 `i2c@980000` 的 `0x5d`，ABS 尺寸 1440×3200 已经用户验证。Adreno 660 由 Flyme 固件启动，Phoc 使用 `renderD128` 和 `WLR_RENDERER=gles2`。详见 [显示、触摸和 GPU 记录](M2181-BUILTIN-DISPLAY-TOUCH-01.md)。
- `pmic2` 以静态 DTB 加模块启动成功。SPMI 下 `0-00` 正常，ADC7 注册 `iio:device0`，RTC 注册 `/dev/rtc0`，PON 注册 `pmic_pwrkey`。RTC 已在本轮确认计数走时，但未校准日历或验证掉电保持/闹钟唤醒；实际按键事件仍待测。电池电压通道 `in_voltage_pm8350b_vbat_sns_input` 多次读到约 **4.298 V**。
- `bat1` 的 `/battery` 绑定 IIO 通道 `0x38f`。续接发现手机磁盘仍是旧模块，ADC 实际约 4.296 V，而电池模块伪报 0 µV / 0%。现已替换为 0.2、经正常重启确认自动加载，并安装 UPower；用户确认 Phosh 电量显示正常。**95% 是未校准的电压查表估值**。真实 SoC、充电状态和电池健康尚未测得，驱动现如实返回 `STATUS=Unknown`、`HEALTH=Unknown`。
- 上次复制/depmod 时 SSH 超时属于历史断点；本轮最初已可正常登录，但旧超时的确切原因仍未定位。本轮替换和 depmod 均完成、一次正常重启成功。最后 Phosh/UPower active、failed units 为 0、taint 4096，无新 Oops/panic。

## 电源驱动实验结论

- `pmic1` 同时加 PON、ADC 和 RTC 并内建 ADC/RTC。重启后当时只有 ping 可达，未出现锁屏，具体失败阶段未定位。`perf1` 已成功将设备从这次实验恢复。
- 运行期 overlay 需要 `allow_hardware=1`，模块 `vermagic` 需匹配 `6.18.0-m2181-bringup`。运行期新增 PMIC 节点后，重绑 `spmi_pmic_arb` 才枚举 `0-00`。PON 经 `qcom-pon.ko` 能生成电源键设备。后加的 ADC/RTC platform 设备出现在 `/sys/devices/platform/` 根下，缺少正确的 PMIC 父级，ADC 无法取得父级 regmap，bind 返回 `-ENODEV`。静态 DTB 解决此问题。ADC 驱动 `qcom-spmi-adc5.ko` 依赖 `qcom-vadc-common.ko`，RTC 用 `rtc-pm8xxx.ko`。
- Stock 定义为 PMK8350 ADC7 `adc@3100`，PM8350B 电池感测虚拟通道 `0x38f`，预缩放 `<1 3>`。`bat1` 的消费者引用该 ADC phandle 与 `0x38f`，ADC7 的 xlate 按 SID 和通道匹配。可用以下节点对照原始读数与电池模块上报。

  ```sh
  cat /sys/bus/iio/devices/iio:device0/in_voltage_pm8350b_vbat_sns_input
  cat /sys/class/power_supply/battery/uevent
  upower -d
  ```

- **旧模块有卸载缺陷，不要热加载回旧版。** 0.2 已删除有空指针风险的手写 `.remove`，改用 `devm_delayed_work_autocancel()`，修复 IIO 返回值、缓存有效性和健康状态。主机取消顺序/失败路径测试通过，实际热卸载与整机睡眠尚未测试。源码和产物在 [build/battery](../build/battery/)，旧手机模块备份在 `/root/m2181-power-backups/20261127-021156/`。
- 真实充电遥测依赖 Flyme 的 ADSP charger PD（`PMIC_RTR_ADSP_APPS`、`msm/adsp/charger_pd`）。ADSP remoteproc 尚未运行。**已找回更早的原厂固件读回备份** `build/phone-adsp-service-01/firmware/`，29 个文件已重新核对大小和 SHA256，staging 固件归档也存在，不必只在 `dsp.img/vendor.img` 中重复找。尚未证明主线 PAS 认证/启动或充电协议兼容；按 PAS 依赖/电源交接审查、GLINK/PDR 服务发现、电池/充电协议的顺序验证。参考 [原厂 ADSP 资料](PHONE-ADSP-SERVICE-2026-11-21.md)、[ADSP staging](ADSP-SERVICE-STAGING-REVIEW.md) 和 [原厂设备树](../build/flyme-extract/)。

## 恢复与镜像

USB 网段主机 `192.168.77.1`，手机 `192.168.77.2`，SSH 用户 `root`。历史 askpass helper `/tmp/opencode/pw.sh` 最新续接时已不存在，不能假设临时凭据仍可用。新会话先确认屏幕是否能操作，再做一次短时 SSH 探测；当前可用通道是 USB ACM 串口。可登录就记录 boot ID、uptime、内核日志及模块状态，用 `sha256sum /dev/sde11` 和下表识别当前镜像。同一 `uname -r` 被多版镜像使用。若仍失联且设备进入 fastboot，可确认设备后依次执行下面三条，前一步成功再执行下一步。

```sh
fastboot flash boot_a build/touch-05/boot_a-perf1.img
fastboot set_active a
fastboot reboot
```

`boot_a` 对应 `/dev/sde11`，大小 100663296 字节。`/dev/sda11` 是 display 分区。历史上 `slot-successful:a` 为 `no`，A 槽重试耗尽会回 fastboot，`set_active a` 曾将次数恢复至 7。**最新已在线标记 successful=true，retry 保持 2，详见本文顶部；上述 set_active 仅为历史故障恢复流程，不是日常确认成功的方法。** 早先 `pmic2` 和 `bat1` 的刷写命令在发出重启后超时，随后 SSH 中已分别看到相应的新设备。交接中镜像哈希是主机文件实算结果。

| 产物 | 状态 | SHA256 |
| --- | --- | --- |
| `build/touch-05/boot_a-perf1.img` | 首选恢复镜像，显示触摸 GPU 已验证 | `eda2fd6b87fbc9b438473f319b6f14fbc5556bbecdda1914512671abf8081889` |
| `build/touch-06/boot_a-pmic1.img` | 曾启动异常，保留供对比 | `56855a71fa11c2fe6de489d41db6cd8d966165aa21f1f18a9c206e642d79e276` |
| `build/touch-06/boot_a-pmic2.img` | 已验证 ADC、RTC、PON 的 PMIC 基线 | `7a5db92bfc095ac7bfb9b49a06ad828d812974f0a04530ed24c7d8e4e0c8c7e3` |
| `build/touch-06/boot_a-bat1.img` | 已验证启动，电池模块从根文件系统加载 | `2f6060a35c35b1d53be8361290528767db351470470cacfa3a994278e75fa1cf` |
| `build/battery/m2181_battery.ko` | 0.2，正常重启自动加载、桌面电量已验证；仍是电压估算 | `826b3f812e9d23230304dcd095304ed9c843c975a62ff771174eca7509753e41` |

`pmic2` 和 `bat1` 使用同一个 `Image`，DT 源分别为 `build/touch-06/inert-pmic.pre.dts` 和 `inert-pmic-bat.pre.dts`。打包脚本 `tools/package_mobian_boot2.py` 的共享输入 `build/display-staging-02/inert-final.dtb` 最后一次被设置为 `bat1` 的 DTB。内核构建目录 `build/kernel-display-light-diagnostic-01` 将 `QCOM_SPMI_ADC5`、`QCOM_SPMI_VADC`、`RTC_DRV_PM8XXX` 和 `POWER_RESET_QCOM_PON` 设为模块。旧会话未记录提交或推送。APT 已按用户要求关闭旧的 `127.0.0.1:18080` 代理，保留清华源；旧的 SSH 反向代理方案仅为历史记录，详见顶部最新续接。

## 并行研究交接

上一会话派了四个 agent 做本地研究，各写一份报告。交接检查时四份报告尚未在 `notes/` 找到，新会话可先检查文件是否已生成，再继续研究或安排实机验证。

| 方向 | 报告预期路径 | 子会话 |
| --- | --- | --- |
| Wi-Fi | `notes/RESEARCH-WIFI-01.md` | `ses_de700ef02ffeLXhrP2CH4rE4By` |
| 蓝牙 | `notes/RESEARCH-BLUETOOTH-01.md`（待产出） | `ses_de700eefdffe5XIcIpBbXeGkxd`（已取消） |
| 音频，兼查 ADSP 固件 | `notes/RESEARCH-AUDIO-01.md` | `ses_de700eefbffeaGhDWwSdeQctIH` |
| 实体键和亮度 | `notes/RESEARCH-KEYS-BRIGHTNESS-01.md` | `ses_de700eef6ffeEvsPLTY5k1ujhX` |
