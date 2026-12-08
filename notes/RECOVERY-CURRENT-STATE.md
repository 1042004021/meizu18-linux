# 当前实机恢复状态（2026-11-21，后续续接必读）

## 2026-11-27 最新：Mobian A 槽成功标记与自动确认已通过一次正常重启验证

本节更新于用户从中断截图要求继续之后；下方 2026-11-26 黑屏快照是历史记录，
不再代表当前 Mobian 状态。当前基线与完整交接见
`notes/M2181-MOBIAN-HANDOFF-2026-11-27.md`。

用户随后“做完了试试呗”允许一次正常重启，已仅执行一次 `systemctl reboot`。
当前 boot ID `4b65f78f-15b3-40af-88e9-daaea334aafb`；`boot_a` 仍是 `bat1`，
SHA256 `2f6060a35c35b1d53be8361290528767db351470470cacfa3a994278e75fa1cf`。
`boot_a` GPT 成功位由 0 置 1，active 不变、unbootable=false，retry **仍为 2**；
上游 qbootctl 同时置位 `vbmeta_system_a` 成功位，其余分区条目和 B 槽不变。
两盘主备 GPT CRC/一致性、主机独立逐字节读回通过，完整写前/写后备份已保存到手机
和主机。重启前、首次重连（uptime 32.25 秒，timer 前）、timer 后的 GPT/MBR 原始
字节完全相同，重试次数没有扣减。没有切槽、`set_active`、刷写镜像或继续 ADSP 实验。

`m2181-boot-success.timer` 已 enabled，开机 90 秒后调用受严格基线/健康保护的
oneshot；新启动 uptime 90.7 秒已自动运行成功，返回 `already-successful-no-write`，
不是手动运行。`phosh-test`、SSH、UPower active，failed units=0，相关桌面进程存在。
**屏幕、触摸和解锁仍待用户实机确认；更换 boot 镜像须先复核更新服务的哈希 policy。**
详细记录：`notes/M2181-BOOT-SUCCESS-2026-11-27.md`；
首次写入证据：`build/boot-success-20261127-023154/`；重启验证证据：
`build/boot-success-reboot-20261127-01/`。后续不依据旧的 RAM 显示实验快照重跑。

## 2026-11-26 收尾：首帧后同值亮度写入仍全黑，用户要求明天再继续

用户明确反馈“记录下还是全黑”，确认下述首帧后追加1365亮度的5秒纯红测试没有
可见输出。本轮记为软件成功、光学失败；仅能说明本次追加写入不足以恢复画面，
不能排除所有亮度时序问题，也不是PPS负结果。随后用户要求“明天继续今天先到这儿”，
**今天停止实机操作，没有新增设备查询、点屏、重启、刷写或后台实验。** 收尾仅更新
主机记录及校验清单，原始日志不变。

明天续接必读 `notes/NEXT-SESSION-2026-11-27.md`。设备状态以下述最后快照为准，
本次没有重新实读；若期间重启/断电，RAM模块与脚本可能已消失，必须先核对，
不直接重跑旧wrapper、不清除一次性latch。

按用户“验证下首帧后再写亮度”的要求，只追加一次首帧后的1365亮度写入，原早期
初始化/自动亮度动作保留；纯红、830 Mb/s/lane和5秒均不变，不加PPS或DCS回读。
同boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`、23模块、taint4096，ELF原样
复用，只部署两个shell脚本；19项实际worker主机保护测试通过。

一次KMS的保持期5447.371191–5452.371314秒；worker确认PP0 TXdone由3到4、
CRTC89 enable/active=1、backlight未消隐后，于5447.411132秒尝试写回1365，
5447.416358秒返回0。worker/KMS/wrapper/cleanup均0，写入严格在5秒保持期内。
完整dmesg201845→258002字节，前缀连续，新增段无故障/超时，软件IRQ累计4/4/12。

事后panel=N、auto_client=N、ratelimit，brightness1365/bl_power4，两CRTC off、
八plane fb=0、deferred空，DPU/DSI/PHY/MDSS auto/suspended、DISPCC auto/active。
未重启、刷写、切槽、重载模块、改DT或操作数据盘，两项新attempt latch已置位。
**用户已明确确认本轮仍全黑，未见红色；不由软件写成功宣布修复。**
追加动作不是完整推迟早期亮度的策略，负结果不能排除所有亮度时序问题。
详见 `notes/DISPLAY-POST-FRAME-BRIGHTNESS-01.md` 与
`build/display-post-frame-brightness-01/status.json`，不要自动重跑。

## 2026-11-26 最新确认：纯红复测5秒仍黑，已记录边界并完成主机分析

用户明确反馈“没有 还是黑屏 记录下黑屏的节点 然后分析下”，确认
`build/display-solid-red-repeat-01/` 在uptime4410.075196–4415.075309秒的观察窗口
未见红色。本轮分类为软件成功、光学失败；首次纯红没有独立明确反馈，不倒填。
最后一个明确logo可见的检查点是connector/mode查询后；后续首次暗条KMS收到黑屏
反馈，具体物理消失时刻未知，不能写成已证实的某次reset/某条DSI命令导致黑屏。

本次仅分析已保存主机文件，**没有新设备命令、KMS、重启、刷写或驱动修改**。
三轮dmesg哈希/前缀连续性、各35条on-command描述符和159个clock设置返回都已核对。
没有新故障或超时，软件IRQ正常增长仍不等于面板接收或发光。

新增具体线索：所选原厂面板配置`qcom,bl-update-flag="delay_until_first_frame"`，
但当前非零初始化亮度及generic panel enable亮度回调均在首帧kickoff前，尚未验证
TXdone后写回相同1365亮度。PPS独立128字节发送差异仍是另一项未实机测试的候选；
两者都不是已证实根因。原表已有全屏`2a/2b`，不再把漏设显示窗口作为简单解释。

建议后续优先审查首帧后亮度更新，再考虑单独PPS对照，不混测、不继续原样换色。
详细节点表、结论和局限见 `notes/DISPLAY-BLACK-BOUNDARY-ANALYSIS-01.md`，机器审计
见 `build/display-black-boundary-analysis-01/report.json`。复测status已纳入用户反馈，
旧status及校验清单保留，原始日志字节未动；最后设备状态沿用复测事后快照，不是本轮
重新实读。仍应保持panel=N、CRTC off，不自动试验，后续重新核对现场。

## 2026-11-26 最新：按用户“再来一次”单独复测纯红5秒，待本轮目视反馈

用户未报告首轮纯红的光学结果，明确要求“再来一次”。只复用相同纯红工具与musl，
在新RAM目录 `/run/client/solid-red-repeat-01/` 建立独立的一次性wrapper和latch；
旧latch保留，没有重编译、重载模块或改变驱动/亮度/链路。新的主机/手机端SHA256
一致，事前确认同boot ID、23模块、taint4096、panel=N、两CRTC off、八plane fb=0。

已仅执行本次授权的一轮纯红5秒，KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT均0。
完整dmesg146241→201845字节，前缀连续，新增段无内核故障或超时；软件IRQ累计
由start2/TXdone2/tear6到3/3/9。事后仍boot ID
`241319c7-3158-48bb-b291-d742c1ab7d9c`、23模块、taint4096，panel=N、auto_client=N、
ratelimit、两CRTC off、八plane fb=0、deferred空，DPU/DSI/PHY/MDSS auto/suspended，
DISPCC auto/active。模块仍在RAM，不自动重复，不刷写、重启、切槽或操作数据盘。
**本轮和首轮纯红均还没有明确目视结果，不能记为出图或全黑。**
证据、校验清单和状态见 `build/display-solid-red-repeat-01/`。

## 2026-11-26 最新：用户指定纯红色已单次运行5秒，待目视反馈

按用户“换个纯色的 纯红色”的要求，仅为用户态 KMS 工具增加 `--solid-red`，
显式填充全屏 XRGB8888 `0x00ff0000`（RGB255/0/0）。默认暗条保留；36项实际C
ASan/UBSan测试全通过，其中纯红逐像素检查2592000个可见像素及padding不变。
ARM64构建通过，只传入带全部校验的v2用户态RAM包，未改内核或面板驱动。

`build/display-solid-red-stage-01/result-01.txt`：一次纯红SETCRTC启停、保持5秒，
KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT均0。仍为boot ID
`241319c7-3158-48bb-b291-d742c1ab7d9c`、23模块、taint4096，830 Mb/s/lane、
1365初始化亮度不变。这是暗条后的同启动周期第二轮，不是新启动首次接管。

完整dmesg90637→146241字节，前缀连续，新增段无故障/超时；软件IRQ累计从
start1/TXdone1/tear3到2/2/6。事后panel=N、auto_client=N、ratelimit、两CRTC off、
八plane fb=0、deferred空，DPU/DSI/PHY/MDSS auto/suspended、DISPCC auto/active。
**纯红目视反馈仍待用户确认，不把前一轮“黑屏了”套用为本轮结果，也不把软件成功
当出图证明。** 一次性latch已置位，不自动再跑；模块仍在RAM。未刷写、重启、切槽、
重载模块、改DT或操作数据盘。详情见 `notes/DISPLAY-CONTROLLED-PATTERNS-01.md`。

## 2026-11-26 最新：保留 logo 的基线上单次暗条测试仍黑屏，用户改要纯红色

`build/display-kms-stage-01/` 已执行一次 1080×2400@60 暗色竖条、保持 5 秒；
KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT 均为 0。用户随后反馈“黑屏了 要不换个纯色的
纯红色”，因此本轮明确不是可见输出成功。没有重载任何驱动，未添加 PPS 或回读。

boot ID 仍 `241319c7-3158-48bb-b291-d742c1ab7d9c`，23 模块、taint4096；完整
dmesg90637字节，SHA256 `9d9a3d4ff440a8ca6f4e5dfd665dea36ef4c3cfdf6d12fb2a7b6b402ad3d27f7`，
前35052字节逐字节连续，新增段无 Oops/panic/failed/timeout。供电/复位/35 包初始化
和 SETCRTC 启停已实际执行；软件 IRQ 从空到 CTL start1、PP TXdone1、tear3，
这些不是面板接受命令或可见出图的证明。

事后 panel=N、printk_devkmsg=ratelimit、auto_client=N、两 CRTC off、八 plane fb=0，
DPU/DSI/PHY/MDSS auto/suspended、DISPCC auto/active、deferred 空。旧模块仍在 RAM，
`/run/client/kms-stage-01/kms.attempted` 已置位，不原样重跑暗条测试。

按用户的新要求，下一步仅给用户态 KMS 工具增加纯红色 framebuffer，维持1365
初始化亮度、830 Mb/s/lane 和5秒时限。新实验目录 `build/display-solid-red-stage-01/`；
尚未编译/部署/运行纯红测试，不改内核/面板驱动或重新执行 setup。本次是同启动周期
第二轮，不是重新保留 logo 的独立首次接管实验。不刷写、不重启、不切槽或操作数据盘。

## 2026-11-26 续接：单次 connector 查询已成功，用户确认 logo 仍在

截图所示的 connector/mode 查询实际已经执行一次，退出 0；原阶段 `status.json`
尚停在 pending，本次根据保留的 `query-01.txt`、DRM state 和完整 dmesg 补齐，
**没有重跑查询**。DSI-1 connector34 报 connected，固定模式 1080×2400@60，
181200 kHz。这只是驱动模式报告，不是主线可见输出的证明。

截图中用户随后回复“在”，确认查询后 MEIZU logo 仍可见。当前只读复核仍为
boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`，23 模块、taint4096、完整
dmesg35052字节无新内核故障；面板=N、auto_client=N、两 CRTC off、八个 plane
fb=0、deferred 空。DPU/DSI/PHY/MDSS auto/suspended，DISPCC auto/active。

下一独立阶段为一次 5 秒暗色竖条 KMS，不更换/重载当前驱动，不加 PPS/DCS 回读。
工具与 musl 逐字节复用冻结包，原 host mock 的 32 个 ASan/UBSan 场景已重新运行
并全部通过；仅含工具/runtime/wrapper 的 RAM 包已在手机核验。当前尚未放行面板
或提交 KMS，准备记录在 `build/display-kms-stage-01/`。真正 KMS 会复位和初始化
面板，正常清理会关闭输出，不保证恢复固件 logo；不能把“保护 logo 的绑定成功”
视为该 KMS 的成功。不刷写、不重启、不切槽、不操作手机数据文件系统。

## 2026-11-26 最新：原面板与 DRM aggregate 绑定成功，用户确认 logo 仍在

用户确认 DPU reprobe/DSI 绑定后 logo“在”。本轮仅加载一次原冻结面板 ko（SHA
`8f9d9889bdce914ade5b71edec6e461866ff97bb0b0c5c66482ca17472ae41f5`），显式
allow_power=0、init_brightness_test=1、dcs_power_mode_test=0；没有加载当前新
PPS 模块。原冻结函数 ASan/UBSan、自动客户端四项回归、符号依赖和手机端包校验
均通过，没有重建或重载 MSM。

panel driver 已绑定，component debugfs 显示 DPU aggregate/DSI component 均 bound；
DRM minor0 注册、automatic client setup gated，存在 card0/DSI-1/Writeback-1/
renderD128。panel allow_power=N、auto_client=N；两个 CRTC89/90 均 enable0/
active0，八个 plane 的 fb=0。deferred 空，完整 dmesg34977字节无新内核错误，
新增日志没有 panel prepare/命令标记。boot ID 仍
`241319c7-3158-48bb-b291-d742c1ab7d9c`，二十三模块、taint4096；DPU/DSI/PHY/
MDSS auto/suspended，DISPCC auto/active。

**用户随后回复“在”，确认本阶段后 logo 仍可见。** connector/mode 查询将单独
进行，继续保持面板供电许可关闭，不自动提交用户态 KMS。
本阶段确已执行 DPU/DRM/KMS 对象和硬件初始化，不能称“未初始化 KMS”；只是
没有用户态模式/帧提交、面板上电或初始化命令。未重启、刷写、切槽、改 DT、
reprobe 或操作手机数据文件系统。不要重复加载/卸载面板。详情见
`notes/DISPLAY-PANEL-BIND-STAGE-01.md` 和 `build/display-panel-bind-stage-01/status.json`。

## 2026-11-26 最新：单次 DPU reprobe 解除 DSI 阻塞，用户确认 logo 仍在

用户确认 DSI status-overlay 后 logo“在”。本轮审查/哈希核对仅含脚本的 RAM 包，
十五项实际 MSM match 测试与四项自动客户端 gate 测试通过后，仅对
`ae01000.display-controller` 写一次 drivers_probe，没有显式 DSI/PHY 重试。

DPU 现已绑定 `msm_dpu`，deferred DSI 随后自动绑定 `msm_dsi`；MIPI panel device
`ae94000.dsi.0` 已登记且 of_node 正确，**仍没有 panel driver**。component debugfs
显示 aggregate not bound、单个匹配项 not registered；DRM 仅 version，deferred 空。
这不是完整 DRM/KMS 初始化或可见主线输出。boot ID 仍
`241319c7-3158-48bb-b291-d742c1ab7d9c`，二十二模块、taint4096，完整 dmesg32508
字节无新内核错误。DSI/PHY/MDSS auto/suspended，DISPCC auto/active，DPU 实读
auto/unsupported（aggregate 尚未初始化）。

**用户随后回复“在”，确认本轮 logo 仍可见。** 下一步 panel/aggregate 绑定继续
独立审查，不直接执行 connector/用户态 KMS。不重复 DPU reprobe、不重跑 setup。
本阶段未加载新模块或改 DT，未重启、刷写、切槽或操作数据盘。
下一步若审查原 panel driver 的 allow_power=0 登记，必须同时考虑它会经 DSI
component_add 触发 DPU aggregate/DRM 初始化，不能称为纯 panel-only。
详见 `notes/DISPLAY-DPU-REPROBE-STAGE-01.md` 与
`build/display-dpu-reprobe-stage-01/status.json`。

## 2026-11-26 最新：DSI status 已激活，等待 DPU supplier；用户确认 logo 仍在

用户确认 REFGEN 后 logo“在”。随后只加载新的 status helper，将 DSI 和 panel
描述节点改为 okay，未加载 panel driver；MIPI host 只枚举注册时已 available 的
子节点，故先开放描述节点以便将来登记未绑定设备，不执行面板 probe/初始化。

单次 overlay10/apply0，`ae94000.dsi` device 已创建，**但 DSI driver 未绑定**。
deferred 明确为 `platform: supplier ae01000.display-controller not ready`；DPU
此前正常 -ENODEV 后没有自动重试，目前仍无 driver。MIPI panel device 尚未创建，
panel 模块/driver 缺席，DRM 仅 version。不将 overlay 成功误记为 DSI probe 成功。

boot ID 仍 `241319c7-3158-48bb-b291-d742c1ab7d9c`，二十二个模块、taint4096，
完整事后 dmesg31418字节，无新增内核错误；PHY/MDSS auto/suspended、DISPCC
auto/active、DSI auto/unsupported。**用户随后回复“在”，确认 logo 仍可见；本阶段
未越界 reprobe DPU/PHY，未加载 panel 或执行 connector/KMS。** 未重启、刷写、
切槽、操作数据盘。

不要重复 overlay 或盲重试 DSI。主机源码审查指向下一独立步骤：单次明确 DPU
reprobe，注册非空 DSI match 并等待 panel component，以解除 DSI supplier 阻塞；
这一步尚未实机执行。详见 `notes/DISPLAY-DSI-STAGE-01.md` 与
`build/display-dsi-stage-01/status.json`；实际传包为 `dsi-stage-ram-v2.tar`。

## 2026-11-26 最新：REFGEN 独立绑定完成，用户确认 logo 仍在

用户确认 PHY 阶段后 logo“还在”。审查发现 DSI 控制器还需要未加载的 REFGEN
supplier，故本轮先单独加载冻结原 `qcom-refgen-regulator.ko`，不同时激活 DSI。
只传入 `/run/client/refgen-stage-01/`，主机架构/导出闭包及手机端 SHA256 全部
通过，未重建或修改原模块，没有 DT 变化。

一次 insmod 后 `88e7000.regulator` 已绑定 `qcom-refgen-regulator`，新增
`regulator.9/name=refgen`；boot ID 仍
`241319c7-3158-48bb-b291-d742c1ab7d9c`，二十一个模块、taint4096、deferred 空，
完整前后 dmesg 均29789字节且相同，无新内核错误。PHY/MDSS auto/suspended，
DISPCC 仍 auto/active。DSI device/panel 模块不存在、DPU 未绑定，DRM 仅 version。

