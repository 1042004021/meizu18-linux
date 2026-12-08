# 原始 ABL overlay / DTB selector 主机执行研究

日期：2026-11-21。**仍为 NO-GO，不可据此刷写或启动手机。**

后续原始 RAM reader、memory writer 与原始 FDT node-cache 研究见
`notes/ABL-RAM-HOST-STUDY.md`；完整 caller 静态审查和独立 RAM auxiliary
helper 见 `notes/ABL-FDT-CALLER-HOST-STUDY.md`，最新完整回归为 106 项。
下文 65 项和未执行
RAM 阶段的说明保留为 overlay/selector milestone 的边界，不表示最新研究
仍未执行独立 writer/reader；完整 fixup caller 和真实硬件 RAM map 仍未验证。

本轮仅执行主机 Python/Unicorn、DTC 和本地测试；未运行 ADB/fastboot，未重启、
切槽、修改 AVB 或写入任何手机分区。用户当前已授权任务内自主推进；剩余阻塞
是技术证据不足，不是重复申请权限。

## 1. 执行边界与可复现性

- 输入是匹配 OTA 的原始 `LinuxLoader.efi`，SHA256：
  `187ade1e95342cae4334b6a860e28b8761ed92bd121037af5c59a34007aa4f92`。
  每次初始化重新核对。没有使用清理 PE 调试目录的分析副本执行。
- `tools/emulate_abl_overlay.py` 使用隔离环境的 `unicorn==2.1.4`。原始
  `.text` 的 `0x1000..0x5d000` 映射为只读/可执行；其他输入、堆、栈不可执行。
  证据重新读取代码并计算哈希，不仅仅宣称“未改代码”。
- allocator 初始化 `0x411a8`、install-blob `0x3c7d8`、overlay-list apply
  `0x3d150` 均运行原始指令。FDT 解析、查找、fixup、合并和输出序列化没有
  用主机 libfdt 替换。新增执行范围逐项检查原始反汇编，范围外执行立即失败。
- 显式 mock 只覆盖池分配/释放 `0xc930`、`0xc9a4`、`0xc9c8`，debug gates
  `0x34b30` / `0x34b58` 和日志格式收集 `0x3d618`。完整主线成功案例实际只命中
  一次 `0xc930`，内部 allocator 继续运行原始指令。mock 分配不模拟真实 UEFI
  地址、碎片、释放重用或失败条件，因此不是完整固件执行。
- 每个原始函数调用最多 60000000 条指令、90000000 微秒；不是无限循环。
  完整成功合并约 3243–3274 万条原始指令，之前 2000 万的预算会正常触顶，
  不能把那个超限当作引擎拒绝。小型 fixture 验证强制预算失败、未审查入口失败、
  代码页写保护，以及一到八项链表和非零 FDT reserve-map 的处理。

## 2. 上游 fdtoverlay 通过，不代表原始 ABL 行为相同

`build/abl-overlay-engine-study-02/manifest.json` 的 11 个完整主线案例记录：

1. 未添加符号节点的主线基树被原始引擎拒绝：
   `Bad main_symbols in ufdt_overlay_do_fixups`。
2. 只添加空 `/__symbols__` 的基树，配 study-02 无 fixups 的 overlay，仍被拒绝：
   `Bad overlay_fixups in ufdt_overlay_do_fixups`。
3. study-03 加空 `/__fixups__` 和 `/__local_fixups__` 后可以完成合并，但**不是
   真正 no-op**：原始 ABL 会把 overlay 根的 `model`、`compatible` 复制到基树根，
   即使 fragment 内的 `__overlay__` 完全为空。其余节点/属性未变。
   上游 fdtoverlay 不会在本案例中复制这两个根属性，所以之前上游不变性检查
   不足以发现此问题。`build/abl-overlay-engine-study-01/` 是这一成功但有身份
   覆盖的研究结果，不能误当作 corrected no-op。
