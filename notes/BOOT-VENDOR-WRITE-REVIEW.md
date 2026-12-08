# boot / vendor_boot 候选与写入方案审阅

最新授权（2026-11-21）：用户已授予任务内持续自主推进权限，无需阶段性汇报或
重复申请；需要用户协助设备操作时再消息联系。以下“尚未授权”语句保留为
review-01 编写阶段的历史记录，当前不再是权限阻塞。技术阻塞未解除，review-01
依然不可刷。新增必要分区必须先说明技术依据并备齐恢复材料，不能顺手扩大写入。

实机进展补充（2026-11-21）：已按用户明确要求仅向 `boot_b` 安装基于原厂的
Magisk 镜像，正常启动并获 root；后续已只读回读 ABL A/B、当前槽启动分区与
live FDT。活动 B 槽 ABL EFI 与此前研究源精确匹配，该身份门槛已解除。
详情见 `notes/PHONE-ROOT-READBACK-2026-11-21.md`。USB 三路电源的消费关系和
软件电压报告已核对，但物理父电源与跨内核 Type-C/charger 服务仍未知；
实际 stock config 禁用 DEBUG_FS 与 KEXEC，不能靠挂载 debugfs 或现有 root
直接 kexec 解决。见 `notes/PHONE-USB-POWER-RUNTIME-2026-11-21.md`。
另已核对 review-01 实际嵌入的 kernel/ramdisk：从对应 Image 提取的 IKCONFIG
确认 PMIC glink / UCSI / ADSP 等链条为模块，ramdisk 中没有这些模块或固件；
所以只加 DTS 节点不足以恢复原厂 Type-C/charger 服务，需独立整合与审查。
以下“本轮未重启/写分区”等是早期审阅历史，不适用于上述 Magisk 安装；
mainline review-01 仍 **NO-GO**，没有打包或启动新的主线候选。

## 授权与状态

用户允许：在主机准备涉及 boot、vendor_boot 的方案与候选镜像。
**尚未授权实际写入。本文命令仅供审阅，当前不可执行。**
本轮未重启手机、切槽、发送镜像、写分区、修改 AVB 或擦除数据。
用户报告已验证手动恢复操作并接受必要时 9008 线刷的风险，不重复要求确认。

## review-01：布局候选，不可直接刷入

目录：`build/boot-candidates-v3-review-01/`。完整输入/输出哈希在 `manifest.json`。

| 文件 | 大小（字节） | 内容 |
| --- | ---: | --- |
| boot-review-only.img | 41054208 | v3 header + USB profile ARM64 Image + debug initramfs |
| vendor_boot-review-only.img | 77824 | v3 header + 空 vendor ramdisk + 原样 mainline DTB |
| vendor-empty.cpio.gz | 53 | 有效 gzip/newc 空归档，不含 Android init 或模块 |

- 两项均小于先前读取的 96 MiB 分区容量，未填充至整个分区大小。
- 无 AVB footer/签名；未复制原厂尾部元数据以假装签名有效。
- 保留原厂 boot header OS 字段 Android 11 / 2022-11，仅作格式候选元数据，
  不表示 Linux 是 Android，也未拿 OTA Android 13 值覆盖。
- 保留原厂 vendor load-address 字段，**不表示主线物理安置方案已确认**。
- 调试 bootargs 放入 boot header，vendor cmdline 留空。ABL 参数追加/覆盖未确认。
- 原始主线 DTB 未改动，缺少 `qcom,msm-id`、`qcom,board-id`、`qcom,pmic-id`、
  `meizu,board-id`。选择器接受性和 stock DTBO 处理尚未解决。
- 不直接把 stock DTBO 套到 mainline DTB，不能假定 phandle 与绑定兼容。
- 空 vendor archive 加 boot ramdisk 的拼接符合候选格式意图，但未实机验证。

`tools/prepare_boot_candidates.py` 按本地 AOSP `bootimg.h` 使用明确的 LE v3 布局。
缓存 `mkbootimg.py` 因缺少 `gki` 模块不能运行，未修改第三方工具或声称使用原版
打包器。用本地解析器及独立 AOSP `unpack_bootimg.py` 解包核对候选。

## 精确写入范围草案——不是执行授权

以最近只读检查的活动槽 `_b` 为**暂定**目标，不自动切换另一槽。
执行前重新读取状态；若不再是 b，重审而非自动改变目标或 set_active。
**review-01 不能按此草案刷入；它只用于布局审阅。**

