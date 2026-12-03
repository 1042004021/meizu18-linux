# 魅族 18 Docker IPv4 桥接网络修复

记录始于 2026-12-03，收尾复核延续至 2026-12-04。手机墙钟会校时，测试关联使用启动会话、单调时钟与镜像校验和。此前的 [网络基线实测](docker-network-2026-12-03.zh-CN.md) 保留为历史记录；本次是单独的内核和配置修复实验，不是将原有失败结果改写为成功。

**当前状态：已保留通过验证的 `6.18.0-m2181-net03`，net01 与 net02 未提升。net03 跨两个启动会话完成累计 117.99 GB 的普通缓冲读取回归，第三次正常启动又通过完整网络与日志检查；三个会话中的 SMMU/GPU/UFS 故障记录均为 0，三轮通过的网络测试共 120/120 次发布端口请求成功。经用户批准仅更新启动成功策略的镜像校验和和内核版本，原有 90 秒服务已在第三次启动自动确认成功。**

后续 rootful Docker 全矩阵已通过：重启后无需手动重启 Docker 的 registry TLS 拉取、本地 IPv4/IPv6 双栈 DNS/TCP/UDP、双向跨桥隔离、64 KiB 传输、MTU 1500、双栈回环端口发布、host/none 模式、20 个并发受限容器、Docker 重启后的 IPv6 持久性，以及 **15 分钟 1,800 次请求、15 次容器增删的稳定性循环（0 失败）**。按用户明确范围，公网 IPv6 不作为验收项。临时测试镜像和测试资源已清理；长期稳定性仍需观察，日用内存规避继续保留。

## 修正内容

旧日用内核没有 `NF_NAT` / `NF_TABLES`，Docker 配置为 `"iptables": false`。因此用户态代理可以发布端口，但桥接出网、内置 DNS 和跨桥隔离失败。

本轮采用：

1. 从独立 `6.18.0-m2181-net01` 网络配置开始，经下文显示交接对照试验后保留 `6.18.0-m2181-net03`。保持 8 核及原有平台、存储配置，添加模块化 NAT、nftables、nft compatibility、conntrack netlink 和 Docker 所需匹配/目标扩展。
2. 沿用已验证的 SMEM DTB，保留 `0x80900000–0x80afffff`；不启用 SMEM 驱动，不增加 SMMU 参数。
3. 重编全部 1,424 个模块和内置 initramfs，使用独立 release/module 目录，不混用旧内核模块。`NF_NAT`、conntrack mark/zones 会改变条件编译结构，不能仅把新 NAT 模块塞入旧内核。
4. 将原 Docker 配置中的 `iptables` 从 `false` 改为 `true`，保留其他键，继续使用 `overlay2` 和现有 `iptables-nft` 用户态后端，不切换 legacy，也不以临时手写 NAT 规则替代 Docker 规则管理。

源文件：

- [`kernel/config/docker-net01.fragment`](../kernel/config/docker-net01.fragment)：叠加于当前 Stage A1 基线的模块化网络配置。
- [`mobian/m2181-net03-module-preload`](../mobian/m2181-net03-module-preload)：net03 release 使用的匹配面板、电池和 Wi-Fi 模块预加载器；在原日用内核下不执行加载。net01 首轮使用同样的加载顺序，但模块目录对应 net01。
- [`m2181-panel-backlight.service.d/60-net03-preload.conf`](../mobian/systemd/m2181-panel-backlight.service.d/60-net03-preload.conf) 与 [`m2181-wifi.service.d/60-net03-preload.conf`](../mobian/systemd/m2181-wifi.service.d/60-net03-preload.conf)：内核专用兼容 drop-in，不覆盖原 service 文件；Wi-Fi 的执行入口改用下述版本专用适配器。

Wi-Fi 的实际日用组合是 **r16 电源时序 + r8 PCI 电源控制 + force_hw_rev=3 的 ath11k**。两份同名 pwrseq 源码不能随便替换；本轮最终模块包采用 r16，参数与原日用在线值一致。原有带私人设备配置的启动脚本不公开、不改写；兼容 drop-in 先加载新 ABI 模块，原脚本即可继续设置本机网络信息。

