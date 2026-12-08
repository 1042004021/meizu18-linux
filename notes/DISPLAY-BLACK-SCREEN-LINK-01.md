# M2181 黑屏：首帧中断对照与 DSI 链路待核对项

## 2026-11-26 最新边界与分析入口

新的分阶段boot-on供应者基线已使logo保留至panel/DRM绑定及connector查询之后；
随后暗条KMS被报告黑屏，最新5秒全屏纯红复测也被用户明确确认为未见图案。
因此要将下文较早的“suppliers注册即黑”与本轮“接管后主线无可见输出”分开记录。
具体光学消失时刻仍未知，不凭日志里的reset标记断言因果。

完整记录见 `notes/DISPLAY-BLACK-BOUNDARY-ANALYSIS-01.md`。新主机核对还发现选中
原厂面板配置要求首帧后更新亮度，而当前非零亮度动作都在kickoff前；这只是新的
时序候选，不是已确认根因。独立标准PPS仍未实机运行，不得把纯红黑屏当PPS负结果。
本次仅分析已有证据，无新设备操作。

## 实机证据

- `build/m2181-brightness-live-01/`：用户观察到黑屏，初始化明确发送 `51 05 55`。不能判定面板坏了，也不能把主机传输返回当作接收确认。
- `build/m2181-dcs-live-01/`：仅加一次 `GET_POWER_MODE`；`0x0a` 在 DSI 命令 DMA 完成等待处返回 `-110`，未到响应字节解码。随后亮度和首帧完成也超时，不能将这组超时追溯为上一次黑屏原因。事后 `core_irq` 有 CTL_0 start 和 tear read pointer，无 PP_0 done。
- `build/m2181-frame-irq-live-01/`：关闭回读的独立启动对照，已有 `debug/core_irq` 计数从空升至 CTL_0 start=1、PP_0 done=1、INTF1 tear read pointer=3，未报上述超时。接口只读驱动软件计数，不新增 MMIO。该轮没有目视观察；PP done 不是线上的像素捕获或面板出光证据。

## 静态对照：优先核对 link clock，不乱改 DSC 参数

本机 `build/stock-ctl-reference-01/stock-live-fdt.dts` 的 3K panel `timing@0`
确为 1080×2400@60；拓扑 `<2 2 1>`、540×40 slice、8 bpc/8 bpp、1 slice/packet、
DCS `2c/3c`，与本次主线的目标和单接口两路 DSC 方向相符。上述只覆盖静态描述，
不是对实际 DSI 线上包内容或窗口解释的验证。

同一原厂 timing 还给出 `qcom,mdss-dsi-panel-clockrate = <0x3178cb80>`（830,000,000）
和 `qcom,mdss-mdp-transfer-time-us = <0x38a4>`（14,500）。主线 `dsi_host.c`
对本次 DRM 模式按压缩后的水平总长 `488/1208` 计算，源码预期 pclk 73.2 MHz；
若为四线 D-PHY/RGB888，按其公式为 byte clock 54.9 MHz、lane bit clock 439.2 MHz。
公开 OnePlusOSS SM8350 参考（固定提交及哈希在 `build/m2181-dsi-link-reference-01/`）
确认字段语义：`dsi_panel.c:1281–1289` 解析到 mode 和 priv_info，`:5082–5085`
给 host `bit_clk_rate_hz_override`；`dsi_ctrl.c:994–1022` 优先用非零 override，
对 D-PHY 每 lane 除以 8 得 byte clock。这不是 DRM pixel clock。按同一参考的
普通 D-PHY 路径，830 Mb/s/lane 对应 103.75 MHz byte clock；此模式节点未见
动态时钟属性。14,500 µs 在两字段并存时可单独用作 MDP 传输时间，不能代替 bit clock。
这证明参考实现的含义，仍不是魅族原厂或者主线活跃时钟的实测值。下一步优先在
已有 `dsi_calc_pclk()` 和 clock-set 路径记录已计算的请求值与既有返回值，不临时读
全局 `clk_summary` 或 `clk_rate`：CCF 的 debugfs rate 会调用 `clk_core_get_rate_recalc()`，
不保证只读缓存。若证实差异再审查单变量链路时钟诊断，不改变
DRM mode clock 来间接加速、不改裸 PLL、不重跑 DCS 回读、不刷写。

