# UFS 存储首次枚举成功（2026-11-26 深夜）

## 结果

在**已运行的 Linux**（RAM initramfs）中，通过运行时 DT overlay 使能 UFS，
**UFS 控制器与全部 LUN 枚举成功，且 USB ACM/ECM 未丢失**。

- boot ID `27740001-e58a-4d13-9d68-7a22848238f4`
- `scsi host0: ufshcd`，`/sys/class/scsi_host/host0` 存在
- `sda` 487292928 扇区（约 232 GiB，userdata）
- `sdb/sdc` 8 MiB、`sdd` 32 MiB、`sde` 6 GiB（主 GPT）、`sdf` 32 MiB
- 设备型号 `SDINFDK4-256G`

## 关键做法（与过去失败的区别）

过去把 UFS 编进内核并开机会在 0.23 秒丢 USB；后来定位到是 **TLMM 全引脚
direction 读取**导致。这次：

1. 不刷写、不改内核，**UFS 驱动以模块在 RAM 中加载**（`ufs_qcom`、
   `phy-qcom-qmp-ufs`）。
2. 用一个很小的 overlay helper 只做三件事：
   - 把 `pinctrl@f100000` 打开，并把 `gpio-reserved-ranges` 设为
     `<0 24 28 54 83 120 204 4>`，即**只放开 24–27、82、203**；
   - 把 `ufshc@1d84000`、`phy@1d87000` 状态改为 okay；
   - 不动供电、不动 reset 引脚数值。
3. 之前一次 apply 失败（`-22 Invalid overlay_fdt header`），原因是
   **libfdt 要求 DTBO 在 8 字节对齐地址**；加上 `__aligned(8)` 后 apply 返回 0。

## 已知的“借来的状态”

- `qcom-qmp-ufs-phy` 报 `vdda-phy`/`vdda-pll` 缺失，用 dummy regulator；
- `ufshcd-qcom` 报 `vdd-hba`/`vcc`/`vccq`/`vccq2` 找不到，假定已使能。

也就是说：**UFS 现在能用，是因为 bootloader 已经把这些电源打开并保持了**。
和显示一样，这属于“接管已初始化硬件”。真正的独立上电仍未实现。

## 分区表（只读，`fdisk -l`）

主 GPT 在 `sde`（逻辑扇区 4096），共 67 个分区，包含：

- `boot_a` @11（96 MiB）、`boot_b` @36
- `dtbo_a` @15、`dtbo_b` @40
- `vendor_boot_a` @23、`vendor_boot_b` @48
- `modem_a/b`、`abl_a/b`、`tz_a/b`、`dsp_a/b`、`vbmeta_a/b` 等
- `last_parti` @67：约 3.8 GiB，看起来是尾部剩余空间

`sda`（232 GiB）是 userdata 所在的大 LUN。

**以上均为只读读取，没有挂载任何分区，没有写入、格式化或擦除。**

## 下一步（未执行）

1. 只读挂载一个非用户分区做验证（例如 `vm-bootsys` 或 `last_parti`），确认可读。
2. 为 Mobian 选一个存放根文件系统的位置：
   - `last_parti`（~3.8 GiB，若确认未使用）风险最小；
   - 用户数据分区需要用户明确同意，且涉及加密与数据安全，必须单独讨论。
3. 让 UFS 在开机自动可用：把这两个模块 + overlay helper 加入启动流程，
   并确认 USB/显示不受影响。
4. 之后再考虑去掉“借来的电源”，为休眠/独立启动准备真正的 UFS 供电控制。

## 只读挂载验证成功

- 扫描分区文件系统（blkid，只读）：
  - `dsp_a`(sde9) / `dsp_b`(sde34)：ext4，LABEL=dsp
  - `sda2`：ext4（userdata LUN 上的小分区）
  - `logfs`(sde56)、`modem` 相关：vfat
  - `last_parti`(sde67)：**没有文件系统签名（空白）**
- `mount -o ro,noload /dev/sde9 /mnt/ro` 成功，挂载选项显示
  `ro,relatime,norecovery`，可见 `adsp/ cdsp/ lost+found/ sdsp/`，
  容量 59.0M（已用 41.1M），读取正常，随后 `umount` 干净卸载。

**结论：UFS 的块设备读写路径和 ext4 都是可用的。**
本次仍然没有任何写入/格式化。

## Mobian/Debian 根文件系统已写入 userdata（2026-11-26 深夜）

用户明确同意使用 userdata（“直接 userdata 吧”）。执行内容：