跨启动复测还发现两项测试/兼容问题，并单独处理：

- Wi-Fi timer 约 25 秒才启动电源时序，接口约 44 秒出现。过早只尝试一次 `nmcli connect` 的探针会在设备出现前结束等待；实际稍后已自动连接。测试现在先等既有 Wi-Fi service 完成，再检查 NetworkManager 状态，不修改保存的网络配置。
- 原私有启动脚本对 ath11k 等仍有无条件 `insmod`，即使新模块已被预加载，也会让内核记录旧 vermagic 的**被拒绝加载尝试**。没有因此混入旧 ABI 模块。新增 [`m2181-net03-wifi-start`](../mobian/m2181-net03-wifi-start) 在 net03 下仅跳过已预加载的四类已知模块；缺少匹配预加载时失败，不回退旧模块。其他内核继续执行原脚本。该适配器已实际重启 Wi-Fi service 验证，并有 [4 项无硬件 mock 自测](../tools/test_m2181_net03_wifi_start.py)。

## 离线校验和

| 项目 | SHA-256 |
| --- | --- |
| net01 boot_a | `06c7a0c6b42c55842e12e392f0a327dc9f82302c3dbfc70f0611f919e75abfeb` |
| net01 Image | `03a9e65eb0d917aec4f83a3f7d2518a7f8e27d994e1acaf2c46ad6a64429c43e` |
| net01 内置 initramfs | `515806a24808539d335a6f69f9d281d81aa139c14b285d3f29e313bb0a6d2a40` |
| net01 最终匹配模块包（含 r16 pwrseq） | `bb06b440f588a64a5d6d454c96c2b23f625c848f6c0b428141da209ff6596057` |
| 不变的 SMEM DTB | `f259626343f26d47797094183a7fe40c36ea43e7db5f91780bb890fee9f3ce46` |
| 已验证 SMEM 回滚 boot_a | `e004471f60f6506fe7a78a35da7cac1f2dde49a10e6be9d4480faa9c3450cabd` |
| 更早的原日用回滚 boot_a | `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b` |
| net03 boot_a | `217be92ee5a7c391c38544160cb6ee94f7e0e0b9ee06d156620c2730b1e58579` |
| net03 Image | `fc1efda496afb760a24289479e26897d92b841160203c2104d98729252d228f4` |
| net03 内置 initramfs | `199e65ebf2ee41a414d783f07b53f78dcd1fa07d5b4ae50611cb1717d86be27e` |
| net03 匹配模块包 | `4fc109aac5d6b38825a875b88439377ac0f250458bc4ff69d7d001a5dbe7396c` |

离线检查确认 boot 内核、嵌入的 initramfs 与其中的 UFS 模块逐字节匹配，所有模块 vermagic 对应新 release，depmod 符号依赖检查无告警，SMEM DTB 与此前已验证版本一致。发布源代码、说明和校验和，不上传本机构建镜像、模块包或私人备份。

## net01 实机首轮结果（历史对照）

新内核正常启动，8 核、Phosh、面板、电池和 Wi-Fi 正常，MCQ=Y，日用内存规避与 boot-success timer 保留。**timer 仍启用不代表启动成功确认通过**，后续审计发现策略锁定更早的镜像，见下节。在线确认 SMEM 仍保留且驱动禁用。备份原 daemon 配置和已验证 SMEM 镜像后，以限时自动回滚保护启用 Docker 规则管理。

| 项目 | net01 首轮结果 |
| --- | --- |
| host 网络 DNS、HTTPS | 通过，保留 CA 验证 |
| 自定义桥的容器别名、TCP/UDP 互通 | 通过 |
| 默认桥、自定义桥 DNS、HTTPS 出网 | 通过，包括按域名访问 HTTPS |
| 电脑经 USB/Wi-Fi 访问发布端口 | 每个接口的 TCP/UDP 各 10 次，合计 40 次均通过 |
| 默认桥直接访问另一自定义桥容器 | TCP、UDP 均被阻断 |
| 内核规则证据 | DNAT TCP/UDP 分别命中 22/4 包，MASQUERADE 命中 14 包，隔离 DROP 命中 4 包 |

