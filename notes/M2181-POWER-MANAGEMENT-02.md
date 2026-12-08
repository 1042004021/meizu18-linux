# M2181 电源管理续接：电池采样与桌面电量（2026-11-27）

## 本轮结果

- 用户要求继续电源管理；在说明旧模块不能安全热卸载后，用户明确同意一次正常重启。
- 未刷写任何 boot 分区、未切槽、未卸载运行中的旧电池驱动，也未改变充电电压、电流或 ADSP 状态。
- `bat1` 镜像保持不变。修订的 `m2181_battery` **0.2** 已经从根文件系统自动加载。
- 安装 UPower 后，用户明确确认手机桌面的电池图标/电量显示正常。
- 本轮完成的是**诊断性电池电压和估算电量接入**，不是完整充电管理或真实 SoC 支持。

证据目录：`build/power-management-resume-20261127-021156/`。

## 续接现场与旧模块问题

最初 SSH 已恢复，boot ID `37963c15-2c83-48d4-9dc2-001023cee504`，uptime 约 133 秒。
`/dev/sde11` 的 SHA256 与 `boot_a-bat1.img` 相同。Phosh active，taint 4096。
直接读取 ADC7 电池通道得到 **4296408 µV**，但旧电池模块仍上报 **0 µV / 0%**、
硬编码 `HEALTH=Good`。手机磁盘模块 SHA256 为
`a946c093b75574df2dee4001d21aa4024b086d0240ed392c17976ebeeff3555c`，
不是上一交接记录的主机修订版。这说明此前持久化更新未完整生效；不能把旧 SSH 超时
简单认定为驱动采样故障或系统死机，具体超时原因仍未定位。

旧模块已同时保存在主机证据目录 `m2181_battery.ko.phone-before` 和手机
`/root/m2181-power-backups/20261127-021156/m2181_battery.ko`，不要热加载回旧模块。
主机改前源码与模块分别保存在 `*.host-before`。

## 驱动修订

源码：`build/battery/m2181_battery.c`，模块：同目录 `m2181_battery.ko`。

1. IIO 返回值按 `ret < 0` 判断错误，接受非负成功返回。此树 ADC7 processed 路径
   返回 `IIO_VAL_INT`，此电压通道的实际 processed 值为微伏。
2. 电压仅接受 2–5 V 的诊断性宽范围；用于排除 0、错误单位和明显异常值，
   **不是电芯充放电保护阈值**。电压表及其粗略估算方法保持原样，没有假称已校准。
3. 用 mutex 保护有效标记和缓存值。首次采样失败或后续采样失败时，电压/电量属性
   返回 `-ENODATA`，不再向用户态暴露伪造的 0 或把旧缓存冒充当前有效测量。
4. 充电状态与电池健康都返回 Unknown，不假造真实状态。
5. 删除会从未设置的 platform drvdata 取指针的 `.remove`，使用实际内核
   `devm_delayed_work_autocancel()`，在 power supply 与 IIO 资源释放前取消轮询。
6. 轮询放入 `system_freezable_wq`；初次延时 1 秒，后续 10 秒。
   **未据此宣称整机挂起/恢复可用**；显示仍依赖 bootloader handoff。
7. 模块标记 `version=0.2`，说明文字明确 capacity 是 voltage-based estimate。

新版 SHA256：`826b3f812e9d23230304dcd095304ed9c843c975a62ff771174eca7509753e41`。

## 主机验证与部署

- 新增 `tests/test_m2181_battery.py` 和 `tests/m2181_battery_host.c`。
  编译实际驱动源码及实际 `devm-helpers.h`，外部接口采用 host mock。
- **16 项 ASan/UBSan 测试通过**：IIO 返回 0/1、错误、异常电压、失败后恢复、
  初次注册前取样、容量表单调与边界、Unknown 状态、probe 各失败路径、
  freezable 队列和 devres 取消顺序。没有把这些 mock 测试当作实际挂起或热卸载验证。
- 首次测试运行因测试桩未使用的 inline 函数触发 `-Werror`，调整测试桩编译选项后
  通过；没有为此放宽生产模块的构建检查。