4. study-04 保留每项原厂 **numeric selection metadata** 和六个 DTBO table
   metadata 字段，但把 overlay 根的 `model`、`compatible` 改成当前主线基树值，
   并保留上述空 fixups。全部八项分别运行原始引擎后，节点、属性和 FDT
   reserve-map 均与带空符号节点的输入基树一致。

study-04 **不再声称所有原厂 root metadata 字节完全相同**；manifest 明确记录
`root_metadata_byte_identical=false`、`numeric_selection_metadata_byte_identical=true`。
八项受控 overlay 图像共 3216 字节，SHA256：
`ad99f6a5966407d48036f60a6b1367fe9f96a7ba1e6f6a668563fedd2add7ad6`。
原厂 DTBO 分区尾部、AVB footer/签名没有被移植到研究镜像。

不能把这种语义不变性写成二进制字节相同：原始引擎重新序列化 FDT，会改变
布局、大小和 SHA256。空符号基树 SHA256：
`dea33cb672565012ca24daac82e137b3eae2b6c042f7c8db7244be8746b3f719`。

## 3. 完整 DTB bundle selector 的条件执行

`tools/emulate_abl_selector.py` 在同一只读代码机制上执行 `0x20640` 的 bundle
遍历、头部检查、原始 matcher 和真实 FDT 根属性查找。与旧 Matcher 的区别是：
**本工具不 mock 根路径/属性查找**。mock 额外限定为已显式给出的假设 hardware
getters、scratch context 及 BootServices CopyMem。容器以 8 字节前缀模拟非零
DTB offset；零 offset 的原始拒绝路径也有测试。它不是 vendor_boot loader
或 normal-boot 调用方的端到端执行。

- `notes/abl-bundle-selector-study-01.json`：stock base-02 被选中，exact flag=0。
- `notes/abl-bundle-selector-study-02.json`：只有空符号节点、没有 selector identity
  的主线基树没有被选中。单一 DTB 不是自动接受或自动跳过 overlay 的依据。
- `dts/studies/sm8350-meizu-m2181-selector-msm.dts` 只额外添加一条 stock base-02
  已有的 `qcom,msm-id=<0x19f 0x20001>`。没有复制其他型号记录，也没有添加
  PMIC、foundry、board 或 Meizu 猜测值。
- `notes/abl-bundle-selector-study-03.json`：该 fixture 在报告的显式假设环境中
  被原始 bundle selector 选中，exact flag **仍为 0**；没有调用 PMIC / Meizu
  getters。SoC/revision 数字也与既有只读 sysfs 记录一致，但不是对全部 runtime
  getters 或 installed ABL 的确认。
- `build/abl-overlay-engine-study-03/manifest.json`：对同一 MSM fixture 单独运行
  corrected overlay-07，主线节点、属性和 reservation map 保持不变。输出 SHA256：
  `47c3907c22ce40b2f29732c9595f49cfd573052bb688e207e97ddcc21afd3986`。
  这是两项独立主机阶段通过，不是 DTBO table selector/normal boot 的连贯执行。

### 后续：同一 emulator 内执行两个 selector、原始链表与 apply

`notes/abl-selected-overlay-study-02.json` 在**同一实例**中依次调用原始
bundle selector `0x20640`、DTBO v0 table selector `0x21728`、原始链表
append `0x222d8`、原始 overlay apply 以及原始链表 cleanup `0x22388`。
table 的 magic/size/entry/span 先经过主机严格边界检查；不是对任意损坏表的
固件验证能力测试。`select_overlay` 不用主机评分替代原始 table 遍历/选择。

显式假设环境下选中 MSM fixture 的第 0 项和 corrected table 的第 7 项，
exact flag 仍为 0；合并结果节点、属性、reserve map 不变，SHA256 与上述
独立 apply 相同。共执行 33230579 条原始指令，代码未改。原始链表 helper
的分配/释放仍通过 mock UEFI pool；不是对真实 allocator 生命周期的验证。
旧 `abl-selected-overlay-study-01.json` 是相同 selector 链但由主机直接构造
单节点链表的较早报告，保留不覆盖。

