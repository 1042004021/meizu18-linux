# 首帧后写回相同亮度对照（2026-11-26）

## 当前结果

用户要求“验证下首帧后再写亮度”。已执行**一次**5秒纯红KMS，在本轮PP0 TXdone
软件计数从3到4、SETCRTC已成功进入保持期、CRTC89 enable/active均1、backlight
未消隐且亮度仍1365时，额外写回**一次相同1365**。亮度写入、worker、KMS、wrapper
和cleanup均退出0。用户随后明确反馈**“记录下还是全黑”**，确认本轮观察期未见红色。
本轮分类为**软件成功、光学失败**，不是沿用前一轮的反馈。

只追加首帧后的同值更新，保留了原初始化及generic panel enable的早期亮度动作，
所以这不是完整实现原厂“所有非零亮度都推迟到首帧后”的策略。本次全黑说明
这次追加动作不足以解决，不能排除一切亮度时序问题，也不能当作PPS对照结果。

## 不变项和保护

- 同boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`、23模块、taint4096。
- 原纯红二进制和musl逐字节不变，1080×2400@60、830 Mb/s/lane、1365亮度、5秒。
- 无内核/模块/DT改动，没有PPS、DCS读事务、新MMIO或额外vblank ioctl。
- `core_irq` debugfs仅读已有软件atomic计数，使用IRQ=[1,9]的PP0 TXdone增量，
  **不是面板接收或出光证据**；不靠固定sleep冒充首帧完成。
- worker要求成功hold标记、恰好+1计数、正确boot/模块数/taint、panel=Y、auto_client=N、
  日志策略on、CRTC89启用且只有一路active、bl_power=0、brightness=1365。
- 最多40次50ms轮询，写前需在worker启动2.5秒内；worker外层3秒timeout，KMS仍5秒
  hold及原12秒timeout。KMS和亮度各有独立不可清除的attempt latch，失败不重试。
- 复用原EXIT清理并管理worker；正常KMS disable后关闭panel许可、恢复日志策略。

## 主机检查与部署

`backlight.c:186–222`的sysfs写路径无“同值则跳过”的优化，仍调用
`backlight_update_status()`。冻结面板`meizu_brightness()`使用现有DSI亮度helper。
读取`brightness`或`actual_brightness`属性只是软件值，不能作为物理亮度测量。

`build/display-post-frame-brightness-01/worker-host-tests-02/report.json`：实际shell
worker的19项fake-filesystem/mock-write测试全部通过，覆盖缺少hold、无TXdone增量、
异常增量/格式、boot/gate/亮度/blank/CRTC条件不满足、超时、重复attempt及写失败等。
首版host harness因`/proc/sys`路径被二次替换失败，已修正为单次映射；失败记录保留，
未部署或执行该harness。KMS二进制仍为先前通过36项sanitizer测试的原版本。

手机只接收20480字节的脚本包，两个ELF从已核验的原RAM目录复制；归档与四个文件
SHA256全部通过。包SHA256
`10c8805fa3806aeb919d8ce2c8f3a05ecb96984725308ed8faa7bf3818f41760`。

## 实机时序证据

| 节点 | uptime秒 |
| --- | --- |
| SETCRTC成功进入5秒保持 | 5447.371191 |
| 已见PP0 TXdone 3→4，准备写1365 | 5447.411132 |
| sysfs亮度写入返回0 | 5447.416358 |
| 5秒保持结束 | 5452.371314 |

写入发生在保持期开始约39.941ms后，严格在关闭输出之前；两条专用kmsg标记之间
新增一次DSI传输时钟操作（三项设置均返回0），与现有亮度回调路径一致，不宣称ACK。
`write-evidence-01.txt`保留IRQ、写前active DRM state、时刻和worker结果。

完整dmesg201845→258002字节，前缀连续、新增段无故障/超时；事后SHA256
`7d640edc65d5d627e42577fa66554f359002d1e232c74880c02d41d932d59394`。
软件IRQ累计start4/TXdone4/tear12。事后同boot、23模块、taint4096，panel=N、
auto_client=N、ratelimit、brightness=1365、bl_power=4，两CRTC off、八plane fb=0、
deferred空，DPU/DSI/PHY/MDSS auto/suspended，DISPCC auto/active。
未重启、刷写、切槽或操作手机数据文件系统；模块仍在RAM。用户确认全黑后要求
“明天继续今天先到这儿”，已停止实机操作，不自动重跑或安排后台测试。
本次收尾只更新主机记录，原始日志/工具字节未动，改前status、report和校验清单已保存。
明天续接见 `notes/NEXT-SESSION-2026-11-27.md`，先核对现场，不清除旧attempt latch。
