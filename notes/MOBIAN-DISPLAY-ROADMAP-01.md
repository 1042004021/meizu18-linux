# Mobian 显示路线与当前状态（2026-11-26 收尾）

## 已验证可重复的显示路径

**冷启动 → `display-up.sh`（分阶段加载）→ `display-frames.sh`（连续 6 帧）→ 稳定纯红。**

- 两次独立冷启动均成功，用户确认红色持续保持。
- boot ID 示例 `cb55e028-4488-477f-b980-90c2e3b2b7a3`，23 模块、taint 4096、无故障。
- 120 Hz、1460 Mb/s/lane、DSC 开启；面板保持 bootloader 初始化，不复位、不断电。

产物：
- `build/display-mobian-01/mobian-display.tar`（32 文件，含模块、工具、两个脚本）；
- `notes/DISPLAY-FIRST-STABLE-OUTPUT-01.md`（首次成功记录）；
- `build/display-multiframe-01/result.json`（二分与多帧结论）。

## 已知限制（挡在 Mobian 前面的）

1. **面板不能由我们重新上电/复位**：一旦断电或复位，DDIC 不再接受我们的初始化，
   画面回不来。原因是上电/复位时序或实际电源替身接线，尚未验证。
   - 影响：suspend/resume、面板掉电恢复、无 bootloader 初始化时都无法点屏。
2. **显示依赖 bootloader 预初始化**：这是“连续画面接管”，需要在启动早期加载模块，
   目前是手动执行。
3. **尚未做的 Mobian 基础**：UFS 存储、文件系统、用户空间开机、充电/温度策略。
   目前只有 RAM initramfs。

## 建议顺序（下一步）

1. **把显示拉起自动化**：在 initramfs 的 init 脚本里加入同样的分阶段加载和首帧推送，
   让每次启动自动出画面。纯脚本改动，可先主机验证。
2. **修面板上电/复位**：
   - 核对三路电源替身与实际引脚（现在软件显示 enabled、电压 1.8/1.8/3.0 V，但未物理验证）；
   - 复位脉冲长度/电平与复位后稳定时间；
   - 是否需要“先复位面板再初始化 DSI 主机”的顺序。
3. **UFS 存储接入**：只读挂载先行，为 Mobian 根文件系统做准备。
4. 用户空间：把 RAM 里的 Alpine 经验扩展成 Debian/Mobian 最小系统。

## 每次重启的注意事项

A 槽重试会耗尽并回 fastboot（Linux 不标记 slot successful）。恢复方式：
`fastboot set_active a` → `fastboot reboot`，然后重新授予 `/dev/ttyACM0` 的 ACL。
这不是故障，是既有已知行为。