这次不仅端口可用，还捕获了实际内核 DNAT、MASQUERADE、隔离 DROP 的非零计数。跨桥阻断在源地址直达容器 IP 的路径测试，不能被域名解析失败冒充；同桥允许路径也同时测试，避免“所有通信都坏了”被误判为隔离成功。

本轮沿用严格白名单的本地 Python 测试镜像，测试进程无宿主目录挂载、非特权、只读根目录，有内存/PID 限制。原始地址、启动 ID、规则明细和日志只保留在私有工作区。

## SMMU 异常归因及定向修正

net01 的重启前检查发现 10 条 `Unhandled context fault`。完整内核 journal 表明，它们集中在开机 `0.213369–0.213966 s`，位于显示设备加入 IOMMU group 之后、`/init` 启动之前；不是 Docker 测试或存储压力阶段才发生。

- SMMU：`15000000.iommu`，context bank `2`；`FSR=0x402`，解码为 translation fault；`FSYNR0=0x160021`，未设置 WNR（读事务）。
- SID 为 `0x820` / `0xc20`；DT 的显示 `iommus` 是 `<... 0x820 0x402>`，两个 SID 均落在该 stream mask 内。不是据同一 SMMU 实例就把问题归因于 UFS 或 PCIe。
- net01 的故障 IOVA 位于 `0xe9894200–0xe98bcd00`，落在原 DT 已保留的 `0xe9600000–0xeb8fffff` 内。保留物理页不等于建立 IOMMU 页表；这次没有因此扩大内存保留区。
- 恢复原内核的 SMEM 镜像后，从开机 0 秒开始采集到同类故障，时间为 `0.190571–0.191216 s`，SID、FSR、context bank 相同。此前两份仅从约 151/183 秒开始的压力日志不覆盖启动早段，不能拿其零匹配作“旧内核无异常”的证据。
- 日志输出有 ratelimit；10 条是保留的日志记录数，不保证硬件只发生了 10 次异常。

代码中 `qcom_smmu_client_of_match` 含 SM8250 等显示 compatible，但缺少本机唯一的 `qcom,sm8350-mdss`。因此显示启动交接未采用已有的 identity default-domain 路径，而会被过早切到尚无映射的默认 DMA domain。定向补丁 [`0002-arm-smmu-qcom-sm8350-mdss-handoff.patch`](../kernel/patches/0002-arm-smmu-qcom-sm8350-mdss-handoff.patch) 仅补上这一项。

**该单项修正不完整。** net02 的显示 default domain 确实变为 identity，约 0.21 秒处的故障消失，但完整日志在 `0.680322–0.680995 s` 又捕获同类 SID/translation fault，context bank 变为 `3`，紧邻 DPU 初始化自身 MMU 的位置。测试在开机健康检查处中止，没有启用 Docker 新配置。它证明 DRM 的第二次页表切换也需要处理，而非只补 compatible 即可。

net03 增加 [`0003-m2181-bound-boot-display-dma-handoff.patch`](../kernel/patches/0003-m2181-bound-boot-display-dma-handoff.patch)：

1. 仅匹配 `meizu,m2181` 机器和 `qcom,sm8350-mdss` 设备，核对原有 DT 保留节点、精确物理地址/大小、非 reusable 属性以及内核 reserved-memory 登记。缺失或变化时失败退出，不退化成无边界旁路。
2. 在新 paging domain 的 context 初始化后、stream route 切换前，为已保留的 35 MiB `0xe9600000–0xeb8fffff` 建立只读、不可执行的 identity 映射。重挂同一域时允许完整一致的已有映射，部分或冲突映射报错；映射失败不继续切换 stream。
3. 将该板显示 GEM 的 IOVA 分配上界限制在 `0xe9600000`，排除与保留映射冲突。保持此只读映射直到域销毁，是本机 bring-up 方案，不是完整的通用 continuous-splash 实现。

两项修改都不是全局 `iommu.passthrough=1`，不删除 `iommus`，不屏蔽 fault IRQ，不放宽 UFS/USB/PCIe。DRM 仍 attach 自己的 paging domain；default identity 不能被误述为 DRM 永久不使用地址转换。**SMEM DTB 逐字节不变，没有新增或扩大内存保留区。**

