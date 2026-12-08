# 实机阶段定位：入口与 start_kernel（2026-11-22）

用户在上次明确关机暂停后重新连接设备并要求续接。本轮只做已有 boot_b
范围内的单因素阶段标记，不重复恢复原厂，不新增 vbmeta/DTBO/引导分区写入。
截至本文件创建时，尚无主线 USB/log/init 成功证据。

## 1. 外层入口关机对照：已实际运行

`build/firstboot-entry-probe-01/`。
以最后刷入的 Haven 版 boot 为基准，仅改变 kernel-relative
`[0x40,0x64)`（boot file `[0x1040,0x1064)`）36 字节。
头部、内核、DTB、ramdisk、布局与其余填充完全一致；逐字核对反汇编。
该诊断入口不执行 Linux：PSCI `0x84000008` SYSTEM_OFF、SMC、x1..x3=0，
若意外返回则 WFE 自循环，不再重复固件调用。不写 MMIO/存储。

boot 输入 SHA256：
`a89ca5a4e6e4bbc32ef46d86cc523771d768a1af240a6488af596e0dfccb66b0`。
实际只刷 boot_b，sending/writing/reboot 明确 OKAY；本轮未切槽。
30 秒观察未再看到目标 ADB/fastboot。

用户先报告充电图标，随后更正为充电图标/黑屏循环；拔 USB、不按键观察
约 20 秒后保持黑屏。这与 SYSTEM_OFF 后外部供电重新拉起离线充电的解释
相符，支持入口已经接到控制权，**不是 Linux 执行/正常关机日志证明**。
不能把首次“画面固定”选择当最终结果，也不能把仅 USB 消失算成功。

## 2. start_kernel 同类标记：已准备，尚未刷入

`build/firstboot-startkernel-probe-01/`。
恢复正常外层 shim，与 Haven 正常版逐字节比较，只在内部主线
`start_kernel` 前 32 字节放同样的 PSCI SYSTEM_OFF/WFE 标记。
不用入口关机版作基线：外层必须能继续进入内核。

自行构建 vmlinux 符号 `start_kernel=0xffff800081e7038c`，内核 Image
offset=`0x1e7038c`，boot offset=`0x207138c`。ELF section bytes 与
实际 Image 目标独立一致；函数原字节和反汇编已保存。没有重编内核或
同时改驱动/DTB/参数；只有这 32 字节不同。

boot 输入 SHA256：
`70486fd793706bcee8d59dbfc428c78301d3c29405706f44c8754663a7bb5398`。
若出现与入口版一致的关机/充电表现，支持 Linux 已经过 primary_entry、
早期页表/MMU 与 primary switch 到达 C 入口。若失败，也不能仅据无关机
推断具体异常原因。该版故意在 C 入口停止，不是正常 OS 或 init 成功。

当前手机拔线黑屏，需用户手动回 fastboot 并接线才能进行第二阶段。
本文件后续实际操作与结果以各编号目录新日志和追加记录为准。

### 第二阶段已执行

实际只刷 start_kernel 标记 boot_b、reboot 均明确 OKAY；无切槽。
用户报告“闪屏、充电、重启”，随后按要求拔 USB、不按键观察约 20 秒，
确认保持黑屏。该结果与第一阶段 SYSTEM_OFF 表现相符，支持正常 shim
进入 Linux 并越过早期汇编/MMU到达 start_kernel 位置。仍是关机对照，
不是用户态、驱动或 kernel console 的成功证明；不可记录为完整开机。

## 3. PID 1 内核初始化入口标记：已准备，尚未刷入

`build/firstboot-pid1-probe-01/`。
同一正常 Haven boot 基准，仅改变 `kernel_init_freeable` 前 32 字节。
正常 shim 和 start_kernel 恢复为基准内容，没有累加之前的关机标记。
真实 ELF section bytes 与 Image 目标再次独立核对一致。
Image offset=`0x1e7105c`，boot offset=`0x207205c`。

boot 输入 SHA256：
`d6e7e2ffb1f0f037c6ec8f235cb60c69c6d07f31956d1761668f4b01d43ded6a`。
若同类关机出现，支持核心 start_kernel 初始化和 PID 1 kernel thread
调度已通过，尚不意味着 `/init` 或外设成功。若仍复位则将范围收窄到
start_kernel 入口之后、PID 1 内核入口之前，需要定位而非盲改 USB。

### 第三阶段已执行

只刷 boot_b/reboot 明确 OKAY，未切槽。用户实际报告 Meizu 后重启，随后
离线充电循环，拔 USB 后保持黑屏。与前两个 SYSTEM_OFF 对照同类，支持
已调度到 PID 1 的 `kernel_init_freeable` 入口（此时该函数体没有执行）。
这不证明 initcalls 完成、USB 驱动成功或用户态存在。

