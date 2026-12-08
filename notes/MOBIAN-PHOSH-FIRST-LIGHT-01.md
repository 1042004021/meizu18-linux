# Phosh 图形界面在 M2181 上跑起来（2026-11-26 深夜，里程碑）

## 结果

主线内核 + Debian 12 + **phosh 0.24 + phoc（wlroots）** 在手机屏幕上显示了
**带顶栏和时钟的桌面界面**（用户目视确认）。

这是在：
- 6.18.0-m2181-bringup 主线内核；
- 从 UFS 启动 systemd；
- 面板采用“接管 bootloader 初始化、不复位”的 handoff 方式；
- 120 Hz、DSC、显示链路完全由主线驱动

的条件下实现的。

## 组成与启动顺序

1. initramfs：USB gadget + UFS 模块 + 状态 overlay → 挂载 `/dev/sda22`
   → `switch_root` 到 systemd。
2. `m2181-display.service`（oneshot，WantedBy=multi-user.target）：
   分阶段加载 23 个显示相关模块（TLMM/MMSS/RPMh/三路供电保留/DISPCC/
   REFGEN/PHY/DSI/MSM/panel），面板以 `skip_panel_init=1` 交接，
   最后 `/dev/dri/card0` 就绪。
   - 注意：UFS 的 overlay 已先打开了 TLMM 并放开引脚 24–27、82、203，
     所以显示 helper 的 `tlmm.ko` 会返回 `EBUSY`，脚本已容忍。
3. `phosh-test.service`：
   ```
   Environment=LIBSEAT_BACKEND=seatd
   Environment=WLR_RENDERER=pixman
   Environment=WLR_BACKENDS=drm
   Environment=WLR_DRM_DEVICES=/dev/dri/card0
   ExecStart=/usr/bin/dbus-run-session -- /usr/bin/phoc -S -E /usr/libexec/phosh
   ```
   依赖 `seatd.service`（seatd 提供 seat，避免 logind 会话限制）。

## 已装的关键包

`phosh phoc seatd xwayland gnome-settings-daemon-common dbus kmod`

## 当前限制

- **软件渲染**（pixman），没有 GPU 加速（内核未启 Adreno，Mesa freedreno 也需要固件）。
- phosh 报大量 D-Bus 缺失：系统总线未起、无 NetworkManager、无 ModemManager、
  无 gnome-session（`org.gnome.SessionManager`），界面能显示但功能不完整。
- **没有输入设备**：触摸屏（Goodix GT9897，I²C 0x5d，GPIO30 reset / GPIO31 IRQ）
  尚未启用，只能用 SSH 操作。
- 显示依赖 bootloader 已初始化面板与供电（借用状态），休眠/唤醒未验证。

## 下一步建议

1. 起系统 D-Bus + `systemctl enable` 相关服务，减少 phosh 报错。
2. 触摸屏驱动（Goodix Berlin I²C，需 `CONFIG_TOUCHSCREEN_GOODIX_BERLIN_I2C`
   与 DT 节点）——这是“能用”的关键。
3. GPU（Adreno a6xx + 固件）以获得流畅度。
4. 把 phosh 的启动方式从测试 unit 换成正式的 `phosh-session`/greetd。