net03 首次核验已在从序号 0 到当前标记的连续 `/dev/kmsg` 记录中确认：预映射和 GEM 上界日志均出现，SMMU/GPU/UFS 异常为 0，USB/UFS default domain 仍为 DMA。原日志采集目录已达其 128 MiB 上限，旧记录未删除；另开有 16 MiB 单文件、64 MiB 总额和 900 秒期限的试验采集目录。不能因为 systemd journal 轮转缺失早段就把剩余日志判为“完整开机通过”。

补丁自测 [`test_m2181_boot_display_handoff.py`](../tools/test_m2181_boot_display_handoff.py) 编译实际 C helper/mapper 函数，覆盖 17 个本机/其他设备、缺失/变化/可复用保留区、映射冲突、重挂和错误传播分支，并检查映射发生在 stream 切换之前、GEM IOVA 排除范围。它使用 host stub，不等同于硬件验证。

## A 槽启动成功策略审计

主动执行原回滚逻辑后，设备进入 Fastboot。只读检查发现 A 槽 `successful=no`、`unbootable=yes`、retry count 为 0。核验机型及本地镜像后，仅重刷已验证 SMEM `boot_a` 并重新激活 A，USB SSH、Phosh、SMEM 保留和日用内存限制恢复；未刷 B 槽或数据分区。

原 `m2181-boot-success` 明确检查内核 release 和整个 `boot_a` SHA-256。当时的策略仍锁定更早的镜像，所以仅保留 timer 启用状态不足以保证候选启动能被确认成功；盲目重复重启会耗尽槽位重试。已保存私人只读 GPT/策略快照，试验限制重启次数，不绕过守卫或直接写 GPT。

两次启动的全部回归通过后，用户明确批准对 net03 进行策略审核。备份原策略后，仅将 `kernel_release` 更新为 `6.18.0-m2181-net03`、`boot_a_sha256` 更新为上表 net03 校验和。其他策略字段、90 秒等待、服务健康检查、守卫源码、qbootctl 二进制均不变。由原服务执行启动成功确认并核验其允许的 GPT 属性差异，读回 A 槽 `successful=yes`、`unbootable=no`；B 槽镜像校验和与分区布局不变。

原服务已成功完成，但辅助脚本紧接着读取 B 槽符号链接时碰到 udev 重建链接的短暂窗口而中止。没有重复调用 `--mark` 或 qbootctl；等待 udev 完成后，使用原守卫的只读快照/差异核验函数再次检查，确认本次仅一个 A 槽分区成功属性变化、B 镜像不变，再取消试验回滚 timer。

保留 SMEM 与原 Stage A1 回滚镜像。以后若回滚到其他镜像，必须针对其精确 release/hash 重新审核策略；不能把过期锁定值或“timer 启用”当成已经确认成功。

## net03 跨启动回归结果

两次会话之间正常重启一次，新会话中原有 Docker 配置、匹配模块和试验保护均生效。

| 项目 | 第一会话 | 第二会话 |
| --- | --- | --- |
| 完整开机记录及负载后故障扫描 | 从记录序号 0 连续采集，无 SMMU/GPU/UFS 故障 | 同左 |
| 默认桥/自定义桥的 DNS、HTTPS，自定义桥的容器别名 | 通过 | 最终复测通过，见下述超时记录 |
| 同桥 TCP/UDP、已测方向的跨桥阻断 | 通过 | 通过 |
| USB/Wi-Fi TCP/UDP 发布 | 40/40 请求 | 40/40 请求 |
| 内核规则命中 | DNAT TCP/UDP 22/4，MASQUERADE 14，隔离 DROP 4 | DNAT TCP/UDP 22/4，MASQUERADE 21，隔离 DROP 4 |

第二会话的首次网络轮次中，按域名 HTTPS、DNS、本地端口与隔离均正常，但两个固定外部 IP HTTPS 探针在 3 秒 socket 预算下超时；该轮不计为完整通过，原始失败记录保留。随后对公开域名的两个 IPv4 分别做 host/bridge TLS 对照，均返回 200，耗时 1.09–2.77 秒。记录选定的外部 IP 与耗时，并将固定 IP 探针的 socket 预算明确改为 8 秒后，重新完成整轮；四种网络路径的固定 IP HTTPS 实际耗时 1.46–3.04 秒，均通过。没有降低 CA/SNI 验证要求，也没有放宽跨桥 TCP/UDP 的 3 秒负向检查；不把这些记录解释成外网永不超时的保证。

