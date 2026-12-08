# M2181：显示 + 触摸编进内核（2026-11-27）

## 结果

内置内核 + 全静态 DTB：开机即出现 `/dev/dri/card0` 与 `/dev/input/event0`，
phosh（`phosh-test.service`）正常渲染，触摸可上滑解锁。用户目视确认屏幕点亮。

- 镜像：`build/touch-04/boot_a-builtin2.img`
- sha256：`452584fabc4eccee84fbd570e02f46ad368381279c955742b5db2bebdf9b9394`
- 内核：`6.18.0-m2181-bringup`，全内置（见下）
- DTB：`build/touch-04/inert-builtin2.pre.dts`

## 关键结论 / 踩坑（重要）

1. **显示必须走 bootloader handoff**：面板由 bootloader 初始化，内核不得复位/断电。
   面板驱动保持 `allow_power=0`、`skip_panel_init=1`。

2. **运行期 shim 依赖 phandle 逐字节匹配**：
   `vddio/vddr/vci-preserve`、`mmss`、`rpmh`、`mdss-parent`、`phy-status`、
   `dsi-status`、`dispcc_only` 等模块的 preflight 会比对目标节点的属性
   （含 phandle）。在基础 DTB 里**新增任何带 label 的节点都会让 phandle 位移**
   （实测 `/regulator-panel-vddio` 0x88 → 0x8d），导致全部 shim 失败
   （EBUSY / EINVAL）→ 显示栈起不来。

3. **面板三路电的 `regulator-boot-on` 是黑屏根因**：
   `*-preserve` 的 overlay 不只是 `status = "okay"`，还加了
   `regulator-boot-on`。内置/静态 DTB 如果只写 status，fixed-regulator
   probe 后保持 `disabled`，面板不供电 → 黑屏，但 DSI 无 frame timeout、
   背光写入也“成功”。加上 `regulator-boot-on;` 后点亮。

4. **TLMM 的 `gpio-reserved-ranges` 必须在 probe 前就设置**：
   TLMM 驱动在 ~0.1s 读取；initramfs 的 UFS overlay 在 ~0.42s 才写，
   太晚。因此 DTB 里要直接写：
   `gpio-reserved-ranges = <0 4 6 18 28 2 32 50 83 120 204 4>;`
   放开 gpio4/5（触摸 I²C）、24–27（面板电/复位）、30/31（触摸 reset/IRQ）、
   82（面板 TE）。

5. **GT9897 I²C 触摸上电时序**：
   主线驱动默认复位释放后只等 4ms 就访问 → `-110`。必须按原厂：
   复位拉低 10ms → 释放 → **等 100ms** 再读；`dev_confirm` 重试/间隔也加长。
   驱动需加 `gt9897` 的 of/i2c match（Berlin-A 地址）。

6. **phoc 输入相关**：
   `WLR_BACKENDS=drm` 会**排除 libinput 后端**，必须写 `drm,libinput`；
   再加 `WLR_LIBINPUT_NO_DEVICES=1` 兜底，避免触摸设备晚于 phoc 启动时
   直接失败。

7. **scp 传输曾损坏**：出现过同尺寸但 sha 不同的镜像。**刷写前必须先在手机上
   `sha256sum` 校验**。

## 内核配置（全部 =y）

```
CONFIG_DRM_MSM=y
CONFIG_DRM_PANEL_MEIZU_M2181=y
CONFIG_SM_DISPCC_8250=y
CONFIG_INTERCONNECT_QCOM_SM8350=y
CONFIG_REGULATOR_QCOM_REFGEN=y
CONFIG_I2C_QCOM_GENI=y
CONFIG_TOUCHSCREEN_GOODIX_BERLIN_I2C=y   # CORE 自动 =y
CONFIG_QCOM_MDT_LOADER=y                 # 后续 GPU zap 需要
```

构建：`LLVM=1 ARCH=arm64 LOCALVERSION=-m2181-bringup`，`make Image`。

## 源码默认值（内置后不依赖模块参数）

- `drivers/gpu/drm/msm`：
  - `m2181_phy_probe_stage = 2`
  - `m2181_skip_core_reset = true`
  - `m2181_resume_init_opp = true`
  - `m2181_dsi_clock_log = true`
  - `m2181_dsi_stock_link_test = true`
  - `m2181_dsi_link_120 = true`
  - `skip_gpu = true`（GPU 待开）
- `drivers/gpu/drm/panel/panel-meizu-m2181.c`：
  - `skip_panel_init = true`
  - `init_brightness_test = true`
  - `post_on_pps_test = true`
  - `timing_120 = true`
- 触摸：`goodix_berlin_core.c` 的复位时序补丁（10ms/100ms、confirm 重试）。

## DTB（全静态）

`build/touch-04/inert-builtin2.pre.dts`：
- `&tlmm`：status okay + gpio-reserved-ranges
- 显示 11 节点：`mmss_noc`、`dispcc`、`mdss`、`mdss_dsi0`、`mdss_dsi0_phy`、
  `panel_vddio/vddr/vci`（含 **regulator-boot-on**）、`display-regulators`、`panel@0`
- 触摸：`qupv3_id_0`、`gpi_dma0`、`regulators-1`（ldo2=1.8V / ldo11=3.008V）、
  `i2c0@400k`、`touchscreen@5d`（goodix,gt9897）

## 镜像与回退

- 当前（内置版）：`build/touch-04/boot_a-builtin2.img`
  sha256 `452584fa…b9394`
