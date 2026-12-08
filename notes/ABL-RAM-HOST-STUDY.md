# 原始 ABL RAM reader / memory writer 主机研究

日期：2026-11-21。**仅主机研究，仍为 NO-GO。以下范围不是手机 RAM map。**
本轮没有 ADB/fastboot、重启、切槽、镜像发送、分区写入或 AVB 修改。
review-01 未重新打包，既有研究目录与证据未覆盖。

后续完整 caller 静态 inventory 与独立 `+0x20` RAM auxiliary helper 见
`notes/ABL-FDT-CALLER-HOST-STUDY.md`。最新隔离环境回归为 **106 tests 全通过**；
下文 92 项保留为本 reader/writer milestone 的结果。

## 1. 原始 64-bit `/memory/reg` writer

`tools/emulate_abl_memory_writer.py` 沿用只读 executable pages、固定 EFI SHA256、
Unicorn 2.1.4、逐调用 60000000 指令 / 90000000 微秒上限。新增执行范围仅
`0x22740..0x229a0`；`0x312c0` 路径查询、FDT mutation、endianness conversion
和 cache adjustment `0x31290` 使用原始库指令。scratch-context getter
`0x31f40`、pool/debug services 仍为明确的 mock。主机先给 FDT 增加 4096 字节
尾部空闲空间，这不是原始 full-fixup caller 的扩容/placement 路径。

初次运行发现的是**主机检查器问题**：它把 `/reserved-memory/memory@...`
也算成 root RAM node。原始 writer 已执行，但之后检查误报。现限制 root-level
`/memory` 或 `/memory@...`，完整比较保留所有 reserved-memory 子节点；未修改
原始指令，也未扩大执行 allowlist 来绕过检查。

| 证据目录 | 显式假设输入 | 原始指令数 | 结果 |
| --- | --- | ---: | --- |
| `build/abl-memory-writer-study-01/` | `0x80000000:0x10000000` | 453980 | 只替换 root memory `reg` |
| `build/abl-memory-writer-study-02/` | 上述范围，再加 `0x100000000:0x20000000` | 570416 | 第一项替换、第二项追加 |
| `build/abl-memory-writer-study-03/` | 同两项，另 prime/check 原始 node cache | 4591686 | 同样的语义结果，cache offsets 通过独立检查 |

输入是既有 `sm8350-meizu-m2181-selected-noop-native-study.dtb`，SHA256：
`47c3907c22ce40b2f29732c9595f49cfd573052bb688e207e97ddcc21afd3986`。
单范围输出 SHA256：
`01fb76903dd06ee828f25b5afc2ba1f2aabd0a98306ff9048ad750467ee3d658`。
两个范围的输出 SHA256（study-02/03 和下述 reader→writer 一致）：
`df92c666cb3f20329279e1f39b4583226b7023274cd5e82542fa61e5ca6a2d82`。
所有案例逐节点/属性比较，只有 root memory `reg` 按给定顺序变化，FDT reserve-map
不变，原始 executable bytes 未改。`/memory` 请求能找到带 unit address 的根节点。

## 2. 更正：原始路径查询会自行建立 node-offset cache

**早期“external FDT node-offset list 未填充”的描述不准确。**检查原始
`0x313ec..0x31624` 后确认，`0x312c0` 自己通过 pool 分配 name/offset/next
记录并挂到 global `0x74e88`；`0x315a0..0x315dc` 是实际建立路径。
因此 study-01/02 已可能运行自然建立的 cache，并非始终空链表。
早期这两份 manifest 及 `abl-ram-reader-study-01/` 的 limitation 保留不覆盖，
以本节更正为准；这些旧结果的 DTB hash 和 semantic checks 仍然通过。

初步人为构造 cache 时遗漏 name 指针，导致后续原始字符串比较走到异常路径
`0x43694`，执行审查钩子正确停止。检查发现 list 的首字段也被 lookup 读取后，
已移除这种构造方式；**没有放行 `0x43694` 或 mock 掉这个错误**。
最终版本只通过原始 lookup prime cache，不手工构造链表。

`--cached-path` 目前仅支持 root-level 路径（含 `/`），最多 64 个唯一值。
每次完整 range 写入后，读取原始 cache offset，再用**不读取 vendor cache 的
原始 libfdt path lookup `0x32590`**独立核对，避免拿同一缓存自证正确。
完整主线 study-03 / reader-study-02 的原始缓存检查值：

| path | before | after |
| --- | ---: | ---: |
| `/` | 0 | 0 |
| `/chosen` | 188 | 188 |
| `/memory` | 4380 | 4380 |
| `/reserved-memory` | 6064 | 6080 |
| `/soc` | 9532 | 9548 |