后续候选通过技术审查并得到准确操作授权后，拟只写：

```text
fastboot -s 181QGFYJ226PW flash vendor_boot_b <已审阅 vendor_boot 候选绝对路径>
fastboot -s 181QGFYJ226PW flash boot_b <同批次 boot 候选绝对路径>
```

两步之间不 reboot。任意一步设备报告 FAILED、超时或断连立即停止。
历史客户端曾在设备 FAILED 时仍退出 0，不能只看退出码。
一项成功另一项失败会留下不匹配组合，不能继续启动或临时扩大写入范围。
启动/重启是另一明确步骤，确认两项结果后按首启计划执行。

不包含 set_active、erase、format、OEM、AVB disable、relock，或对
DTBO/vbmeta/bootloader 的写入。不能预设不修改 AVB 就一定能启动。

## 原厂恢复候选——实际操作仍需确认

以下是匹配 OTA 的原厂镜像，不是手机当前分区的读回备份。
仅在未来确实修改 b 槽这两项且能回到 fastboot 时，拟恢复同两项：

```text
fastboot -s 181QGFYJ226PW flash vendor_boot_b /home/elder/satam2/meizu18-linux/firmware/Flyme-10.5.0.1A/images/vendor_boot.img
fastboot -s 181QGFYJ226PW flash boot_b /home/elder/satam2/meizu18-linux/firmware/Flyme-10.5.0.1A/images/boot.img
```

不以“验证恢复”为由先刷原厂镜像。上述不是 EDL/9008 脚本；当前未验证
9008 programmer、授权或完整包。

## 下一版技术工作

### Full FDT caller audit / 独立 auxiliary helper（2026-11-21，仍不可刷）

- `notes/ABL-FDT-CALLER-HOST-STUDY.md` 记录完整 caller 的 pinned static
  inventory（263 direct call sites、42 targets、4 indirect calls），并明确
  prefix-only 依赖审查不是执行许可。此前停在 `0x23014` 的描述已更正。
- 新增独立原始 RAM revision check / `+0x20` helper 的有界执行，协议 revision
  和 uint32 output 仍全部 synthetic；没有运行 full caller 或使用真实 RAM map。
- timer、runtime display variables、更多协议、in-place FDT backing capacity
  和多种 postprocessor 仍待完整处理，不能沿用只有 memory `reg` 变化的假设。
- 最新完整隔离回归 **106 tests 全通过**，日志
  `notes/continuation-host-tests-fdt-caller-aux.log`；无设备操作、候选重打包或
  安全门槛变更。

### 原始 RAM reader / memory writer 补充（2026-11-21，仍不可刷）

- `notes/ABL-RAM-HOST-STUDY.md` 记录独立原始 64-bit `reg` writer、两阶段
  RAM protocol reader 和 cached wrapper 的主机执行；协议返回和 RAM ranges
  都是显式假设，不是手机 map，没有用于候选打包或硬件启动。
- 原始路径查询会自行建立 FDT node-offset cache，已更正早期“未填充”描述；
  新 study 使用原始 lookup 建立记录、原始 helper 更新 offsets，再用不读
  该 cache 的原始 libfdt lookup 独立核对。没有放行异常代码路径绕过错误。
- 同实例 reader → cache hit → 独立 writer 条件通过，除预期 root memory
  `reg` 外节点、属性和 reservation map 不变。不是 full-fixup caller。
- 完整隔离回归 **92 tests 全部通过**，日志为
  `notes/continuation-host-tests-memory-ram.log`。installed ABL、actual RAM、
  normal boot / placement / AVB / 电气安全门槛仍未解除；review-01 未重打包。

### 原始 ABL 引擎与完整 bundle selector 补充（2026-11-21，仍不可刷）

- 详细证据：`notes/ABL-OVERLAY-HOST-STUDY.md`。11 案例完整主线 matrix 在
  `build/abl-overlay-engine-study-02/`，不是手机执行。
- 上游 no-op 不代表原始 ABL no-op：本例原始引擎要求空 symbols/fixups
  scaffolding，且会覆盖根 `model` / `compatible`。study-03 不再作为真正
  no-op；保留为发现该差异的反例。