1. 只读确认目标：`sda22` = userdata，`start=22477632`，大小约 221 GiB；
   sda1–21（含 `super`、`persist`、`misc`、`metadata` 等）**完全未触碰**。
2. 主机用 debootstrap 构建 Debian bookworm arm64（minbase，CachyOS 主机，
   经 qemu-user-static 完成第二阶段）；`/etc/hostname=mobian`，
   root 口令设为 `mobian`，写入了基础 fstab。
3. `mke2fs -t ext4 -L mobian -d <rootfs> image 4G` 生成镜像，
   `e2fsck -fn` 通过；gzip 后 109 MB。
4. 传输到手机 RAM（31 MB/s），`gunzip -c | dd of=/dev/sda22 bs=4M`，
   `sync` 完成。
5. 验证：`blkid` 显示 `LABEL="mobian" UUID="a7940cec-..." TYPE="ext4"`；
   `mount -o ro` 看到完整根目录；`df` 显示 3.9G 容量、已用 200.5M。
6. **chroot 原生运行成功**：
   `PRETTY_NAME="Debian GNU/Linux 12 (bookworm)"`，`uname -a` 为
   `6.18.0-m2181-bringup aarch64`。

之后已 `umount`，当前未挂载任何手机分区。

### 还没做的

- 让手机**直接从 sda22 启动**：需要在 initramfs 里加载 UFS（模块 + overlay），
  挂载根分区并 `switch_root`。这需要重新打包 boot 镜像（刷 boot_a），
  或继续用 RAM 内 shell 手动 chroot。
- 根文件系统内还没有可用的串口/网络控制台（需要 getty on ttyGS0 或网络）。
- UFS 供电仍是“bootloader 已打开”的借用状态。

## 从 UFS 启动 Debian 成功（2026-11-26 深夜，里程碑）

### 关键坑：initramfs 是编进内核的

这个 shim 启动方案的注释写明：“The inner kernel forces its own built-in
RAM-only initramfs/cmdline.” 即 **initramfs 来自内核 Image 内置
（CONFIG_INITRAMFS_SOURCE），不是 boot 镜像里的 ramdisk 字段**。

第一次尝试只替换了 boot 镜像的 ramdisk 字段 → 实际启动的仍是内核内置旧 init，
表现为“启动后没有 UFS、仍是 RAM shell”。排查中一度误判为 A 槽回落 B 槽。

### 最终做法

1. 新 initramfs：加入 `phy-qcom-qmp-ufs.ko`、`ufs-qcom.ko`、`m2181_ufs2.ko`
   和新的 `/init`（加载 UFS → 等待 `/dev/sda22` → 挂载到 `/newroot`；
   失败则停留在原 RAM shell，保持可恢复）；登录改用 `/bin/mobian-shell`
   （`exec chroot /newroot /bin/bash -l`）。
2. 把 `CONFIG_INITRAMFS_SOURCE` 指向新的未压缩 cpio，重编 `Image`
   （`56c754f2e778324f7b5d374c0ee4e2eee401a6f1fbdd3eebe02cab99f8747ec9`）。
3. 用 `boot/firstboot-shim.S` 重新生成 shim（内核在 0x180000、DTB 随其后），
   以当前 boot_a 原样镜像为模板，只替换内核 payload：
   `build/mobian-boot-01/boot_a-mobian-02.img`
   （`014c2d144060e64d6facab54945bf4ce35d581e13ef34f36ba09a501105cd970`）。
4. `fastboot flash boot_a`（retry 7）→ 重启。

### 实机结果

- 启动后自动：insmod UFS → overlay → `/dev/sda22` → 挂载 → chroot。
- 串口会话直接进入 **Debian 12 bookworm**：
  `PRETTY_NAME="Debian GNU/Linux 12 (bookworm)"`，`uname -r` 为
  `6.18.0-m2181-bringup`。
- `/dev/sda22` 为根，`rw`，3.9G 容量、已用约 201M；
  手动挂上 `/proc`、`/sys` 后工具正常，`/dev/null`、`/dev/zero` 可用，
  写文件/`df` 均正常。

### 仍未做

- 没有启动 systemd（当前是 initramfs 里 chroot 到 Debian bash）。
- Debian 侧没有网络（USB ECM 只在 initramfs 配置；无 NAT、无 apt 源可用）。
- 显示栈没有随这个启动自动加载（可选）。
- UFS 供电仍是“bootloader 已打开”的借用状态。