数值是 FDT structure offsets，不是物理地址或页码。小型回归还验证缺失 `reg`
时的属性创建、非零 reservation、root memory 前后 cache offsets，以及故意
损坏缓存后的独立核对失败。这里没有验证任意嵌套/同名 cache key 的通用正确性。

## 3. 原始 RAM protocol acquisition 与 cached wrapper

`tools/emulate_abl_ram_reader.py` 额外运行完整原始 reader
`0x1ac08..0x1adbc` 和 cached wrapper `0x1adc0..0x1ae9c`。已逐指令查看这段
反汇编后才添加窄执行范围。BootServices LocateProtocol 和 protocol `+0x18`
方法为**显式 synthetic services**；协议 GUID 来自已核对 hash 的原始 EFI。
没有读取真实 RAM protocol，没有声称取得了实际硬件范围。

`build/abl-ram-reader-study-02/manifest.json` 在同一 emulator 内：

1. 原始 wrapper 调用原始 reader。
2. mocked LocateProtocol 返回 synthetic protocol。
3. 首次 protocol 查询返回 `0x8000000000000005`，count=2。
4. 原始 reader 调用 pool 分配 32 字节，再调用协议填入两项假设范围。
5. 再次调用原始 wrapper，返回相同 pointer/count/ranges；没有再次访问协议。
6. **主机 driver**把得到的范围传给独立原始 memory writer，并检查上述原始
   node cache。总计 4591793 条原始指令，输出与独立两个范围 writer 完全相同。

这不是原始 full-fixup caller 的连续调用。缓存 RAM 范围的 globals
`0x65da8/0x65db0` 与 FDT node cache `0x74e88` 是两个不同机制。
protocol fill mock 只允许原始 probe 得到的 count 和实际 mock pool 分配大小，
不会向任意地址/越界 allocation 写数据。分配/释放没有模拟真实固件重用行为。

回归覆盖原始 locate failure、非预期 probe status、pool allocation failure、
fill failure、零 count、缩短 count、失败后重试、cache hit 和执行预算触顶。
原始返回码并非始终逐层照抄协议 status：例如 fill failure 本例转换为
`0x800000000000000e`，unexpected probe status 转为 `0x8000000000000018`。
这些均为指定 mock 输入下的原始分支结果，不扩大为真实固件行为保证。

## 4. 复现与回归

使用不存在的新输出目录，保留原有证据：

```sh
/tmp/opencode/m2181-abl-venv/bin/python tools/emulate_abl_memory_writer.py \
  --base build/dtb/sm8350-meizu-m2181-selected-noop-native-study.dtb \
  --range 0x80000000:0x10000000 --range 0x100000000:0x20000000 \
  --cached-path / --cached-path /chosen --cached-path /memory \
  --cached-path /reserved-memory --cached-path /soc \
  --out build/abl-memory-writer-reproduce
/tmp/opencode/m2181-abl-venv/bin/python tools/emulate_abl_ram_reader.py \
  --range 0x80000000:0x10000000 --range 0x100000000:0x20000000 \
  --base build/dtb/sm8350-meizu-m2181-selected-noop-native-study.dtb \
  --cached-path / --cached-path /chosen --cached-path /memory \
  --cached-path /reserved-memory --cached-path /soc \
  --out build/abl-ram-reader-reproduce
/tmp/opencode/m2181-abl-venv/bin/python -m unittest discover -s tests -v
```

最终完整隔离环境回归：**92 tests，全部通过**，日志
`notes/continuation-host-tests-memory-ram.log`。新增 writer/parser/cache 14 项，
reader/cache/pipeline 13 项。之前 65 项继续通过。

## 5. 下一技术边界

原始 full-fixup caller 从 `0x229a0` 开始，后续已继续读取到末尾 `0x241c4`，
并在 `build/abl-fdt-caller-audit-01/` 逐字校验完整 `[0x229a0, 0x241c8)`。
此前“只检查到 `0x23014` 邻近范围”的进度描述已过时。
**仍未执行此 caller**；新增执行仅为独立原始 RAM auxiliary helper，见上述
后续笔记。postprocessor/timer 依赖和输入/容量合同仍有未审查部分；不能把静态
inventory 当成执行 allowlist，也不能 mock 掉未解释分支。

仍未解除：installed ABL 身份、真实 RAM/getter 值、normal-boot caller/partition
loading、完整动态 fixups、kernel/initrd/DTB 最终 placement、AVB acceptance、
PMIC/供电/Type-C 安全性。假设 RAM map **没有**被用于打包或手机启动。
