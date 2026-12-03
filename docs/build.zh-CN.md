# 魅族 18 构建手册

[English](build.md) · [项目首页](../README.zh-CN.md) · [Fastboot 刷入与回滚](flash.zh-CN.md)

## 准备源码

内核基线为 Linux v6.18。归档来源与 SHA-256 见 `kernel/upstream.json`。开发补丁包含一些晚于日用镜像的实验改动。

准备 Git、Python 3 和 `local/linux-6.18.tar.xz`，在仓库根目录运行以下命令。使用全新解压的源码树。

```sh
printf '%s  %s\n' \
    9106a4605da9e31ff17659d958782b815f9591ab308d03b0ee21aad6c7dced4b \
    local/linux-6.18.tar.xz | sha256sum -c -
mkdir -p sources
tar -xJf local/linux-6.18.tar.xz -C sources
git -C sources/linux-6.18 apply --check "$PWD/kernel/patches/0001-m2181-development-tree.patch"
git -C sources/linux-6.18 apply "$PWD/kernel/patches/0001-m2181-development-tree.patch"
```

本机已验证的独立 `net03` Docker/显示交接构建还需依次应用
`0002-arm-smmu-qcom-sm8350-mdss-handoff.patch` 与
`0003-m2181-bound-boot-display-dma-handoff.patch`。它们不属于已锁定的原日用镜像，
网络配置片段、不变的 SMEM DTB、模块匹配要求和明确的启动策略审核见[验证报告](docker-network-fix-2026-12-03.zh-CN.md)。
仅将补丁应用于下文的单核开发示例，不等于复现八核 net03 部署。应用后可运行 host stub 自测：

```sh
python3 tools/test_m2181_boot_display_handoff.py --kernel-source sources/linux-6.18
python3 tools/test_m2181_net03_wifi_start.py
```

面板驱动需要从配套 Flyme 的运行设备树生成命令表。可从已有读取权限的 Flyme 系统保存 `/sys/firmware/fdt`，也可使用留档副本。将它存为 `local/stock-live-fdt.dtb`，核对 SHA-256 为 `2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446`。

```sh
python3 tools/generate_meizu_panel_header.py \
    --dtb local/stock-live-fdt.dtb \
    --out sources/linux-6.18/drivers/gpu/drm/panel/panel-meizu-m2181-data.h
```

## 编译日用设备树

日用 DTS 已展开并保留设备树覆盖层所需的符号。使用 DTC 1.7.2 在仓库根目录运行。

```sh
mkdir -p build
dtc -I dts -O dtb -o build/m2181-daily-max8.dtb dts/sm8350-meizu-m2181-daily-max8.dts
printf '%s  %s\n' \
    cfc9d80aa8ca5ba2f79ab5d77e301f947d62b83989f15ef5280266aa84a3be32 \
    build/m2181-daily-max8.dtb | sha256sum -c -
```

生成的 DTB 为 78,704 字节，与日用镜像内嵌的 DTB 逐字节一致。早期 USB DTS 是单独的开发版本。六个音频覆盖层均已单独通过编译，实际叠加时依赖开发设备树或前序覆盖层提供的节点和符号。实验播放通路使用 Flyme 功放保护固件和系数。Wi‑Fi 外部模块源码在 `kernel/modules/`，固件见 [Mobian 安装手册](mobian.zh-CN.md)。

## 重建日用启动镜像

准备留档文件 `local/boot_a-stageA1-cpufreq.img`。输入和预期输出的哈希记录在 `boot/daily-lock.json`。打包脚本核对输入，应用已记录的 CPU 能力、内核命令行和面板改动，编译 ARM64 启动跳板，并将内核与日用 DTB 打包。脚本校验输出哈希后写入文件。

```sh
python3 tools/rebuild-daily-boot.py \
    --base-boot local/boot_a-stageA1-cpufreq.img \
    --dtb build/m2181-daily-max8.dtb --out build/boot-a-daily.img
```

此命令需要 `clang`、`ld.lld` 和 `llvm-objcopy`。生成的 96 MiB 镜像与实机测试过的镜像逐字节一致，SHA-256 为 `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`。

## 重建 Mobian initramfs

参考内核内置 gzip 压缩的 newc 归档。生成器输出未压缩的 cpio，由 Kbuild 压缩并嵌入内核。准备静态链接的 ARM64 BusyBox 和与目标内核匹配的三个 UFS 模块。

```sh
python3 tools/build_mobian_initramfs.py --busybox local/busybox-aarch64 \
    --phy local/phy-qcom-qmp-ufs.ko --ufs local/ufs-qcom.ko \
    --ufs-helper local/m2181_ufs2.ko --out build/mobian-initramfs.cpio
```