测试还比较完整原厂 table 和 corrected table，在同一显式假设环境下都选中
第 7 项。**这不等于再次读到了手机实际 runtime index 或硬件变量。**
normal-boot caller、vendor_boot/DTBO 分区加载、AVB、内存安置及 RAM fixups
没有执行；主机 driver 手动安排上述调用，不能称为完整 normal boot。

补充边界：测试曾错误假设高于假设硬件的 MSM revision 必然被拒绝。检查原始
`0x20b70..0x20ba4` 后修正：本路径只丢失 revision 加分，保留 SoC required bit，
所以单项仍可胜出；同 bundle 中 exact revision 可以取得更高分。不能把评分
偏好等同硬性兼容保证。该行为已加入回归。

## 4. 复现命令

先保留现有目录；所有 `--out` 研究目录必须换成不存在的新目录。

```sh
tools/src/dtc/dtc -q -I dts -O dtb \
  -o build/dtb/sm8350-meizu-m2181-empty-symbols-study.dtb \
  dts/studies/sm8350-meizu-m2181-empty-symbols.dts
tools/src/dtc/dtc -q -I dts -O dtb \
  -o build/dtb/sm8350-meizu-m2181-selector-msm-study.dtb \
  dts/studies/sm8350-meizu-m2181-selector-msm.dts
python3 tools/prepare_noop_dtbo_study.py \
  --base build/dtb/sm8350-meizu-m2181-empty-symbols-study.dtb \
  --abl-scaffolding --abl-root-identity --out build/dtbo-noop-reproduce
/tmp/opencode/m2181-abl-venv/bin/python tools/study_abl_overlay.py \
  --out build/abl-overlay-engine-reproduce
/tmp/opencode/m2181-abl-venv/bin/python tools/emulate_abl_selector.py \
  --bundle build/dtb/sm8350-meizu-m2181-selector-msm-study.dtb \
  --environment notes/abl-matcher-hypothetical-environment.json \
  --out notes/abl-bundle-selector-reproduce.json
/tmp/opencode/m2181-abl-venv/bin/python tools/emulate_abl_selector.py \
  --bundle build/dtb/sm8350-meizu-m2181-selector-msm-study.dtb \
  --dtbo build/dtbo-noop-study-04/dtbo-noop-study-only.img \
  --merged-out build/dtb/selected-noop-native-reproduce.dtb \
  --environment notes/abl-matcher-hypothetical-environment.json \
  --out notes/abl-selected-overlay-reproduce.json
/tmp/opencode/m2181-abl-venv/bin/python -m unittest discover -s tests -v
```

完整 matrix runner 按固定 study-02/03/04 路径读取已保存输入，不隐式重新生成
或覆盖这些证据；上面的新 `dtbo-noop-reproduce` 是额外核对，不替换 matrix 输入。

最终完整回归：**65 tests，全部通过**，日志保存在
`notes/continuation-host-tests-selected-overlay.log`。其中原始 matcher 回归逐项
比较八个原厂 overlay root 和 corrected root，假设环境下的返回值、评分和
mocked-call 结果均一致；不把单一假设环境的等价性扩大为真实设备选中索引。

## 5. 没有解除的技术门槛

installed ABL 身份；真实分区加载、hardware getter 和 normal-boot 集成；未修改
vbmeta 的接受路径；kernel/initrd/DTB 的最终地址、运行空间、动态 RAM fixups；
PMIC/供电/Type-C 的实际安全性。旧 review-01 镜像没有被更新成这些研究 fixture，
继续不可刷。若后续采用 no-op DTBO，必须重新审查包含 DTBO 的三分区一致性和
原厂恢复顺序，不能直接照抄旧的 boot/vendor_boot 两分区命令。
