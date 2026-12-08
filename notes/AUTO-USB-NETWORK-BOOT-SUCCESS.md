# 自动USB网络及对齐修复：实机验证完成

新boot_b镜像SHA256：
`01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a`。
本轮已经实际刷入并重新启动，不能与最初运行时网络升级混淆。

- root串口可用，Linux 6.18.0-m2181-bringup，PID1自动创建ACM+ECM。
- 实际Kernel code起点 `0xa0200000`，旧misaligned警告消失。
- init日志0.46秒出现NETWORK_READY，手机usb0=192.168.77.2/24。
- 主机静态NetworkManager连接m2181-usb-debug，192.168.77.1/24，
  UUID=a92902bd-eb26-40bf-85d3-fb69569f0c5a，不添加默认路由。
- NM静态配置后双向ping各3包0%丢包，延迟约0.12ms。
- 1MiB文件电脑->手机RAM->电脑逐字节相同，三端SHA256均为
  `22dbd3f0e91a6d737ef7b08018fa3a4fbd5b7ea553a7ab4f4545e9c2eead0c76`。
- uptime200秒时USB configured，devices_deferred无条目。

证据在build/firstboot-usb-network-01/：boot-success.json、完整
phone-boot-verification.txt/raw、phone-nm-ping.txt、host-nm-verification.json、
transfer-phone-hash.txt/raw及回传文件。临时地址曾被默认DHCP连接撤掉，
NM修复前的丢包记录保留，不能归咎于手机USB驱动。

新成功镜像/config/manifest/验证摘要已冻结在
build/mainline-next-01/known-good-network/，旧ACM-only基线保留。
这次受控重复启动已完成，不再刷同一版或反复要求用户重新配网。
当前实例保持运行。设备树和供电占位没有改变，额外外设/存储未开启。
显示、完整供电/充电、多核、Android恢复仍未验证或未解决。