## 实机时钟诊断

`build/m2181-dsi-clock-live-01/final-policy-and-phy.txt` 记录到四线 D-PHY 命令模式
的 PHY 请求为 439.2 Mb/s/lane，escape clock 为 19.2 MHz。现有时钟路径请求
pixel 73.2 MHz、byte 54.9 MHz、byte-interface 27.45 MHz，日志中的三个设置接口
均返回 0。以上是驱动请求和返回值，物理时钟未经测量。

5 秒 SETCRTC 正常完成，事后计数为 CTL_0 start=1、PP_0 TX done=1、INTF1 tear
read pointer=3。启动 ID 保持不变，面板供电门控恢复为 N，日志策略恢复为
ratelimit，两 CRTC 关闭，MDSS/DPU 为 auto/suspended。本轮无目视结果。

### 830 Mb/s 对照的时钟约束

SM8350 的 DSI0 字节和像素时钟共用 PHY 的 bit-clock 分支。`dsi_phy_7nm.c`
的 D-PHY 像素路径提供 /1 或 /2 父选择以及 4 位整数分频。DISPCC 的
`clk_pixel_determine_rate()` 另用固定 M/N 表，要求父时钟与目标父时钟的误差
在 100 kHz 内。对固定 830 MHz bit clock 枚举两种父选择、1–15 分频和五个
M/N 比例，距离 73.2 MHz 最近的理想值为 73.778 MHz（`830 / 5 × 4/9`）。
因此须先解决时钟约束，才能把此对照称为保持像素时钟的单变量测试。

厂商参考实现从同一 bit-rate override 计算两个时钟。四 lane、RGB888 时，
830 Mb/s/lane 对应 byte 103.75 MHz 和 pixel 约 138.333 MHz。两者可作为同一
原厂链路配置的配对请求，具体能否成立取决于主线 CCF 的分频和舍入结果。
`msm_dsi_host_xfer_prepare()` 目前忽略重复设置时钟的返回值。测试判据需要覆盖
初次上电及各命令阶段的时钟操作，并结合 PP 完成中断与目视结果。

`m2181_dsi_stock_link_test` 已通过主机 ASan/UBSan，RAM 包仅替换基线的
`msm.ko`。重建 Image 与运行基线只差 GNU build ID，`Module.symvers` 完全一致。
新模块和基线模块的全局及未定义符号集合一致。已加载并完成只读模式检查，等待目视。

### 830 Mb/s 实机结果

`build/m2181-dsi-stock-link-live-01/post-test.txt` 记录 PHY 请求 830 Mb/s/lane，
pixel 138,333,334 Hz、byte 103,750,000 Hz、byte-interface 51,875,000 Hz。
三个设置接口各记录 53 次返回 0。5 秒提交期间记录了 `0x0555` 初始化亮度，
清理后 CTL_0 start=1、PP_0 TX done=1、INTF1 tear read pointer=3。启动 ID 未变，
面板供电门控恢复为 N，显示设备恢复自动挂起。用户随后确认 5 秒测试窗口内
全程黑屏。在这套配置下，采用原厂字段推导的时钟请求后，可见输出仍未恢复。

### 用户换新屏后的同配置对照

`build/m2181-new-screen-live-01/` 使用与上述黑屏试验哈希相同的冻结 RAM 包，
未新增 PPS 或 DCS 读事务。用户授权后，仅运行一次原 5 秒 `run.sh`，SETCRTC
启停和清理返回 0；初始化亮度仍为 `0x0555`。三个时钟设置接口各 53 次返回 0，
请求仍为 bit 830 MHz、pixel 138,333,334 Hz、byte 103.75 MHz、byte-interface
51.875 MHz。软件 IRQ 从空增至 CTL_0 start=1、PP_0 TX done=1、tear read pointer=3。
试验段日志未见 timeout/failed/error/panic 关键字。

