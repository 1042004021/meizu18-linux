# ADSP / charger 主机侧 staging 审阅（2026-11-21）

## 状态与本轮产物

已将上一轮的“准备 service staging”落实为独立、可复核的主机产物：
`build/adsp-service-staging-01/`。**这是禁止启动的集成审阅件，不是新 boot
候选。** 未访问手机、未编译新的内核 Image、未打包 boot/vendor_boot，
没有覆盖原 USB build 或 review-01。

新增可复用输入/工具：

- `config/adsp-service-review.fragment`：在原 USB 配置副本上解析的内建服务链。
- `dts/studies/sm8350-meizu-m2181-service-review.dts`：服务路径/固件名的禁用态
  审阅树；隔离 APR 和 FastRPC，不启动远端或 PMIC glink。
- `tools/prepare_service_staging.py`：离线检查配置和固件读回 manifest，生成
  不含 init 的 firmware-only archive，拒绝覆盖已有输出目录。
- `tests/test_service_staging.py`：8 项新测试，覆盖错误 loader、模块依赖、
  helper、文件集、hash、路径穿越、重复项、symlink 和确定性归档等。

## 重要更正：SM8350 的 PAS loader

实际节点 compatible=`qcom,sm8350-adsp-pas`，匹配的是
`drivers/remoteproc/qcom_q6v5_pas.c` / **CONFIG_QCOM_Q6V5_PAS**。
CONFIG_QCOM_Q6V5_ADSP 对应非 TrustZone ADSP loader，不能替代它。
此前列出 Q6V5_ADSP=m 只能说明那个功能是模块，并未正确指出本板 PAS 节点
所需的 loader；原 review-01 的 Q6V5_PAS 实际也为 m，因此“原 RAM 环境缺少
这条服务链”的结论仍成立，但具体所需符号现已更正。

## 配置解析结果

以 `build/kernel-usb/.config` 的副本运行 merge_config + olddefconfig，
输出在 `kernel-config/.config`；原配置未动。

- USB 原有两份要求和新服务 fragment 合计 87 个请求符号全部满足。
  结果在 `config-audit.json`，不是仅检查 fragment 的声明。
- 打包工具另外要求 38 项架构/传输/loader/service/固件装载依赖实际为 y。
  此路线选择内建服务链，避免原 init 没有模块、modprobe/udev 的问题；
  **并未声称已经编译链接或获得实际 .ko 依赖图**。
- 覆盖 PAS、SMEM/SMP2P/IPCC、GLINK SMEM、QRTR/QRTR_SMD、SYSMON、
  PDR/PD mapper、PMIC glink、UCSI 和 battery manager；select 导出的 MDT、
  Q6V5 common、RPROC common、QMI/PDR 消息等也检查为 y。
- PMIC_GLINK 依赖 DRM，所以独立配置将 DRM 和所需 AUX HPD bridge 内建。
  不因此启用板级 MDSS，也没有给 DisplayPort 补猜测的 GPIO/mux。
- 关闭 Android 用户态 firmware helper，EXTRA_FIRMWARE 仍为空。
  本地 firmware loader 的文件读取路径先调用 wait_for_initramfs；未来如形成
  经审核的启动环境，固件应先存在于 initramfs 的 lib/firmware，而不是等 /init
  挂载 Android vendor 分区。
- 完整符号差异保留在 `firmware-review/manifest.json`，不要将原模块配置与
  新内建配置混用；这份新配置目前尚未生成 Image。

## 固件归档与路径

`firmware-review/firmware-only-review.cpio.gz`：8900376 bytes，SHA256：
`bdcf31e4a48ce2e10706e03272396ae4d053721be92a462ef9f73c70a7a67021`。

只包含目录和 27 个普通文件：`lib/firmware/qcom/meizu/m2181/adsp.mdt`、
`adsp.b00` 至 `.b25`。DTS 的 firmware-name 与该路径匹配，split loader
会在相同目录查找各 `.bNN`。没有 `.b26`，因为其 filesz=0；不创建伪造段。
归档没有 init、shell、设备节点、模块或启动脚本，**不能代替可启动 initramfs**。

输入文件必须来自上一轮核对的固定清单：29 项证据均重新检查 source/path、
size 和 SHA256；其中 JSN 仅作证据，不放进 firmware archive。kernel PD mapper
提供服务定位，不在这个 RAM 环境内新增依赖 Android 的 mapper daemon。
这些机制不证明 vendor 协议或签名已验证。

## 设备树审阅与原候选保护

审阅树仅有五处属性语义变化：增加禁用态 PMIC glink 的 compatible/status、
指定 ADSP firmware-name、禁用 APR 和 FastRPC。PAS、PMIC glink、APR、
FastRPC 全部仍是 disabled；没有添加 connector graph、PDO、父电源或 mux
GPIO，也没有更改内存保留区。

重编原基线，结果逐字节再现原 review-01 DTB；比较审阅树与基线，只有上述
五处变化。两者 dtc 都有同样的 24 项原有警告，新增警告为 0，日志原样保留。
这不是 dt-schema 全量验证；禁用态 stub 尚无完整连接器描述，不能直接启用。
详见 `dtb-semantic-audit.json`。

## 实际启动路径的安全含义

本轮针对本地 qcom_q6v5_pas.c 的 start/handover/stop 做了限定范围审阅：

1. SM8350 descriptor auto_boot=true，PAS ID=1，代理域为 lcx/lmx；其 DT
   同时依赖 XO、SMEM 状态、IPCC/SMP2P 等。不是启用一个纯查询节点。
2. start 会开启代理电源域/时钟，提交 PAS metadata，写入固件段，调用
   auth_and_reset，再等待最多 5000 ms 的 DSP ready。
3. ready 超时分支会调用 PAS shutdown，并执行相应资源释放；没有证据证明
   这种失败后仍保留可工作的 charger 服务。
4. handover callback 会显式释放临时 supply、clock 与 proxy-domain 投票。
   这些是驱动直接调用，不是 ignore_unused 能自动阻止的空闲资源清理。
5. PMIC glink 等到 RPMSG endpoint 和 PDR 服务状态均可用后才通知客户端；
   battery manager 随服务 UP 会请求通知。因此完整服务链不是“被动读取原厂
   运行态”，不能将启用它描述为完全无副作用。

以上只读源代码，没有执行任何 SCM、PAS、regulator 或 RPMSG 控制。
物理父电源、代理投票交接、vendor 协议和启动失败后的充电/Type-C 安全仍是
独立门槛。review-01 仍 **NO-GO**。

## 验证与下一项

完整主机回归 **114 tests passed**，见
`notes/continuation-service-staging-tests-02.log`。第一次测试启动器因此前
`/tmp/opencode` 临时 venv 已消失而未启动测试（tests-01.log 为空）；之后重新
建立同一路径并安装仍固定的 unicorn==2.1.4，环境日志另存，未改变执行边界。

下一项不是刷入这个禁用态审阅件：先核对 PAS/代理电源交接与板级父电源证据，
同时继续完成独立的 ABL fixup/placement 和可恢复启动路线。不要通过删除失败
检查、伪造供电或直接把 status 改为 okay 来制造“可启动”的假象。
