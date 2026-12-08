# 关机后 fastboot 恢复记录（2026-11-26 夜）

## 经过

1. 用户要求关机。经只读预检（root shell、仅 RAM/虚拟挂载、panel allow_power=N、
   两 CRTC off、无内核故障）后，单次执行 `/bin/busybox poweroff -f`。
   返回帧显示 BEGIN 与 CALL 标记，随后串口 EOF、USB 设备消失，
   `/dev/ttyACM0` 不存在；关机返回标记未出现。**电气断电未直接测量**，
   只能确认关机命令已到达且 USB 断开。未重试。证据 `build/phone-poweroff-01/`。
2. 之后用户再次开机，设备进入 **fastboot**（USB `18d1:d00d`，序列号
   `181QGFYJ226PW`），而不是 Linux。
3. 只读核对：`current-slot=a`、`slot-successful:a=no`、`slot-unbootable:a=yes`、
   `slot-retry-count:a=0`、`fastboot-reason=avb`、`unlocked=yes`、`product=M2181`。
   这与既有记录一致：主线 Linux 从不把槽标记为成功，固件耗尽 A 槽重试后回退
   fastboot。证据 `build/phone-fastboot-check-01/getvar-01.txt`。
4. 按既有已验证流程，仅 `fastboot set_active a` 重置**同一槽**启动尝试元数据：
   之后 `unbootable:a=no`、`retry-count:a=7`、`current-slot=a`。
   未刷写任何分区、未切 B 槽、未改 AVB。证据 `set-active-01.txt`。
5. `fastboot reboot` 后 USB 重新枚举为 `1d6b:0104` 复合设备，`ttyACM0` 出现，
   `192.168.77.2` ping 通。证据 `reboot-01.txt`。
6. 新串口节点 ACL 丢失，经一次 GUI askpass 仅 `setfacl -m u:elder:rw /dev/ttyACM0`，
   密码未进入聊天、文件或日志。

## 恢复后的实际状态（只读）

- 新 boot ID `fdd4e8be-4447-4d10-abe5-f6bccd4d60d3`，uptime 68 秒左右；
  `6.18.0-m2181-bringup`，root shell。
- **0 个模块**，taint 0；`/run/client` 不存在；`/sys/module/panel_meizu_m2181` 不存在；
  `/sys/class/drm` 只有 `version`；MDSS/DSI/PHY platform 设备未创建。
- 挂载仅 rootfs/proc/sysfs/devtmpfs/tmpfs/devpts/debugfs/configfs。
- 证据 `build/phone-reboot-check-01/state-01.txt`。

**结论：RAM 中的驱动、脚本与一次性 latch 全部随关机消失，符合预期。**
此前所有实验证据已保存在主机，不受影响。日志类结论不变，但当前不是旧现场，
任何后续测试都必须从本次干净启动重新开始，不能沿用旧模块或 latch 假设。