boot ID 前后均为 `75284ca3-63a9-4b01-9c48-55475b6bc9b7`，结束后 panel=N、
ratelimit、两 CRTC off、MDSS/DPU auto/suspended，模块仍在 RAM。用户随后确认
全程黑屏并要求继续。旧屏故障不足以解释现象，但不能单凭换屏排除兼容性、
连接或所有硬件因素。不原样自动重跑。未刷写或操作手机存储文件系统。

### 局部彩条反馈及明确计时的基线确认

用户随后报告进入 Linux 几秒后出现过左上方、距顶部有间隔、约半屏宽的彩色
区域，之后进入 fastboot，具体对应哪次命令不确定。用户照片另有 MEIZU 标志
和已知瑕疵线；这些线不能作为测试图案证据。PPS 新代码当时只完成主机审查，
没有执行新 PPS KMS，不能把局部画面归因该开关。

恢复干净 Linux 后，按用户明确请求原样重跑一次，证据
`build/m2181-new-screen-confirm-live-01/`：boot ID
`1438c248-97e7-4844-a638-058a9b49b3bf`，原包 SHA 和无 PPS 面板已核验。
单次 5 秒提交启停成功、首帧软件计数 start1/TXdone1/tear3，收尾为 panel=N、
ratelimit、CRTC off、MDSS/DPU auto/suspended，未重启。用户随后确认本轮仍全黑，
没有看见测试图案；另报告开机 MEIZU logo 在执行显示命令后消失/变黑。
当前干净启动模块空且 MDSS 默认禁用，logo 属于固件留下的画面，不能记作主线
自绘成功。绑定时 MDSS reset 和随后 panel reset/初始化均可能打断它，但具体
熄屏命令和根因未确定。不因为这一现象原样重跑旧 skip-reset 负结果。
程序填充全屏 8 条暗色竖条，每条宽 135 像素；小块区域不是预期完整图案。

### 启用后的 DSC PPS 发包差异

`build/m2181-dsi-link-reference-01/dsi_display.c:8808` 的参考实现普通启用路径先调用
`dsi_panel_enable()`，再由 `:8817` 的 DSC 分支调用 `dsi_panel_update_pps()`。
`dsi_panel.c:212` 构造 128 字节 PPS 长包，`:2659` 将 PPS 命令集设为 LP，
`:5144` 的更新函数发送该命令集。当前 M2181 主线驱动
`drivers/gpu/drm/panel/panel-meizu-m2181.c:202` 生成 PPS 并校验原厂 `0x9e`
记录内的 89 字节前缀，初始化流程没有发送独立的标准 PPS 长包。

下一轮候选对照是在已知黑屏的 830 Mb/s 配置中，于最后一条 `0x29` 完成后发送
一次独立 LP PPS 长包，默认关闭，观察传输返回值、PP TX done 和屏幕。这里
`0x0a` 是 DSI 包类型。此前超时的 `GET_POWER_MODE` 则使用 DCS 命令字节 `0x0a`。
当前证据来自参考代码与静态命令表，实际面板对独立 PPS 的反应待测。

## 2026-11-25：原测试命令顺序复核（只读）

`build/m2181-new-screen-confirm-live-01/dmesg.txt` 将一次测试中几个不同阶段
区分开了：

- setup/overlay 激活在 uptime 641.30 秒开始；641.421951–641.443800 秒，
  `msm_mdss_reset()` 实际执行 MDSS core BCR reset。调用位于 MDSS probe/init，
  早于 KMS 测试约 91 秒，且当时面板 `allow_power=N`、CRTC 未启用。这是本次
  流程里最早确认会改显示硬件状态的操作；若画面恰在 setup 后消失，reset 是
  首要候选，但日志没有同步目视记录，不能证明它就是黑屏原因。此前单独
  skip-core-reset 对照结果为负，不自动重跑或把跳过 reset 当修复。
- `run.sh` 后来才将 `allow_power` 设为 Y 并调用 KMS。SETCRTC 于 uptime
  732.85 秒进入，之后日志确认 DSI PHY/host reset、面板电源使能、active-low
  reset 脉冲及 35 条初始化命令均完成；传输返回值成功不代表面板接受或出图。