- ARM64 `W=1 modules` 构建通过，checkpatch **0 errors / 0 warnings**。
- 内核 `.config`、`Module.symvers`、`Image` 与改前 SHA256 均相同。
- 部署脚本 `install-battery-v2.sh` 校验 boot ID、boot 镜像和新旧模块哈希，
  先备份，后同目录原子替换，只执行 `depmod`，不操作内存中的旧驱动。
- 经用户同意后只请求一次 `systemctl reboot --no-block`，再以只读 SSH 查询确认新启动。

只复现本轮主机测试：

```sh
python3 -m unittest discover -s tests -p test_m2181_battery.py -v
```

不要重跑已经执行完毕的部署脚本，它的一次性旧哈希/目录门控会拒绝重跑。

## 重启后验证

新 boot ID：`fac43258-9626-4a5c-8816-9e06f3113f30`。

- `/sys/module/m2181_battery/version` 为 `0.2`，证明新版实际自动加载，不只是磁盘文件更新。
- 初次读到 4341759 µV / 100%，之后为 4299522、4297575、4296408 µV / 95%。
  动态变化表明缓存得到周期更新，也说明不应把短期电压估值当作精确 SoC 或“已充满”。
- 最后 uptime 约 242 秒、taint 4096；Phosh 与 UPower active，systemd failed units 为 0。
- 最后完整 dmesg 815033 bytes，SHA256
  `e2badb72ad3fbfaeab153b85c960e83a42bf0d9700a5de15c1e0e2582cae9446`。
  与 `result.json` 一致；无匹配的 BUG/Oops/panic/lockup/stall。
  仍有原有 UFS overlay removal memory-leak 提示，未将其误报为本轮新内核故障。
- `boot_a` 实读 SHA256 仍为
  `2f6060a35c35b1d53be8361290528767db351470470cacfa3a994278e75fa1cf`。

## UPower 与桌面

原来只有 `libupower-glib3`，没有 UPower daemon/命令。
根据手机 APT 索引下载 `upower 0.99.20-2 arm64`，77620 bytes，SHA256
`ba4b8d9f67b6ce8440317c24d4320664c4e004ab8996949ebb3717f20d41dde5`。
主机下载和手机安装前均验证哈希，只新增这一个软件包，没有改 APT TLS 校验或全系统升级。

UPower 的 `battery_battery` 已读取约 4.296 V / 95%，实际电池 `state=unknown`。
`DisplayDevice` 汇总为 95%，用户确认桌面显示正常，没有重启 Phosh 或显示驱动。

**易误读的限制：**

- 汇总 `DisplayDevice state=discharging` / `on-battery=yes` 是缺少 charger 电源对象时的
  用户态推断，不能证明没有 USB 充电。
- `capacity:100%` 是 UPower 在缺少设计/满充能量信息时显示的值，不是实测健康度；
  能量、功率的 0 也不是已测得的零功耗。
- 真实 SoC、电流、温度、充电中/充满、设计容量和电池健康尚未获得。
- UPower 默认报告 `critical-action=PowerOff`。未修改其默认策略，也未运行低电量/
  自动关机测试。当前估值不可作为已验证的低电量保护或无人值守长测依据。

## RTC 与后续顺序

`rtc0` 的 since_epoch 在 uptime 238.67→241.68 秒期间从 102470 增至 102473，
可确认计数在走；目前启动日历仍是 1970-01-02，**未校准、不保证跨掉电保持或闹钟唤醒**。
本轮没有写 RTC、修改 PMIC 寄存器或测试整机休眠。

下一独立重点是 ADSP 真实充电遥测，不是继续调这张电压表：

1. 已找回 `build/phone-adsp-service-01/firmware/` 的原厂读回备份，29 个文件
   与原 manifest 的大小及 SHA256 全部重新匹配。
2. `build/adsp-service-staging-01/firmware-review/firmware-only-review.cpio.gz` 也存在。
   旧审查只证明格式/装载范围/服务定位资料相容，不证明 PAS 认证或主线启动成功。
3. 先审查当前实际内核配置、DT 的 PAS/SMEM/SMP2P/IPCC/GLINK/QRTR/PDR 依赖和
   电源域交接，再决定独立可回退试验；不得直接把禁用态审阅 DTB 刷入。
4. 继续保留显示/触摸/GPU/120 Hz 工作基线；不盲目改 charger 限流/电压，不测试
   未恢复面板初始化支持下的整机睡眠。