**用户随后回复“在”，确认 REFGEN 阶段后的 logo 仍可见。** 后续 DSI/panel、DPU
reprobe 与 KMS 仍须独立审查，不直接运行整套 setup。
没有主动 enable/disable regulator、重启、刷写、切槽或操作手机数据文件系统。
不要重复加载 REFGEN；下一阶段还须核对 MIPI 子设备枚举时机，不能假定单独改
panel status 会自动补建 MIPI device。详见 `notes/DISPLAY-REFGEN-STAGE-01.md`
及 `build/display-refgen-stage-01/status.json`。

## 2026-11-26 最新：PHY 单独绑定完成，无新 Oops，用户确认 logo 仍在

续接截图中的 PHY 准备断点，确认仍是 boot ID
`241319c7-3158-48bb-b291-d742c1ab7d9c`，十九个模块、taint4096、完整 dmesg 无
新内核错误。原 `build/display-phy-stage-01/prepare.py` 构建与 allowlist/符号审计
通过；十二项显示 Python 测试、十五项实际 PHY helper ASan/UBSan 场景通过。

阶段包仅传入 `/run/client/phy-stage-01/`，手机端全部 SHA256 通过后，单次将
`phy@ae94400/status` 从 disabled 改为 okay：overlay9/apply0，`msm_dsi_phy` 已
绑定，PLL init 与 PM release 均为0。当前共二十个模块，taint4096、boot ID 未变，
完整事后 dmesg 29751 字节无新 Oops。PHY/MDSS auto/suspended，DISPCC 实读
auto/active，未强制改变其 PM。deferred 空，DRM 仅 version，DPU 仍未绑定；DSI/
panel disabled 且无 DSI device/panel 模块，未 reprobe DPU 或执行 connector/KMS。

**用户随后回复“还在”，确认本次 PHY 阶段后 logo 仍可见。**
后续仍须逐阶段推进，首次黑屏即停止。没有重启、刷写、切槽或手机数据文件系统
操作；不要重复加载永久 PHY helper。详情与证据见 `notes/DISPLAY-PHY-STAGE-01.md`
及 `build/display-phy-stage-01/status.json`。

## 2026-11-26 当前：NULL-match 修复实机通过，无新 Oops，用户确认 logo 仍在

新启动 `241319c7-3158-48bb-b291-d742c1ab7d9c` 中，用户先确认恢复 suppliers/
DISPCC 基线后 logo 仍在。随后只加载经过审计的新 MSM 和原依赖，单次启用原
MDSS-only helper：overlay8/apply0，core BCR reset before/after 完成；DPU 明确
报告 `error -ENODEV: no available display or GPU components`，正常拒绝空列表，
没有再进入 component 框架 NULL dereference。

完整现场 `build/msm-component-match-guard-live-01/complete-guard-state-01.txt`
29323 字节已回传。启动 ID 未变、taint4096（仅 OOT，无 Oops 位）、十九个模块，
MDSS/DISPCC auto/suspended，DPU 无 driver symlink，DRM 仅 version，完整 dmesg
无 Oops/NULL dereference/panic。DPU 未绑定是该 guard 对照的预期结果，不是显示
驱动全部注册成功。DSI/PHY/panel 的 DT status 均仍 disabled，未加载 panel、未
connector probe/KMS，未刷写/切槽/访问数据盘。

**保护逻辑实机验证通过，用户随后确认 logo 仍可见；本轮不再启用输出接口。**
新 guarded MSM 与十九个模块仍在 RAM。后续启用接口时需另审查 DPU 明确单次
reprobe，不能因 -ENODEV 假定它将自动重试。

## 2026-11-26 当前：手动重启恢复干净 Linux，原 suppliers/DISPCC 基线已恢复

用户长按电源重启后报告 logo 可见，USB 重新枚举为 Bus003/Dev014。通过原主机
认证窗口只恢复当前 ACM ACL，新 boot ID 为
`241319c7-3158-48bb-b291-d742c1ab7d9c`；uptime54.74、taint0、模块空、无
`/run/client`，故已经清除旧 Oops 启动。未进入 fastboot，未修改槽元数据。

新比较包只传入 `/run/client/guard-compare-01/`，归档与全部文件手机端 SHA256
校验通过。按原顺序恢复已验证 TLMM/MMSS/RPMh/三路 boot-on supplies/DISPCC，
共八个模块，fixed regulator 与 DISPCC driver 均已绑定，deferred 空、无 Oops；
taint4096 仅为原 out-of-tree helper 标记，不含旧 Oops 位。
**正在等待恢复基线后的 logo 目视确认，新 MSM 尚未加载，MDSS 尚未激活。**
不启用 DSI/PHY/panel 或 KMS；证据在 `build/msm-component-match-guard-live-01/`。

## 2026-11-26 当前连接阻塞：单次软件重启后串口失响应，待手动重启

用户授权一次重启现有 Linux、恢复既有 suppliers/DISPCC 基线并验证 NULL-match
修复。已准备仅替换 MSM 的分阶段比较包
`build/msm-component-match-guard-live-01/guard-comparison-ram.tar.gz`（SHA256
`2e70edce2d6adfc03e3d65d8aa11a7f290bb84d47b44255139c65d31a1a6903f`），**未传入
手机，未加载新 MSM**。原十八个其他模块字节相同，脚本有 boot-ID/模块数/一次性
attempt 文件门控，不包含 DSI/PHY/panel 激活或 KMS。

重启前只读实查仍为旧 Oops boot ID `a251a469-5f52-48bd-a94f-6ab1e0d117f6`，
uptime 2936.84、taint4224、十九个模块、RAM/虚拟文件系统。仅发送一次经过 boot-ID
门控的 `busybox reboot -f`，capture 取得 BEGIN 后无返回。USB 仍为 Bus003/Dev013，
ECM ping 正常；一次只读串口查询无任何返回，未再重发重启或其他硬件命令。
**不能确认新启动，不把网络仍可 ping 当重启成功。** 可能卡在 Oops 后关机路径，
当前无法用串口验证具体原因。

已请用户仅长按电源键进行手动强制重启。若进入 fastboot 则保持原样，先只读
核对，不自行刷写、切槽或修改同槽重试元数据。恢复后须先取得新 boot ID、空模块、
无 `/run/client` 和目视 logo，再开始修复验证。证据和状态记录均在
`build/msm-component-match-guard-live-01/`。

## 2026-11-26 主机修复已就绪：NULL match 正常拒绝，尚未部署

`msm_drv_probe()` 新增 ERR_PTR/NULL match 保护；没有可用显示/GPU 组件时返回
`-ENODEV`，不进入组件框架。实际函数十五项 ASan/UBSan 测试、旧代码负对照、
自动客户端四项回归和显示十二项 Python 测试均通过。ARM64 `make modules` 成功，
Image/config/Module.symvers 哈希未变，新旧 MSM 符号集合相同。修复包
`build/msm-component-match-guard-01/msm-match-guard-ram.tar.gz` 已校验，**未发送或
加载手机**；详见 `notes/MSM-COMPONENT-MATCH-GUARD-01.md`。

手机仍保留下节的已 Oops 现场，用户确认 MDSS/DPU 阶段后 logo 仍在。不热卸载或
重试 probe，下一实机试验必须先干净重启；恢复此前已验证到 DISPCC 的基线并
目视确认后，只验证空 match 正常拒绝，不启用 DSI/PHY/panel 或 KMS。

## 2026-11-26 当前阻塞：MDSS/DPU 分阶段 probe 触发 NULL match Oops

VCI、DISPCC 后用户均确认 logo 仍可见。随后在同一 boot ID
`a251a469-5f52-48bd-a94f-6ab1e0d117f6` 中，只激活 MDSS parent status。
DPU 在 base DT 中没有 status（隐式可用），因此会随 MDSS populate；DSI/PHY/panel
仍 disabled，未加载 panel。原冻结 MSM（skip_gpu=1、fbdev=0、auto_client=0）
及依赖均按哈希复用，未改 reset/UBWC/regbus 默认行为。

overlay8/apply0，core BCR reset before/after 均完成，但 DPU 异步 probe 在
uptime 2275.573879 秒 Oops：`component_master_add_with_match+0x18`，调用者
`msm_drv_probe+0x184`，x2(match)=0。输出接口全禁用且无 GPU 时 match 保持 NULL，
组件框架无 NULL 保护。这不证明先前完整链路黑屏根因。

**当前已 Oops，不继续硬件阶段，不 reprobe、不加载或卸载模块、不跑 KMS。**
USB 串口尚响应、启动 ID 未变，共十九个模块，DRM 仅 version；DPU driver symlink
不代表 probe 成功。完整现场 `build/display-mdss-dpu-stage-01/live/dmesg-after-oops-01.txt`
32712 字节已回传。用户随后确认 logo 仍可见；主机可继续审查空 match 保护，新的实机
验证须先干净重启。本轮未重启/刷写/切槽或操作手机数据文件系统。
详见 `notes/DISPLAY-PIPELINE-STAGES-01.md`。

## 2026-11-26 DISPCC 独立阶段：用户确认 logo 仍可见

VCI 后用户确认 logo 仍可见，故在同一 boot ID
`a251a469-5f52-48bd-a94f-6ab1e0d117f6` 中继续独立 DISPCC 阶段。只从冻结旧包
复制原 DISPCC driver/单节点 helper，主机及手机端 SHA256、FDT 单属性 allowlist、
模块依赖闭包均通过；没有重跑整套 setup 或重载供应者。

DISPCC overlay7/apply0，`disp_cc-sm8250` 已绑定，power auto/suspended，deferred
空。当前共八个模块，DRM 仅 version；未加载 MSM/DSI/panel 或其 pipeline，未
connector probe/KMS、重启、刷写、切槽或操作手机数据文件系统。
**用户随后确认 DISPCC 后 logo 仍可见，后续 MDSS/DPU 阶段结果见上节。** 详见
`notes/DISPLAY-PIPELINE-STAGES-01.md`、`build/display-dispcc-stage-01/live/`。

## 2026-11-26 最新：VCI boot-on 后用户确认 logo 仍可见

续接截图断点后，只读确认仍为 boot ID
`a251a469-5f52-48bd-a94f-6ab1e0d117f6`。此前用户已逐阶段确认 TLMM、MMSS、
RPMh、VDDIO-preserve、VDDR-preserve 后 logo 可见；本轮未重启，也未重载这些模块。

VCI 包主机/手机端 SHA256 全部核对通过，只传入新的 RAM 子目录。一次过长串口
命令被截断；先独立只读确认 VCI 尚未激活，再用短命令单次成功加载
`vci-preserve.ko allow_hardware=1`。实读 overlay6/apply0、boot-on 属性存在、
reg-fixed-voltage 绑定，启动 ID 未变；六个 helper 在 RAM，DRM 仅 version。
完整证据见 `build/display-vci-preserve-01/live/` 和
`notes/DISPLAY-VCI-PRESERVE-01.md`。

**用户随后确认 VCI 后 logo 仍可见。** 三路保留启动供电的阶段均已通过用户目视
检查，但不是主线自绘成功。当前未加载 DISPCC/MSM/DSI/panel，未做 connector
probe/KMS、刷写、切槽或手机数据文件系统操作。不要重复加载 VCI 或尝试卸载
永久 helper。下一步仅审查原冻结 DISPCC 模块及单节点 helper，分阶段推进，
不执行整个 setup；证据单独保存为 `build/display-dispcc-stage-01/`。

## 最新分阶段结果：仅 suppliers 加入即黑屏，早于 MDSS/DSI/KMS

在 boot ID `ebe73ac3-6f8b-4df6-b457-44291c16c4f2` 中，用户确认 TLMM 后 logo
仍亮；随后只执行一次冻结 `suppliers.ko allow_hardware=1`，返回成功，实读
overlay_id=2、apply_result=0。用户立即反馈“黑屏了”。完整日志及只读现场保存为
`build/display-phase-diagnostic-01/stage3-post-black-state.txt`；模块仅 TLMM helper
和 suppliers helper，DRM 仅 version，DISPCC/MSM/panel 均未加载，无 probe/KMS。
黑屏后没有执行下一硬件阶段。因而**这次 logo 消失不需要 MDSS BCR reset 或
DSI/panel 初始化；先前把 BCR 当优先候选的假说不适用于这次首次黑屏边界**。

suppliers 同时激活 mmss_noc、RPMh display-regulators 及三路 GPIO 面板电源。
主机 fixed.c:195–196、299–321 的 probe 在无 regulator-boot-on 时选 GPIOD_OUT_LOW；
三路 active-high 面板电源使用 GPIO25/27/26。实机 OF 属性列表确认三路均没有
regulator-boot-on，且都已经绑定 reg-fixed-voltage。故供应者 probe 将 enable
GPIO 初始化到关电逻辑值是明确代码路径，不受 panel allow_power 或
regulator_ignore_unused 阻止；未直接测量物理引脚/电压，尚未拆分三路以确认哪一项
最先使 logo 消失。这个发现只解释启动画面的中断，不证明后续 KMS 黑屏根因已修复。

## 前一阶段：TLMM 后 logo 仍亮

证据 `build/display-phase-diagnostic-01/`。完整 setup 后黑屏已由用户确认；没有
继续 probe/KMS。用户另授权一次直接重启恢复干净基线，新 boot ID
`ebe73ac3-6f8b-4df6-b457-44291c16c4f2`，确认 logo 亮。只加载冻结包的 `tlmm.ko`
后，用户再次确认 logo 仍亮。helper 的实际模块名是 `m2181_display_activate`
（不是 tlmm），实读 overlay_id=1、apply_result=0；模块列表仅此一项、DRM 仅
version。归档及提取后 TLMM/suppliers 哈希都核对成功。一次不支持的 BusyBox
sha256sum 参数报错未阻止该次 insmod，不因此重复加载。未刷写、切槽或操作数据
文件系统。后续逐项在仍亮的同启动周期累加，每项停下问用户；仅在画面已黑、
需要新基线时考虑重启。下一项是原 setup 的 `suppliers.ko`，不同时加载其他模块。

## 最新反馈：明确计时复测仍全黑；开机有 logo，执行显示命令后黑屏

用户确认 `build/m2181-new-screen-confirm-live-01/` 这次 5 秒窗口“啥也没有，
还是黑屏”。此前报告的左上小块彩色区域未在这次明确计时测试中复现，不能
记为主线彩条成功。用户补充开机能显示 MEIZU logo，执行显示相关命令后黑屏，
并询问开机是否已经点屏：**是，启动固件已点亮并提供启动图像，但这不等于
主线 Linux 成功绘制自己的 framebuffer。** 当前干净启动的模块空、DRM 仅
version、base DT 的 MDSS disabled，足以区分保留的启动画面和主线自绘输出。

主机源码/已有日志核对：显示绑定阶段正常执行 MDSS core reset，用户态 KMS
随后还会触发面板复位/初始化，均可能打断固件留下的显示状态。但用户说的
“执行命令后”尚未精确到绑定、prepare 或 SETCRTC 某条命令，不能将某个 reset
单独确认为根因。早前 skip core reset 对照已有负结果，不因此盲目重复。
logo 证明至少能显示固件图像，不是证明所有硬件、信号或面板兼容性均正常。

本次反馈后只核对主机源码并更新记录，未再点屏、重启或加载新模块。最后
实查状态仍是 boot ID `1438c248-97e7-4844-a638-058a9b49b3bf`、旧显示模块在
RAM、panel=N、ratelimit、两 CRTC off、MDSS/DPU auto/suspended。PPS 代码已构建，
新 PPS 实机 KMS 仍为 0 次。

## 最新：已恢复干净 Linux，按用户请求原配置复测一次；待本轮目视反馈

PPS 模块切换后的串口失响应，经一次 USB 拔插仍未恢复。用户随后进入 fastboot，
实读 A 槽 retry=1、unbootable=no；仅 reboot 后再次 fastboot，A retry=0、
unbootable=yes、fastboot-reason=avb。沿既有流程 `set_active a` 重置同槽元数据，
核验 a/retry7/unbootable=no，再 reboot 现有镜像一次，未刷写或切 B 槽。
恢复 boot ID `1438c248-97e7-4844-a638-058a9b49b3bf`，模块空、DRM 仅 version、
`/run/client` 不存在。原 PPS 加载脚本执行情况未证实，**新 PPS KMS 从未运行**。

用户报告曾见左上方小块彩条，进一步说明“重启到 Linux 后过了几秒出现，距
顶部有间隔、约半屏宽”，随后回 fastboot；未与某次命令精确关联。用户提供
照片显示 MEIZU 标志及已知线缺陷，并说明是瑕疵屏，须把已知几条线排除出
点屏结果。用户报告的局部彩条与照片里的瑕疵线不可混为一谈，也不能归因 PPS。

用户明确要求“再用刚才的点一次屏，我确认一下”，因此暂停新 PPS 试验，
仅在恢复的干净启动中 RAM 加载**原冻结包**（同 SHA97622352...），旧面板没有
post_on_pps_test 参数。`build/m2181-new-screen-confirm-live-01/` 保存完整证据。
setup 后第一次即时查询早于异步 DRM 注册，未执行 KMS；后来确认 card0、
deferred 空、精确 1080×2400@60、初始 IRQ 空、两 CRTC off 后才启动一次原脚本。

本轮 5 秒 KMS 启停/清理返回 0；159 条时钟设置返回均为 0，试验段没有
timeout/failed/error/panic 关键字，软件 IRQ 为 start1/TXdone1/tear3。boot ID
未变，事后 panel=N、ratelimit、两 CRTC off、MDSS/DPU auto/suspended；旧显示
模块及工具仍在 RAM。没有新重启、刷写或手机数据文件系统操作。
**用户随后确认本次明确计时复测仍全黑，不自动再跑。** 程序期望图案为全屏
8 条暗色竖条，每条 135 像素宽，并非左上角的小矩形。

恢复后实际挂载 pstore 并回传上次 console 19288 字节，只有至 0.294718 秒的
早期启动内容，无模块切换/PPS 记录，不足以追溯用户先前所见画面或断言根因。
原 PPS 主机 patch 和 fresh-boot 包都已准备好，但这次均未使用；继续前先收
本轮目视反馈。详见 `notes/DISPLAY-POST-ON-PPS-01.md`。

## 最新 PPS 对照准备：构建通过，空闲卸载成功；串口失响应，尚未点屏