- study-04 的八项 overlay 把这两个根属性改为基树值，保留原厂 numeric
  selector properties / table metadata，八项原始引擎合并的节点、属性和
  reservation map 均不变；不再声称原厂全部 root metadata 字节相同。
- 完整原始 bundle selector 的条件执行表明：未补 selector 元数据的主线树
  不会只因“只有一棵树”自动选中；单独添加 stock SoC/revision MSM 记录的
  fixture 可选中，但 exact flag=0，不能因此省略 DTBO。没有伪造 PMIC 身份。
- `build/abl-overlay-engine-study-03/` 另外验证该 MSM fixture 与 corrected
  overlay-07 的不变性；随后的 `notes/abl-selected-overlay-study-02.json`
  在同一 emulator 内执行原始 bundle selector、完整 v0 table selector、
  原始链表 append/apply/cleanup，条件选中 base 0 / overlay 7 后仍语义不变。
  这些调用由主机 driver 编排，不是 normal-boot caller 或真实分区加载。
- 完整隔离环境回归 **65 tests 全部通过**，日志为
  `notes/continuation-host-tests-selected-overlay.log`。hardware getters 仍为
  显式假设，不能把这个选中索引当成新的手机只读回报。
- 这些是单独研究输入，**未替换 review-01 的 vendor_boot 内容**。原有
  NO-GO 和三分区/恢复一致性审查要求不变，本轮没有任何设备操作。

### 本轮主机验证补充（2026-11-21，仍不可刷）

- 修正了未完成测试中的错误预期：在明确标注为假设的 getter 环境中，
  1–16 个零 PMIC cell 均未覆盖完整掩码；16-cell 路径还观察到临时评分区
  写入重叠。可复现报告为 `notes/abl-pmic-count-study.json`，不是本机评分，
  不据此伪造 PMIC 身份或宣称 DTBO 已跳过。
- `build/dtbo-noop-study-02/` 是替代路径研究，不是下一版可刷候选：保留
  8 项原厂选择元数据，将实际叠加内容换成空 root fragment。8 项本地合并
  均未改变主线节点、属性和 FDT reserve map；这不等于验证了 ABL 叠加引擎。
- 工具现在区分 DTBO 声明表长与整个分区大小；原厂分区尾部含 AVB footer
  magic，不复制到研究镜像，也不声称其签名能复用。研究镜像 3056 字节，
  SHA256 `465f46bdd1d3125fddf4928aed4da802608015dbdb00a21b063b36436a5f56a4`。
- 如最终采用该替代方案，需说明新增 `dtbo_b` 的必要性，并把原厂 DTBO
  恢复纳入同批计划；本文现有两分区命令不能直接沿用。当前未增加设备操作。

### 已核对的选择条件（仍未解除阻塞）

`notes/stock-abl-dtb-selector.json` 记录了原始 EFI 字节核对结果。
ABL 需要 `score != 0` 且 `(0x00f5555555550000 & ~score) == 0` 才设置
`0x65e08` 标志；正常启动调用方根据其反相低位决定是否调用原厂 overlay
选择器。这不是“只有一棵 DTB 就跳过”，也不证明所有后续 DTBO 阶段都跳过。

Meizu 第一/第二个 cell 分别比较固件变量 getter `meizu_project_id` /
`meizu_hw_id` 的返回缓冲区值，匹配可增加 bit 55 / 54；变量名和调用路径
已核对，实际值及读取成功与否未确认。不能直接把 stock base `<3 0>` 或
overlay `<1 0xf>` 当作本机变量值。SoC/board/Meizu 的简单补齐不能证明
覆盖完整掩码，PMIC 等评分仍需继续追踪。review-01 保持不可刷状态。

1. 追踪 ABL DTB matcher 的 Qualcomm/Meizu 属性，确定有证据的选择元数据。
   不凭身份字段猜“完全匹配”，不直接断言能跳过 DTBO。
2. 确认保留 stock DTBO 时不会把原厂节点错误叠加到 mainline DTB。
3. 检查 kernel/initrd/DTB 最终安置与 RAM fixup；Image 运行空间需求
   41222144 字节，大于文件长度 40393216 字节。
4. 检查 vendor archive、boot ramdisk、bootargs 和未修改 vbmeta 的处理路径。
5. 供电/Type-C 仍是明确风险，不用离线哈希掩盖硬件未验证项。

审查后再给出下一版精确哈希与操作，不要求用户批准刷已知选择路径未成立的 review-01。
