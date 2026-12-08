# 真机 root 与启动链只读回读（2026-11-21）

用户允许 Shell 超级用户请求后，实测：

```text
uid=0(root) gid=0(root) groups=0(root) context=u:r:magisk:s0
```

本次没有重启、切槽或写入手机分区。全部证据在
`build/phone-root-readback-01/`，manifest 对每个二进制文件记录设备端读取前、
本地文件和设备端读取后的 SHA256，一致后才登记。

## 1. 已取得实际分区备份

| 回读件 | 大小 bytes | 核对结果 |
| --- | ---: | --- |
| `abl_a.img` | 1048576 | 与 B 槽不同；保留原样，未修改 |
| `abl_b.img` | 1048576 | OTA ABL 的 167936 字节前缀完全一致，其余全零 |
| `boot_b-magisk.img` | 100663296 | 与刚刷入的补丁镜像逐 hash 一致 |
| `vendor_boot_b.img` | 100663296 | 与对应 OTA 镜像完整一致 |
| `dtbo_b.img` | 25165824 | 与对应 OTA 镜像完整一致 |
| `vbmeta_b.img` | 65536 | 与 OTA 的 8192 字节前缀一致，其余全零 |

注意：`boot_b-magisk.img` 是 **root 安装后的实际分区回读**，不是 root 前的
原厂 boot 备份；原厂 boot 仍是先前核对版本的 OTA 提取件。

## 2. 活动槽 ABL 身份已核对

活动槽仍为 B。对实际 `abl_b.img` 从 `0x3078` 做有输出/内存上限的
LZMA_ALONE 解压，确认 stream EOF 和 487624 字节输出，再取 offset 184、
length 487424 的 EFI：

```text
187ade1e95342cae4334b6a860e28b8761ed92bd121037af5c59a34007aa4f92
```

**与此前主机静态分析/Unicorn 使用的 EFI 完全匹配。**
独立输出为 `active-LinuxLoader.efi`，结果记入 `first-comparison.json`。
因此“活动槽已安装 ABL 身份未核对”这一门槛现在已经解除。
这不等于对启动路径做了执行追踪，也不能推广到不同的 A 槽 ABL。

## 3. 实际运行中的 FDT

已读取 `/sys/firmware/fdt`，661200 字节，SHA256：
`2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446`。
根节点 address/size cells 均为 2，实际 `/memory/reg` 按原顺序为：

| address | size | end-exclusive |
| --- | --- | --- |
| `0x80000000` | `0x39700000` | `0xb9700000` |
| `0xc0000000` | `0x1c0000000` | `0x280000000` |
| `0xb9d00000` | `0x1e00000` | `0xbbb00000` |

这是**本次原厂内核/Magisk 启动所见的实际 FDT RAM 描述**，不再是此前研究
人为给定的两个假设范围。但它不是 ABL RAM protocol 的原始响应，不能据此
断言协议原始返回条数、顺序或所有引导阶段转换都已恢复。

root properties 的实际 bytes、reserve-map bytes 均保留在 comparison。
额外只读保存 `/proc/iomem`、`/proc/cmdline`、`/proc/bootconfig`、当前 kernel
dmesg、SoC sysfs、电池基线及 pstore 文件清单。SoC sysfs 报告 soc_id=415、
revision=2.1、platform_version=65536、foundry_id=3；不将这些自动等同于
所有 ABL getter 或伪造 PMIC 数据。

## 4. 对后续工作的影响

- 现在已有活动槽 ABL 的精确源身份和实机 live FDT，后续优先用这些实测证据
  验证启动输入，不再把假设范围当成唯一可用数据。
- root、原厂系统成功启动和读取分区，不等于 mainline Linux 已经启动。
- 完整动态 fixup/placement、真实协议响应、临时启动入口、独立恢复流程以及
  主线 PMIC/供电/Type-C 安全仍需验证；review-01 未变为可刷。

采集时首次组合 shell 命令的 quoting 使部分 blockdev 查询在普通 shell 执行，
得到 Permission denied；更正为完整引用的单条 `su -c` 后成功。没有改权限或
绕过 SELinux。比较报告首次 JSON 序列化因 reserve-map bytes 失败，改为 hex
后写入；原始二进制回读和 manifest 未覆盖。