`post_on_pps_test`（bool、0400、默认 false）已在面板驱动实现：完整保留
原厂命令表和 DSC 前缀校验，仅在 on-commands 返回成功后，使用已生成的
128 字节 PPS 发送一次 LP `MIPI_DSI_PICTURE_PARAMETER_SET`。记录原始返回，
短传输/负错误走原电源清理路径。没有改时钟、电压、GPIO、DSC 参数或 MSM。

主机实际 prepare/power ASan/UBSan、原命令发送 ASan/UBSan、真实 DRM DSC
生成/89 字节前缀比较、12 项 Python 命令测试通过；checkpatch 忽略无提交说明/
签名的元数据要求后 0/0。`build/m2181-post-on-pps-build-01/report.json`：构建
退出 0，15.149 秒，Image/config/Module.symvers/MSM 哈希均未改变。新 13 模块
依赖闭包 `build/m2181-post-on-pps-modules-01/` 通过。RAM patch 的面板 ko（去
debug）SHA256 `b279c654dea310be2bc24cceef1b2495a7c314ffee871053a0a552cb6b63be32`，
全局/未定义符号集合与已成功加载的冻结旧面板一致。详见
`notes/DISPLAY-POST-ON-PPS-01.md`。

实机 `build/m2181-post-on-pps-live-01/`：patch 已传入
`/run/client/pps-test-01` 并核验哈希；确认 panel=N、ratelimit、两 CRTC off、
MDSS/DPU auto/suspended 后，正常 `rmmod msm` 及 `rmmod panel_meizu_m2181`
均返回成功，DRM 和 DSI 子设备消失，boot ID 仍为
`75284ca3-63a9-4b01-9c48-55475b6bc9b7`。未强制卸载永久的 DT helper。

随后的加载脚本 `setup.txt.raw` **只有 ANSI 光标位置请求 `ESC[6n`，无 BEGIN
标记**，不能确认脚本是否执行、新面板或 MSM 是否加载。不能盲目重发 insmod。
USB 仍是原 Bus003/Device003，192.168.77.2 ping 正常；原 RAM SSH 服务未运行。
回复终端位置、Ctrl-C、清行及单次纯只读串口恢复均无响应。

**本轮新 PPS KMS 测试尚未执行，不得记作 PPS 成功/失败或黑屏结果。** 未重启、
刷写、切槽或操作手机存储文件系统。当前面板许可无法再次读回，但加载脚本
仅含 allow_power=0、没有放行或 modeset。下一步请用户仅拔插一次 USB 数据线，
恢复串口后先读 boot ID、模块和参数，不重跑未知状态的加载命令。

## 最新新屏对照：用户确认仍全程黑屏，继续独立 PPS 对照

用户反馈“黑屏，继续往后”，新屏在同配置下仍无可见输出。旧屏故障不足以
解释现象，但这不单独证明面板兼容性、连接或所有硬件均正常。后续优先检查
驱动/传输：计划仅增加默认关闭、加载时设置的 post-on 标准 DSC PPS 发送，
保留已有 830 Mb/s 和 1365 亮度，不重复 DCS 读事务，不刷写。代码/主机测试/
构建审查后才进行一次新实机试验；本段记录时尚未实现或部署 PPS 改动。

用户“可以测试”授权后，仅使用上次冻结的 RAM 包
`build/m2181-dsi-stock-link-live-01/bundle.tar`，SHA256
`976223527e299c339c88c5c64045e6ab4014c0c91d916d5b651a994aac788df9`。
运行内核 config 与主机构建 config 的 SHA256 均为
`d8a5dfd19359d37600837a8043d379f5d695eb6f0ef746553fac7a156f2c9ad9`。
本轮无内核/驱动代码修改，没有加入独立 PPS 或 DCS 状态回读。

证据 `build/m2181-new-screen-live-01/`：`preflight-02.txt` 确认 connector 34、
精确 1080×2400@60、空 IRQ、两 CRTC 关闭、MDSS/DPU auto/suspended；仅执行
一次原 `run.sh`，使用 830 Mb/s/lane、初始化亮度 1365/4095、保持 5 秒。
`result.txt` 的 SETCRTC 启停和清理成功，KMS_EXIT/WRAPPER_EXIT 均为 0。
`dmesg.txt` 保存完整 88737 字节日志；本轮三个时钟设置接口各 53 次返回 0，
明确记录 `0x0555` 亮度，试验段未见 timeout/failed/error/panic 关键字。
软件 IRQ 计数为 CTL_0 start=1、PP_0 TX done=1、INTF1 tear read pointer=3。

`post-state.txt` 确认 boot ID 始终
`75284ca3-63a9-4b01-9c48-55475b6bc9b7`，面板门控 N、日志 ratelimit、两 CRTC
关闭、MDSS/DPU auto/suspended。显示模块和工具仍在 RAM，不可再假定模块空。
未重启、刷写、切槽或操作手机存储文件系统。用户随后确认全程黑屏，
不能把软件成功或 PP done 当作可见输出证据，不原样自动重跑。

准备阶段曾有一次手机向主机的文件连接超时，随后改为主机向手机单次 RAM
文件接收并核验归档哈希；首次查询因归档二进制缺少执行位未运行，补 RAM
文件执行权限后探测成功。这两次均未执行 KMS，不计作点屏测试。

## 最新只读重连：用户已换新屏，尚未重新点屏

用户报告今天更换新屏，正在充电，准备稍后重跑上次点屏测试。目前只要求确认
连接并恢复主机串口权限；本轮未点屏、重启、加载模块或刷写。

本机授权窗口完成后，仅为 elder 授予当前 `/dev/ttyACM0` 读写 ACL。USB 网络
`192.168.77.2` 两次 ping 成功。串口实读证据保存在
`build/phone-readonly-check-c7fxqazu/state.txt` 及其 `.raw`：

- `6.18.0-m2181-bringup`、root shell，uptime 935.69 秒；
- boot ID `75284ca3-63a9-4b01-9c48-55475b6bc9b7`，与上一轮显示试验不同；
- `/proc/modules` 为空，DRM 仅 `version`，日志策略为 `ratelimit`；
- `/sys/class/power_supply` 为空，不能读取电量、温度或确认实际充电状态；
- 挂载列表仅 RAM/虚拟文件系统，无手机数据文件系统挂载。

因此不能继承上次 RAM 中的显示模块、工具或实验参数。等用户准备好后再核对、
加载上次保存的 830 Mb/s / 1365 亮度 / 5 秒测试配置；本轮换屏对照先不加入
独立 PPS 改动。新屏是否出图尚无测试结果。

## 2026-11-25 续接线索：面板启用后的独立 DSC 参数包

只读审查已完成。OnePlusOSS SM8350 参考实现的普通启用路径在 `dsi_panel_enable()`
之后调用 `dsi_panel_update_pps()`，另发一个 LP 模式的 128 字节 DSC PPS 长包
（DSI 数据类型 `0x0a`）。本机原厂 DT 命令表含较早的 `0x9e` 厂商命令，当前
主线驱动仅随命令表发送该命令，并用生成的 PPS 校验其 89 字节前缀。
参考实现与魅族实机的实际发包行为仍待验证。下次可沿用已保存的 830 Mb/s
黑屏基线，在最后一条 `0x29` 完成后增加一次默认关闭的独立 PPS 发送作为对照，
记录传输返回值、首帧中断及目视结果。尚未修改驱动或开始下一轮实机测试。
参见 `notes/DISPLAY-BLACK-SCREEN-LINK-01.md`。

## 2026-11-25 续接：原测试命令触发黑屏的阶段复核（只读）

既有 `build/m2181-new-screen-confirm-live-01/` 日志显示 setup/overlay 阶段在
uptime 641.42 秒执行了 MDSS core BCR reset；它早于五秒 KMS SETCRTC 约 91 秒，
执行时面板许可仍为 N。KMS enable 后另有 DSI host/PHY reset、面板 reset pulse、
上电及 35 包初始化；测试五秒后主动 disable CRTC，触发 panel off 命令、reset
assert 和三路供电关闭。故“命令后黑屏”至少对应三个不同时间点；现有证据不能
确认用户当时看到 logo 消失的具体阶段。setup 的 BCR 是最早确认的硬件状态改变，
但不是已证实根因；旧 skip-core-reset 负结果不重跑。详情见
`notes/DISPLAY-BLACK-SCREEN-LINK-01.md`。本次只读审查，未碰手机/未改代码。

## 2026-11-25 最新实机分阶段观察：setup/驱动绑定后 logo 消失

用户授权一次直接 RAM 内核重启以恢复干净基线；没有刷写、切槽或操作数据文件
系统。新启动 ID `92ed3cbf-3ee4-4f5b-9a43-1620eb0727a2`，起始模块为空、
`/dev/dri` 不存在，用户确认开机 MEIZU logo 仍亮。

随后只传输并核验冻结包 `build/m2181-dsi-stock-link-live-01/bundle.tar`
（SHA256 `976223527e299c339c88c5c64045e6ab4014c0c91d916d5b651a994aac788df9`），
单独执行其中的 `setup.sh`。脚本成功到达 `BRIGHTNESS_BIND_SETUP_COMPLETE`；
没有运行 `drm-query-probe`、`run.sh`、KMS 或 SETCRTC。实读 panel
`allow_power=N`、`m2181_skip_core_reset=N`，DRM 已注册且 automatic client setup
仍 gated。日志记录 MDSS core BCR reset（uptime 880.141740–880.163699），随后
DRM registered（880.195591）。用户确认 setup/驱动绑定阶段之后屏幕黑屏。

因此首次黑屏已限定在 setup/驱动绑定阶段，发生在显式 connector probe、panel
prepare/初始化及用户态 modeset 之前；但不能单独归因 BCR，因为 setup 同时激活
供应者/overlay、DISPCC、DSI PHY 和 MDSS/DPU probe。当前启动周期已经经过该阶段，
不继续执行 probe/KMS 来判断首次熄屏点。证据及阶段清单见
`build/display-phase-diagnostic-01/`，细节见 `notes/DISPLAY-BLACK-SCREEN-LINK-01.md`。

## 2026-11-25 最新：830 Mb/s 彩条试验全程黑屏

`build/m2181-dsi-stock-link-live-01/` 已核验并加载到新启动的 RAM Linux，
boot ID `d5adfd26-0583-44b3-9b22-287a4620ad88`。`preflight.txt` 确认
`m2181_dsi_stock_link_test=Y`、面板门控 N、1080×2400@60 精确模式及空 IRQ 计数。
用户报告测试前黑屏，USB 复查确认面板供电门控 N、两 CRTC 关闭。随后运行一次
5 秒提交。PHY 请求每 lane 830 Mb/s，时钟接口均返回 0，PP_0 TX done 增加 1。
结束时 boot ID 相同，面板门控 N、日志策略 ratelimit、两 CRTC 关闭，MDSS/DPU
auto/suspended。用户确认 5 秒窗口内全程黑屏。保留这组对照，转查原厂与主线的
面板命令传输和压缩首帧路径。

## 2026-11-25 最新：实机确认主线 DSI 请求为 439.2 Mb/s/lane

`build/m2181-dsi-clock-live-01/` 已完成 RAM 包测试。当前 boot ID 为
`19e2acc2-e698-4908-af49-7833470c2b43`。5 秒提交正常清理，控制器有 PP TX done，
面板供电门控 N，日志策略 ratelimit，两 CRTC 关闭，MDSS/DPU auto/suspended。
时钟日志确认主线活动请求与原厂参考字段 830 Mb/s/lane 存在差异。下一步审查
像素和字节时钟的父链路、分频器及 OPP 后决定链路速率测试方案。见
`notes/DISPLAY-BLACK-SCREEN-LINK-01.md`。

## 2026-11-24 最新：不回读对照有首帧完成中断

`build/m2181-frame-irq-live-01/`：新 boot ID `b84b30d5-eda8-49e9-9906-5de5031019fd`，
RAM 加载仅含 1365 亮度诊断的已审核包。5 秒 SETCRTC 成功，无超时；已有
`debug/core_irq` 从空增至 CTL_0 start=1、PP_0 TX done=1、INTF1 tear read pointer=3。
控制器完成不等于面板已出图，本轮无目视结果。手机保持 Linux，panel=N、ratelimit、
两 CRTC off、MDSS/DPU auto/suspended，无刷写或数据文件系统操作。不要重复
DCS GET_POWER_MODE 超时测试。初步静态对照已记录在
`notes/DISPLAY-BLACK-SCREEN-LINK-01.md`：片宽、每包片数和拓扑相符；原厂 60 Hz
模式的链路速率字段为 830 Mb/s/lane（厂商参考代码语义），主线公式预期 439.2。
下一步只记录现有链路时钟计算和设置结果，不新增 MMIO 或直接改 PLL。

## 2026-11-24 最新：面板 DCS 状态回读在命令 DMA 阶段超时

`build/m2181-dcs-live-01/`：保留 1365 亮度、OPP 恢复和相同模式；仅在 35 个
初始化包之后加一次 `GET_POWER_MODE`，无返回字节。命令 `0x0a` 的 DMA 完成等待
约 200 ms 后 `-ETIMEDOUT`，随后亮度回调及首帧完成也超时，但 SETCRTC 用户态
返回成功。由于这次新增的是读事务，不能把它之后的超时追溯为先前黑屏的根因。
仍在 boot ID `72b8c80e-fa2f-4587-864c-e2c560a04216`，panel=N、日志=ratelimit、
两 CRTC off、MDSS/DPU `auto/suspended`。只加载了 RAM 包，未刷写。下一轮关闭
回读，优先只记录现有 CTL-start 和 ping-pong TX-done 回调，不增加寄存器访问。

## 2026-11-24 最新：1365/4095 初始化仍目视黑屏

`build/m2181-brightness-live-01/`：新启动周期、仅 RAM 加载亮度测试模块。
日志确认第 33 包选用 `51 05 55`，DSI 主机传输返回 8，随后初始化和 5 秒
SETCRTC 启停完成，无复位；用户报告直接黑屏，未见彩条。主机返回不证明面板
接受或显示。单纯提高初始化亮度不足以解决，勿继续加亮度或原样重跑。
已确认 panel=N、ratelimit、两 CRTC off、MDSS/DPU auto/suspended。
没有刷写或操作数据文件系统；亮度测试模块仍在 RAM。

## 2026-11-24：约 1/3 亮度的 RAM 测试包已就绪，尚未上机

`build/m2181-brightness-ram-01/`：显式加载 `init_brightness_test=1` 时，只将
初始化亮度命令 `51 00 00` 替换为 `51 05 55`（1365/4095），并将亮度回调使用的
初始值设为相同数值。参数默认关闭、仅加载时设置；保留原始命令表和 `allow_power=0`。
主机传输／电源 ASan/UBSan 及 11 项命令测试通过，Image 哈希未变，13 模块中仅
面板模块哈希有变化；RAM 包内哈希已核验。本轮没有重启、加载新模块、点屏或刷写。

## 2026-11-24 最新：独立启动周期首帧提交通过，未见彩条

`build/m2181-visual-live-3gIWmk/`：本次彩条前用户看到 Meizu logo，测试报告黑屏；
用户亦报告 fastboot 偶尔黑屏。独立 boot ID 下 OPP、CTL write after、prepare、
SETCRTC 与清理均成功，panel=N、ratelimit、两 CRTC off；不代表可见输出，勿判定
面板故障。排查初始化亮度为 0 后是否实际发送非零亮度；不原样重跑。

## 2026-11-24 最新：按用户请求重启，已回到惰性 Linux

`build/m2181-user-reboot-4bedgY/`：用户报告测试前屏幕黑，要求重启。重启前仅
RAM/虚拟文件系统、面板许可 N。设备先进入 fastboot；原 A 槽 retry=0、
unbootable=yes，按已验证流程 `set_active a` 恢复同槽启动元数据再 reboot。
未刷写、不切 B 槽。USB ACM 已确认回到 `6.18.0-m2181-bringup`，新 boot ID
`89d39235-cf04-43e7-97f1-fe10bbb02e79`，模块列表空、无 DRM card；旧 RAM
模块和工具已清除。未重新加载显示驱动、未跑彩条；独立启动周期的 KMS 验证待做。

## 2026-11-24 最新：第三次同一开机周期启停，vblank 序列 5→8

`build/m2181-opp-sequence-live-01/`：仅加可选 GET_SEQUENCE 首尾采样，未改驱动配置。
5 秒内软件计数 5→8，两次 CRTC 89 均 enabled；这不是 60 Hz 测量或目视证据。
SETCRTC 启停和清理成功，boot ID 与前两次一致，面板=N、日志=ratelimit、两 CRTC
off、MDSS/DPU `auto/suspended`。无刷写/切槽/手机数据文件系统操作。
主机 Mobian 小型隔离层 `build/mobian-isolated-policy-01/` 已核验、未注入 ext4。

## 2026-11-24 最新复测：同一开机周期第二次 SETCRTC 成功

`build/m2181-opp-repeat-live-01/`：相同 OPP 诊断模块、同一 KMS 二进制，
5 秒启停成功；boot ID 不变。保持期两次读取 CRTC 89 active、FB 91、
DPU/MMCX 票 128，区间内 DPU/DSI IRQ 总数未增长，不作为实际扫描输出的证明。
结束后恢复 panel=N、ratelimit、两 CRTC off、MDSS/DPU auto/suspended。
没有刷写、切槽或操作数据文件系统；还需要独立启动周期和可见图案验证。

## 2026-11-24 最新：OPP 恢复后首次实机 SETCRTC 成功

`build/m2181-resume-opp-kms-live-01/`：在已加载的 OPP 诊断模块上只加入 RAM
KMS 工具，不重载驱动。维持 skip_gpu=Y、fbdev=N、PHY 阶段 2、auto_client=N，
high regbus / skip reset / skip UBWC 均 N，PM 为 `auto`。`printk_devkmsg=on` 后
单次提交 connector 34 / CRTC 89 的 1080×2400@60，保持 5 秒后关闭。
日志确认 460 MHz OPP 恢复先于 `CTL_PREPARE`，首次获得 `write after`；面板
prepare 与 on-commands 成功，SETCRTC 成功，程序退出 0。未独立目视确认彩条，
不能据此宣布可见扫描输出或生产修复。没有重启、刷写、切槽或操作数据文件系统。
已读回 panel=N、printk_devkmsg=ratelimit、两 CRTC off、MDSS/DPU auto/suspended、
DPU/MMCX 投票为 0。OPP 诊断模块和 KMS 工具仍在 RAM。下一步是有明确观察手段的
扫描输出验证。若要解释 OPP 的作用，先在不提交 KMS 的条件下对照 DPU resume 前后
的 CCF rate 与 genpd 投票；不为拆分变量而强行以低票运行高频，或直接改电压。

