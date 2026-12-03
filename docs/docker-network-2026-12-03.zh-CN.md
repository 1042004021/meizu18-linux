# 魅族 18 Docker 网络与端口实测

测试日期：2026-12-03。仅记录本次 IPv4 结果，不代表 IPv6、所有 Docker 网络模式或生产防火墙已验证。

## 结论

**当前组合能运行容器、使用 host 网络，也能通过用户态代理发布 TCP/UDP 端口；但桥接容器出网、内置 DNS 和跨桥隔离不完整，不能称为完整 Docker 网络支持。**

| 项目 | 实测结果 |
| --- | --- |
| `overlay2` 与容器启动 | 正常 |
| `--network host` 外部 DNS | 正常，解析公开测试域名 |
| `--network host` HTTPS 出网 | 正常，直接连接宿主解析得到的 IPv4，保留 TLS SNI 与 CA 证书验证，返回 HTTP 200 |
| 手机宿主直接访问桥接容器 | HTTP/TCP、UDP 回显均正常 |
| 同一自定义桥内，容器按 IP 访问另一容器 | HTTP/TCP、UDP 回显均正常 |
| 自定义桥容器别名解析 | 失败，临时名称解析错误；因此按别名发起的 HTTP/UDP 也失败 |
| 默认桥、自定义桥中的外部 DNS | 均失败 |
| 默认桥、自定义桥直接连接已知外部 IPv4 的 HTTPS | 均超时；不是仅靠修 DNS 就能解决 |
| 手机访问 USB/Wi-Fi 地址上发布的端口 | TCP/UDP 均正常 |
| 电脑经 USB 访问发布端口 | TCP 10/10、UDP 10/10 成功 |
| 电脑经 Wi-Fi 访问发布端口 | TCP 10/10、UDP 10/10 成功 |
| 仅绑定 `127.0.0.1` 的发布端口，本机访问 | TCP/UDP 均正常；未据此验证其他接口无法访问或所有 localhost 隔离场景 |
| 默认桥容器直接访问另一个自定义桥中的容器 | **TCP/UDP 均可达，未实现预期的跨桥隔离** |

端口测试使用 TCP `18080 → 8080` 和 UDP `18081 → 8081`。服务只返回固定的非敏感测试标记，不提供文件浏览或 shell。电脑的 40 次请求全部收到预期标记；这验证了应用数据收发，而不只是端口能建立连接。

## 测试环境与限制

- Docker Engine `20.10.24+dfsg1`，存储驱动 `overlay2`，cgroup 驱动 `systemd`。
- 内核 `6.18.0-m2181-bringup`，8 核，Phosh 运行，MCQ=Y。
- 保持已经通过存储回归的 SMEM 保留区候选，`boot_a` SHA-256 为 `e004471f60f6506fe7a78a35da7cac1f2dde49a10e6be9d4480faa9c3450cabd`。
- 日用 `memory.high` 保留：`user.slice=3500M`、`system.slice=1G`。
- Docker 的既有配置为 `"iptables": false`；本轮没有修改或重启 Docker daemon，没有增加手工 NAT/转发规则，没有改路由、系统 DNS 或启动镜像。
- 运行时 `ip_forward=1`，但实际内核配置缺少 `CONFIG_NF_NAT`、`CONFIG_NF_TABLES` 以及 legacy xtables 引擎。`iptables-nft` 初始化返回 `Protocol not supported`，运行时模块目录也没有 NAT 模块。

仓库的 [`kernel/config/docker.fragment`](../kernel/config/docker.fragment) 已列出 NAT/nftables 等目标配置，但**片段中写着启用，不等于当前日用内核实际已经启用**。本轮以 `/proc/config.gz`、模块目录和功能实测为准。

尝试从仓库拉取 Python 测试镜像失败，Docker daemon 报告本地回环 DNS 解析器拒绝连接；宿主的域名解析和 HTTPS 访问则正常。未修改 daemon 配置来掩盖这个差异，也不能把本次离线测试记成 `docker pull` 已验证。

为避免镜像仓库故障阻塞网络测试，本轮从手机的系统 Python 3.11、标准库、动态库和 CA 证书严格白名单创建临时本地镜像。未打包主目录、凭据、私人文件或固件；镜像没有推送到任何仓库。测试容器无宿主目录挂载、非特权、丢弃 capabilities、只读根目录，并设置 64 MiB 内存和 64 个 PID 的上限。

## 为什么发布端口能用，但桥接出网不行

本轮在线观察到两个 `docker-proxy` 进程，分别承接 TCP 和 UDP 的发布端口；协议、宿主端口、容器端口与测试配置一致。因此，本次发布端口成功走的是 **Docker 用户态代理**，不能据此宣称内核 DNAT/SNAT 或 MASQUERADE 已工作。

桥接容器能够通过宿主路由访问另一桥上的容器，但访问外部已知 IPv4 仍超时，符合当前缺少源地址 NAT、上游没有容器子网回程路由的限制。自定义网络的内置 DNS 也失败；其内部转发规则和 daemon 上游解析需要在补齐内核网络支持后分别复查，不能把两个 DNS 故障直接当成同一个已定位缺陷。

**安全边界：当前不能依赖 Docker 自动建立网络隔离。** 实测默认桥容器能直接访问另一自定义桥容器的 TCP/UDP 服务。只有端口发布可用，不等于未发布服务不可达，也不等于防火墙已正确配置。不要把当前桥接网络作为互不信任容器之间的安全边界。

## 有效性与清理

最终结果使用修正并自测后的探针：HTTP 模块未被同名函数遮蔽，HTTPS 显式指定测试镜像内的 CA 文件。初次探针的这两项工具错误没有算作 Docker 功能失败；修正后，host 模式的 HTTP 和证书验证 HTTPS 均通过。

所有正式测试前后启动 ID 一致，8 核、Phosh、MCQ、日用内存上限、`boot_a` 哈希及 UFS 错误统计未变。没有发生复位，daemon 配置的 SHA-256 前后相同，boot-success timer 仍启用。

结束后已确认：

- 临时容器、网络、离线镜像、rootfs tar 和设备端测试脚本已删除。
- 测试端口无监听且可重新绑定。
- 原有 `hello-world` 镜像保留，Docker 网络恢复为原有 `bridge`、`host`、`none`。
- Docker 和 Phosh 仍运行，原存储回滚镜像保留。
- B 槽、GPT、recovery、启动成功策略及 `userdata` 均未改。

原始日志仅保留在私有主机工作区；本报告不包含设备网络地址、启动 ID、凭据或私人数据。

## 下一步

若要完整桥接出网与 Docker 自动隔离，需要作为**单独实验**：准备启用 NAT、nftables/iptables 所需功能的内核及匹配模块，保留 SMEM 修正、原回滚镜像和日用内存规避；在可恢复条件下启用 Docker 规则管理，再重新覆盖 DNS、出网、TCP/UDP 发布、跨桥隔离与回滚。当前没有为本轮测试擅自切换内核或持久启用防火墙规则管理。
