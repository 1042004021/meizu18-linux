# Full FDT caller：静态依赖清单与独立 RAM auxiliary helper

日期：2026-11-21。**仅主机研究，review-01 仍为 NO-GO。**
没有设备命令、重启、刷写、切槽、AVB 修改或 boot/vendor_boot/DTBO 候选重打包。
原有研究目录和测试日志均保留。

## 1. 完整 caller 的 pinned static audit

新增 `tools/audit_abl_fdt_caller.py`，复用 `audit_abl_followup.py` 的原始 EFI
身份、disassembly 校验及 ARM64 branch/address decoder。固定源 SHA256：
`187ade1e95342cae4334b6a860e28b8761ed92bd121037af5c59a34007aa4f92`。

`build/abl-fdt-caller-audit-01/manifest.json` 校验 caller 的完整半开区间
`[0x229a0, 0x241c8)`，共 **1546 条原始指令**，包括尾部 failure instruction。
该区间字节 SHA256：
`3242015c374e337c6c1d07fa803f61af074895cb6413d99c65aacb665be8fee4`。
连同明确列出的 helper/full-or-prefix 区间共核对 **2343 条**。

逐字解码得到 caller 线性范围中的 **263 个直接 BL call sites、42 个唯一直接
target、4 个 BLR**。同时保留 B、条件分支、register transfer、目标是否仍在
被审查区间；不以人工抄录调用清单代替原始字节检查。
这是静态指令 inventory，**不证明所有分支可达、不构成传递依赖闭包，也不是
执行 allowlist**。依赖的 prefix-only 范围在 manifest 中明确标注，不能当成
对应函数已完整审查。

四处直接 caller 的 indirect call：

| call site | 已定位的数据来源/方法 |
| --- | --- |
| `0x23180` | BootServices `+0x140` LocateProtocol，GUID bytes 位于 `0x5c430` |
| `0x23204` | 该协议 `+0x8` 方法，接收先前分配的 208 字节 buffer |
| `0x2336c` | global `0x74eb8` 所指 runtime table 的 `+0x48` GetVariable，UTF-16 `DisplaySplashBufferInfo` |
| `0x23ae8` | 同上，UTF-16 `DisplayDemuraInfo` |

两个 runtime variable 共用位于 `0x5c1f0` 的 vendor GUID。字符串 ADRP/ADD、
encoding 和 NUL terminator 与原始 EFI 逐一检查；间接调用 load chain 的关键
指令也有显式断言。这些是匹配 OTA 的静态事实，不是已安装 ABL 的身份确认。

## 2. 新确认的执行前置条件

- 原始 `0x1aea0` 再次 LocateProtocol，使用与 RAM reader **同一个**
  `0x5c3c0` GUID；协议 revision 必须**严格大于 `0x10000`** 才会调用
  method `+0x20`。先前 `RamReader` 的独立 fixture 只有 revision=0、
  `+0x18` 方法，不能直接沿用为 full caller 的完整协议实现。
- caller 在 `0x23010` 把 scratch output 传给该 helper；成功路径随后在
  `0x23048` 读取 uint32。这只定位了 caller 的读宽，**没有恢复完整方法 ABI
  或输出值的真实硬件含义**。
- `0x241c8` 是另一协议边界：LocateProtocol GUID 在 `0x5c330`，随后调
  `+0x8`，参数包括 key `0x5c240`、长度 8 和 caller output pointer。
  本轮仅静态审查，没有执行该 helper、没有假定它是真实随机数源。
- `0x256d8` 缓存 `0x65e2c/0x65e30`，调用 `0x3c74c` 和 `0x3c714`
  取得/处理 counter 参数。不能不审查这两个依赖便放行 timer 或随便返回 0。
- `0x242e0` 的 `/firmware/android/fstab` 处理、`0x45508` 的 `bootinfo`
  构造、`0x45cd0` 的 `/firmware/android` 属性写入和 `0x2fd70` 的协议
  postprocessor 仍有未完整审查的部分。conditional `0x24900/0x24ab0`
  涉及 display `reg` / `qcom,demura-panel-id`。所以将来 full caller 的验证
  必须报告真实 semantic differences，不能沿用“只有 memory reg 变化”的断言。