## 4. init exec 入口标记：已准备，尚未刷入

`build/firstboot-initexec-probe-01/`。
同正常 Haven boot 基准仅改 `run_init_process` 前 32 字节；所有此前标记
恢复正常。Image offset=`0x14b60`，boot offset=`0x215b60`，ELF/Image
原字节一致。输入 SHA256：
`0029d5d537139dd46759924a654871f47e79e5e42c028b0f38a24e94b0a97935`。
目标是判定能否完成 kernel_init_freeable/initcalls/async/free-initmem，
到达初始用户态 exec 尝试。标记会在 `kernel_execve` 前主动关机，不执行
`/init`。预期路径来自强制 cmdline 的 `/init`，但这个关机标记不记录实际
argument，不能单凭它声称已经执行或打开了 `/init`。

### 第四阶段结果不同：未确认标记到达

实际只刷 boot_b/reboot 明确 OKAY，未切槽。45 秒主机监测无目标 USB，
用户观察多次快速黑屏闪动，随后 Meizu 首屏重启，整体呈大循环，与此前
主动关机/离线充电结果不同。用户随后已手动回到 fastboot。没有确认
run_init_process 标记命中，也没有 `/init` 执行证据；不能推断具体驱动。

## 5. 中间阶段 do_basic_setup 标记：已准备，尚未刷入

`build/firstboot-basicsetup-probe-01/`。
基准同一 Haven 正常版，仅替换 `do_basic_setup` 前 32 字节，其他标记
恢复正常。Image offset=`0x1e71224`，boot offset=`0x2072224`。
目标处 ELF 与 Image 一致；原始 40 字节函数反汇编完整保留，标记不跨函数。
该位置在 kernel_init_freeable 的 workqueue/pre-SMP initcalls/SMP 准备
之后，主要 built-in initcalls 之前。用于分割第三阶段和第四阶段之间的范围。
输入 SHA256：
`ae7f05cdcc155a8d4a847456a936028dc898718d3310a97078ddcc900aba22f2`。

### 第五阶段已执行，未确认标记命中

第一预检发现已由前一轮循环回退 A，未刷即停；随后按既有 B 测试范围
set_active b（明确 OKAY）、仅刷 boot_b 并 reboot。用户观察 Meizu
闪屏重启，没有电池/离线充电效果；约 39 秒时主机出现 fastboot 是用户
**手动**进入，不能记作自动返回。do_basic_setup 标记到达未获确认。

## 6. do_pre_smp_initcalls 入口对照：已准备，尚未刷入

`build/firstboot-presmp-probe-01/`，仅改同基准目标入口 32 字节。
Image offset=`0x1e7119c`，boot offset=`0x207219c`。
输入 SHA256：
`5495ca2e82244c498033b410078011e975d997549c513ecac9235b490453befd`。
该位置在 workqueue_init/init_mm_internals 之后，早期 initcall 循环之前。
同时从真实自建 vmlinux 的 PREL32 table 解码了 39 个早期 initcall，库存
保存在第五阶段目录 `pre-smp-initcall-inventory.json`。它是静态顺序清单，
不是每个调用已成功的证据。Haven 实验 handoff 也在这个早期区间内。

### 第六阶段已执行

仅刷 boot_b/reboot 明确 OKAY，未切槽。用户报告“闪屏充电 logo”，与前面
SYSTEM_OFF 表现相容；本轮未另行确认拔线结果。32 秒主机看到了 fastboot，
其手动/自动来源未单独确认，不据此断言内核自动复位。此结果支持早期
initcall 入口可达，仍不证明循环已完成。

## 7. 早期 initcall 返回边标记：已准备，尚未刷入

`build/firstboot-after-presmp-probe-01/`。
从真实 Image 解码唯一 `kernel_init_freeable -> do_pre_smp_initcalls` BL
（`0xffff800081e71104`），在其 fallthrough `0xffff800081e71108` 放 32 字节
关机标记，正处于 `smp_init` 调用前。所有此前函数入口恢复原字节；
parent 函数/ELF 原字节和 BL 目标独立核对，不以源代码行号猜地址。
输入 SHA256：
`8042d55dbfe0e33ebea003a9ce8862f40299285811d972afc55ac9d0b8296e01`。
同类关机支持早期 initcall 循环返回（不代表各自 status=0）；失败则该返回
边未获确认，应收窄到循环内部，而非直接开始改 major USB/DSP 驱动。

### 第七阶段已执行

