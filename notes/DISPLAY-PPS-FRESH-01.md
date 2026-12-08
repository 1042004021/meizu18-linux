# 干净启动上的标准 PPS 单变量对照（2026-11-26 夜）

## 为什么做这一轮

上一轮“首帧后追加同值亮度”失败后，剩余未实机验证的独立差异是**标准 post-on DSC
PPS 发送**。用户要求“今天你来试试”，因此在关机→fastboot→恢复后的干净启动上，
用 11 月 25 日准备好的 `fresh-boot-bundle`（相对基线**只替换面板 .ko**）做了一次
单变量对照，并把 KMS 图案换成容易辨认的全屏纯红。

## 干净启动基线

boot ID `fdd4e8be-4447-4d10-abe5-f6bccd4d60d3`，0 模块、taint 0、`/run/client`
不存在、DRM 仅 version、显示 platform 设备未创建、仅 RAM/虚拟挂载。

## 加载与状态

`fresh-boot-bundle.tar`（SHA256 `83fe8929…f264`，12718080 字节）与守护脚本
（`guard.tar` SHA256 `eedadd23…179f`）传入并逐项校验；`setup.sh` 返回
`POST_ON_PPS_BIND_SETUP_COMPLETE`、退出 0。

- 17 模块，taint 4096（仅 OOT）。
- 面板驱动已绑定，`post_on_pps_test=Y`、`init_brightness_test=Y`、
  `dcs_power_mode_test=N`、`allow_power=N`、初始亮度 1365。
- component aggregate bound，DSI component bound，deferred 空。
- DRM：card0、card0-DSI-1、card0-Writeback-1、renderD128。
- 两 CRTC off，八 plane fb=0。无内核故障。
- 说明：DRM 注册是**异步**的，setup 脚本末尾立刻读 `/sys/class/drm` 时还没完成；
  稍后复核才看到完整 DRM 节点。这不是失败。

## 第一次提交被安全拒绝

`kms-test-red` 首先报 `connector 34 status=3 (disconnected) modes=0` 并退出，
**没有执行任何 modeset**。原因是新启动上从未有人做过连接器探测，而该工具用
`count_modes=1` 的 GETCONNECTOR 不会触发 detect，读到的是过期状态。
（在旧会话里之所以正常，是因为之前单独跑过一次 `drm-query-probe --probe`。）

随后用既有只读工具做**一次**强制探测：connector 34 恢复 `connected`、
1080×2400@60。第一次尝试只发生 GETRESOURCES/GETCRTC/GETCONNECTOR/open/close。

## 第二次：单次 5 秒纯红

守护脚本再次核对全部前置条件（同一 boot、PPS=Y、panel=N、auto_client=N、
亮度 1365、card0、deferred 空、两 CRTC off、无内核故障），并强制探测一次后提交。

- SETCRTC enable → 5 秒 → disable → RMFB → DESTROY_DUMB → close，全部成功，
  `KMS_EXIT=0`、`CLEANUP_EXIT=0`、`WRAPPER2_EXIT=0`。
- 保持期 uptime 310.807347–316.083553 秒。
- 35 条初始化包 `prepare on-commands ret=0`。
- **标准 PPS 真实发出**：
  `M2181_PANEL: post-on PPS attempt type=0x0a len=128 LP` →
  `M2181_PANEL: post-on PPS ret=132`（128 负载 + 4 字节 MIPI 头），
  发送发生在进入 5 秒保持之前。
- 关闭时 off 命令 15 包完成。
- 事后：同 boot、17 模块、taint 4096、panel=N、ratelimit、两 CRTC off、
  core_irq start1/TXdone1/tear3、无内核故障。

## 结果

用户反馈：**“全黑 没有动静”**。

即：标准 PPS 分包路径本身可工作（发出并完成主机 DMA），但**没有带来可见输出**。
因此“完全没发 PPS”这一解释被排除；不能据此排除 PPS 内容、时序、DSC 路由或
物理链路等其他问题。

补充观察：同一次提交的 DPU 日志为
`M2181_ENC: mode_set resources id=33 pp=2 ctl=1 dsc=2`，说明 DPU 侧也分配并使用
了 DSC 资源块，压缩链路两端都已配置，不是“只有 DSI 压缩、DPU 不压缩”的明显错配。

## 局限

- 该包是早期“一次性 setup”版本，供应者不带 `regulator-boot-on` 保留；它与
  分阶段基线不同，PPS 对照是相对**同一包族此前 PPS=0 的黑屏结果**。
- 主机 DMA 完成、软件 IRQ 计数均不等于面板接收或发光。
- 单帧提交与厂商 60 Hz 持续刷新不同，尚无多帧对照。