| 存储项目 | 普通缓冲读取量 | 文件数 / 时长 |
| --- | --- | --- |
| 第一会话，持有 5.5 GiB 匿名内存 | 35,195,123,528 字节 | 60.005 秒 |
| 第二会话，持有 5.5 GiB 匿名内存 | 39,512,561,032 字节 | 60.004 秒 |
| 第一会话完整遍历 | 14,391,655,080 字节 | 48,105 个文件，41.14 秒 |
| 第二会话完整遍历 1 | 14,443,525,065 字节 | 48,112 个文件，42.75 秒 |
| 第二会话完整遍历 2 | 14,445,917,078 字节 | 48,112 个文件，34.88 秒 |
| **合计** | **117,988,781,783 字节（117.99 GB）** | **5 项回归，0 次非预期复位** |

这些是应用层 buffered read 字节数，不等于全部来自物理磁盘。专用测试 slice 和子组的 `memory.high`/`memory.max` 均为无限，`memory.events` 中的 high/max/OOM 均为 0；日用 `user.slice=3500M`、`system.slice=1G` 从未取消。读错误、OOM kill、UFS 错误/复位/中止计数均为 0，测试前后启动会话不变。

## 接纳后的第三次启动及清理

策略审核和成功标记核验完成后，再正常重启一次；net03 合计验证 **3 个启动会话、2 次正常重启**。第三会话验证：

- 原有 `m2181-boot-success.timer` 自动触发原服务，约 97 秒时只读检查确认 A 槽 `successful=yes`、`unbootable=no`；没有手动再次调用 `--mark`。
- 匹配模块和 Wi-Fi 适配器随启动生效，连接与宿主 HTTPS 正常；从序号 0 开始的连续记录未见旧 ABI 加载尝试、Unknown symbol 或版本不一致。
- 完整网络轮次再次通过，USB/Wi-Fi 的 TCP/UDP 发布各 10 次，40/40 请求成功。DNAT TCP/UDP 为 22/4，MASQUERADE 为 14，隔离 DROP 为 4；跨桥负向探针仍为 3 秒。
- 启动早段、网络测试后和清理前的完整日志检查均未发现 SMMU/GPU/UFS 故障。第三会话没有增加存储压力测试，117.99 GB 的统计仍只对应前两会话的 5 项回归。

三轮**完整通过**的网络测试累计 120/120 次发布请求成功；第二会话原失败轮次不计入这个通过统计，原始证据也未覆盖。

清理仅删除经过镜像 ID、标签、文件校验和或已保存 unit 内容确认归属的临时资源：本地网络测试镜像、剩余测试网络脚本，以及 net02/net03 回滚试验 unit 和 net03 临时内核采集 unit。临时根文件系统归档与两份压力/遍历脚本在此次重启后已不存在，没有将其误记为本次删除。测试容器、自定义测试网络和测试端口均已退出/关闭，空测试 slice 已停止。匹配模块、版本专用运行时适配器、原有服务、Docker NAT 配置和启动成功 timer 保留。

旧日志、三次启动的完整内核证据、私人策略/GPT 备份以及 SMEM/Stage A1 回滚镜像均保留，不公开。清理后只读核验确认：8 核、Phosh、面板、Wi-Fi、Docker 与启动成功服务正常，SMEM 驱动禁用且保留区不变，MCQ=Y，日用内存限制不变，B 槽镜像、分区布局和非 A 槽属性不变。原日用 `boot/daily-lock.json` 与 DTS 未改写，net03 使用本报告的独立校验和；这不是把历史日用镜像重新命名。

## 回归与边界

net01 的首轮成功不能替代 net03 验证；net02 只作故障对照。上表是 net03 自己完成的网络、内核日志与存储回归。