触屏下一步的主机线索：公开 M2181 日志在 I²C `980000.i2c`（400 kHz）初始化
Goodix，分配 TLMM GPIO31 中断，随后读到 `rom_pid:BERLIN`、`pid:9897`。
本机 stock FDT 也选 `goodix,brl-generic`（I²C `0x5d`），GPIO30 reset、GPIO31 IRQ、
GPIO4/5 为总线引脚，AVDD/I/O 分别引用 PM8350C L11/L2。Linux 6.18 binding 虽列
`goodix,gt9897`，但本地源码只在 Berlin **SPI** 前端匹配该型号，I²C 前端不可直接
套用。先审查 GT9897 的 I²C 支持与供电映射，不用 GT9916 compatible 假冒，不做
盲扫。本轮没有启用触屏或扩大 TLMM 范围。

主机审核补充：公开 Goodix Berlin-A I²C 实现使用 32 位大端寄存器地址、
repeated-start 读取及最多 256 字节的传输块，与主线 I²C 前端一致。GT9897
应选现有 Berlin-A 版本和 IC 信息地址 `0x1000c`、`0x10068`。上游
`4d395cb071a343196ca524d3694790f06978fe91` 只添加了 SPI 匹配，当前诊断内核
也缺少 `CONFIG_TOUCHSCREEN_GOODIX_BERLIN_I2C`。触屏实机试验仍需核对 PM8350C
L11（原厂初始化 3.008 V）和 L2（1.8 V）的父供电，以及 TLMM GPIO4/5/30/31。
当前 USB 用的 `pm8350_l2` 是另一个 PMIC 上的 3.072 V 供电。

## 2026-11-24：仅 PM 的 OPP 对照通过

只在 RAM 加载审核后的模块，仍使用现有诊断 Image。`m2181_resume_init_opp=1`
在 DPU 开时钟前重新请求已有的精确 460 MHz OPP；主机 9 项 ASan/UBSan 测试、
Image/modules 构建及 13 模块依赖检查通过，Image 哈希不变。对照详见
`build/ctl-pm-bind-live-01/` 和 `build/m2181-resume-opp-live-01/`：关闭开关时唤醒
投票仍为 0；打开后 DPU 和 MMCX 聚合投票随挂起→唤醒→再挂起为 0→256 (NOM)→0。
这是软件投票，不是物理电压或显示修复。本轮没有提交 KMS、刷写、切槽或操作数据文件系统。
测试后 MDSS/DPU 均 `auto/suspended`、面板 `N`、两 CRTC off，OPP 新模块仍在 RAM。

## 最新：实机仅绑定/PM观察，MMCX活动但性能投票未恢复

主智能体独立确认 clock provider；原厂 gcc_iface 对应主线 GCC 已开启的 gate，
DISPCC AHB/MDP branch+source 偏移相符。见 `notes/DISPLAY-CTL-PARENT-REVIEW-01.md`。
`build/ctl-pm-bind-live-01/` RAM包校验、全部skip/high=0、panel=N/auto_client=N。
init460MHz ret0；受控 suspend→active 时 MDSS/DPU active、mdss_gdsc on，但
MMCX聚合和DPU设备性能值均0（软件票，不是物理电压）。源码 suspend清OPP、
resume无对应restore，正常atomic_flush投票晚于故障点。不能宣称根因。
两设备已恢复 `auto/suspended`，panel=N、两个CRTC off，RAM显示模块**仍加载**；
没有模式设置、手机数据写入、主动重启或刷写。切换到新包不可假设模块空。
已派 DeepSeek 实现默认关闭的 M2181 OPP 恢复诊断，主智能体审查、构建和实机。
首次仅验证 panel=N、无 KMS 的 active 投票能否变为 NOM(256)、再次挂起能否清零。
不直接改电压、不叠加 skip、不重放 KMS；被动观察结果不是 CTL 根因确认。

## 主智能体独立复核首个 CTL 访问

详见 `notes/DISPLAY-CTL-PARENT-REVIEW-01.md`。最新单路 command-mode 首帧的
mode_set 只绑定资源/IRQ，两个 trace-only read 都明确跳过，PREPARE 是此提交路径
的首个 CTL MMIO；较早版本停在更前面的 CTL_FLUSH 读前，问题不能简化为写 0xd0。
新取 OnePlusOSS 固定提交 CRTC/atomic/phys_cmd/RM 文件到 `build/ctl-parent-review-01/`：
vendor 同样在 atomic_begin 触发，未预建 mixer 路径会先实际写 CTL_LAYER/FETCH；
splash 路径更早读 CTL 并接管现有资源。仅说明首次访问上下文不同，不证明解锁，
不搬未知寄存器读写、不重复点屏。本轮仅主机源码与旧证据审查，无实机操作。

## 最新只读telemetry盘点完成：仅console，无panic dump；运行config一致

证据build/display-reset-inventory-live-01。ACM ACL丢失，GUI askpass临时文件
也消失，已重建askpass并只setfacl当前ACM；未保存凭据。uptime835.39s模块空。
初始pstore未挂载（目录为空不能断言无记录）；mount pstore成功后实际只有
console-ramoops-0，wc39929字节，无dmesg-ramoops。全部记录已保存。
旧capture39941字节含12字节uptime前缀，不是console实际长度，审计已要求
追加纠正；都小于512KiB，未见回卷。末行仍原1136.182844 CTL write-before。

/proc/config.gz回传解压与host build .config逐字节相同，SHA256
d8a5dfd19359d37600837a8043d379f5d695eb6f0ef746553fac7a156f2c9ad9。
确认panic=0、无lockup detectors；chosen仅bootargs/name，无bootreason，
watchdog/nvmem类空，无现有resetreason接口。本轮不点屏/重启/新MMIO。
仍不能区分bus stall与silent firmware reset，无dump不证明无fault。

已派DeepSeek只读首个CTL访问精确路径/SM8350 ops和vendor调用条件审查，
新notes/DISPLAY-FIRST-CTL-ACCESS-AUDIT-01.md；仅existing host evidence/source，
不实现代码/编译/设备/网络。等待通知，不重复modeset或叠加skip。

## 最新完成：UBWC skip单变量仍同CTL边界重启，已恢复Linux

`build/mdss-ubwc-skip-live-01/result.json`已完成：默认core reset前后marker、
UBWC skip marker、default74000ret0均确认；单次KMS后自动重启，uptime43.27，
RAM模块消失。完整console SHA256 b50ccd2a08306b00466fffd2886f31e8b03c4f700b640a10a51b3669b4701c54。
末行1136.182844 CTL_PREPARE write before idx1 caps1 base15000 len1e8 offd0，
无after/panic，不建立panel上电/成功modeset/可见图像。没有新flash/切槽。
单独skip globalUBWC不足以修复，但不能因此排除整个handoff/UBWC问题。
恢复base显示disabled，RAM参数失效，不需要热卸载，勿重复同测试。

暂停添加skip组合，已派DeepSeek同会话只读异常/SError/watchdog/ramoops及
现有config/cmdline审查，新notes/DISPLAY-RESET-TELEMETRY-AUDIT-01.md。
仅分析现有host证据、支持的诊断路径与副作用，不改代码/config、不编译/
设备/网络/MMIO/SCM。等待自动通知，主智能体review下一可观测性方案。

## 最新UBWC单变量已实机启动，测试后USB断开，持久日志待取

UBWC skip diff已review，主智能体独立display_votes及reset actual-C tests
ASan/UBSan通过。build/mdss-ubwc-skip-build-01成功10.880s，Image仍f6615f48...；
13模块闭包mdss-ubwc-skip-modules-01通过。初始手机模块空/DRM仅version。
build/mdss-ubwc-skip-live-01/setup-result.txt确认包SHA20e5823220ed46156717be1d605a652a8a9def77ec35f5b6ecff76b4680dd01a，
严格setup成功，skip_mdss_ubwc=Y/skip_core_reset=N/regbus_high=N。
日志core BCR before/after、74000ret0、EXPERIMENT skip MDSS global UBWC真实存在。
connector34 exact1080x2400@60确认，panel初始N，无deferred。

单次kmsg hold5s启动PID201，随后ACM write返回ENODEV、USB检查无手机。
尚无持久日志，不能认定本轮同一CTL边界或成功/失败；禁止重复test。
待设备恢复后取pstore，若fastboot先只读slot/retry再恢复现有镜像。
未flash/切槽/手机数据文件系统操作，下一恢复干净启动不得继承skip参数。

## Shared-HW方案review完成：仅UBWC实验开关编码中，未部署

DeepSeek报告notes/DISPLAY-SHARED-HW-TAKEOVER-PLAN-01.md返回。
vendor splash skip的reset_ubwc与主线MDSS global UBWC写地址组精确对应
ae00144/150/154；VBIF vendor body本地缺失，不能声称已等效比较，先不动。
主智能体已读当前msm_mdss_enable和dec40代码，批准最小默认关闭参数
m2181_skip_mdss_ubwc(bool0400)，仅M2181在ICC/clock及mdp5/no-data guard后
跳过UBWC switch；不改其他功能/新增MMIO/SCM。

关键局限：core reset仍为默认执行，可能已经清除bootloader UBWC状态，
故不能声称skip保留原厂全状态；每管线UBWC和VBIF仍配置，存在混合状态风险。
基线skip_core_reset=0/regbus_high=0，不能合并多个skip。主机真实enable/
disable tests须扩展后独立review/build才能考虑一次实机。未新部署/点屏。
代理同会话ses_df79f733dffet1yDjUA4mhBrDY运行中，等通知不轮询/重复编辑。

## 最新完成：skip core reset A/B仍重启；下一共享硬件方案只读审查中

`build/mdss-reset-ab-live-01/result.json`已核对：skip reset marker存在、
regbus default74000 ret0，复位后uptime42.22s、RAM模块为空。
末行2489.712139：CTL_PREPARE write before idx1 caps_id1 base15000 len1e8 offd0。
没有write-after/panic/SETCRTC成功证据；不能断定总线挂死或硬件损坏。
这项reset-skip不足以修复，和high regbus负结果分开保留，未新flash/切槽。

用户要求继续。已向DeepSeek会话ses_df79f733dffet1yDjUA4mhBrDY派只读方案任务：
精确对比vendor splash跳过的shared HW初始化和mainline VBIF/UBWC写组，选择
一个独立默认关闭实验评估混合状态风险，不同时跳过两组，不新增MMIO/SCM。
目标新notes/DISPLAY-SHARED-HW-TAKEOVER-PLAN-01.md及对应分析目录。
尚未批准实现/部署此方案；等待自动通知，不重复派任务/轮询。
本轮未执行新点屏，保留已恢复Linux USB，不能假设旧RAM参数仍加载。

## 用户明确同意复位单变量思路，当前干净Linux状态已核对

用户“行 按照你的思路继续把”，继续既有DeepSeek reset A/B实现任务。
本次只读串口确认uptime1952.98s、模块为空、DRM只有version、日志policy
ratelimit，适合从干净RAM载新包，不需rmmod活跃pipeline或刷boot。
计划保存build/mdss-reset-ab-live-01/plan.json，唯一变量m2181_skip_core_reset，
regbus_high=false原74000，不同时skip VBIF/UBWC，不加SCM、不改DT/catalog。
代理代码/hosttests尚待完成通知，主智能体review/build后可按用户授权执行
一次1080x2400@60暗图5s。当前未新点屏/硬件初始化，不能提前记为测试结果。

## GitHub官方/LOS研究已返回，下一单变量复位对照代理实现中

已找到baizhi958216/android_device_meizu_prebuilt_m2181的Flyme9.3 DTB/DTBO，
两个LOS树都强制prebuilt stock5.4内核+DTB，无另一套mainline修复DTB。
研究报告notes/GITHUB-M2181-DTB-LOS-RESEARCH-01.md与63文件研究包已收到，
主智能体sha256sum -c SHA256SUMS全通过。发现analysis/mainline-vs-stock.md
把当前panel误称skeleton/noDSC/noCommands，已要求代理纠正，该描述不是事实；
本地完整panel早已实现/编译/测试。保留原checksum并记录修订hash。

公开stock base v2.1+board1/f overlay显示逐属性与captured stock一致，未发现
可直接套用的LOS显示差异。不要直接刷其DTB/DTBO/5.4kernel。
代理下一任务仅msm_mdss.c加显式m2181_skip_core_reset readonly默认false，
M2181且true时在reset get前skip core BCR reset作A/B；不同时跳过VBIF/UBWC，
不改GDSC/SCM/CTL/OPP。用regbus high=0原档作基线，先host实际reset helper
mock再主智能体review/build/实机。尚未实现/部署/新测试，不宣称根因。
等待DeepSeek会话ses_df79f733dffet1yDjUA4mhBrDY完成通知。

## 用户指定GitHub查找官方/LOS DTB，DeepSeek研究已启动

用户记得GitHub有人提取魅族18官方DTB和LOS DTB，要求DeepSeek查找。
已派workbuddy/deepseek-v4.1-flash新会话ses_df29b0adcffeDNTYSsLXJVO2x7，
公开只读查M2181/Meizu18/SM8350/lahaina设备树/内核/DTB/DTBO，排除18s/Pro
混淆；记录repo/branch/commit/URL/SHA，小量下载不执行代码，限制100MB。
新产物notes/GITHUB-M2181-DTB-LOS-RESEARCH-01.md和build/github-m2181-dtb-
los-research-01，等自动通知不轮询/重复研究。主智能体review后才决定采用，
LOS DTB不能直接替换mainline binding。已有本机stock live DT不丢弃。

前轮HIGH实机已取回完整console：build/regbus-high-clean-live-01/
post-test-ramoops.txt/result.json，high265000 ret0仍末行108.383058 CTL_PREPARE
write before idx1 base15000 len1e8 offd0，自动重启、恢复Linux USB。未循环重试。
因此high vote不足以修复，不能再把bandwidth差异当已证实原因。当前最后实查
重启后模块为空、base显示关闭，boot_a现有诊断版无新flash。

## 最新：干净启动HIGH265000已生效，单次KMS后断联，待取pstore

用户已回fastboot，确认slot a/retry6，仅reboot既有镜像，不set_active/不flash。
GUI askpass恢复ACM权限，uptime53s/模块空。新live目录
build/regbus-high-clean-live-01，bundle ac3b8ad52aef51993683ba76ca21ba5d591c9e3fc678817ae33302e37699a18b
RAM全部hash核对通过，严格setup成功。sysfs m2181_regbus_high=Y，实际日志
mode=high present1 bw265000 ret0；connected1080x2400@60确认，panel初始N。
执行1次--allow-modeset --kmsg hold5s，PID171，随后ACM不存在，尚未读结果。
不能认定HIGH成功/失败或已恢复gate；禁止再次执行同一test。待一次USB检查，
恢复后取console；若fastboot则核对retry再启动当前镜像。未新写其他分区。

## 最新：regbus high已review/build，切换时串口失响应，未执行新点屏

DeepSeek bool m2181_regbus_high默认false只读实验已review，独立host votes测试
display-regbus-high-review-01 ASan/UBSan通过。增量build0/8.724s，Image仍
f6615f48...，新13模块包display-regbus-high-modules-01闭包通过。
当前live目录build/display-regbus-high-live-01。pre-switch实查所有CRTC
enable0/active0、所有fb0、allow_powerN；RAM传入new msm+tools/runtime并sha全OK。
rmmod msm返回0，DRM card消失但USB可用；之后insmod high命令capture只有shell
prompt、无BEGIN marker，无法确认该命令实际执行或high参数生效。后续串口
只读命令/ctrlC/DTR/EOF均无响应，USB仍枚举且ping77.2成功。不能把串口故障
当regbus high硬件失败/成功，不能重复执行insmod或点屏。未新模式设置。
下一步需要恢复shell入口，优先保留RAM现场；若需物理fastboot请用户协助，
不盲写启动分区/数据/发随机网络服务命令。所有raw evidence在live目录。

## 2026-11-24：takeover审查结束，准备有stock依据的单变量regbus对照

DeepSeek只读notes/DISPLAY-TAKEOVER-AUDIT-01.md返回。主智能体核对vendor
sde_kms.c1125-1157：first kickoff明确sde_power_scale_reg_bus HIGH，stock
HIGH=265000；vendor normal路径也无MDSS restore_sec_cfg。不乱调用SCM，
不把缺restore、splash或RSC当已证实CTL锁/根因。当前metadata实机ICC/clock/
OPP460MHz均ret0，当前USB/DRM在位、panelN；未进行新点屏。

已派同DeepSeek会话实现最小实验：msm_mdss.c新增readonly bool
m2181_regbus_high默认false，仅M2181 opt-in将existing regbus peak vote替换
为stock265000，不改core voltage/frequency/CTL逻辑/SCM。High缺path或投票
失败在clock前拒绝并撤销已发mdp最小票；default/nonMeizu行为不变。每次
runtime resume高档并非精确vendor firstkickoff时机，必须记录实验局限。
只改msm_mdss+display_votes hosttests，新display-regbus-high-host-01，等代理
完成后主智能体review/build。未部署此实验，不在已活跃DRM上盲卸载模块。

## 最新实机metadata成功：ICC/clock/460MHz OPP均ret0，未再点屏

DeepSeek投票日志3-file diffreview通过，主智能体独立真实C MDSS enable/disable
ASan/UBSan测试通过display-vote-metadata-review-01。Image+modules构建0/10.203s，
Image仍f6615f48...，包display-vote-metadata-modules-01的13模块闭包已核对。
RAM载入使用分开的dispcc_only+pipeline2顺序，没有旧pipeline包含dispcc重复
启用/preflight EBUSY；setup严格set-e不忽略insmod错误。已成功注册DRM。

build/display-vote-metadata-live-01/setup-result.txt及binding-status.txt：
mdp0/mdp1/reg_bus全present1，400000/74000 ICC投票ret0，时钟enable ret0；
DPU init OPP max_freq460000000 ret0；resource mdpae01000 size8f000；CTL1(enum
CTL_0)base15000 len1e8 rev7.0，全部metadata符合stock对照。日志sm8350_dpu=
1073741823是of_device_is_compatible正匹配分数，不是bool/内存损坏。
当前USB/DRM正常、panel allow_power=N、auto_client仍关闭，未新modeset/
升压/改频率/刷写，当前RAM模块就是metadata版，不是空模块状态。

