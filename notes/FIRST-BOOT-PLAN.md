# M2181 首次主线启动与恢复计划（草案，未授权执行）

## 最新授权覆盖历史权限说明（2026-11-21）

用户随后授予为完成本机 bring-up 持续自主推进的权限，不再要求每阶段汇报或
重复请求授权；需要用户协助插拔、重启等设备操作时再发消息。下文及旧报告中的
“仅主机准备 / 尚未授权写入 / 需再次确认”是此前阶段的权限快照，不再代表
当前授权。授权扩大不等于技术门槛已经通过：review-01 仍不可刷，NO-GO 不变。
持久操作仍须在本地记录准确槽位、必要分区、哈希、恢复材料及停止条件；不把
这一授权扩张为与任务无关的数据擦除、重锁或 bootloader 修改。当前未进行写入。

更新：2026-11-21。**结论：NO-GO，目前不能按本文件启动手机。**
本文件不是刷机脚本，也不授权 reboot、download、boot、continue、OEM 命令、
切槽或分区写入。当前工作只读取主机本地文件。

### 用户后续确认与当前连接检查

用户随后明确允许主机侧准备 boot/vendor_boot 候选和刷写方案，实际刷写前仍需
列明槽位、分区、命令并再次确认。草案在 `notes/BOOT-VENDOR-WRITE-REVIEW.md`；
第一版布局候选在 `build/boot-candidates-v3-review-01/`，不可直接刷入。

用户确认已验证强制重启、按键进入 bootloader fastboot 和原厂 recovery，
并表示接受必要时采用 9008 线刷的风险。按键恢复验证视为用户报告已完成，
不再反复要求确认。未据此推定已有可用的签名 programmer、EDL 授权或完整
刷机包，也未将其视为对任意分区写入、切槽、清数据或修改 AVB 的授权。

本轮只读连接检查：ADB 序列号与历史设备一致，型号 MEIZU 18，当前 `_b`，
`sys.boot_completed=1`，`ro.boot.flash.locked=0`，DTB 索引 2，DTBO 索引 7；
fastboot 设备列表为空。未重启或向手机下载镜像。此前“只读取主机本地文件”
描述适用于计划编写阶段；这次新增检查仅执行 ADB 属性读取与设备枚举。

## 1. 首启目标与非目标

- 目标：Linux 6.18.0-m2181-bringup → RAM-only initramfs → USB ACM root shell，
  成功后再验证 ECM 网络。
- 黑屏不直接算失败：当前未启用显示。出现 USB 设备也不直接算成功：必须取得
  shell 中的内核版本和设备树 model，排除仍在 Android/bootloader 的情况。
- 不启动 Docker，不挂载手机存储，不启用 UFS、GPU、显示或 remoteproc。
- initramfs 的 USB 串口是无认证 root，仅连接可信主机；不启动网络登录服务。

## 2. 启动路线决策

| 路线 | 已有证据 | 当前决定 |
| --- | --- | --- |
| bootloader 临时 RAM 启动 | 未确认入口；匹配固件 36 个观察到的注册中没有 boot | 不发送试探命令或下载镜像 |
| 下载后使用 continue | continue 回调构造启动上下文，再调用共同启动代码；没有证明它消费下载镜像 | 不能当作临时启动替代方案 |
| v3 boot 只换 kernel | 所检查的正常路径从 vendor_boot 取 DTB | 不认为能传递主线 DTB |
| Image 后拼接 DTB | 所检查路径没有建立这种传递方式，其他路径也未穷尽 | 不打包试运气 |
| 写 boot/vendor_boot/DTBO 或切槽 | 需要不同的恢复和授权范围，当前未满足 | 不执行，也不默认备用槽安全 |

**停止条件：**如果找不到可用的非持久路线，应明确报告它与“不写分区”的冲突。
不能以解锁状态、双槽 successful、有 OTA 镜像为理由直接改走持久写入。
不尝试绕过权限、安装 root、修改 AVB 或使用未经核实的 EDL/firehose。

## 3. 进入实机测试前必须逐项补齐

- [ ] 明确实际启动入口、镜像格式、DTB 选择及传递方法，并区分 OTA 静态证据和手机实测。
- [ ] 明确该路线如何对自定义 DTB 的 RAM 节点执行 fixup，以及 Image 运行时空间的安置。
      不从零填充 memory/reg、fastboot 最大下载量或其他手机推测 RAM。
- [ ] 审阅 PMIC 父级供电及 USB Type-C 外设角色安全性；当前依赖固件初始状态仍是风险。
- [x] 用户报告已验证强制重启和按键进入 bootloader/recovery。
      具体按键组合和耗时未记录，不在这里猜测，也不重复要求验证。
