# 自动 USB 网络及加载对齐候选

用户在完成首启/运行时ECM验证后同意继续。新候选已准备，尚未刷入。
当前手机仍为成功USB-deps内核运行实例，ACM+ECM在RAM中启用，网络验证通过。

- 新目录 build/firstboot-usb-network-01/，独立kernel-usb-network-01构建成功。
- boot_b-usb-network-01.img SHA256：
  01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a
- DTB逐字节等于已成功USB-deps版，不改硬件节点、供应者或供电占位。
- init-usb-log可选调用内置enable-usb-network.sh，保留ACM后添加ECM；失败
  尝试回退ACM-only。BusyBox兼容修正已加入。网络地址192.168.77.2/24。
- 内核运行大小从实际Image header读取，41877504，DTB位于runtime之后。
  实际嵌入config/initramfs与输入一致，AOSP独立解包kernel一致。
- 实机原kernel code起点a0280000、原inner offset200000，条件推导外层
  ABL加载基址a0080000。新inner offset180000，若外层基址相同则kernel
  text应到a0200000（2MiB对齐）。这是条件预测，必须新启动后读iomem和
  dmesg核实，不能预先声称对齐修复已实测成功。
- boot/firstboot-shim.S新INNER_IMAGE_OFFSET宏默认不影响旧布局，旧镜像
  已在build/mainline-next-01/known-good/冻结，不能覆盖。

下一步需用户进入fastboot，核对b/unlocked后仅刷boot_b并reboot，立即返回，
不运行主机长等待脚本。新枚举后检查ACM+ECM、重新授主机tty ACL（可能丢失）、
验证uname/标记/网络/对齐警告。主机sudo授权只限此前网卡/ACL配置；必要时
按用户要求用GTK askpass（/tmp/opencode/m2181-host-network-askpass.py）。
不扩大到其他分区，不启用存储或外设，不把当前成功实例与新启动混淆。

## 已实际启动，串口/自动网络/对齐修正通过

用户确认fastboot后只刷上述boot_b、reboot明确OKAY，无切槽。新枚举后
ACM与ECM自动出现，串口实读uname/root/完整dmesg。uptime从90秒到119秒，
Kernel code实际起点a0200000，旧misaligned警告消失。日志确认0.46秒内
ACM+ECM bound及NETWORK_READY，手机usb0=192.168.77.2/24，deferred无条目。
证据phone-boot-verification.txt及raw、phone-network-recheck.txt。

主机经GTK askpass恢复临时地址和串口ACL后，首次ping各3包只通2包；复查
变100%丢包，但手机串口仍正常。主机ip addr发现192.168.77.1被撤掉，nmcli
显示默认“有线连接2”在DHCP取地址，非已确认的手机网络故障。
现等待GTK askpass授权创建专用NetworkManager连接m2181-usb-debug：
绑定现有USB网卡/MAC，192.168.77.1/24、never-default、IPv6 link-local、
自动连接优先级100，不修改其他网卡/默认路由。后台shell
sh_201755d32001lN7whOglPoP5Kh，等待通知后继续双向ping/必要数据验证，
不要重复创建profile或重复刷本版本。当前成功运行实例保留。
