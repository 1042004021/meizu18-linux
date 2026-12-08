# VDDIO takeover 单变量对照

## 已有边界

- `build/display-supplier-split-01/live/plan.json`：同一次启动中，用户确认干净 logo、TLMM、MMSS/NoC、RPMh 后均仍亮；单独启用 VDDIO fixed regulator 后首次黑屏。未启用 VDDR、VCI、MSM、DSI 或 panel，也未做 KMS。
- `live/vddio-load.txt` 显示 `/regulator-panel-vddio` 绑定 `reg-fixed-voltage`；GPIO25 的 TLMM 诊断日志在该次 overlay 后出现。
- `sources/linux-6.18/drivers/regulator/fixed.c`：`regulator-boot-on` 令 `config->enabled_at_boot=true`，随后 enable GPIO 以 `GPIOD_OUT_HIGH` 获取。原节点为 active-high。物理电压/引脚电平没有测量，所以这仍是由源码推导的假设，不是已测电气事实。

## 本次对照包

构建目录：`build/display-vddio-preserve-01/`

- 唯一变量：相对前轮 VDDIO status-only overlay，在 `/regulator-panel-vddio` 加一个空布尔属性 `regulator-boot-on`；没有加 `regulator-always-on`，没有改 GPIO、其他 regulator、时序或显示驱动。
- base FDT SHA256：`75b14350864bc837459ef9d479bd8003bfbfcf43a9b8b790065071049e7ac6f5`。
- 前轮拆分包 SHA256：`ebc47f6e601af716087e77783347cc41687795a1f937b96369c555c37f1bbd4b`。
- 新 RAM 包 `vddio-preserve-ram.tar` SHA256：`a947393554605646ee1eb5f52392a74d63533ddbe5a225c06db9366b3ae54a86`。
- 只替换 VDDIO helper；TLMM、MMSS、RPMh、VDDR、VCI 模块从前轮已核验包原字节复制。基线的 VDDIO 模块不放入新包，避免误加载。
- 完整合并 FDT 比较及 reservation-map 检查通过； helper C 与前轮哈希相同；模块为 AArch64，vermagic 正确，未定义符号集合匹配；Image、`.config`、`Module.symvers` 哈希均未变化。`tests/test_display_activation.py` 6 项通过。
- 生成报告：`build/display-vddio-preserve-01/report.json`。仅做主机生成/审计，没有在生成阶段访问手机或测量 GPIO。

## 实机试验状态

对照尚待实机执行。当前连接的手机仍处于前轮黑屏启动周期（boot ID `5be1d53f-282c-4caa-9e7d-8bebb2bf277c`，VDDIO 原试验模块仍在 RAM），因此需先做一个干净重启。之后只在每一步收到目视确认后继续：logo baseline → TLMM → MMSS → RPMh → `vddio-preserve.ko`。若加 boot-on 后仍亮，才进入原有分阶段顺序 VDDR、再 VCI；第一次黑屏立即停止。该对照只检验是否避免接管时的 GPIO 低初始化，不等同于屏幕驱动或 KMS 点亮验证。

计划不刷写、不切槽、不访问手机数据文件系统，不运行 connector probe/KMS，也不将软件 regulator 状态冒充实际引脚电压。

## 2026-11-26 实机对照与分阶段验证

- 已从旧 VDDIO 黑屏启动周期发送一次 `busybox reboot -f`；USB gadget 重新枚举，主机到 `192.168.77.2` 的 ping 正常。
- USB 重枚举后 `/dev/ttyACM0` ACL 未保留，当前用户无串口读写权限。`sudo -n setfacl` 因需要密码而未执行成功；没有尝试其他权限绕过方式。
- 恢复串口 ACL 后，新启动 ID 为 `8e652590-68ba-4856-b667-ce2303566933`，uptime 203.10 秒，模块为空，`/run/client` 不存在；用户确认 MEIZU logo 可见。
- RAM 包在手机端 SHA256 校验通过，解包清单包含 `vddio-preserve.ko` 而无旧版 `vddio.ko`。
- TLMM overlay1/apply0；GPIO24/25/26/27/82 direction reads 完成；用户确认 logo 仍可见。
- MMSS/NoC overlay2/apply0；`qnoc-sm8350` 已绑定；用户确认 logo 仍可见。
- RPMh overlay3/apply0；`qcom-rpmh-regulator` 已绑定，L5/L6 regulator 注册完成；用户确认 logo 仍可见。
- 对照 VDDIO overlay4/apply0；实机 DT 中 `regulator-boot-on` 存在，`reg-fixed-voltage` 已绑定；用户确认 logo 仍可见。由 fixed regulator 源码，预计 probe 时 GPIO 以逻辑高初始化；实际 GPIO 电压仍未测量。
- VDDIO 的 status-only 原试验曾在相同此前阶段后首次黑屏；本轮唯一新 DT 属性是 `regulator-boot-on`，因此结果支持“避免 fixed-regulator takeover 时把 VDDIO enable 初始化为低”这一假设，但不证明 GPIO25 实际电压、面板电源规格全部正确，也不代表完整显示链路点亮。
- 继续既定分阶段验证时，仅启用 VDDR（`build/display-vddio-preserve-01/vddr-load.txt`）：overlay5/apply0，`reg-fixed-voltage` 绑定，GPIO27 direction-read 日志出现；用户随即报告黑屏。因此按预案立即停止，没有启用 VCI，也没有 probe DISPCC/MSM/DSI/panel、connector/KMS 或尝试恢复。
- 目前实验只把新一轮首次黑屏定位到 **VDDR 节点启用阶段**；不能单凭时序断定实际 GPIO27 电压或面板 rail 状态。VDDIO `regulator-boot-on` 对照在 VDDR 前保持了 logo 可见，支持 VDDIO handoff 假设；VDDR 尚无 boot-on 单变量对照。
- 当前结果摘要：fresh baseline、TLMM、MMSS、RPMh、VDDIO+boot-on 均用户确认可见；VDDR 激活后用户确认黑屏；VCI/显示链路各阶段未执行。所有物理 GPIO/rail 电压仍未测量。