- [ ] 用户确认重要数据已备份，并接受本次实验范围和残余风险。
- [ ] 临近测试时，经单独授权重新确认连接的是 M2181、槽位和启动状态；
      2026-11-19 的记录不是当前状态。
- [ ] 列明准确操作、每一步停止条件、时间上限和返回原厂系统的路径，取得明确授权。

### 如果未来考虑持久写入，还需额外满足

- 明确准确分区和槽位，说明为什么每个写入都必需；不能自动扩大至 vbmeta、
  DTBO、vendor_boot、bootloader 或 userdata。
- 确认可用的恢复工具、协议、写回权限及设备模式，不能等失败后再寻找。
- 为每个拟修改分区准备兼容的恢复镜像并校验哈希；说明镜像来源及版本匹配依据。
  OTA 提取的 stock 镜像是恢复候选，**不是手机当前分区的读回备份**。
- 审阅 AVB、rollback index、槽位元数据及启动失败计数带来的影响；不为试验默认关闭验证。
- 明确另一槽的实际可启动性及共享组件依赖；getvar 的 successful 不是恢复保证。
- 先提出逐项恢复方案、失败升级路径和数据风险，再获取单独的写入/切槽授权。

## 4. 主机侧材料核对（不操作手机）

已编译的 USB 配置优先用于首启，Docker 配置不作为首轮测试对象。
`build/usb-artifacts.json` 保存配对材料和哈希；部分阻塞描述是历史记录，
不得据此把 readiness 改成 true。用以下只读命令复查当前产物：

```sh
sha256sum -c build/kernel-usb/Image.sha256
python3 tools/audit_abl_bootflow.py --out /tmp/opencode/m2181-bootflow-preflight.json
python3 tools/audit_abl_followup.py --out /tmp/opencode/m2181-ram-preflight.json
python3 -m unittest discover -s tests -v
```

本次核对还应检查 manifest 中**所有**文件，而不只是 Image；核对报告可由
`tools/check_first_boot.py` 生成。它不会联系手机，材料通过也不会解除硬件门槛：

```sh
python3 tools/check_first_boot.py --out /tmp/opencode/m2181-first-boot-preflight.json
```

## 5. 条件满足并获授权后的测试顺序（现在不执行）

1. 主机开始记录 USB 内核日志、时间戳和串口输出；为此次尝试建立独立记录，
   不覆盖已有原厂证据。串口端口按本次枚举确认，不硬编码 ttyACM0。
2. 仅执行预先审阅的启动操作。USB gadget 标识预期为 `1d6b:0104`，
   serial 为 `m2181-mainline-debug`；这些不是成功判据或唯一设备身份。
3. **建议观测上限为 90 秒，需测试前确认。** `/init` 等待 UDC 最多约 30 秒，
   但这不是内核启动时长保证。无输出时不重复下载、不连续重启、不转刷分区。
4. 若取得 shell，只读采集以下信息并保存到主机串口记录中，不重定向到手机存储：

   ```sh
   uname -a
   cat /proc/version
   tr '\000' '\n' < /sys/firmware/devicetree/base/model
   cat /proc/cmdline
   cat /proc/iomem
   cat /proc/mounts
   ls /sys/class/udc
   ip addr show
   dmesg
   ```

   预期 model 为 `Meizu 18 (M2181), experimental USB bring-up`。
   `/proc/iomem` 是启动后佐证，不能替代启动前的 RAM/镜像安置审查。
5. 串口稳定后才考虑 ECM：手机预期 `192.168.77.2/24`，主机候选地址
   `192.168.77.1/24`。先检查主机路由冲突并确认本次 USB 网卡，不自动改系统网络；
   网络配置另行确认后只做连通性测试，不连接外网。
6. 采集结束即按已确认的退出路径返回原厂系统，重新确认槽位和
   `sys.boot_completed=1`。不假定 initramfs 中的软件 reboot 一定可用。

## 6. 异常与停止规则

| 现象 | 处理 |
| --- | --- |
| 只有黑屏、无 USB | 记为无观测结果，不猜是 DTB、RAM 或 USB 某项；到时限后走已验证退出路径 |
| 出现 panic/循环复位/USB 反复断连 | 保存记录并停止；不现场扩大改动 |
| 原厂 Android 启动了 | 不算主线成功；记录实际启动链表现并停止本轮 |
| 意外发热、气味、供电异常 | 立即停止实验、断开外部供电；硬件安全优先，不继续采日志 |
| 不能回到 bootloader/recovery/原厂系统 | 使用事先审阅的恢复路径；未批准的刷写、擦除和 EDL 不作为临时救场步骤 |

`panic=0` 可能使 panic 后一直停住；因此手动恢复方式必须先验证。
ramoops 虽保留了地址，重启后的内容是否保存和能否读取都未验证，不能依赖它救日志。
