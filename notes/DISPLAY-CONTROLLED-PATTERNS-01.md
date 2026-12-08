# 分阶段保护 logo 后的暗条与用户指定纯红对照（2026-11-26）

## 当前结论

- connector/mode 查询后，用户在续接截图中回复“在”，确认 MEIZU logo 仍可见。
- 随后一次 5 秒暗色竖条 KMS 软件启停成功，但用户反馈“黑屏了”，不算可见输出成功。
- 用户要求改为纯红色；已单独运行一次全屏纯红、保持 5 秒并清理。
  首次纯红没有单独的明确目视反馈，不用后续复测倒填。
- 用户随后要求“再来一次”，又单独执行了一轮相同纯红5秒；随后明确反馈
  **“没有 还是黑屏”**，确认复测窗口内未见红色，不能把软件成功当作出图。
- 三次测试均未重启、刷写、切槽、加载/卸载模块、修改 DT 或操作手机数据文件系统。
- 最新黑屏边界与原因分析见 `notes/DISPLAY-BLACK-BOUNDARY-ANALYSIS-01.md`。

## 基线与边界

同一 boot ID `241319c7-3158-48bb-b291-d742c1ab7d9c`，23 模块、taint4096。
当前 MSM 含已经实机验证的空 component match 保护，原冻结面板含1365初始化亮度，
不含新 post-on PPS 参数。三路 panel supplier 带 `regulator-boot-on`。
原模块、PHY、DSI、panel/aggregate 注册以及 connector 查询阶段已分别通过用户
“logo 仍在”的检查，但这不是主线自绘成功。

KMS 阶段确实会唤醒显示硬件并执行面板供电、reset pulse、35包初始化和启停。
正常 disable/面板清理不保证恢复固件 logo，因此要区分测试窗口内画面与结束后黑屏。

## 暗色竖条阶段

证据：`build/display-kms-stage-01/`。
工具和 musl 都逐字节复用冻结包；重新运行保存的32项 ASan/UBSan mock 全通过。
仅打包两个用户态 ELF 和带 boot-ID、模块数、参数、状态检查及一次性 latch 的 wrapper。
测试固定 connector34、CRTC89、1080×2400@60、181200 kHz，八条暗色竖条，5秒。

`result-01.txt`：KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT 均0，只有一次 SETCRTC enable 和
disable，FB和dumb buffer正常释放。用户随后反馈“黑屏了 要不换个纯色的 纯红色”。
完整dmesg35052→90637字节，前缀逐字节连续；新增段无 Oops/panic/failed/timeout。
软件IRQ从空到 CTL_0 start1、PP_0 TXdone1、INTF1 tear3。软件完成不证明面板接受命令
或显示图像。

## 纯红色实现与主机验证

只修改 `tools/m2181_kms_test.c` 的用户态选项和像素填充，新增 `--solid-red`。
默认暗条不变，显式选项将1080×2400的所有可见像素填为 XRGB8888 `0x00ff0000`，
即 RGB(255,0,0)；没有修改面板亮度、时限或驱动。原有可选 scanout-evidence 仍未启用，
实际使用与暗条相同的legacy ioctl顺序，不增加 GET_SEQUENCE 或 WAIT_VBLANK。

`tools/check_meizu_kms_test.py` 增加未授权纯红拒绝、活动CRTC拒绝、纯红正常流程、
kmsg纯红四项，并在ADDFB2前核对每一个可见像素及pitch padding；包括原32项在内，
36项 ASan/UBSan 全通过。ARM64 clang/musl构建开启 -Wall/-Wextra/-Werror 成功。

证据：`build/display-solid-red-stage-01/`。
源码/测试改前快照和 `userspace-source.diff` 已保留。`host-report-v2.json` 对应实际
传输包 `solid-red-stage-ram-v2.tar`，SHA256
`1e2884b5fa3bbb7afd260ab65b455e86d62c98e14c6366855a767e723aa73ec0`。
二进制SHA256 `dd264b253985e05d523f656ff792820b5e5ca0f1d684a1ef12de011a710da7c2`。
主机审查发现首版wrapper有旧文件名的执行位检查，未发送；修正后只部署v2。
第一个RAM文件接收器等待期间超时、接收0字节，没有执行KMS；第二次接收成功，
手机端归档与各文件 SHA256 均通过。

## 纯红色实机结果与停留状态

同一启动周期的第二轮，**不是新启动下的首次接管对照**。没有重跑 setup/query。
保持830 Mb/s/lane、初始化亮度1365/4095、1080×2400@60和5秒不变。
`result-01.txt`和dmesg均明确记录 `filled solid red XRGB8888 (0x00ff0000)`。
SETCRTC enable/disable各一次；KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT均0。
完整dmesg90637→146241字节，前缀连续，新增55604字节无故障/超时关键词。
完整事后dmesg SHA256
`b2c8379ded1525ef19a84bccfdf15de5776ea71d737577737df4bb81078225c8`。
软件IRQ累计从start1/TXdone1/tear3变为2/2/6，不能作为可见红色证据。

事后确认启动ID不变、23模块、taint4096，panel allow_power=N、DCS回读=N、
auto_client=N、printk_devkmsg=ratelimit，两CRTC off，八plane fb=0，deferred空；
DPU/DSI/PHY/MDSS auto/suspended，DISPCC auto/active。两轮的一次性latch均已置位。
显示模块仍在RAM，勿假定模块空，勿自动重试。这是首次纯红的阶段记录；后续复测
及其明确的黑屏反馈见下节，不倒填首次纯红的光学结果。

## 用户明确授权的一次纯红复测

用户“再来一次”后，复核关闭状态和完整dmesg无新故障，使用相同二进制、runtime、
1365亮度、830 Mb/s/lane及5秒时限，在新的 `/run/client/solid-red-repeat-01/` 运行
一次。新wrapper只更改工作目录，旧测试latch保持不动，新latch也已置位。
未重编译或改任何显示驱动/DT，没有重启或重跑setup。

`build/display-solid-red-repeat-01/result-01.txt`：SETCRTC启停各一次，明确记录纯红，
KMS_EXIT/WRAPPER_EXIT/CLEANUP_EXIT均0。完整dmesg146241→201845字节，前缀连续，
新增段无故障/超时；软件IRQ累计由2/2/6到3/3/9，不作光学输出证明。
事后同启动ID、23模块、taint4096、panel=N、auto_client=N、ratelimit、两CRTC off、
八plane fb=0、deferred空、DPU/DSI/PHY/MDSS auto/suspended，DISPCC auto/active。
用户随后明确反馈“没有 还是黑屏 记录下黑屏的节点 然后分析下”，确认这轮在
uptime4410.075196–4415.075309秒的5秒观察期未见红色。首次纯红仍无单独明确反馈。
本次只更新记录并分析已有主机证据，没有新增设备命令或点屏。旧status/校验清单
保留为 `status.before-visual-feedback.json` / `SHA256SUMS.before-visual-feedback`，
当前 `status.json` 和重新生成的 `SHA256SUMS` 纳入用户反馈，原始日志字节不变。