已派DeepSeek只读固件takeover/SCM restore_sec_cfg/RSC/secure归属分析，新
notes/DISPLAY-TAKEOVER-AUDIT-01.md及stock-takeover-reference-01，允许公开
GitHub read，不准SCM调用/MMIO/设备/sudo。等待自动完成，不重复同一分析。
ICC/OPP ret0不证明全部硬件状态正确，不再泛泛建议给已验证点加同样日志。

## Mobian真实rootfs已完成主机只读验证，显示metadata代理仍在实现

unsparse成功5998936064字节raw ext4、SHA256
5f1911a4d542821d596476f62f5b34d82754aaed293e2305021878fa09b34974。
无headerCRC/CRC chunk，完整性是signed tar SHA+结构验证，不宣称内嵌CRC通过。
debugfs只读确认Debian13arm64/Phosh0.46/Phoc0.46，e2fsck -f -n退出0；
检查记录build/mobian-rootfs-review-01/inspection。未mount/未运行rootfs，
donor fstab含自动growfs、SDM845内核和greetd服务必须改造后才能用，未写手机。
主机可用空间约11GB，避免再复制整rootfs。

DeepSeek同会话仍在做msm_mdss/dpu_kms/dpu_hw_ctl的ICC/OPP返回和resource
metadata日志/hosttests，等待完成通知勿轮询或并行改文件。无新模式设置，
当前手机最后实查恢复Linux USB、RAM模块空。用户已有持续实机授权，未来
新诊断审查/编译完成可按限定范围继续，不要反复要求相同授权。

## 2026-11-24：vendor核实CTL语义，投票metadata任务/真实rootfs展开进行中

DeepSeek已追加mapping audit第11节，stock基址±1000问题关闭，公开OnePlus
vendor CTL_PREPARE/FLUSH/START offsets同构；不是精确Meizu源，不认定根因。
真正待核实差异：mainline init OPP请求返回被忽略、regbus path缺失可保持NULL、
ICC投票返回被忽略；vendor首次kickoff regbus高档/mainline74k固定，未升档实验。
已派同代理仅msm_mdss/dpu_kms/dpu_hw_ctl请求/返回/metadata日志和实际C投票
wrapper host tests，不添加clk_get_rate（其callback也可能访问硬件）、新read
probe/skip功能write/改电源频率。等待自动完成主智能体review。

unsparse工具review、主智能体独立15 synthetic tests通过，真实转换后台
sh_20d46a03a001c7jVUe8vHhCQf9，目标build/mobian-rootfs-review-01/rootfs.raw.img，
仅host regular file，校验CRC/header/chunks并计算输出SHA256，等待通知不轮询。
输出不完成前不挂载/当有效rootfs；不写手机。手机仍当前恢复Linux USB，未新点屏。

## 2026-11-24：手机实际DTB及stock CTL基址对照已核实

重连Linux只读回传/sys/firmware/fdt完整73090字节，SHA75b14350864bc837459ef9d479bd8003bfbfcf43a9b8b790065071049e7ac6f5，
与inert-final字节相同，当前DPU resource mdp=ae01000/8f000已在真机确认。
build/reconnect-20261124-01/live-fdt.dtb和live-fdt-verification.json留证。
captured stock /soc/qcom,mdss_mdp@ae00000：reg mdp_phys=ae00000/84000，
qcom,sde-ctl-off第一个16000。故stock ae00000+16000 = mainline ae01000+15000
=ae16000，CTL_PREPARE地址ae160d0。不再将±1000猜测当未核对项，不改catalog。
只读回传未加载模块/新点屏。

DeepSeek同会话继续只读stock clocks/reg-access/RSC/secure信息，允许下载公开
OnePlus参考4文件至stock-ctl-reference-01，明确非精确Meizu源码；不改kernel。
另独立DeepSeek会话ses_df2c13449ffe9a5Ma6iwC711rF实现host Android sparse转换
工具tools/unsparse_image.py及synthetic tests；不操作真实rootfs、不手机/挂载。
主智能体review后才转换Mobian donor。任务独立，等待自动通知不轮询。

## 最新重连 2026-11-24：恢复Linux USB，未重复点屏

用户“连上了”。只读确认fastboot/current-slot=a、successful=no/retry0。
在已有全程授权内set_active a重置同槽尝试状态，reboot现有boot_a，未刷镜像。
本机临时udev rule/askpass已随主机重启消失；新GUI askpass仅setfacl当前
ttyACM0，用户完成授权。Linux6.18 root、USB ECM77.2恢复、模块为空。
证据build/reconnect-20261124-01/linux-state.txt。完整36543字节上轮pstore
已再次保存previous-console.txt，仍末行105.525798 CTL_PREPARE write before。
这次没有模块加载/点屏/存储挂载。DeepSeek的CTL mapping只读审查还在等待通知。

Mobian rootfs主机抽取完成43.253s、4221440856字节，SHA256
d3065b3765f1a78453d90b791b0da216c560d5b81110f8dd299f9f470183a1bd。
file确认这是Android sparse image，展开后1464584*4096=约6GB，不能当raw ext4
直接mount。尚未unsparse/挂载/安装；其他机型boot未抽取/未刷写。

## 最新续接：用户继续，USB目前未检测到，主机CTL核对和Mobian抽取进行中

用户询问昨晚进展后要求继续。只读lsusb当前没有手机（不再假定Linux USB
在线），未新发reboot/flash/set_active。昨晚额外实验应以实物文件为准：
trace guard后清软件pending成功，末marker推进到CTL_PREPARE write before；
单独提前DISPCC、MDSS绑定并power/control on验证GDSC on后仍同处重启，
build/pstore-gdsc-on-02.txt。旧probe -110不证明最终未绑定，不能再把GDSCoff
当根因。日志不证明write本身必然挂死，也无硬件坏结论。

已派DeepSeek同会话只读notes/DISPLAY-CTL-MAPPING-AUDIT-01.md分析：核对
resource物理起点/长度、catalog相对基址、CTL寄存器版本；不新增MMIO probe，
不随意更换catalog或跳过功能write。等待自动完成，勿重复同一分析。

Mobian官方包校验完成。只读tar库存6成员：5个其他机型boot和1个rootfs，
rootfs成员mobian-sdm845-phosh-20251002.rootfs.img大小4221440856。
主机仅抽取该rootfs到build/mobian-rootfs-review-01/rootfs-donor.img，后台
sh_20d343e7a001IkRJkc5p8H93Gf，等通知不轮询。其他机型boot不抽取/不刷，
不挂载/写手机文件系统。文件还未完成前不当验证rootfs。

## 最新定位：资源已分配，CTL_0的trace-only CTL_FLUSH读附近失响应

set_active a重置用尽的A槽尝试数后，同诊断镜像已成功回Linux，自动串口规则
使ACL可用，无需用户交互。完整38909字节console在build/kms-encoder-pending-
live-01/post-test-ramoops.txt。mode_set资源pp2/ctl1/dsc2，phys=1/ctl=1，
ctl_id=1是枚举CTL_0（不是物理CTL1），排除了本轮日志显示的null资源路径。
末行1373.234086 M2181_CTL clear_pending_flush flush_read before idx1。
没有after/panic，尚未确定访问为何失败（power/security/firmware等不能猜）。

CTL_FLUSH在此仅为trace参数，清软件pending mask不需要读该寄存器。已派
DeepSeek只改dpu_hw_ctl.c四个trace-only读点，用对应trace_enabled() guard：
trace未开启不读，trace开启仍单次读取；功能性PREPARE/START/FLUSH写保留。
这不是logging-only而是减少无用debug MMIO的实际改动，不能声称根因已修。
hostmock需同时覆盖trace enabled/disabled且用inline函数建模参数求值。
新工具仍check_meizu_encoder_pending.py，产物ctl-trace-read-guard-host-01，
等待完成通知，不在同文件并行修改。当前无新点屏，旧成功/失败包全保留。

## 无人值守恢复新发现：A槽启动尝试数用尽，不等于诊断内核新坏了

编码器pending新日志测试后手机处fastboot，一次reboot现有镜像又返回fastboot。
只读查询明确slot-successful:a=no、slot-unbootable:a=yes、retry-count:a=0，
B也successful=no/retry0。证据build/kms-encoder-pending-live-01/
fastboot-recovery-status.json。不能把这次停fastboot归因于Linux镜像被破坏，
RAM-only Linux并未通过Android boot control将slot标为successful，连续诊断
重启会耗尽ABL尝试次数。按用户全程操作授权，仅set_active a重新授权同一
当前槽（OKAY），随后reboot同镜像（OKAY），未刷boot或数据。该操作改变启动
元数据，不能声称完全只读；没有切换到别槽/格式化/手机文件系统写入。
待USB就绪即取本次pstore，后续不要无限reboot丢证据或误判自动回落。

## 2026-11-24 无人值守续接：用户授权持续推进，不回复/不索要交互

用户明确希望睡觉期间主智能体统筹、DeepSeek编码并继续Linux/Mobian；涉及
本机权限已授权，不把凭据写入项目或日志。仅在/run/udev/rules.d增加临时
88-opencode-m2181-serial.rules：精确VID1d6b/PID0104/serial m2181-mainline-debug
的ttyACM设备owner elder/mode0600，已reload/trigger验证。只影响该调试串口，
不配置全USB或全局永久规则。Host临时rule来源/tmp/opencode/m2181-debug-serial.rules。

最新包encoder-pending-diagnostic-modules-01编译成功0/9.417s、Image不变；
主智能体review实际diff及host再跑encoder-pending-diagnostic-review-01通过。
tracepoint在本地是static inline，原trace参数CTL_FLUSH访问即使不记录事件仍
会求值；保留一次读、未增加MMIO。新mode_set/encoder/CTL日志无电源行为改变。

单次新诊断build/kms-encoder-pending-live-01已setup/mode确认/启动hold5s，
bundle hash5b3148d65552e642980e7ad8de3b4fbf15e208807d83e41e7908e64bdd4682b1，
随后ACM消失；没有循环重跑同测试。后一次只读lsusb发现fastboot/current-slot=a，
不能猜用户手动还是固件自动回落。仅fastboot reboot现有镜像，无flash/切槽。
待USB恢复先取最新pstore，禁止下一点屏直到新日志审查。

独立Mobian材料准备已启动：build/mobian-materials-01，官方repo.mobian.org key
验证官方images.mobian.org sdm845 phosh13.0 SHA256签名成功，后台下载
sh_2096069b3001pahLuxZ4M2lqbm（等自动通知勿轮询）。sdm845镜像仅用于抽取
ARM64用户空间，不能刷到M2181或误当设备支持。材料不写手机存储。

## 最新实机 2026-11-24：已缩小到commit_planes，手机自动恢复

用户“试 别怕随便试”授权继续。仅RAM加载display-commit-diagnostic-modules-01
及已验证helper，没有刷写/重启命令/切槽。payload全部hash通过，setup成功，
connector34 connected/1080x2400@60确认，panel gate初始N。设置日志policy on
后执行一次带--kmsg的5s暗色图，launch返回PID187；随后USB007→008，ACL丢失。
恢复ACL后uptime123s、模块为空、/run/client消失，证实重启且自动回Linux。

完整console37580字节保存在build/kms-commit-live-01/post-test-ramoops.txt，
stage-tail.txt和result.json已保存。atomic_check ret0、framebuffer pin ret0、
DPU runtime resume/clock/VBIF/encoder恢复done、PM get ret0、lock/wait_flush/
modeset_disables完成。末行1848.979024 M2181_ATOMIC commit_planes before。
没有after、DSI_BRIDGE/Panel prepare、enable-success或panic。只确认这些
阶段已返回，不代表实际scanout DMA或全部IOMMU行为验证；不能确诊硬件根因。
本轮不原样重复点屏，当前base显示禁用、RAM模块清空，USB root恢复。

下一任务已派DeepSeek同会话：仅dpu_crtc.c/dpu_plane.c/dpu_core_perf.c的
begin/flush/SSPP/perf分段日志及实际wrapper hostmock，禁止改电源/控制流/
generic DRM/访问设备。tools/check_meizu_plane_diagnostics.py计划新增，
新产物dpu-plane-diagnostic-host-01（失败新编号），等自动完成勿轮询或重复改。

## 2026-11-24：提交路径诊断包完成，等待新一次实机授权

构建sh_20930722d0016epjSaTCK2M9jG成功0/8.298s，Image仍f6615f48...，
与已启动诊断内核字节相同。最新包build/display-commit-diagnostic-modules-01，
13模块/1302导出引用/14归档项hash通过，archive SHA256
820ab0c0527c0e2bd5b6b12742ee3e8c3ee1b226eca305a1db4c6a21481d3ac7。
MSM ko SHA2568fb2d1cbb6edb47b145df126781f86a2fc2efc38452fc2f318bc2009901421e3。
source review和独立实际C helper回归通过，commit_tail/bridge未host mock。
所有构建/代理任务已完成，无后台任务。未加载此包/未进行第三次点屏。
上次仅捕获用户SETCRTC前marker，本包会记录atomic check、FB pin、DPU PM/
clock/VBIF/encoder resume、commit_tail各阶段和DSI bridge；仍未记录generic
DRM ioctl入口/锁。日志有时序影响，不是已证明的修复。
下一次需用户确认后RAM换模块/恢复已验证供应链，使用严格--kmsg policy=on
和单次KMS5s；没有必要刷启动分区，不自动重复失败测试。

## 2026-11-24：提交路径日志review通过，编译中，无第三次点屏

DeepSeek完成4个MSM文件的M2181限定日志（msm_atomic/msm_fb/dpu_kms/dsi_manager），
实际diff在build/display-commit-diagnostic-host-03/kernel-diff.txt。主智能体
review确认无generic DRM或callback替换、硬件调用序和错误返回未改；新增
日志会影响时序，不能声称完全无硬件影响。完整commit_tail未host mock，
不宣称全部路径被测试。独立真实C framebuffer/enable_commit/runtime_resume
回归通过build/display-commit-diagnostic-review-01/report.json，ASan/UBSan。

在已有build/kernel-display-light-diagnostic-01缓存增量Image+modules构建，
输出build/display-commit-diagnostic-build-01，shell
sh_20930722d0016epjSaTCK2M9jG，等待自动完成不轮询/不重复启动。旧modules-02
归档SHA001dcf...已先核对并保留。完成后比较Image、生成新13模块评审包；
如果Image不同则不能仅以vermagic认为匹配。当前未部署新模块、未新模式设置。

## 2026-11-24：SETCRTC调用链已审查，模块内提交诊断由DeepSeek实现中

DeepSeek只读报告notes/DISPLAY-SETCRTC-PATH-01.md已返回，主智能体核对
msm_atomic.c/msm_fb.c/msm_kms.c/dpu_kms.c。最后用户日志是在调用ioctl前写的，
不能证明drm_mode_setcrtc已进入或取锁。prepare_planes会先pin/map IOVA；
commit_tail先DPU runtime resume、planes/MMIO/性能投票，才到DSI pre_enable。
故缺少DSI marker不等于面板坏或DSI代码一定未执行。

下一任务已派同DeepSeek会话ses_df79f733dffet1yDjUA4mhBrDY：仅msm_atomic.c/
msm_fb.c/dpu_kms.c/dsi_manager.c内M2181限定阶段日志及实际C helper mock；
不动generic DRM/配置回调/电源参数、不编译整核、不碰设备。模块only方案保留
generic SETCRTC入口/锁盲区，不能声称覆盖原报告全部14点。等待自动完成通知，
不轮询/重复写这些文件。新工具计划tools/check_meizu_commit_diagnostics.py。
当前无构建任务、未新modeset，手机最后确认自动恢复Linux USB、base显示关闭。

## 最新实机：用户授权第二次带日志点屏，SETCRTC阶段重启，USB已自动恢复

用户“在来”授权一次新日志版点屏。没有flash/reboot命令、没有切槽，仅RAM
加载display-light-diagnostic-modules-02 + 原已验证overlay/helper，payload全部
hash核对。build/kms-light-live-02/：setup成功、connected1080x2400@60确认，
写printk_devkmsg=on并显式allow_power=1，kms-test-kmsg一次hold5s测试。
launch响应未完整返回；USB从Device006重新枚举007、ACL丢失。恢复ACL后实查
uptime113s、模块列表空、/run/client消失，证实这一轮重启且自动回Linux。

完整pstore console30496字节在post-test-ramoops.txt，带正常M2181_KMS marker。
缓冲创建handle1/pitch4352/size10444800、MAP_DUMB offset4294971392、mmap、
暗色填充、ADDFB2 fb91都完成。末行3670.254374 SETCRTC enable crtc89
connector34 fb91 mode1080x2400@60；没有enable-success/hold/disable marker，
没有新的DSI_HOST/PHY enable或PANEL prepare标记，无panic。不能把缺少marker
当作函数一定未调用，也不能据此确定DPU硬件坏；目前定位到模式设置路径。
result.json及kms-stage-tail.txt保存结果。没有循环重试，第二次5秒关闭未证实。
重启后RAM参数/模块清空，显示base默认禁用，当前USB root恢复，用户不需按键。

已派DeepSeek同会话只读追踪SETCRTC→atomic check/commit→MSM/DPU→bridge的
调用顺序和建议日志点，仅生成新notes/DISPLAY-SETCRTC-PATH-01.md；代理不能
改源码/编译/碰手机，等待自动完成，主智能体review后另行派实现任务。

## 点屏持久诊断版已完成review/构建，未执行第二次点屏

最新有效包build/display-light-diagnostic-modules-02：13模块/1302导出引用，
archive SHA256001dcf4d6de78104b995d6ab4144e602bbecd0424f7a61a3411a5eaad1c108d0。
panel ko SHA256043dbf131388bc99f9e74fddbb87c39098f09cc8102f2043caf83a16f1f4d2bc。
运行Image配套仍f6615f48...，无需新boot打包/刷写。最终构建使用已有
build/kernel-display-light-diagnostic-01缓存，增量0/10.035s；完整复制新缓存
kernel-display-light-diagnostic-02曾在make前超时，部分复制保留但不是有效构建，
不要误用。旧modules-01归档原样保留。

