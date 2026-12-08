# 明天续接点（2026-11-26收尾，用户要求明天再继续）

## 用户反馈与停止要求

- 首帧后追加同值亮度的测试后，用户明确：“记录下还是全黑”。
- 随后要求：“明天继续今天先到这儿”。今天停止实机操作，不安排后台实验或自动重试。
- 本次最后收尾仅改主机记录、保存改前状态/校验清单，没有重新查询手机或改变其状态。

## 最新实验结论

证据：`build/display-post-frame-brightness-01/`；说明：
`notes/DISPLAY-POST-FRAME-BRIGHTNESS-01.md`。

一次纯红5秒，1080×2400@60，830 Mb/s/lane、亮度1365。保留既有早期初始化和自动
亮度动作，只在本轮PP0 TXdone软件计数3→4、CRTC89 active、backlight未消隐后，
通过现有sysfs接口追加一次1365。保持期5447.371191–5452.371314秒；
5447.411132秒写入，5447.416358秒返回0，worker/KMS/wrapper/cleanup均0。

**用户明确确认观察期仍全黑，无可见输出。** 这次追加写入不足以恢复画面，不能
等价排除所有亮度时序方案，尤其没有测试“移除早期非零亮度、完全推迟到首帧后”。
也没有运行独立标准PPS，不能记为PPS成功或失败。不原样再跑这次对照。

## 最后保存的设备快照（不是明天的实时状态）

- boot ID：`241319c7-3158-48bb-b291-d742c1ab7d9c`。
- Linux `6.18.0-m2181-bringup`，23模块、taint4096；显示模块仍在RAM。
- panel allow_power=N、auto_client=N、printk_devkmsg=ratelimit。
- brightness=1365、bl_power=4；两CRTC off、八plane fb=0、deferred空。
- DPU/DSI/PHY/MDSS auto/suspended，DISPCC auto/active。
- 软件IRQ累计：CTL start4、PP TXdone4、tear12，不是光学出图证明。
- 完整dmesg258002字节，SHA256
  `7d640edc65d5d627e42577fa66554f359002d1e232c74880c02d41d932d59394`。
- 无新故障/超时；未刷写、切槽、改DT、重载模块或操作手机数据文件系统。

## 明天开始时的边界

1. 先读本文件及 `notes/RECOVERY-CURRENT-STATE.md`，再做新的现场核对。
   若用户期间关机、重启或断电，RAM模块/脚本可能已失效，不能假设仍是旧启动。
2. 不直接执行setup，不盲目insmod/rmmod/reprobe，也不清除旧attempt latch。
   最新KMS与亮度latch分别在 `/run/client/post-frame-brightness-01/kms.attempted`
   和 `brightness.attempted`；旧暗条/纯红各轮latch也保持原样。
3. 最后有明确logo可见反馈的检查点是connector查询后，之后首轮KMS被报告黑屏。
   毫秒级logo消失点未知；初始化/首帧软件成功不等于面板接受或出光。
4. 剩余候选包括独立标准PPS交付、完整延后亮度策略、DSC/DSI首帧格式/路由和实际
   传输、reset/供电时序。先选一个独立方案审查，不叠加变量或继续原样换色。
5. PPS主机代码/包已有准备产物，但实机KMS仍未验证；之前热切换曾导致串口失响应，
   不因“包已就绪”就盲目热卸载。不要重跑已超时的DCS GET_POWER_MODE读事务。

本文件只是交接记录，不是今晚或明天自动执行任何硬件试验的授权。
