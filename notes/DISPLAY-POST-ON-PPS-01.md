# M2181 post-on 标准 DSC PPS 对照

## 目的和范围

用户更换新屏后，相同的 830 Mb/s/lane、1365/4095 亮度、1080×2400@60、
5 秒彩条仍被目视确认为全程黑屏。参考实现的面板启用路径另发标准 PPS，
因此本轮只对比这个发包差异，不把软件首帧完成当作实际出光证明。

`sources/linux-6.18/drivers/gpu/drm/panel/panel-meizu-m2181.c` 新增
`post_on_pps_test`：加载时设置、0400、默认 false。原厂 35 包命令和
`0x9e` 的 89 字节 DSC 前缀校验保持不变；仅在整个 on-command 序列（含末尾
`0x29`）成功后，用同一个已生成的 PPS 结构发送一次：

- channel 使用 DSI 外设的 channel；
- 数据类型 `MIPI_DSI_PICTURE_PARAMETER_SET`（0x0a），不是 DCS GET_POWER_MODE；
- LP、128 字节，无 DCS 命令前缀、无读事务、无重试；
- 保留 host 原始返回值日志，接受 128 字节或 MSM padded DMA 长度；
- 短传输映射为 `-EIO`，负错误原样返回，走既有电源清理。

不改面板供电/复位、模式、DSC 配置、链路时钟、背光、MSM 或 generic DRM。
未经实机确认，不能把 OnePlus 参考流程当作精确魅族原厂行为。

## 主机验证

- `build/m2181-post-on-pps-power-host-01/`：真实 prepare/power 函数，mock 电源、
  DSI 和 PPS pack。ASan/UBSan 通过。覆盖默认关闭、初始化之后恰好一次发送、
  4 个 channel、128/132 返回、所有 0–127 短返回、负错误和清理、失败初始化不发、
  已上电不重复发、失败关电跟踪。该测试的 PPS pack 和命令发送是 mock。
- `build/m2181-post-on-pps-transport-host-01/`：真实原厂命令发送函数及生成表，
  ASan/UBSan 通过；50 个 on/off 包、延时、70 个失败/短传输等回归不变。
- `build/m2181-post-on-pps-dsc-host-01/`：真实 DRM DSC 参数和 pack 源码，
  128 字节生成成功，原厂 89 字节前缀完全一致。没有物理面板或 PHY。
- `tests/test_meizu_panel_commands.py`：12 项通过，新增默认关闭/加载时参数、
  保留原表、先初始化再 PPS 的源代码约束检查。
- `build/m2181-post-on-pps-source-review-01/panel.diff`：保留改前源码和精确 diff；
  checkpatch 使用 `--no-signoff --ignore COMMIT_MESSAGE`，代码风格 0 errors/0 warnings。

## 构建和 RAM patch

`build/m2181-post-on-pps-build-01/report.json`：Image+modules 构建退出 0，
15.149 秒。Image、config、Module.symvers、MSM 模块均逐字节不变；仅取新面板。
13 个显示模块导出/依赖闭包审查记录在 `build/m2181-post-on-pps-modules-01/`。

`build/m2181-post-on-pps-ram-01/` 包含：

- `panel-post-on-pps.ko`，去除 debug，SHA256
  `b279c654dea310be2bc24cceef1b2495a7c314ffee871053a0a552cb6b63be32`；
- `panel-baseline.ko`，直接来自已成功加载的冻结基线，保留作比对；
- `run-pps.sh`，仅给原测试脚本添加 PPS 参数必须为 Y 的检查和新日志标题；
- `patch.tar`，30720 字节，SHA256
  `12592235d4e568a684bb91e3a9654edcc36a6fc5a3a906608f29d3bba34b4d05`。

新旧面板全局/未定义符号集合相同。不是只凭 vermagic/config 判断 ABI：继续使用
已实际加载成功的冻结 MSM/其他模块，以及未改变的内核构建/符号元数据。

## 实机进度和阻塞

证据 `build/m2181-post-on-pps-live-01/`。patch 已入手机 RAM 并校验。在供电许可
关闭、两 CRTC off、显示自动挂起后正常卸载 MSM 和旧面板，均明确返回成功，
没有强制卸载 DT helper，也没有新 modeset。

随后的新面板/MSM 加载脚本串口返回只有 `ESC[6n`，没有 BEGIN 标记，因此是否
执行未知。USB 枚举及 ping 正常，终端恢复无响应，不能把此现象当作 PPS 或
硬件失败。尚未启动新的 5 秒测试。等待一次物理 USB 拔插，恢复后首先只读
核对 boot ID、模块、供电许可和参数，再决定是否还需加载；不盲重发 insmod。

未刷写、重启、切槽或挂载/写手机存储文件系统。

## 后续恢复与用户要求的基线复测

上节是当时状态。USB 拔插后串口仍无回复；用户进入 fastboot，A retry=1。
一次 reboot 又返回 fastboot，A retry=0/unbootable=yes，reason=avb。已按既有
授权 `set_active a` 恢复**同槽**启动元数据，再 reboot 现有 Linux；无新刷写或
切 B。新 boot ID `1438c248-97e7-4844-a638-058a9b49b3bf` 下确认模块空和 RAM
client 目录不存在。Pstore 仅早期启动日志，无 PPS 加载或点屏证据。

用户报告过距顶部有间隔、左上方约半屏宽的彩色区域，称其在进入 Linux 几秒
后出现、之后返回 fastboot；时机无法和某次命令准确对应。照片中的已知瑕疵
线另行排除，不当作彩条测试输出。**没有执行新的 PPS KMS，不能归因此改动。**

用户随后要求重跑原配置确认。`build/m2181-new-screen-confirm-live-01/` 只使用
原冻结包，无 PPS 参数，运行一次 5 秒原脚本。软件启停成功、boot ID 不变，
正常收尾；用户随后确认明确计时的本轮仍全黑，未见图案。新 PPS 试验暂停，不把此次基线重跑
错误记录为 PPS 对照。

为以后干净启动准备的 `build/m2181-post-on-pps-ram-01/fresh-boot-bundle.tar`
SHA256 `83fe892970089f3b2d8e9a1f1fd2455c75dc64ffc531e10bf3753eefa362f264`，
仅面板 ko 与冻结包不同，显式 opt-in PPS 的 setup/run 脚本和清单随包更新。
该包当前未传手机、未加载或执行。