本轮显示交接异常在不做存储压力时也会出现；**未证明它就是此前存储压力复位的原因**。SMEM 区域的内存保留与显示 DMA 映射是两个独立修正；原有存储调查的因果证据边界不变。

## rootful Docker 全面验收

以下项目在 net03 上单独执行，不改变内核、A/B 槽或启动成功策略。

### registry 冷启动可靠性

重启后曾出现 registry 拉取失败：dockerd 在约 3.5 秒启动，早于 NetworkManager 写入可用 `resolv.conf`（约 40–55 秒）。Docker 20.10 的 Go 解析器缓存了当时没有 nameserver 的配置并回退到 `[::1]:53`，因此后续拉取一直失败，直到手动重启 Docker。

修复是 [`50-m2181-cgo-resolver.conf`](../mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf)：只给 `docker.service` 增加 `Environment=GODEBUG=netdns=cgo`。dockerd 与 glibc 动态链接，cgo 解析器每次查询重新读取当前 `resolv.conf`，不再缓存早期空配置。实测冷启动后 Docker 仍在 3.5 秒启动，NetworkManager 约 40.6 秒启动；在网络就绪后的第一次 `docker pull`（约 50 秒）直接成功，无需重启 Docker。该 drop-in 不修改 `ExecStart`、iptables 规则或容器 DNS。

### 功能矩阵

| 项目 | 结果 |
| --- | --- |
| registry TLS 拉取、冷启动后首次拉取 | 通过，未手动重启 Docker |
| 默认 bridge 双栈地址分配 | IPv4 + ULA IPv6 均分配 |
| 用户自定义 bridge 内 DNS、别名、IPv4/IPv6 TCP+UDP | 通过 |
| 跨 bridge 隔离 | IPv4 与 IPv6、A→B 与 B→A 四个方向均阻断 |
| 64 KiB IPv6/TCP 传输 | 通过，服务端收到 65,536 字节 |
| 容器 MTU | 1500 |
| 回环端口发布 | `127.0.0.1` 与 `[::1]` 均通过，未绑定通配地址 |
| `host` / `none` 模式 | 基本语义通过 |
| 20 个并发容器 | 全部启动；64 MiB、PID 限制、只读 rootfs、`CAP_DROP=ALL`、`no-new-privileges` 检查通过 |
| Docker 重启 | IPv6/ip6tables 配置和新建容器均正常 |
| 15 分钟稳定性循环 | 1,800/1,800 次请求成功，15 次容器增删，0 失败 |

稳定性循环中每 2 秒执行 IPv4/IPv6 的 HTTP 和 UDP 各一次，共 450 轮、1,800 次请求；每分钟额外创建并删除一个受限容器。结束后 UFS 错误/复位/中止计数不变，内核记录中 SMMU、UFS、SError、I/O error 为 0，最低 `MemAvailable` 约 5.97 GiB。15 分钟不能替代多天长期运行。

### 范围说明

- **公网 IPv6 按用户明确要求不在本轮验收范围**，也没有在设备上配置全局 IPv6 或默认 IPv6 路由；本地 ULA 通过不代表公网 IPv6 通过。
- Docker 20.10 要求 `experimental=true` 才接受 `ip6tables=true`。示例配置见 [`docker-daemon-ipv6.example.json`](../mobian/docker-daemon-ipv6.example.json)，实际部署时需与已有的 registry 配置合并。
- 当前为 rootful Docker。设备未安装 `rootlesskit`、`slirp4netns` 或非 root 运行时用户，因此 rootless Docker 未安装、未验证，也不在本轮声明范围内。
- 仍不等于 Swarm、Kubernetes、macvlan、多天长期稳定性或完整安全审计。
- 原日用 `memory.high` 保留；B 槽内容、分区布局、recovery 均未改，未构建或刷入 `userdata.img`。启动成功策略仅按明确授权修改两字段，A 槽成功属性仅由原有守卫/qbootctl 路径管理，不声称 GPT 原始字节完全不变。扬声器听测不在本轮范围内。

公开运行时自测 [`test_m2181_docker_runtime.py`](../tools/test_m2181_docker_runtime.py) 检查 cgo drop-in 只包含预期环境项，且示例配置保持 `overlay2`、iptables、experimental、IPv6 和 ULA 键一致。