| 参考文件 | SHA-256 |
| --- | --- |
| `busybox-aarch64` | `198f6f675a49ac734082e054b823d3e2e947180ca2f632852ae1c09e950fd676` |
| `phy-qcom-qmp-ufs.ko` | `b3a6cfaa2ccbca5036df0ffe30ca4bed1bb0fadcab132eedd4fe135eb175bc2f` |
| `ufs-qcom.ko` | `afd6d9463a5c841aa3f1b5f0a248a5e273872c03fc9366ed7dc6dceaffd62210` |
| `m2181_ufs2.ko` | `31404cda09d58b6239753d7e85e88d56987da85b1052d87b1b4a63de6bab7431` |
| 输出 `mobian-initramfs.cpio` | `eed1161d682e203121e33130531550070edf88c83a3d5f3f0fa9e9a6024200e4` |

使用表中的参考输入生成的归档与从 Stage A1 提取的归档逐字节一致。init 脚本将 `/dev/sda22` 上已有的 ext4 文件系统挂载为 Mobian 根，并提供 USB 串口恢复。恢复 shell 无需登录即可取得 root 权限，USB 应连接到可信主机。

## 从源码编译开发内核与模块

参考工具链为 LLVM 和 LLD 23.1.5。安装 Kbuild 所需的宿主机依赖，包括 `make`、`bc`、`flex`、`bison`、ELF 和 OpenSSL 开发头文件。启用 BTF 时还需要 `pahole`。

```sh
kernel_src="$PWD/sources/linux-6.18"
kernel_out="$PWD/build/kernel"
mkdir -p "$kernel_out"
cp kernel/config/display-diagnostic.config "$kernel_out/.config"
"$kernel_src/scripts/config" --file "$kernel_out/.config" \
    --disable LOCALVERSION_AUTO --set-str LOCALVERSION '-m2181-bringup'
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=meizu18-linux
export KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP='1970-01-01 00:00:00 +0000'
make -C "$kernel_src" O="$kernel_out" ARCH=arm64 LLVM=1 olddefconfig
make -C "$kernel_src" O="$kernel_out" ARCH=arm64 LLVM=1 -j"$(nproc)" Image modules
for module in ufs wifi-r16 wifi-r8 ath/ath11k panel-backlight battery; do
    make -C "$kernel_out" ARCH=arm64 LLVM=1 M="$PWD/kernel/modules/$module" modules
done
```

使用刚生成的 `phy-qcom-qmp-ufs.ko`、`ufs-qcom.ko` 和 `m2181_ufs2.ko` 生成 `build/mobian-initramfs.cpio`。用 `scripts/config` 设置 `--set-str INITRAMFS_SOURCE "$PWD/build/mobian-initramfs.cpio"` 后重新构建 `Image`。部署前检查内核发行标识和模块 ABI。开发配置默认只启动一个核心。八核日用镜像放宽了 ARM64 能力检查，相关源码实现和实机行为仍待验证。历史 Stage A1 内核的确切源码版本仍待确认。

开发打包模式以留档 Stage A1 镜像作为 Android 启动容器模板，直接采用新编译的内核。仍需验证开发镜像能否在实机启动。

```sh
python3 tools/rebuild-daily-boot.py \
    --base-boot local/boot_a-stageA1-cpufreq.img \
    --development-image "$kernel_out/arch/arm64/boot/Image" \
    --dtb build/m2181-daily-max8.dtb --out build/boot-a-development.img
```

## 主机端验证结果

使用 LLVM 和 LLD 23.1.5、留档 initramfs 以及全新解压并打过补丁的 Linux v6.18 源码，已构建 ARM64 `Image` 和 1,390 个树内模块。六个外部模块目录均使用本次构建的 `Module.symvers` 编译成功，共生成九个模块，vermagic 均为 `6.18.0-m2181-bringup SMP preempt mod_unload aarch64`。开发启动镜像通过了离线打包脚本的内核和 DTB 检查。

第一次构建的开发 `Image` 的 SHA-256 为 `8ae398b4e03d9e6a8642a307f364031d0f7ac9d8adc6427b7776805b06f4bab4`。该文件包含本次构建的本机元数据，哈希与留档 Stage A1 内核不同。

随后用此次编译的三个 UFS 模块重新生成 initramfs，并从新 `Image` 中解压比对，确认嵌入内容逐字节一致。重新打包的开发镜像 SHA-256 为 `88007937842858076310d9fa4a185b92d6000bb6a93ae6e6e346de3f4089a739`。模块安装到独立的主机目录后，`depmod -e -F System.map` 未报告问题，`modprobe --show-depends` 能解析自定义 `ath11k_pci` 及其依赖。

## 实机启动验证

上述开发镜像已在 M2181 上成功启动 `/dev/sda22` 中现有的 Mobian 系统。新构建的 initramfs 拉起了 USB 以太网，并挂载 ext4 根文件系统。Phosh 已启动，DSI 接口和 Goodix 输入设备已注册，USB 和 5 GHz Wi‑Fi 均能通过 SSH 登录。开发配置启动了 CPU0。运行服务使用现有根文件系统及其已安装的模块。全新根文件系统及其重新编译的运行时模块仍待上机验证。恢复日用镜像后，八核均已上线，A/B 启动镜像和启动成功策略均通过校验。