### FDT backing capacity 不能照搬先前 writer 的 +4096 fixture

`0x22afc` 的原始 open-into 调用把**同一指针**作为 source 和 destination，
主机必须独立保证 backing allocation 大小。`0x22ae8/0x22aec` 的扩容长度为
uint32 运算 `old totalsize + strlen(x1) + 0x800`，随后观察到的是 zero test；
这不能取代主机端 overflow/capacity 检查。

另一个易错点：`0x22abc` 的 `mov w9, #-0x801` 实际写入 **w9=0xfffff7ff**
并将 x9 高 32 位清零，之后 `0x22ac0` 用 **x9** 做加法。因此不能直接把
该比较翻译为 signed `strlen - 2049`。audit 保留精确关键字和这个限制；
没有据此为完整 caller 制造一个看似“够用”的输入或放宽内存区域。

## 3. 新的窄执行：独立原始 `0x1aea0` helper

新增 `tools/emulate_abl_ram_aux.py`，单独派生自先前 reader，**不改变原有
RamReader fixture**。唯一新增原始执行区间是已完整查看并校验的
`[0x1aea0, 0x1afe8)`；原始 executable pages 继续只读，预算继续逐调用
60000000 instructions / 90000000 microseconds。

`build/abl-ram-aux-study-01/manifest.json` 使用显式 synthetic revision
`0x10001` 和 synthetic uint32 output `0x12345678`。在同一 emulator 中由
**主机 driver**先执行原始 reader → cache hit，再独立调用原始 auxiliary
helper；原始 helper 自己完成 revision check 和 `+0x20` dispatch。
协议发现、`+0x18` 数据与 `+0x20` 输出仍然全部 mock。

结果：151 条原始指令，auxiliary status=0，输出 bytes=`78563412`，scratch
context 恢复，output canaries 和原始 executable bytes 不变。既有 RAM cache
没有因这个独立 helper 被破坏。没有执行 caller 的 RAM free/cache clear，也
没有创建新的 DTB 或把 auxiliary 假设值用于 boot candidate。

分支回归额外保留了两个不能被“成功 mock”掩盖的行为：

- revision≤`0x10000` 时，原始代码返回 unsupported `0x8000000000000003`，
  不调用 `+0x20`；method error 与 LocateProtocol error 都按原始 helper 保留。
- synthetic LocateProtocol 返回 success **但 interface=NULL** 时，原始 helper
  也返回 success，却不写 output。测试明确检查这个反例；不能将 status=0
  本身当成完整 output 已初始化的证明。

## 4. 复现与测试

以下 out 必须是尚不存在的新目录：

```sh
python3 tools/audit_abl_fdt_caller.py --out build/abl-fdt-caller-audit-reproduce
/tmp/opencode/m2181-abl-venv/bin/python tools/emulate_abl_ram_aux.py \
  --revision 0x10001 --value 0x12345678 --out build/abl-ram-aux-reproduce
/tmp/opencode/m2181-abl-venv/bin/python -m unittest discover -s tests -v
```

完整 Unicorn 环境套件：**106 tests，全通过**，日志
`notes/continuation-host-tests-fdt-caller-aux.log`。新增 static audit/decoder
5 项、auxiliary validation/dispatch/failure/cache/budget 9 项；原有 92 项仍通过。

## 5. 下一步和仍未解除的边界

先完成 timer 原始依赖、输入 x2/x3 合同、FDT backing capacity 与 postprocessor
完整审查，明确新发现协议/variables 的容量和失败分支，再设计 caller 的分阶段
执行。尤其不要因为地址已出现在 audit 中就允许执行，或把未解释的协议失败改为
success。尚无 full caller 的连续执行，也未验证 final kernel/initrd/DTB placement。

installed ABL、真实协议/RAM/getter 值、normal boot/partition loading、AVB 和
PMIC/电源/Type-C 安全门槛均保持未解除；没有产生 hardware-ready 候选。
