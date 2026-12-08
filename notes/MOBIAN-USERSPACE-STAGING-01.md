# Mobian 用户空间准备（2026-11-24）

主机隔离方案见 [`MOBIAN-ISOLATED-STAGING-01.md`](MOBIAN-ISOLATED-STAGING-01.md)。
已识别需禁用的 donor 首启服务：`qbootctl` 会写槽位元数据，`droid-juicer`
可触发重启；图形启动链为 `greetd → phrog → Phosh`。方案仍是文档，未创建
新的根文件系统镜像、生成密码或启动手机上的 Mobian 服务。
另已独立核验 `build/mobian-isolated-policy-01/overlay/` 的 46 个 `/dev/null`
掩码链接、`multi-user.target` 默认目标和空 `fstab`。这是仅主机的配置层，
没有注入 donor ext4；旧启用链接的移除清单未应用，启动、USB 交接仍未验证。

## 最新主机验证完成：raw ext4 可读、e2fsck只读通过

主智能体审查 `tools/unsparse_image.py`，独立15 synthetic tests通过。
真实转换 `build/mobian-rootfs-review-01/unsparse-report.json`：
输入4221440856字节，输出5998936064字节，11468 chunks（RAW5729/FILL5739）。
此镜像header checksum为0、无CRC chunk，不能宣称有内嵌CRC验证；来源完整性
依靠签名校验过的压缩包SHA256。输出raw SHA256：
`5f1911a4d542821d596476f62f5b34d82754aaed293e2305021878fa09b34974`。

未mount，仅用debugfs/dumpe2fs读取，`e2fsck -f -n`退出0、无修复，记录于
`build/mobian-rootfs-review-01/inspection/`。ext4 volume=rootfs、state=clean，
UUID=6cad760a-7957-4d99-896d-7adf1845e68b。
`/usr/lib/os-release`确认Debian13(trixie)/13.1；dpkg库确认arm64 libc6 2.41-12、
systemd257.8、Phosh0.46.0-3、Phoc0.46.0-1、mobian-base/mobian-phosh0.5.3。
donor kernel linux-image6.12-sdm845不能用于M2181。

`/etc/os-release`为symlink，debugfs直接cat链接会报short read；改读实际
`/usr/lib/os-release`成功，不把这个工具的链接处理错误归为文件系统损坏。
`/etc/fstab`按donor UUID挂root并有x-systemd.growfs，移植必须审查，不执行
donor自动扩容。display-manager链接greetd，Phosh service有Restart=always；
未在手机启动这些服务。主机余空间约11GB，后续避免无计划再复制整rootfs。
本轮没有phone operations、挂载或写入手机数据分区。

## 目标与当前边界

用户已确定以 Mobian 为目标，授权主智能体在无人值守时持续推进；DeepSeek
承担代码实现，主智能体审查、安排任务及全部设备操作。显示成功后继续
触摸／存储／电源管理和 Debian/Mobian 用户空间，而不是把 USB shell 作为终点。

手机主线内核和 USB root 已成功；恢复 DPU OPP 后，1080×2400@60 已完成一次
5 秒的 SETCRTC 启用、面板初始化与清理，尚未目视验证输出或确认稳定性，详见
`notes/DISPLAY-HARDWARE-01.md`。UFS 尚未工作。因此不能把现成 Mobian 设备镜像直接
刷进手机，也不在此阶段挂载、格式化或写入 userdata。

## 官方材料与完整性

`https://images.mobian.org/qcom/` 提供 Mobian 13.0 ARM64 Phosh 镜像。
选取 `mobian-sdm845-phosh-13.0.tar.xz` 作为**仅用户空间抽取材料**，不是 M2181
的兼容内核、DTB 或可刷镜像。SDM845 不等于 SM8350。

保存在 `build/mobian-materials-01/`：

- 从官方 `https://repo.mobian.org/mobian.gpg` 获取镜像验证 keyring。
- 从官方镜像目录获取 SHA256 文件及 detached signature。
- `gpgv` 验证成功，签名 key fingerprint
  `782C6C58B583FE966CEE44EBF8BDAB78BEE246C2`，签名者 Mobian Images。
- 校验文件中的 tar.xz SHA256 为
  `32236dc00d75be10f6cb8077138305174452d9f129dc595b89f9df0d36b678f0`。

后台下载脚本只有下载、校验及主机文件重命名，无手机命令。完成通知后核对
`download-result.json`；不要轮询或把 `.partial` 当作已验证镜像。失败产物保留。

## 材料到位后流程

1. 在主机只读检查压缩包条目，确认是 raw rootfs image 还是 tar 根目录。
2. 只抽取用户空间，原样保存 donor 包；不得使用其 boot image、DTB、模块或
   Android 分区布局覆盖 M2181。
3. 初期采用 RAM root/overlay 或 USB 网络 NFS root，保留当前内核、内置
   initramfs 的 USB 回退。根据内存大小、rootfs 大小选择，不先写 UFS。
4. 先验证 ARM64 ELF loader、Debian init/systemd、USB shell/SSH，再安排 Phosh
   画面和输入。GPU 未启用时必须单独核对软件渲染路径，不能保证桌面性能。
5. 显示尚未可靠时，仅准备主机材料，不启动会自动 modeset 的桌面服务。
6. rootfs/init配置、服务自动启动及任何存储安装流程另行审查。充电/温控尚
   不完整，不能把此阶段当作日用手机系统。

## 恢复注意

RAM-only Linux 不会经 Android boot control 将 A/B slot 标为 successful。
多轮硬件诊断重启会耗尽启动尝试数，表现为 fastboot；本次已通过只读查询
确认这一机制，并用 `set_active a` 重置同槽启动元数据恢复。这不是 UFS
格式化，也不能被描述为完全只读操作。后台工作不应无限重启或盲切另一槽。
