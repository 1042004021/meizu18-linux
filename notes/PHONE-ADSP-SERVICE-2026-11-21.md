# 真机 ADSP / charger 服务与主线接管审查（2026-11-21）

本轮承接 `PHONE-USB-POWER-RUNTIME-2026-11-21.md`，只读检查实际固件与
本地 Linux 6.18 的 loader / service mapper。证据在
`build/phone-adsp-service-01/`。未写手机分区、重启、切槽、控制 remoteproc、
重启服务、调用 PAS 或改动主线候选。

后续主机侧 staging 已完成，见 `notes/ADSP-SERVICE-STAGING-REVIEW.md`：
独立解析内建配置、生成不可启动的 firmware-only archive 和禁用态 DTB，
未覆盖原候选。并明确更正本板 loader 为 CONFIG_QCOM_Q6V5_PAS，而不是
非 TrustZone 的 CONFIG_QCOM_Q6V5_ADSP。主机回归增至 114 项全部通过。

## 实际 ADSP 正在运行，不是因 remoteproc class 缺失就没启动

本次重新确认 root、B 槽、Android boot_completed=1 和原 fingerprint。
原厂使用 `/sys/bus/msm_subsys/devices/`：`subsys6/name=adsp`，
`state=ONLINE`。`soc:qcom,msm-adsp-loader` 已绑定 `adsp-loader`。
因此前次未匹配到 remoteproc class 节点只是框架差异；原厂 ADSP 的在线状态
已有直接 sysfs 证据，不再停留在猜测。

这不等于证明下次启动时 ADSP 无需重新加载，也不等于证明主线可以无缝接管。

## 已读取实际固件和 charger 服务定位数据

从 `/vendor/firmware_mnt/image/` 读取 `adsp.mdt`、`adsp.b00` 至 `.b25`、
`adspr.jsn`、`adspua.jsn`：共 29 个文件、17382017 bytes。
另单独读取 `battmgr.jsn`。每个文件均核对设备读取前、本地和设备读取后
SHA256；记录在 `firmware-manifest.json` 与 `battmgr-manifest.json`。
这是当前安装文件系统中的固件，不是运行中 DSP 内存回读，也未证明它们
一定是本次启动实际加载的每一字节。

`battmgr.jsn` 明确给出：

```text
domain: msm/adsp/charger_pd
qmi_instance_id: 74
service: tms/servreg
```

本地 `drivers/soc/qcom/qcom_pd_mapper.c` 的 SM8350 表包含
`adsp_charger_pd`，domain 与 instance 都匹配；mapper 给每个 domain 注册
`tms/servreg`。PMIC glink 的 PDR lookup 也使用同一 domain/service。
`service-compatibility-01.json` 保留核对结果和审阅源文件 SHA256。
**服务定位元数据是相容的；不再把“未知 charger PD 路径”当作缺口。**
这不证明实际 QRTR/PDR 握手成功或 vendor 消息协议完全兼容。

## ADSP 固件的静态装载范围相容

`adsp.mdt` SHA256：
`a0c4768c2544d6ebe9565ae68d7816e273689b38be0c12626e4394300d1eba85`。

按本地 `mdt_loader.c` 的 ELF32、PT_LOAD、hash segment、relocation 和范围
规则检查，得到：

- 27 个 program headers；25 个有效可加载段，包括末尾零文件长度的 BSS 段。
- 可重定位；原始最低 paddr=`0x87300000`，按页取整的最高端=`0x89800000`，
  跨度正好 `0x2500000`（38797312 bytes）。
- 按 loader 的最小地址相对重定位规则，落入实际 live FDT ADSP 保留区
  `[0x86100000, 0x88600000)`；所有段均在范围内，filesz 均不大于 memsz。
- 所有需要的非零文件段都已读取，长度与 header 完全一致。
  header 26 的 filesz=0，因此不需要虚构不存在的 `adsp.b26`。
- MDT 的 916-byte header 加 7712-byte hash segment 正好等于文件长度；
  内嵌 hash segment 与 `.b01` 一致。这里只比对 bytes，未验证签名。
- 当前实验 DTB 的 ADSP memory-region 也正好指向这个实机范围，但节点仍
  disabled，没有在本轮打开。

完整逐段结果在 `adsp-mdt-layout-01.json`。这些只解除“已知格式/段文件缺失/
装载范围不合”的疑问，**不解除 SCM/PAS 认证、启动交接、时钟/电源与电气安全
门槛**。

## 接下来怎样进入可测试阶段

1. 固件来源、charger domain/instance、静态装载范围已有实机支持。
   后续不必继续靠通用 HDK 猜这些值。
2. 下一项是准备独立的 **主机侧 service staging 审阅件**：列出精确内核模块
   依赖、固件路径和大小，隔离不需要的 APR/audio 消费者，审查 glink / QRTR /
   PDR / PD mapper / UCSI / battery 的启动顺序。现有 review-01 不直接覆盖。
3. SM8350 PAS 描述为 auto_boot=true；所审阅 qcom_pas_ops 提供 load/start/
   stop，而没有 attach/detach。不能把启用该节点称为“只旁观现有 ADSP”。
   开始启动远端前，必须审查实际 SCM/PAS 路径、代理电源域及固件服务恢复条件。
4. 即使服务 staging 通过，USB 父电源 wiring 与供电保持仍需独立证据；
   完整 ABL fixup、placement、AVB/临时 boot 和恢复流程也仍需完成。
5. 只有这些门槛满足后才安排短时、可回退的真机实验；本轮没有启动新的
   主线镜像，review-01 仍为 **NO-GO**。

## 证据显示修正

第一份 `live-adsp-nodes.json` 的显示启发式曾把某些全零/零前缀二进制属性
误显示为字符串。`live-adsp-nodes-02.json` 明确取代它：保留每个属性原始 hex，
只对已知字符串属性解码。原 live FDT 二进制未变，范围分析使用原始 bytes，
不使用那份显示结果计算地址。