- 回退（模块版，已验证可用）：`build/touch-03/boot_a-touch6.img`
  sha256 `68838364…ef0939`
- 刷法（Linux 内）：`dd if=<img> of=/dev/sde11 bs=4096 count=24576`
  （boot_a = `/dev/sde11`，不是 sda11）
- fastboot 可直接刷 `boot_a`（镜像是 `ANDROID!` 格式，partition-type raw）。

## 根文件系统状态

- `m2181-display.service`、`m2181-touch.service`：已 **disable**（内置后不需要）
- `/opt/m2181/*.ko` 仍保留（回退用）
- `phosh-test.service`（新版）：
  - 等待 `/dev/dri/card0` + `/dev/input/event0`
  - `WLR_BACKENDS=drm,libinput`、`WLR_LIBINPUT_NO_DEVICES=1`
  - `WLR_RENDERER=pixman`（上 GPU 后改 gl）
- `m2181-net.service`（默认路由/DNS）+ `systemd-timesyncd`
- 自动熄屏/锁屏已关：`idle-delay=0`、`lock-enabled=false`
- 密码：`<redacted>`（squeekboard 已装，OSK 服务待确认）

## GPU / 控制台（2026-11-27 续）

### GPU 失败的两个关键点

1. **GPUCC 必须内置**：`gpucc-sm8350.c` 对应 `CONFIG_SM_GPUCC_8350`，
   默认是 `=m`，本 rootfs 没有该模块 → `3d90000.clock-controller` 没有驱动
   → GMU/GPU 拿不到时钟 → 读 chip-id 失败 → `adreno ... -ENODEV`
   → `msm_dpu: failed to load adreno gpu` → **整个 msm 起不来（card0 消失）**。
   必须设 `CONFIG_SM_GPUCC_8350=y`。
2. **zap 固件路径**：内核目录表写的是 `a660_zap.mdt`，但 linux-firmware 实际提供
   `qcom/sm8350/a660_zap.mbn`（Debian sid 包内是指向 `qcm6490/a660_zap.mbn`
   的符号链接）。在 DT 里给 zap-shader 加：
   `firmware-name = "qcom/sm8350/a660_zap.mbn";`
   `a660_gmu.bin`/`a660_sqe.fw` 在 bookworm 的 `firmware-qcom-soc` 里已有。

### GPU 成功（2026-11-27，已点亮）

结果：Adreno 660 正常初始化，GMU 固件 v3.1.8，phoc 以 `gles2` 渲染，
`/proc/<phoc>/fd` 有多个 `/dev/dri/renderD128`，MESA/EGL 报错消失。

成功所需的完整条件：

1. `CONFIG_SM_GPUCC_8350=y`（原为 `=m`，rootfs 没有该模块）。
2. DTB 启用 `gpu@3d00000`、`gmu@3d6a000`、`gpucc@3d90000`、`iommu@3da0000`
   （adreno-smmu）。**adreno-smmu 必须启用**，否则 GPU iommu 初始化 `-ENODEV`。
3. **zap 必须用原厂签名固件**。Debian/linux-firmware 的
   `qcom/sm8350/a660_zap.mbn`（实际指向 qcm6490）在本机 `-EINVAL`；
   禁用 zap 走 `SECVID_TRUST_CNTL` 会触发同步外部异常（内核 oops）。
   正确来源：`firmware/Flyme-10.5.0.1A/update.zip` → `payload.bin` →
   `vendor` 分区 → `/firmware/a660_zap.mdt` + `.b00/.b01/.b02`。
   取出方法：
   - `python3 tools/extract_payload.py firmware/Flyme-10.5.0.1A/update.zip \
        --out build/flyme-extract --partitions vendor`
   - `debugfs -R "dump -p /firmware/a660_zap.mdt <out>" build/flyme-extract/vendor.img`
   - 把 `.mdt` 和 `.bXX`、以及原厂 `a660_gmu.bin`/`a660_sqe.fw`
     放到手机 `/lib/firmware/qcom/`
   - DTB：`firmware-name = "qcom/a660_zap.mdt";`
4. phosh 渲染器：`WLR_RENDERER=gles2`（wlroots 此版本不接受 `gl`）；
   旧的 `pixman` 会完全绕过 GPU。

镜像：`build/touch-05/boot_a-gpu6.img`
sha256 `f5b4cd1d1d76f1ee67959d2f3abb168a1e8dc559173e37b3c51a19de02b7f367`

### 开机文字控制台（fbcon）

`m2181_auto_client` 默认为 0 时，`msm_drm_kms_post_init()` 会跳过
`drm_client_setup()`，因此**没有 fbdev/fbcon**。设 `m2181_auto_client = true`
后开机自动建立 fbdev，配合已启用的 `CONFIG_VT`/`FRAMEBUFFER_CONSOLE`/
`DRM_FBDEV_EMULATION` 即可在面板上显示内核启动日志/控制台。

## 待办

1. **GPU（Adreno 660 / a660）**
   - DTB 启用 `gpu@3d00000` 与 `gmu@3d6a000`
   - `skip_gpu=false`（重编 Image 或 cmdline）
   - 固件：`qcom/a660_sqe.fw`、`qcom/a660_gmu.bin`、`qcom/a660_zap.mdt`
   - Mesa freedreno（`libgl1-mesa-dri` 已装）+ `WLR_RENDERER=gl`
2. 屏幕键盘 `squeekboard` 的 `sm.puri.OSK0` D-Bus 激活
3. 正式 phosh session / 去掉测试服务