KMS工具已加显式--kmsg，必须只读确认printk_devkmsg严格on，否则在DRM open前
拒绝；程序不改sysctl，不将stdout当持久日志替代。kmsg写失败/短写/3次EINTR
均拒绝后续测试动作；已有自己CRTC清理仍可能改变硬件。close自身FB teardown
语义已纠正，不声称跳过RMFB就能保留FB。主智能体独立32场景ASan/UBSan回归
通过build/kms-test-kmsg-policy-review-01。ARM64动态musl二进制在
build/kms-test-kmsg-cross-01/kms-test-kmsg，hash
e0daa423fb01f41ffbe686381d21e88f7fe887326ddc26b8ad584f9117405cbb，
需/run/client/libc.musl-aarch64.so.1运行时，非静态。

host/PHY/panel仅增加before/after日志，active-low reset已改为明确logical/
physical assert/deassert措辞。真实panel power/transport/PHY回归通过，panel
checkpatch0/0。局限：日志写成功/policy启动快照不保证最终ramoops物理留存，
并未修复或确定首次点屏重启根因。

本轮review/构建后没有新手机操作，未执行第二次modeset；最后已恢复到Linux
USB，RAM模块为空、base显示关闭。若用户授权下一次，先确认状态并在RAM换入
新模块/工具，按受控计划设置和恢复log policy；不重复旧的无阶段日志测试。

## 分段日志版构建完成，待日志policy补丁review（无新实机测试）

sh_208fccfeb001r9oHW6J7zZTdUg成功0/15.344s，Image仍f6615f48...与诊断
运行版字节相同。主机包build/display-light-diagnostic-modules-01，13模块/
1302导出引用闭包/14归档项hash通过，archive SHA256
bebf7183c4fe09a1c7bbc60f6d583869f2738484d3382ba99c145257fd9ea31c。
尚未部署，日志policy改动和active-low reset日志措辞仍待review；旧包装保留。
当前DeepSeek仅改KMS工具/mock，要求只读确认printk_devkmsg=on，否则拒绝；
等待自动通知，无新构建/硬件命令。用户第一次点屏已经失败，不重复同路径。

## 点屏诊断review进行中：没有新的实机点屏/刷写

DeepSeek完成显式--kmsg阶段日志、close语义修正、M2181限定host/PHY/panel
日志。主智能体检查kernel-log-only.diff确认仅日志/参数别名，独立真实C
panel power、transport、PHY guard回归ASan/UBSan通过（build/display-light-
panel-power-review-01、panel-transport-review-01、phy-guard-review-01）。
独立build/kernel-display-light-diagnostic-01 Image+modules后台
sh_208fccfeb001r9oHW6J7zZTdUg，输出build/display-light-diagnostic-build-01。
等自动完成，不轮询、不重启构建。编译输入source hash已留档。

review发现/dev/kmsg在off/ratelimit丢弃消息也返回len；当前实查
/proc/sys/kernel/printk_devkmsg=ratelimit。已派同DeepSeek会话只改KMS工具和
mock，要求--kmsg先只读确认policy=on，否则在打开DRM前拒绝；程序不改sysctl。
等待代理完成通知后独立review/回归。当前没有写日志策略，未执行新modeset。
补充待审：panel日志里的reset pulse high/low是逻辑GPIO值，active-low下
物理电平相反，需要改成assert/deassert或明确logical/physical以免误解。
这一轮只补取证，不自动重试失败点屏。当前手机已恢复Linux，模块为空。

## 点屏失败后已恢复：完整ramoops取回，无新点屏重试

用户反馈“闪了一下，估计重启了”，随后明确手动回fastboot。实查serial
181QGFYJ226PW、slot a；只fastboot reboot现有诊断镜像，未刷/未切槽。
Linux USB恢复，GUI sudo仅补当前串口ACL。完整持久console29349字节在
build/kms-test-cross-01/post-test-ramoops.txt，最后为8846s的USB wakeup日志，
无panic、无KMS阶段marker，无法知道第一次SETCRTC跑到哪一步。用户空间
/run/client/kms-test-run.log已随重启消失；不能据屏幕闪一下宣称色条曾显示。
recovered-state.txt确认当前无RAM模块、只有DRM version属性、uptime376s，
显示base默认禁用。原来的allow_power=1不再存续（panel模块未载入）。

未执行新的点屏/模块激活，禁止相同路径盲重试。已派DeepSeek会话
ses_df79f733dffet1yDjUA4mhBrDY（workbuddy/deepseek-v4.1-flash）补显式--kmsg
用户态stage持久诊断和M2181限定DSI host/PHY/panel上电阶段日志，主智能体
review后构建。代理不能碰手机/网络/sudo；当前等待自动完成通知，不轮询
或并行改同文件。任务也纠正旧uncertain cleanup描述：跳过显式RMFB并不
意味着close后FB一定保留，内核close自身会清理file拥有的FB。

## 最新：首次授权KMS测试启动后USB消失，停止重试，待用户观察

用户授权继续一次点屏。DeepSeek新增tools/m2181_kms_test.c及实际C mock，
主智能体review/独立15场景ASan/UBSan通过build/kms-test-review-01。
ARM64动态musl二进制build/kms-test-cross-01/kms-test，hash
928fa74593c150c8fd7d43a77684830d01c43a849d04017d36ad21712dab7185。
串口确认uptime8825s、DRM/模块仍在、allow_power=N。网络暂不通（host/phone
地址仍77.1/77.2），改串口384byte块传输并hash一致。
第一次exec Text file busy：残留nc PID277持有文件，无KMS执行；allow_power
已立即改回0。随后kill277并复制到新kms-test-run，hash一致。显式allow_power=1，
执行--allow-modeset --hold-seconds5后台PID702。launch02.txt保存启动返回。
下一读取/dev/ttyACM0消失，lsusb没有手机。尚未获得程序阶段日志/没有确认
画面/重启原因。禁止重试或假定5秒关闭成功，不能声称allow_power已恢复0。
如果确实重启则RAM/许可会清除；未验证。等待用户观察/恢复后先提取pstore。
持久boot_a仍诊断fc594...，当前槽a。不新增刷写，不把屏幕闪屏当新故障。

## 用户重新授权一次点屏，KMS工具由DeepSeek实现中

用户在模式探测暂停后问能否上电并明确“你继续”，授权一次受控点屏。
已派workbuddy/deepseek-v4.1-flash会话ses_df79f733dffet1yDjUA4mhBrDY实现
tools/m2181_kms_test.c及host mock测试，默认拒绝，需要--allow-modeset，
精确connector34/1080x2400@60，暗色图，默认5s后关闭，禁止代理碰设备。
等待完成通知，不重复写同文件/不轮询。主智能体负责review/编译/实机。

USB ACL和/tmp askpass被清理已重建、GUI授权成功；实查uptime2017s、RAM
模块/overlay仍在，非重启。pre-light-drm-state.txt确认两个CRTC均enable0/
active0/无FB，背光128/4095，panel allow_power=N。尚未放行/未执行modeset。
证据build/drm-query-probe-cross-01/pre-light-check02.txt及pre-light-drm-state.txt。

## 用户要求本轮结束暂停：模式探测成功，勿继续点屏（2026-11-23）

本轮已结束。DeepSeek --probe代码review、独立21场景ASan/UBSan测试通过，
ARM64动态musl工具编译/传RAM/hash核对成功，实际仅执行一次--probe。
build/drm-query-probe-cross-01/phone-probe.txt：connector34 DSI connected，
1080x2400@60，pixelclock181200kHz，htotal1208/vtotal2500，65x144mm。
PROBE_RC0，allow_power仍N，无modeset/无framebuffer，GPU仍禁用。
after-probe.txt确认sysfs connected/1080x2400、deferred空、USB正常，无新panic。
DRM注册525s，探测时uptime1554s，已存在约17分钟（不是先前误说500s均为
注册后时长）。no GPU device found来自open callback，不表示GPU硬件启动。

现在暂停：不派新任务、不启动构建、不继续开屏/模式设置/刷写/重启。
手机保持当前Linux RAM环境运行，未关机；重启会丢失模块/overlay/工具。
持久boot_a为fc594a...诊断版，slot a。下次从手动KMS测试图设计续接。

## 最新查询成功：Mobian目标继续，DRM已持续约11分钟，待显式probe模式

用户澄清屏幕可显示只是闪屏，不再将疑似坏屏当阻碍，仍不混淆既有闪屏。
DeepSeek新增query工具及11场景mock测试，我review并独立重跑
build/drm-query-host-review-01全部通过。query ARM64编译环境在
build/drm-query-cross-01，Alpine3.23 musl1.2.5-r24 headers/libs已下载；静态
链接缺compiler builtins，改为动态musl（非静态！）使用/run/client/libc.musl-aarch64.so.1。
compile05成功，phone-query.txt记录实机：connector34 DSI unknown modes0，
crtc89/90，encoder33/35，QUERY_RC0，uptime1216s/DRM注册525s，USB正常。
没有force probe/modeset/panel gate；此工具count_modes始终非0仅查缓存。

已派DeepSeek会话ses_df79f733dffet1yDjUA4mhBrDY新增显式--probe选项及mock测试，
只有指定时每connector一次count_modes0触发fill_modes，不允许SETMASTER/
modeset/开panel gate。等待完成通知review，勿重复写同文件。手机仍在线，
当前boot_a诊断版+clientgate模块和overlay运行中；无需重刷/重启。

## 最新成功：client gate版实机DRM持续存在，DeepSeek写代码/主智能体审查

用户要求WorkBuddy DeepSeek-V4.1-Flash写代码，我统筹/review/实机。已创建
general子会话ses_df79f733dffet1yDjUA4mhBrDY，模型workbuddy/deepseek-v4.1-flash。
第一项真实C client gate测试完成，我独立审查重跑host-review-01通过4场景。
后续已派只读DRM查询工具tools/m2181_drm_query.c（不含modeset），等待自动通知，
不要重复实现/轮询该任务。代理不允许访问手机/sudo/刷写。

client gate13模块实机脚本成功，build/display-client-gate-live-01/setup-result.txt。
DRM注册后15s和45s以上两次串口仍正常，/dev/dri/card0、renderD128、DSI-1、
Writeback-1均存在，deferred列表空；日志M2181_DRM自动client gated。sysfs
DSI status unknown、modes为空，不能仅凭这点判断面板硬件好坏或宣称查询无副作用。
allow_power=N、m2181_auto_client=N。未手动开屏/modeset。
当前运行boot_a诊断fc594...，RAM载入client gate版modules及3overlay/populate，
不是官方Android。运行Image仍f6615f48...。下一步review只读KMS工具查询mode。

## 最新实机 2026-11-23：目标Mobian，A槽Linux，DRM已注册但随后重启

用户明确授权实机，不再只主机等待。确认fastboot当前a，已仅刷boot_a为诊断
fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac，重启
USB root正常。不能再说保留官方boot_a不动。用户已选Mobian为最终方向。

新PHY guard实机：stage0子设备创建成功，stage1供电获取/清理成功；stage2
checked iface发现DISPCC未就绪而defer，不再盲进PLL。显式drivers_probe
af00000.clock-controller后DISPCC绑定，PHY PLL init/publish/PM释放均成功，
MDSS/DPU绑定成功。DSI随后缺REFGEN，加载matching qcom-refgen-regulator.ko
后DSI绑定，DPU hw revision0x70000000，MSM DRM minor0已注册；紧随其后
异步路径重启，无panic。新pstore完整保存在
build/display-phy-guard-live-01/after-refgen-ramoops.txt。当前自动恢复Linux，
USB权限已恢复，无RAM模块/base显示禁用。未手动开panel gate/未手动modeset。

发现fbdev=0仅残留参数、未拦msm_kms.c里的drm_client_setup；新增Meizu专用
m2181_auto_client默认false控制自动client，非Meizu保持原行为。尚不能判定
这就是重启根因。prepare_display_module_review新增REFGEN DT供应者root。
独立Image+modules build/kernel-display-client-gate-01后台
sh_2085d4c5a0018bzZRsx7MKaIlT，等通知不轮询。成功后核对Image与运行版一致，
生成新13模块包再继续RAM加载实机，不需重复刷已相同的内核。

## 2026-11-23 最新：用户已刷回官方系统，继续 Linux 主机工作

用户明确报告已刷回官方系统，并怀疑屏幕硬件故障；未提供官方系统成功启动
证据或所刷分区清单，不能将怀疑当确诊，也不能继续假定boot_b仍为诊断镜像。
本次只读lsusb识别18d1:d00d fastboot，显式serial181QGFYJ226PW查询current-slot=a。
不切槽、不刷写、不重启，不覆盖用户刚恢复的固件。旧RAM Linux实例和模块均
不能假定存在。9008临时HTTP服务此前已由harness取消，不再运行。

继续修复DSI PHY probe/PLL初始化的Linux问题：旧实机日志停在mapped,
acquiring supplies，而后续PLL注册、save-state、recalc会读写MMIO，尚未确定
故障具体发生在供电API还是这些后续步骤。先在主机实现受控分段和验证。
屏幕观察不是判断Linux USB/内核是否启动成功的依据。

本轮主机编译已通过：kernel-display-phy-guard-01 Image+modules，Image仍为
f6615f48...（与旧诊断内核字节相同），新12模块包display-phy-guard-modules-01。
PHY新增m2181_phy_probe_stage默认0拒绝、1仅获取供应后defer、2完整初始化。
PLL注册/save/recalc范围内新增PM+显式checked iface enable引用，实际C15场景
ASan/UBSan引用平衡通过，22Python针对性测试通过。非Meizu路径保持原行为。
尚未实机验证，不能将此定为重启根因修复。电源domain先于probe的副作用仍存在。
未发任何新刷写/重启/激活，保留用户官方固件；详见DISPLAY-HARDWARE-01.md。

## 用户暂停：明天继续（2026-11-22）

用户明确要求暂停；不再激活/刷写/重启，不启动新构建。当前手机自动恢复后的
Linux诊断版USB可用，启动仍禁用显示，RAM中上轮模块已随重启消失。
最后本机askpass授权成功，新pstore完整取回
build/display-probe-modules-01/failure-ramoops.txt（带当前uptime和旧console）。
最后定位日志：383.662822 DSI PHY probe entered；383.662884 mapped,
acquiring supplies。尚无DISPCC probe日志，不能断定卡在regulator API本身，
因为后续路径还没足够日志。已在dsi_phy.c补supplies acquired/runtime setup、
iface acquired/before PLL init、PLL initialized/publishing clocks日志，但
这些最新修改尚未编译/部署。7nm PLL init会注册clock、save_state/recalc读
寄存器，是后续需细化点，尚未修改其行为。不重复盲试。
当前安装boot_b仍诊断fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac。
未点屏/未开启panel gate/未modeset。手机未由助手关机，不能声称已经关机。

## 最新实机：GPIO范围限制使TLMM通过；MDSS子设备创建再重启，USB已恢复

当前boot_b为诊断版fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac。
GPIO逐读日志停gpio8；用标准gpio-reserved-ranges仅允许24-27/82后TLMM成功，
build/tlmm-display-only-01/activation.txt。mmss_noc/L5/L6/3GPIO regulator
供应者随后成功probe。完整显示overlay启用后MDSS -110，DISPCC等PHY0，
PHY0又是未绑定MDSS的子设备。显式of_platform_populate尝试后重启，自动回
Linux USB已恢复，当前base显示又禁用/无RAM模块。没有开panel gate/没有modeset。
完整现场build/display-populate-01/full-failure-ramoops.txt，末行是DISPCC/PHY
dependency cycle，未定位具体寄存器。继续细化probe日志，不重复整链盲试。
详情notes/DISPLAY-HARDWARE-01.md最新追加。

## 最新：TLMM单节点激活触发重启，USB已自动恢复；诊断内核构建中

用户回fastboot后重启同一inert镜像，保存整链失败pstore。随后只启用TLMM，
没有加载MSM/panel等模块，也没有启用其他显示节点；再次丢响应后USB重新枚举，
uptime重置、模块为空，证实本轮发生重启并自动回Linux。当前USB root可用。
完整失败ramoops在build/display-debug-boot-02/tlmm-full-ramoops.txt，末行
OF notify action5 /soc@0/pinctrl@f100000，无panic。不能直接判定具体GPIO原因。
已加M2181限定TLMM probe/方向寄存器读取前日志，独立诊断内核
build/kernel-tlmm-diagnostic-01构建后台sh_20303f895001DOMReZ2vc8EV02，
输出build/tlmm-diagnostic-01，等通知不轮询。尚未刷诊断版。

## 实机最新 2026-11-22：显示供应链激活后无响应，需要观察/恢复

用户已回来并授权。仅刷boot_b为display-debug-boot-02/boot_b-display-debug-01.img，
SHA25694f2bd5936de972ed00426fd758f0ccaa1a5508b3928d0db8ac0b8c995129874。
真实Linux root/USB串口网络成功，12模块加载；实际参数skip_gpu=1 fbdev=0，
不是旧计划no_gpu。panel allow_power仍N。激活模块review-06授权加载后8s
未返回，单次ping无响应，ttyACM0仍存在。没发送panel上电或modeset命令。
不能猜已重启或确定哪个供应者故障。详见notes/DISPLAY-HARDWARE-01.md。
当前安装已不是原厂启动链boot内容；保留现场，询问用户屏幕、必要时回fastboot，
不要重复激活或盲卸载overlay。

## 最新评审包：display-module-review-05，没点屏/没操作手机

review-05取代旧模块归档：12模块符号闭包/架构/vermagic/hash通过，
panel SHA256 cc9c927a3ecde46ac33a621680e815c3fc2be46044ef65f977f99247b0f17091，
archive SHA256 1babb42d6ccc79a7fd61256c423f5b9176b46dbc02759136163216c3c6a3759a。
matching kernel217f8f95146c0b747875e0a4c36a40bef1c9d1b6fa5777046dd98ace5d03d98d。
修复MSM成功返回DMA长度误判、VCI关电延时、未设置reset方向前清理写GPIO。
实际C ASan/UBSan传输/供电回归、16focused Python测试/checkpatch0/0通过。
tools/display_module_plan.py只生成审查JSON，不执行，不生成allow_power=1/
modeset/刷写。还需解决GPIO regulator和DSI供应者早期副作用，未boot打包。
用户休息不方便按键，保持其fastboot，主机工作未操作手机。
详见notes/DISPLAY-MODULE-REVIEW-01.md最新追加，不加载旧review03/04。

## 最新主机完成：手动显示模块闭包已验证，仍未实机

