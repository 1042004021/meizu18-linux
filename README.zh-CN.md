# 魅族 18 Linux

[English](README.md)

本项目将 Linux 和 Mobian 移植到魅族 18（M2181，骁龙 888 / SM8350），当前版本供硬件调试和代码审阅使用。

## 使用文档

- 编译内核、设备树和 initramfs，生成启动镜像。 [构建手册](docs/build.zh-CN.md)
- 检查 Fastboot 槽位、刷入启动镜像并恢复日用镜像。 [刷入与回滚手册](docs/flash.zh-CN.md)
- 准备 Mobian 根文件系统、固件、驱动和服务。 [Mobian 安装手册](docs/mobian.zh-CN.md)

## 实机进度

| 功能 | 验证状态 |
| --- | --- |
| CPU | 放宽部分 ARM64 CPU 能力检查后，8 核均可上线。该改动仍处于实验阶段。 |
| 桌面 | Mobian 与 Phosh 可运行，内置屏幕和 Goodix 触摸可用。 |
| 屏幕亮度与唤醒 | Phosh 下拉面板已有亮度滑块，实际亮度变化和闪烁待测。实验面板供电时序已在同一次开机中成功唤醒一次，多次唤醒待测。 |
| 网络 | 已验证 5 GHz Wi‑Fi 和 USB 以太网恢复。 |
| 音频 | ADSP、ALSA 播放通路和功放反馈已打通。内置扬声器仍无声，普通麦克风录音待测。 |
| Docker | 保留的 `net03` 内核通过 rootful IPv4 桥接 NAT/nftables、桥接 DNS/HTTPS、USB/Wi-Fi TCP/UDP 发布、双向跨桥隔离、registry TLS 拉取（含重启后首次拉取）、本地双栈 DNS/TCP/UDP、64 KiB 传输、MTU 1500、IPv4/IPv6 回环发布、host/none 模式、20 个并发受限容器、Docker 重启持久性，以及 15 分钟 1,800 次请求零失败的稳定性循环。IPv6 使用 Docker 20.10 的 experimental 设置和本地 ULA；公网 IPv6 明确不在验收范围，rootless Docker 未安装也未验证。详见[修复与验证报告](docs/docker-network-fix-2026-12-03.zh-CN.md)。 |
| 存储与页缓存 | 原日用 DT 在内存压力下普通读取会复位。仅恢复 SMEM 保留区的候选已跨 2 次启动通过 7 项回归测试；长期稳定性和具体复位机制仍待确认。继续保留 `memory.high` 总内存回收/节流规避，详见 [排查记录](docs/storage-reset-2026-12-03.zh-CN.md)。 |

## 仓库内容

- `kernel/` 保存 Linux v6.18 基线信息、开发补丁、内核配置和外部模块源码。
- `dts/` 包含日用八核镜像的完整设备树、早期 USB 设备树，以及实验性的 ADSP 和扬声器覆盖层。
- `boot/` 和 `initramfs/` 包含启动跳板、日用镜像的锁定修改清单和早期用户空间源码。
- `mobian/` 包含软件包与固件清单、Wi‑Fi 和 USB 配置，以及 Phosh 亮度与电源键集成。
- `tools/` 包含面板数据生成、initramfs 打包及音频分析工具。

使用文档所列的本地输入，已逐字节重建日用 DTB、内置 initramfs 和 `boot.img`。日用 `boot.img` 依赖留档的 Stage A1 内核。从全新解压的 Linux v6.18 源码构建的开发内核，已使用新编译的 UFS 模块在实机启动现有 Mobian 系统。全新 Mobian 根文件系统仍需上机验证。[构建手册](docs/build.zh-CN.md) · [Mobian 安装手册](docs/mobian.zh-CN.md)

内核补丁和设备树保留原有 SPDX 声明，许可证全文见 `LICENSES/`。设备专用固件和派生面板数据需要在本地准备。