- 五秒 hold 后，测试显式关闭 CRTC。DRM panel bridge 随后发送面板 off 命令，
  assert 面板 reset 并关闭三路面板 regulator；`run.sh` 的 EXIT trap 再将
  `allow_power` 恢复为 N。因而测试结束后持续黑屏符合脚本主动清理路径，不能
  用来定位测试开始时何时首次熄屏。
- 本轮强制 connector probe 取得固定模式；面板 `get_modes` 回调只返回静态
  mode，不调用上电/复位/DSI 命令。但这不把整个 DRM probe 声明为硬件零副作用。

结论：用户所说“执行显示命令后黑屏”仍缺少精确阶段。现有证据支持的可区分
阶段是 setup 中 MDSS BCR reset、KMS enable 中 DSI/面板初始化，以及测试 cleanup
中的明确面板关断；不应将三者合并成一个“显示命令”，也不据此诊断面板损坏。
本复核只读源码/既有日志，未执行设备操作或修改驱动。

## 2026-11-25 实机阶段对照：setup/驱动绑定后黑屏

新的分阶段试验记录在 `build/display-phase-diagnostic-01/`。直接重启后，boot ID
`92ed3cbf-3ee4-4f5b-9a43-1620eb0727a2` 起始时模块为空、`/dev/dri` 不存在；用户
确认开机 MEIZU logo 可见。只传输并核验原冻结 bundle，单独运行 `setup.sh`，返回
`BRIGHTNESS_BIND_SETUP_COMPLETE`。该脚本保持 panel `allow_power=N`，本轮没有
运行 connector probe 或 KMS/SETCRTC；用户随后报告屏幕黑。

post-setup 状态确认同一 boot ID、panel gate=N、`m2181_skip_core_reset=N`；日志
显示 MDSS core BCR reset 在 uptime 880.141740–880.163699，DRM 在 880.195591
注册且 automatic client setup gated。因此本轮把首次熄屏定位到 **setup/驱动绑定
阶段**，早于面板显式 prepare/命令表和用户态 modeset；BCR 是该阶段中已确认的
reset，但 setup 还包含供应者/overlay、DISPCC、DSI PHY 及 MDSS/DPU probe，不能
单独认定 BCR 为根因。当前不能在同一已黑屏启动周期继续 probe/KMS 来判断首次黑屏。

## 2026-11-26 进一步定位：TLMM 不熄屏，加入 suppliers 即熄屏

同一证据目录 `build/display-phase-diagnostic-01/` 保存新的独立启动周期：
boot ID `ebe73ac3-6f8b-4df6-b457-44291c16c4f2`，用户先确认 logo 亮。只加载
`tlmm.ko`（实际模块名 m2181_display_activate、overlay1/apply0）后，用户再次
确认 logo 仍亮。随后仅加载 frozen `suppliers.ko`（overlay2/apply0），用户确认
黑屏。期间未加载 DISPCC、MSM 或 panel，也未做 connector probe/KMS；黑屏后
现场仍仅这两个 helper 模块，DRM 仅 version，boot ID 未变，无新重启/刷写。

因此**首次熄屏边界前移到 suppliers probe/绑定阶段**；此前把 MDSS BCR 当最早
硬件状态改变的说法不准确，供应者 probe 本身也改硬件。本轮没有进入 MDSS/DSI
reset，故不能把此次 logo 消失归因 BCR。suppliers 内含五个节点，仍未拆分。

明确的主机代码线索：`drivers/regulator/fixed.c:195–196,299–321` 在没有
regulator-boot-on 时，对 enable GPIO 使用 GPIOD_OUT_LOW 获取/初始化。本机
三路 fixed 面板电源均 active-high（GPIO25/27/26），实读 OF 属性列表确认都没有
regulator-boot-on，且三者已经绑定 reg-fixed-voltage。因而单纯“注册供应者”
会把 enable 初始化为关电逻辑值，早于 panel prepare；panel allow_power 和
regulator_ignore_unused 不能拦住这个 probe 动作。物理电平/电压未测量，五项
尚未单独观察，不先改 GPIO、加 boot-on/always-on 或以此宣称 KMS 出图修复。