仅刷 boot_b/reboot 明确 OKAY，无切槽。用户报告进入充电图标循环并再次
说明“充电 logo 重启”；不记作稳定显示或稳定关机。本轮表现与前面的
PSCI 标记相容，支持早期调用返回边可达；未另行断线复核或读出返回 status。

## 8. smp_init 返回边标记：已准备，尚未刷入

`build/firstboot-after-smp-probe-01/`。
唯一直接 BL `kernel_init_freeable -> smp_init` 在 `0xffff800081e71108`，
标记放 fallthrough `0xffff800081e7110c`，boot offset=`0x207210c`。
所有此前标记移除，基准只变该处 32 字节。
输入 SHA256：
`4368fa96e0706cb8685bf707555ce66de0d08df18540a5c0dcde48f58c1b4f81`。
用于区分 smp_init 本身与后续 sched_init_smp/workqueue topology/async/
padata/page_alloc 初始化；不把 maxcpus=1 等同于 smp_init 完全不执行。

### 第八阶段已执行

仅刷 boot_b/reboot OKAY，未切槽。用户确认“充电图标与黑屏循环”，与
SYSTEM_OFF 标记相容；本轮未另行断线复核。主机曾看到 fastboot 随后消失，
其按键来源未单独确认，不以 USB 变化推断成功/复位。支持 smp_init 返回，
不是所有 CPU/驱动/服务均正常的证明。

## 9. page_alloc_init_late 之前标记：已准备，尚未刷入

`build/firstboot-before-pagealloc-probe-01/`。
验证相邻 padata_init / page_alloc_init_late 的 BL 目标，在前者返回、
后者调用之前 `0xffff800081e7111c` 放 32 字节标记，其他内容不变。
输入 SHA256：
`dde3ff5d980f0f788f5f3abcaccc3f36f5ee34ff153449e85779f5176a3fbbea`。
同类关机支持此前 sched_init_smp/workqueue topology/async/padata 返回；
若无标记，则继续拆分这四个调用，不先修改页面分配器。
捕获 live FDT 的 header reserve map 已再次静态核对，只有全零终止项，
不是漏复制非零 header reservation 的证据。固定 reserved-memory 仍以
此前 native DTB 与 captured stock extent 对照为准。

### 第九阶段已执行

仅 boot_b/reboot OKAY，无切槽。用户确认充电图标/黑屏循环；与关机
标记相容，本轮无单独断线复核。支持 padata 返回/page_alloc_init_late
之前边界可达，不能据此先下内存根因结论。

## 10. page_alloc_init_late 返回边：已准备，尚未刷入

`build/firstboot-after-pagealloc-probe-01/`，标记在 `0xffff800081e71120`，
紧接 page_alloc_init_late 返回、do_basic_setup 调用之前。只有基准32字节
改变，不覆盖 do_basic_setup 的函数入口。
输入 SHA256：
`bfceec62e23d3b95da02533edfa04bd995bb9479dd97380e200a55173ad03ef7`。
如果同类关机，则页面函数已返回、需重新评估旧函数入口标记的有效性；
如果仍无标记，则把问题收窄到页面函数内部。当前 config SHADOW_CALL_STACK
与 FTRACE 均关闭，未发现动态 SCS/ftrace 改写标记的配置证据；不据此声称
已排除所有 runtime patching。CONFIG_DEFERRED_STRUCT_PAGE_INIT 未启用。

### 第十阶段已执行

只 boot_b/reboot OKAY，无切槽。用户确认充电图标/黑屏循环，与标记相容。
支持 page_alloc_init_late 返回，**不再使用旧 do_basic_setup 函数入口探针
的不同表现把页面分配器列为已确认故障**；函数入口标记有效性/现场反应
仍有不确定，后续改用实际调用返回边继续定位。

## 11. do_basic_setup 返回边：已准备，尚未刷入

`build/firstboot-after-basicsetup-probe-01/`。
标记位于 `0xffff800081e71124`，do_basic_setup 返回/wait_for_initramfs 前，
只有32字节改变，所有此前标记移除。输入 SHA256：
`004ec0a3a41ed9b62478c81c322d4a5a000a6b3b80b355a94061f61c02086453`。
目标是判断主要 builtin initcalls 循环能否返回，不证明每个 driver status=0。

### 第十一阶段已执行，返回边未确认

只 boot_b/reboot OKAY，无切槽。用户确认 Meizu 闪屏重启，没有此前充电
图标表现；之后已按要求停在 fastboot。与第十阶段页面函数返回边对照，
将调查范围收窄到 do_basic_setup/主要 initcalls；具体失败 driver 仍未知。
不再继续遍历所有非必要外设，转为 CPU/RAM/native-init 最小首启候选。

## 转向最小首启候选