Image+modules构建成功511秒；最新panel传输返回值修复后增量构建也成功。
matching内核SHA256=217f8f95146c0b747875e0a4c36a40bef1c9d1b6fa5777046dd98ace5d03d98d。
最终review归档build/display-module-review-03/，12模块/1284导出符号闭包/
架构/vermagic/实际归档hash均通过，16focused tests和checkpatch通过。
原MSM返回DMA长度可能大于payload，实际driver已修为拒绝短写而非必须相等，
actual-C ASan/UBSan回归通过。不要加载旧review-02中的panel。
后续关键：GPIO fixed regulator probe本身也会动电源，MSM/panel模块化
不等于整链安全；需设计供应者受控激活流程。尚无boot候选/自动加载脚本，
未发手机命令、未刷未重启。用户暂时不能帮按键，继续主机工作不消耗fastboot。
详见notes/DISPLAY-MODULE-REVIEW-01.md和review-03/verification.json。

## 后续主机准备：独立手动加载显示模块构建中，无手机操作

build/kernel-display-modules-01/配置DRM_MSM=m、Meizu panel=m、
SM_DISPCC_8250=m，目的是先建立USB debug再显式加载显示路径，避免早期
自动初始化。Image+modules后台shell sh_202d04bd6001lw0iSIAPvdtOPt，
等自动通知，不重复启动或轮询日志。输出build/display-modules-01/。
尚无module归档/initramfs autoload/boot候选，未刷未重启。
用户正在休息不能协助进fastboot；继续主机验证，不能把module策略当作
已验证可用或无前置供电副作用。当前手机最后报告fastboot，原厂启动失败。

## 显示最新续接点：代码/整核/16测试/实际C/DSC校验均完成，无实机

panel-meizu-m2181驱动不是草稿占位，已实际内置MSM DPU/DSI并全链接，Image
07426f307e320f0eb59d70f91ccd36bab10950b8fb16678d5453cc5649de2e59。
实际C传输/供电故障注入ASan+UBSan通过，真实内核DSC PPS前89字节与stock
一致，16focused Python tests通过。最新inert-final.dtb/graph-final.dtb
编译和panel-node schema通过，加入stock GPIO82 mdp_vsync TE状态/4lane map。
DT doc仍缺真实maintainer，不能冒充完整文档验证通过。
graph review只剩DISPCC的未用DSI1/DP clock parent引用；不要为消除静态引用
打开第二路面板/USB3。需要进一步确认orphan clock和整显示链runtime-safe
启用流程，再准备boot候选。用户在休息无法协助进fastboot，不刷不重启。
当前手机实际最后写入是原厂三启动分区恢复，Android仍不启动、用户报告
留在fastboot；不要声称Linux实例仍活着。证据notes/DISPLAY-DRIVER-IMPLEMENTED-01.md。

## 最新主机工作：专用显示驱动已写入并通过全内核链接，未刷手机

用户去休息，明确报告手机在fastboot、暂时无法协助再次进入fastboot。
本阶段未发手机命令，未刷显示镜像；不要沿用下文“成功实例运行中”的历史。
最后实际设备写入为原厂B boot/vendor_boot/dtbo恢复，Android仍不能启动。

新增panel-meizu-m2181.c及数据header/Kconfig/Makefile/binding，默认
allow_power=false，单1080x2400@60Hz（不是1440x2400）。原厂延时为发送后，
0x05 dummy字节不能误发成0x15；两项草稿错误已修。真实DSC PPS前89字节
主机对照全一致；10Python测试/实际C发送与供电故障注入(ASan+UBSan)通过。
完整MSM DPU/DSI/panel内置Image成功，SHA256
07426f307e320f0eb59d70f91ccd36bab10950b8fb16678d5453cc5649de2e59。
新DT仍全部禁用，无boot打包，尚未点屏。还需完整显示供应链启用方案和
host/PHY阶段副作用控制；不能以panel gate当作整条pipeline安全闸门。
详细证据/续接点见notes/DISPLAY-DRIVER-IMPLEMENTED-01.md。不要重跑已通过
构建/测试，不再只提取blob当驱动进展，不在用户无法恢复时贸然实机。

## 当前显示方向：原厂面板已锁定，DRM staging 未刷

原厂live FDT bootargs锁定实际panel
`qcom,mdss_dsi_meizu_amoled_3k_cmd`；完整原厂DSI命令、DSC/timing、
GPIO25/26/27 panel power pinctrl已抽取至build/display-staging-01/。
Linux当前成功版关闭MDSS/DSI，不能点亮屏幕；不能直接启用所有显示候选，
必须先实现单面板DRM/DSI staging并保留USB回退。既有低电压花屏由用户确认
先于本项目存在，单独记录。详见notes/DISPLAY-STAGING-01.md。

## 用户确认的既有花屏问题（后续勿混淆）

低电量/低电压时花屏、充满电后消失，在本次移植前已经存在，历史9008
刷机后仍存在。不要归为本项目新引入的回归或据此猜本次损坏；原因未确诊。
独立说明见notes/DEVICE-PREEXISTING-ISSUES.md。新UFS版本的重启/无USB
仍须按各自日志判断，不能与既有花屏混为一谈。

## 当前暂停：held UFS版也循环，用户要求关机充电，已关机

用户确认fastboot后实际仅刷held版boot_b并reboot，全部OKAY，无切槽。
最后boot_b为build/ufs-held-probe-01/boot_b-ufs-held-01.img，SHA256
c29aa66175f6987656c9ba1f9798df02f64eb8acb55cfd7edf7ae1b3439de856。
一次USB检查无ACM，用户明确报告又循环重启，未获得gate日志。不能假定
host gate命中或排除前置供电/domain/PHY动作。

用户随后要求先关机充电。设备已在fastboot，执行一次oem poweroff明确
OKAY，未刷回成功镜像、未切槽/额外reboot。日志
build/ufs-held-probe-01/poweroff-user-pause.txt。当前仍装失败held测试版；
下次先核对状态，考虑恢复成功network版提取该次pstore，别直接重试失败版。
充电若触发启动循环应先断供电，不让持续循环。暂停期间不再操作手机。

## 最新：held UFS调试镜像已打包，尚未刷入

后台held构建已成功，不再等待/重跑。build/ufs-held-probe-01/
boot_b-ufs-held-01.img SHA256
c29aa66175f6987656c9ba1f9798df02f64eb8acb55cfd7edf7ae1b3439de856。
DT与失败UFS版相同，host probe在初始化前按强制参数返回-ENODEV，自动网络
initramfs不变；实际config/符号/布局/解包核对。当前仍成功network回退实例，
串口ACL可用。下一步请用户进fastboot只刷boot_b并读held日志，不盲目解除
gate。详见notes/UFS-FAILED-BOOT-LOG-01.md最后追加。

## 最新：已取失败UFS ramoops，准备默认暂停host probe的调试版

主机ACL恢复成功，成功回退network版串口实际可用。已保存失败候选
console-ramoops-0（19856字节），见build/ufs-probe-01/failed-console-ramoops-0.txt。
cmdline含sd_mod.force_ro=1；日志有四LDO设置、SMMU/UFS加入group0，0.235秒
后中断，无panic/oops、无/init，具体根因仍未知。当前成功network运行，
pstore只是虚拟文件系统挂载，不是手机存储挂载。
新增ufs_qcom.hold_probe opt-in gate默认在host init之前-ENODEV返回，计划
先起串口再手动单次reprobe；platform域attach可能在gate前，不能保证
完全无动作。kernel-ufs-held-01后台构建sh_2018ed48a0017NpA8U1fsQeDZZ，
等自动通知，不重复构建。新candidate未打包/未刷，现boot仍成功network版。
详见notes/UFS-FAILED-BOOT-LOG-01.md。

## 最新：UFS试验循环重启，已刷回成功network镜像，待提取pstore

用户报告UFS-probe“好像无限重启”，尚无UFS识别/日志证明。已在fastboot
仅刷回boot_b成功network版，SHA256
01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a，reboot明确
OKAY，无切槽/其他分区写入。随后成功USB再次枚举，ttyACM0存在。
目前等待GTK askpass授ttyACM0 ACL（只主机权限），后台
sh_2018c6b50001gC4Xb3tFyuR606。完成后读取当前内核pstore，保存失败日志，
不再猜供电/复位根因或重复刷UFS失败版。当前Alpine/SSH因重启已丢失。

## 最新：UFS探测版已实际刷入并启动，尚待用户现象/串口

用户已确认fastboot；仅boot_b刷入UFS候选
98a83713fa0abc780b716fbc93845e557265f0e021f74a33c9b4bbf031aebc3e，
sending/writing/reboot明确OKAY，原槽b/unbootable=no/unlocked，本次未切槽。
日志build/ufs-probe-01/hardware-operations.txt。启动后立即返回，没有长等。
一次USB检查尚无1d6b:0104/ttyACM0，不能立即判断失败/卡死，需要用户观察。
不要再次刷同版或盲目扩大分区范围。成功network版回退仍在
build/mainline-next-01/known-good-network/boot_b-usb-network-01.img。
Alpine/SSH随本次重启丢失，不再尝试旧RAM SSH作为当前活着的证据。

## 当前接续：UFS探测候选已准备，待用户进fastboot；尚未刷入

build/ufs-probe-01/boot_b-ufs-probe-01.img，SHA256
98a83713fa0abc780b716fbc93845e557265f0e021f74a33c9b4bbf031aebc3e。
内核/PHY内置、sd_mod.force_ro=1；四路原机LDO操作点/GPIO203，启用host/
PHY/TLMM。原USB phandles固定，RAM/USB原节点无语义漂移，AOSP解包核对。
物理parent拓扑不完整、UFS初始化包含管理命令，不能称总线零写。
只准备不打扰当前成功SSH实例；下一步需用户现场回fastboot后只刷boot_b，
不挂载/改分区。RAM Alpine/SSH随重启丢失，ACM/ECM仍内置自动恢复。
详见notes/UFS-READONLY-STAGING-01.md最后追加，不重复编译已完成内核。

## 最新：UFS准备内核编译/链接与原机约束核对完成，未探测硬件

kernel-ufs-readonly-01构建已成功，别再等待后台；Image SHA256
0e321a4733930d05e6c646e3415b847e6e2d465c6354cb65c7fb4b30345f112f，
runtime41943040。实际UFS/PHY/RO符号和config已核对；四路供电约束与
captured stock逐值一致、GPIO203最终物理地址差异已解释。仍是inert DT，
controller/PHY/provider disabled，未打包/刷写/探测。标准UFS probe会管理
设备状态，sd_mod.force_ro仅block RO，不能称绝对无底层写。
当前成功主线/自动USB网络/Alpine SSH实例保留，下一步继续设计受控UFS
探测，不重复编译或折腾Android恢复。详见notes/UFS-READONLY-STAGING-01.md。

## 当前：SSH可用，UFS只读驱动/禁用设备树准备中，无新设备操作

用户要求继续。原机host/PHY/供电/GPIO203已经与捕获FDT核对，新UFS staging
节点仍disabled。独立kernel-ufs-readonly-01编译中，后台shell
sh_20182373d001o1UNPsTFJJvp1I，等待自动通知；驱动改built-in并添加本地
sd_mod.force_ro=1默认block RO参数，尚未打包/刷写/探测UFS。
注意L6原厂运行快照为关闭，不能用新固定常开占位跳过供电控制。当前成功
实例/Alpine SSH保留，未挂载存储。详见notes/UFS-READONLY-STAGING-01.md。

## 最新：手机RAM中Alpine3.23.8及密钥SSH已实测成功

当前仍运行自动网络/对齐成功boot，未再重启/刷写。Alpine位于/run/alpine，
动态ARM64程序、apk工具、Dropbear密钥SSH实测returncode0，证据目录
build/ram-userspace-01/。SSH仅USB地址192.168.77.2:2222，密码登录/转发禁用，
host key经串口固定，登录密钥本地0600。具体连接命令与限制见
notes/RAM-ALPINE-SSH-SUCCESS.md。未挂载/写手机存储，原PID1/串口保留。
RAM环境重启丢失，没内置到成功boot。后续不需重复此部署，直接用SSH做
只读检查并准备下一阶段；不把RAM chroot当持久系统或Docker成功。

## 最新完成：新启动自动ACM+ECM、对齐修复、网络往返均实测通过

最后boot_b成功镜像为build/firstboot-usb-network-01/boot_b-usb-network-01.img，
SHA256 01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a。
root串口/自动网络日志/kernel text=a0200000/无misaligned警告均已读到。
主机静态NM profile已激活，双向ping0%丢包，1MiB文件电脑->手机RAM->电脑
SHA256全一致；boot-success.json已保存，新基线冻结到
build/mainline-next-01/known-good-network/，旧ACM-only基线保留。
同一版不重跑、不再要求用户配网/重输密码；当前运行实例保留。
详见notes/AUTO-USB-NETWORK-BOOT-SUCCESS.md，以下标题是历史阶段。

## 当前：新自动网络版已启动，对齐修复已实测，待主机NM配置

最后boot_b输入build/firstboot-usb-network-01/boot_b-usb-network-01.img，
SHA256 01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a，
实际刷写/reboot成功，无切槽。新启动root串口、ACM/ECM自动建立均已确认，
kernel code=a0200000，misaligned警告消失。手机usb0正确192.168.77.2/24。
主机临时IPv4被NetworkManager默认DHCP连接撤掉，导致ping后来失败；手机
串口仍正常。正在GTK askpass建立USB-only静态NM profile m2181-usb-debug，
后台sh_201755d32001lN7whOglPoP5Kh，等待自动完成通知。授权后继续验证，
不重复刷写/重启。详见notes/AUTO-USB-NETWORK-BOOT-01.md最新追加。

## 当前接续：自动网络/对齐候选已准备，待用户进入fastboot

新候选build/firstboot-usb-network-01/boot_b-usb-network-01.img，SHA256
01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a，
尚未刷入。当前成功运行实例未重启，ACM+ECM/ping/文件传输已验证。
新候选仅内置自动网络脚本、inner偏移从200000改180000；DTB不变。
预测kernel text a0200000，对齐警告消失必须实机验证。原成功镜像已冻结。
详见notes/AUTO-USB-NETWORK-BOOT-01.md。下一步用户进fastboot后仅boot_b
写入和一次启动，命令立即返回，不长等或自动重复刷写。

## 最新完成：USB网络双向ping和1MiB文件往返一致

用户通过GTK askpass授权主机配置成功，192.168.77.1/24在enp9s0f3u1i2，
手机usb0=192.168.77.2/24，ACM权限恢复。双向ping各3包0%丢包；1MiB文件
电脑->手机RAM->电脑SHA256全一致，证据build/mainline-next-01/transfer-success.json。
同一次主线运行20分钟，无重启/刷写/存储挂载，USB configured、串口正常。
RAM网络升级阶段已完成，不要再让用户重复配网/输入密码或重做该传输。
修正版脚本initramfs/enable-usb-network.sh已经同步到手机RAM但未内置镜像。
下一步可准备自动ACM+ECM启动候选和对齐修复，保留已冻结ACM-only镜像，
之后安排一次受控重复启动。详见notes/USB-NETWORK-FIRST-RUN.md最新追加。

## 当前增量：ECM已枚举，待用户配置主机地址与重新授串口ACL

首启root shell已确认。用户允许按后续计划继续，本轮固化成功基线并在同一
运行实例通过RAM脚本新增ECM，保留ACM，无刷写/重启。电脑网卡
enp9s0f3u1i2 MAC=02:18:00:00:00:01 UP/LOWER_UP，手机usb0预设192.168.77.2/24。
待用户主机配置192.168.77.1/24，重新授elder ttyACM0 ACL（重枚举失效）后
继续ping/文件传输验证。详见 notes/USB-NETWORK-FIRST-RUN.md 和
build/mainline-next-01/。不再刷旧探针，不把网络枚举当作IP传输已验证。

## 已确认主线首启成功：root shell + 完整日志（2026-11-22）

用户授予 /dev/ttyACM0 主机 ACL 后实际读取到 Linux 6.18.0-m2181-bringup、
aarch64、uid=0 gid=0、PID1=init，以及 Run /init/INIT_REACHED/UDC_FOUND/
GADGET_BOUND 全链路日志。随后保存完整 dmesg/RAM/mount/UDC 基线，uptime
263.87秒、USB configured/high-speed、未挂载手机存储。成功摘要
build/firstboot-usb-deps-01/firstboot-success.json；完整记录见
notes/MAINLINE-FIRST-BOOT-SUCCESS.md。这是实际手机串口数据，不再只是推断。
保持当前运行实例，不重启/不刷写。第一屏是显示未接管，不是卡死。
当前boot_b成功镜像SHA256仍为67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424。
后续修bug按真实日志推进。下面“待读shell”等标题均是历史阶段。

## 最新实机里程碑：USB ACM 已真实枚举，待读 shell（2026-11-22）

用户报告 USB-deps 版停在第一屏，随即一次主机检查真实发现
VID:PID=1d6b:0104、serial=m2181-mainline-debug、product=M2181 RAM-only serial
debug、接口 /dev/ttyACM0。证据在 build/firstboot-usb-deps-01/ 下
usb-observation-20261122T034411Z.json。该序列号由内置 init-usb-log 设置，
支持 Linux 已运行到 configfs gadget 绑定，第一屏不是 kernel hang 证据。
还未读取 uname/id/日志；普通用户 elder 打开 ttyACM0 得 PermissionError，
sudo -n 需要密码。需要用户仅在主机授予 elder 此 ttyACM0 的访问权限，
然后继续串口读取。不要重启/刷写/拔线，保留当前已经枚举的运行实例。
没有主机权限时不能宣称 shell 已确认。用户不接受长等待脚本，串口读取
仅短时间有界，不反复轮询。

## 当前实际状态：USB 依赖修复版已刷入，等待观察（2026-11-22）

用户确认 fastboot 后，USB-deps 候选已仅刷 boot_b 并 reboot，全部明确
OKAY。本次未切槽（已是 b/unbootable=no/unlocked=yes）。最后实际写入为
`build/firstboot-usb-deps-01/boot_b-usb-deps-01.img`，SHA256
`67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424`。
日志为该目录 hardware-operations.txt。脚本启动后立即返回，没有主机
等待/轮询。尚待用户屏幕观察和一次USB枚举检查，不重复刷这版。