`build/firstboot-cpu-init-01/`、`dts/sm8350-meizu-m2181-cpu-init-01.dts`、
`initramfs/init-cpu-proof.S`。先前 USB tree 虽关闭 GPU/显示/DSP 本体，
独立 GMU/GPUCC/DISPCC/LPASS pinctrl/IOMMU 等节点仍默认 enabled；这是
首启探测范围过大，不等于已定位到其中一个导致复位。

新 DT 保持所有 RAM/reg/carveout/根身份/PSCI/timer/GIC/ramoops 属性不变，
仅有 76 处预定 status 改为 disabled。SoC 下唯一活动节点为 GICv3；无
USB、显示、DSP、SCM/SPMI、时钟/供电、SMMU 等外设探测。固定 reserved
memory 和 captured splash extent 未改，FDT header reserve map未改。

新 init 是 1616 字节原生静态 AArch64 ELF，无外部 interpreter/shell。
写 `/dev/kmsg` 的 `M2181_CPU_INIT_01: USERSPACE_REACHED` 和 uname release，
睡眠3秒后用 Linux reboot syscall POWER_OFF 请求关机，若返回则继续睡眠，
不退出PID1。不 mount/读写手机存储、load firmware 或控制外设。
所有直接内核关机探针移除；该候选是完整正常 kernel->native-init 路径。
没有直接日志时，物理关机表现只能作为支持，不能冒充读到了用户态标记。

独立构建 `build/kernel-cpu-init-01/`，未覆盖之前 vmlinux/Images/probes；
配置相对 Haven 版仅 INITRAMFS_SOURCE 改变。准备时尚未刷入，构建结果和
镜像/实际操作以新目录完整日志与后续追加为准。

### 最小候选已编译并打包

独立编译成功29.921秒，inner Image 40393216 bytes、运行需求41222144 bytes，
SHA256 `aeab272de95d2aaeb5763d956ad02f7d4ac85f06ca0bdbb6ba41816cd1fae455`。
实际 Image 的 `__irf_start/__irf_end/__initramfs_size` 与产生的压缩 cpio
逐字节/长度一致，不只检查生成文件；嵌入IKCONFIG与构建config完全一致。
原生init ELF PT_LOAD/无INTERP、已核对6项syscall/magic和目标反汇编。
正常shim恢复，无直接内核关机探针，DTB在内核运行/BSS范围之外。
独立AOSP解包kernel与shim字节一致。

`build/firstboot-cpu-init-01/boot_b-cpu-init-01.img`，100663296 bytes，SHA256：
`1adb28efe77207a8385a9b3e0f9aa061699d98f15d6fc1021c9845e1ba93ee58`。
本文追加时尚未刷入；若后续只观察到充电/关机而没有真实marker日志，
仍不得宣布用户态成功。之前的USB/服务/探针构建与证据未覆盖。

### 最小 CPU/native-init 候选已实机启动

只刷 boot_b（SHA256 `1adb28efe77207a8385a9b3e0f9aa061699d98f15d6fc1021c9845e1ba93ee58`），
sending/writing/reboot 均明确 OKAY，无切槽；完整输出在
`build/firstboot-cpu-init-01/hardware-operations.txt`。主机 45 秒监测无
ADB/fastboot（该版本有意不启用 USB）。用户观察“充电图标，拔线黑屏”；
拔线后保持黑屏，与前几轮 SYSTEM_OFF 表现一致。

解释边界：该镜像不含内核关机探针，这一表现与 native `/init` 执行到
`reboot(POWER_OFF)` 相容，但**仍未读到** `M2181_CPU_INIT_01:
USERSPACE_REACHED` 或 uname，不能据此宣称已确认用户态、驱动或日志成功。
主机端没有任何主线日志，pstore 也未取得。


### 窄范围 USB 调试版已实机启动

输入 `build/firstboot-usb-narrow-01/boot_b-usb-narrow-01.img`，SHA256
`c1a3f790fad2bd7ee36aea66383dda516e8467b21d3f5dedd127548782057b2d`。
仅 boot_b 写入（明确 OKAY），未写其他分区；此前 current=a 由本文件前段
的 A 槽只读尝试造成，本轮按既有范围切回 b。SoC 下仅启用 13 个子节点：
GCC、IPCC、5 个 interconnect、RSC/RPMh、SPMI、USB2 HS PHY、refgen、
usb_1；GPU/显示/DSP/IOMMU/UFS/LPASS/TSENS 等仍关闭。

主机 70 秒内未发现 1d6b:0104 或任何手机 USB 设备；监测结束后 ADB 与
fastboot 均不可见。没有主线日志、没有 gadget、没有 shell。不能据此区分
“内核再次复位”“USB 未初始化”或“init 未绑定 UDC”。物理画面需用户确认。