以下旧阶段标题是历史记录。最新接续以
`notes/USB-ENUMERATION-CONTINUATION.md` 为准，别重跑已完成的探针/恢复测试。
最后实际写入 `build/firstboot-usbctrl-mininit-01/boot_b.img`，SHA256
`be0c75d7890f68aad8805978f6397a54b2de7dfa5370e118259b21cf22144215`。
用户重复确认出现充电图标、拔线后黑屏；支持正常 kernel/init 路径方向，
尚未取得真实 uname/主线日志/USB shell，不能把第一屏静止直接判为挂死。
手机已按用户观察拔线黑屏；下一次操作先请用户进入 fastboot，不盲等设备。

新候选 `build/firstboot-usb-deps-01/boot_b-usb-deps-01.img` 已编译打包、
AOSP 解包/实际链接 initramfs/配置/DT语义校验通过，SHA256
`67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424`。
恢复 cmd-db/gem-noc/PDC/SCM/TCSR/apps-SMMU 已声明的供应者，添加USB2
时钟选择。继承供电占位不改，不删 IOMMU 引用、不造 stream IDs。
只建 ACM 和 RAM 日志；待刷，没产生任何新设备写入。只继续 boot_b。

用户已明确要求：不要运行主机端长睡眠/枚举轮询，flash/reboot 返回即
交还观察，只在用户报告后做一次 USB 检查。不要把手动 fastboot 当自动复位。
此前 `kernel-log-enable` 曾被打开，最后读到 true，未再确认/更动；不等于
USB 日志可用。A 槽 payload 未写，但 Android 两槽都未恢复成功；故障原因
仍未知。旧“PMIC 状态被改坏”“LDO 定义就是根因”均不能当作证实结论。

## 最新续接状态：最小 CPU/init 候选已编译打包，尚未刷入

后台编译已自动完成，returncode=0，用时29.921秒，不再启动同一构建。
正常kernel/native `/init` 候选为
`build/firstboot-cpu-init-01/boot_b-cpu-init-01.img`，100663296 bytes，SHA256
`1adb28efe77207a8385a9b3e0f9aa061699d98f15d6fc1021c9845e1ba93ee58`。
Image实际链接的initramfs/config与输入逐字节核对，AOSP独立解包一致。
准备状态fastboot=b/unbootable=no/unlocked，电压4240mV。用户已明确
确认停在fastboot，允许继续该最小候选。只刷boot_b；数据/其他分区不动。
尚无新候选实机启动结果，不把编译/关机推断当用户态日志证明。

## 构建前与第十一阶段记录

第十一阶段最后输入
`build/firstboot-after-basicsetup-probe-01/boot_b-after-basicsetup-poweroff-01.img`，
SHA256 `004ec0a3a41ed9b62478c81c322d4a5a000a6b3b80b355a94061f61c02086453`。
只 boot_b/reboot OKAY，无切槽；用户观察 Meizu 闪屏重启，无同类关机表现。
用户已回 fastboot。最近只读预检 current=b、B unbootable=no、unlocked，
电压4240mV，记录在新目录 phone-preparation-state.txt。

不再遍历所有非必要外设 initcalls，按用户“先开机”改为新的 CPU/RAM/
native-init 最小候选。`build/firstboot-cpu-init-01/` 输入已核对，76个
状态关闭，RAM/固定保留区/PSCI/ARM timer/GIC/ramoops 未变；新原生 init
无磁盘访问，写日志标记后3秒 syscall poweroff。独立 kernel-cpu-init-01
构建后台进行，shell ID `sh_2011f41890018u4SyQ8w81Xdcy`，等待自动通知，
不轮询/重复启动构建。尚未打包/刷入新候选，原 Android仍未恢复，主线
用户态尚无日志/USB证明。前面完成的探针不重跑。

## 第十阶段记录

第十阶段最后输入
`build/firstboot-after-pagealloc-probe-01/boot_b-after-pagealloc-poweroff-01.img`，
SHA256 `bfceec62e23d3b95da02533edfa04bd995bb9479dd97380e200a55173ad03ef7`。
仅 boot_b/reboot OKAY，无切槽，用户确认充电图标/黑屏循环，与标记相容。
页面函数返回得到支持，不把它当作已确认内存故障。第十一阶段主要
initcalls 返回边标记已准备、未刷。仍没有实际 `/init`、USB 或主线日志。

## 第九阶段记录

第九阶段最后输入
`build/firstboot-before-pagealloc-probe-01/boot_b-before-pagealloc-poweroff-01.img`，
SHA256 `dde3ff5d980f0f788f5f3abcaccc3f36f5ee34ff153449e85779f5176a3fbbea`。
只 boot_b/reboot OKAY，无切槽，用户观察充电图标/黑屏循环，未单独断线
复核。支持 padata 返回前后到页面初始化前的边界可达，不是内存根因证明。
第十阶段 page_alloc_init_late 返回边标记已准备、未刷；boot范围不扩大。

## 第八阶段记录

第八阶段最后写入
`build/firstboot-after-smp-probe-01/boot_b-after-smp-poweroff-01.img`，SHA256
`4368fa96e0706cb8685bf707555ce66de0d08df18540a5c0dcde48f58c1b4f81`。
只 boot_b/reboot OKAY，无切槽，用户观察充电图标/黑屏循环；与关机标记
相容但无本轮单独断线复核。第九阶段在 padata 返回/page_alloc_init_late
之前的标记已准备、未刷。后续只继续 boot_b，没有 init/USB/log 成功。

## 第七阶段记录

第七阶段最后写入
`build/firstboot-after-presmp-probe-01/boot_b-after-presmp-poweroff-01.img`，
SHA256 `8042d55dbfe0e33ebea003a9ce8862f40299285811d972afc55ac9d0b8296e01`。
仅 boot_b/reboot OKAY，无切槽。用户观察充电图标循环/充电 logo 重启，
不记作稳定画面；与前面关机标记相容。fastboot 在线，来源未另行确认。
第八阶段 smp_init 返回边标记已准备、未刷，继续仅 boot_b。
还没有 `/init` 或日志/USB 成功，不重跑前七阶段。

## 第六阶段记录

第六阶段仅刷 boot_b/reboot OKAY，无切槽；最后输入为
`build/firstboot-presmp-probe-01/boot_b-presmp-poweroff-01.img`，SHA256
`5495ca2e82244c498033b410078011e975d997549c513ecac9235b490453befd`。
用户报告“闪屏充电 logo”，与关机标记相容；本轮未单独确认断线结果。
主机已再次看到 fastboot，其手动/自动来源未单独确认。第七阶段在早期
initcall 返回边的标记已准备、未刷，继续只改 boot_b。
完整阶段记录在 `notes/FIRSTBOOT-ENTRY-PROBES.md`，不要重跑已完成版本。

## 第五阶段记录

第五阶段预检看到 A 槽，未刷先停；按既有 B 测试选择回 B 后仅刷 boot_b。
最后输入 `build/firstboot-basicsetup-probe-01/boot_b-basicsetup-poweroff-01.img`，
SHA256 `ae7f05cdcc155a8d4a847456a936028dc898718d3310a97078ddcc900aba22f2`。
用户确认 Meizu 闪屏重启、无电池图标，fastboot 来自手动按键。标记未确认。
第六阶段 do_pre_smp_initcalls 标记已准备、未刷，用于分割 workqueue 与
早期 initcall 区间。只继续 boot_b，前面完成的阶段不重跑。

## 第四阶段记录

第四阶段只刷 boot_b 的 run_init_process 关机标记，sending/writing/reboot
均明确 OKAY，无切槽。最后输入为
`build/firstboot-initexec-probe-01/boot_b-initexec-poweroff-01.img`，SHA256
`0029d5d537139dd46759924a654871f47e79e5e42c028b0f38a24e94b0a97935`。
用户看到多次快速黑屏闪动，随后 Meizu 首屏重启、大循环，与之前三个
阶段关机表现不同，没有确认该标记命中。用户已回 fastboot 停住。
第五阶段 do_basic_setup 中间标记已准备、未刷，前四阶段不重跑。
还没有主线 USB/log/init 成功；不要将前面的阶段对照推广为驱动已正常。

## 第三阶段记录

第三阶段只刷 boot_b 的 `kernel_init_freeable` 关机标记，reboot 明确 OKAY，
未切槽；最后输入为
`build/firstboot-pid1-probe-01/boot_b-pid1-poweroff-01.img`，SHA256
`d6e7e2ffb1f0f037c6ec8f235cb60c69c6d07f31956d1761668f4b01d43ded6a`。
用户报告 Meizu 后进入离线充电循环，拔 USB 后保持黑屏。对照支持核心
start_kernel 已通过并调度 PID 1 内核线程，但尚无 `/init` 或日志/USB 证明。
第四阶段 run_init_process 标记已准备、未刷入，需用户回 fastboot 接线。
前面三个阶段不重复。见 `notes/FIRSTBOOT-ENTRY-PROBES.md`。

## 第二阶段记录

第二阶段仅刷 boot_b 的 start_kernel 关机标记，reboot 明确 OKAY，无切槽。
最后 boot_b 输入为
`build/firstboot-startkernel-probe-01/boot_b-startkernel-poweroff-01.img`，SHA256
`70486fd793706bcee8d59dbfc428c78301d3c29405706f44c8754663a7bb5398`。
用户观察闪屏/充电/重启，拔 USB 20 秒后保持黑屏；与入口 SYSTEM_OFF
对照一致，支持已走过 Linux early assembly/MMU 到 C start_kernel，
但没有主线日志或用户态成功。已准备第三阶段 kernel_init_freeable 标记，
尚未刷入，需要用户再回 fastboot 接线。此前两阶段不重跑。

## 第一阶段与断线观察记录

本轮入口单因素对照已只刷 boot_b、reboot 明确 OKAY，没有切槽；
最后 boot_b 输入为 `build/firstboot-entry-probe-01/boot_b-entry-poweroff-01.img`，
SHA256 `a89ca5a4e6e4bbc32ef46d86cc523771d768a1af240a6488af596e0dfccb66b0`。
用户最终观察：USB 连接时充电图标/黑屏循环，拔 USB 约 20 秒后保持黑屏。
与入口 SYSTEM_OFF 后离线充电路径相符，仅支持入口接到控制权，不是主线
OS 成功。当前需用户回 fastboot 再接线。下一阶段 start_kernel 标记已准备、
尚未刷入。见 `notes/FIRSTBOOT-ENTRY-PROBES.md`；不要重跑已完成入口测试。

## 重连后的预检及此前关机记录

Haven 版 boot_b 已实际刷入，用户仍报告闪屏重启，没有主线日志/USB。
最后写入的 boot_b 输入为
`build/firstboot-builtin-haven-01/boot_b-builtin-haven-01.img`，SHA256
`986787937997633b1824483aa3c4203ee8d391275fba0ca69c453138edcfcf76`。
vendor_boot_b/dtbo_b 仍为下文第 6 项的原厂 payload 对照；无新增写入。
输入哈希和 fastboot OKAY 不是设备回读证明。原 Android 仍未恢复成功。

用户要求暂停到明天，已发送 poweroff 明确 OKAY，fastboot 消失；之后服务器
重启。用户现在重新连上手机并要求继续。最近只读预检：原生 fastboot、
current=b、unlocked=yes、B unbootable=no、retry=5，电压报告 4348 mV。
日志在 `build/firstboot-entry-probe-01/fastboot-preflight.txt`。
不要重复上一版刷写或补做 Recovery 菜单检查。下一步只改 boot_b 的入口
36 字节做 PSCI SYSTEM_OFF 可达性对照，尚未执行；准确结果以后续日志为准。

以下各节为之前的阶段记录，不代表当前最后一次 boot_b 写入。

## 当前事实：仍未恢复成功，暂停继续试刷

用户最新报告“还是重启”。当前 ADB 不在线，原生 fastboot 可见设备
`181QGFYJ226PW`。最近只读查询确认 current-slot=b、fastboot-reason=key、
slot-unbootable:b=no、retry count=5、successful:b=no。**不得声称已恢复 Android。**
用户已确认松开所有按键后 fastboot 一直稳定。随后执行了一次已核对注册
handler 的 `fastboot oem poweroff`（明确 OKAY，不含 flash/slot 操作），
要求用户断开 USB 等至少 30 秒后只按电源启动；用户仍报告循环重启。
记录为 `build/firstboot-recovery-lastgood-01/poweroff-for-cold-start.txt`。
此时的实时槽位尚未再次查询，不能把上一次 b 状态当成冷启动后的事实。
用户明确拒绝继续 Recovery 菜单检查，要求直接推进 Linux，未执行 Recovery
进入/升级/清数据操作。随后独立构建内置 initramfs/DTB 的入口 shim 方案，
只刷 boot_b 后仍无主线 USB；用户报告 Meizu 首屏闪屏后重启。当前 boot_b
最后写入输入为 `build/firstboot-builtin-01/boot_b-builtin-01.img`，SHA256
`b16bf3f62653acb128437cc9a200900830ae3521a25b22f41a012c4ed3ccb24d`，
不是本文件下文第 6 项的原厂对照 boot。vendor_boot/dtbo 仍是第 6 项对照。
见 `notes/FIRSTBOOT-BUILTIN-01.md`，后续只改 boot_b 做单变量 Haven
watchdog 接管实验，不再要求恢复 Android 作为下一次测试前提。

## 已执行的实验和恢复（全部保留日志）

1. `build/firstboot-hardware-01/`：第一次主线，原 USB Image + 新 RAM-only
   init（标记后故意 panic）+ 禁用 USB/PHY/DSP 的 DT + 空 DTBO。
   同批写 B 槽 dtbo/vendor_boot/boot，明确 OKAY；reboot 后自动回 fastboot。
   三项原始回读备份刷回后，Android 完整启动/root 成功，四项 hash 核对正确。
   取得的 pstore 无主线标记，仅原系统之前的日志。
2. `build/firstboot-format-control-01/`：原机 kernel/ramdisk/DTB/DTBO
   payload 一字不改，仅去掉三项 AVB footer/embedded metadata 并补零至
   完整分区大小。三项写入后 **Android 确实完成启动且 root 有效**；实际
   三项 hash 与对照文件一致，vbmeta hash 未变。result.json 有实测记录。
3. `build/firstboot-hardware-02/`：第二次主线，只有 vendor_boot DTB
   bundle 改动：主线硬件树携带原包三组 numeric selection metadata，
   原包第四棵小 metadata tree 不变。kernel/init/空 DTBO 与第一次相同。
   三项明确写入后 reboot 仍回 fastboot。随后发送一次 native `continue`，
   0.67 秒 USB 断开、20 秒仍无 USB；用户随后报告 Meizu 首屏反复重启并
   手动回 fastboot。此时已被固件切至 A，B 被标 unbootable=yes。
   **没有主线成功证据，不能把 USB 消失当内核执行证据。**
4. 在 current=A 时恢复 B 三项原始回读备份，明确 OKAY；current 仍 A。
   向用户解释必须恢复选择原 B。用户回复由 agent 判断，以启动 Linux 为目标，
   不介意槽位。执行 set_active b、确认可启动后 reboot。未等到 ADB，
   用户再次报告重启循环。此后 current=A，B retry=0/unbootable=yes。
5. `build/firstboot-recovery-clean-01/`：先 set_active b，再恢复同版 OTA
   原厂 boot/vendor_boot/dtbo（临时不含 Magisk），全部 OKAY，确认 b 可
   启动后 reboot。45 秒以内未见 ADB，观察回 fastboot。用户后续仍报告重启。
   本地三项 payload 已按实际 vbmeta_b 的 hash descriptors 重新计算，全部
   精确匹配（stock-payload-vbmeta-check.json）。但无设备端实际回读。
   fastboot fetch 尝试为只读，明确返回不支持 max-fetch-size/fetch。
6. `build/firstboot-recovery-lastgood-01/`：为复现第 2 项确实成功的状态，
   set_active b 后刷回第 2 项相同三个对照文件，全部 OKAY，reboot。
   用户最新报告仍重启。当前已再次手动回 fastboot（见顶部状态）。

## 当前 B 槽最后一次实际写入的三个文件

**不是主线，不是完整原始备份；是曾验证成功但最新未成功启动的原厂 payload
无 AVB 尾部对照件。没有设备端回读，以下是输入文件 hash / fastboot OKAY。**

- `build/firstboot-format-control-01/boot_b-stock-payload-no-footer.img`
  `2d8923e224872d7a1d9252dae82110d6eea124539e04cb6f8f984ff99fe23203`
- `build/firstboot-format-control-01/vendor_boot_b-stock-payload-no-footer.img`
  `5da2c665a2dce23a38a388dc3e5a721409868758aec3d889dd8b6a72824b6fdb`
- `build/firstboot-format-control-01/dtbo_b-stock-payload-no-footer.img`
  `76c37fb3e456aea9cbbcb2a4da3493d51ab4379815470f2d312ac3d1169a125f`

## 写入/授权边界

始终仅写 B 槽 boot/vendor_boot/dtbo；未发起 A 槽、vbmeta、ABL/XBL、super、
userdata 的写入/擦除，没有解锁/回锁或关闭 AVB。固件曾自行切至 A；之后
经说明并由用户委托判断，执行过恢复原状态的 set_active b，记录均已保存。
不能再沿用此前“完全没有设备写入/重启/切槽”的旧阶段描述。

完整实际回读备份仍在 `build/phone-root-readback-01/`；匹配 OTA 原件仍在
`firmware/Flyme-10.5.0.1A/images/`。全部保留，未覆盖；新操作日志也未覆盖。
目前没有清数据或扩大写分区的授权。未确定故障原因，不能断言是 AVB、
Magisk、A 槽、硬件或主线 kernel 的某一个因素。先稳定设备并取得证据。

## A 槽也无法启动（2026-11-22）

为取得我们内核写在 ramoops 里的真实日志，只执行 set_active a（明确 OKAY）
后启动，**未写任何分区**。A 槽此前从未被本项目写入，fastboot 曾报告
slot-successful:a=yes、unbootable:a=no；但实际启动仍反复重启，主机最终
看到 fastboot。用户明确报告“不能开机 一直重启”。

因此不能再把故障归因于 B 槽 boot 镜像选择。一个尚未证实的假设是：此前
带较多平台驱动的主线内核改动了跨重启保留的 PMIC/稳压器（rpmh/spmi）
状态，导致两个槽都无法正常启动。没有读到设备端证据，此假设不能当结论。

下一步只做不写分区的强制断电复位（长按电源约 20 秒）以尝试清掉 PMIC
临时状态，再尝试启动 A 槽；仍失败则不得继续试刷，需要重新评估恢复路径
（原厂 EDL/线刷或物理断电），并明确风险与授权。
