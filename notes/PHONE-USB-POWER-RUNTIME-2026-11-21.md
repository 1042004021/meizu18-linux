# 真机 USB / 电源运行态核对（2026-11-21）

证据目录：`build/phone-root-runtime-01/`。本轮仅通过已授权 root 读取文件，
没有 regulator/USB 控制写入、挂载 debugfs、重启、切槽或写入分区。
更正查询时仍确认 `uid=0`、slot=`_b`、`sys.boot_completed=1`。

后续只读核对见 `notes/PHONE-ADSP-SERVICE-2026-11-21.md`：现已从原厂
msm_subsys 证实 ADSP ONLINE，并取得实际 split firmware 与 battmgr 服务
元数据。charger domain/instance 与主线 SM8350 mapper 相符；静态重定位范围
也吻合实机 ADSP 保留区。下文“先核对”中的这些具体子项已有结果，但启动
交接、电源与实际协议握手仍未验证，不能因此打开 ADSP 或刷入 review-01。

## USB2 三路电源：消费关系与软件报告值已核对

`usb-rail-correlation-01.json` 将前次 hash 核对的 live FDT 与本次 sysfs
报告对应起来；`usb-rail-device-links-01.txt` 又确认三路均有指向
`88e3000.hsphy` 的 consumer devlink。

| stock HS PHY 属性 | regulator / RPMh 资源 | 运行态 microvolts | state / num_users |
| --- | --- | ---: | --- |
| `vdd-supply` | `pm8350_l5` / `ldob5` | 880000 | enabled / 1 |
| `vdda18-supply` | `pm8350c_l1` / `ldoc1` | 1800000 | enabled / 1 |
| `vdda33-supply` | `pm8350_l2` / `ldob2` | 3072000 | enabled / 1 |

这些是驱动/sysfs 报告，不是万用表测量。其范围与现有实验 DTS 的三路电压
约束相符，但不能据此宣称完整电源拓扑已经成立。

`pm8350_l5_ao`、`pm8350c_l1_ao` 分别也报告 enabled / 1，电压与相应普通
实例一致；对应 `_so` 实例报告 disabled / 0。devlink 可见 `_ao` 实例关联
`18591000.qcom,cpufreq-hw:qcom,limits-dcvs`。它们不是新发现的独立物理 LDO，
也不证明主线接管后 Android 的投票或固件状态会自动保留。

三路 provider 的 `proxy-supply` 都指回其自身的 regulator 子节点；它不是
LDO 的物理上游输入。子节点未提供上游 `*-supply`。
本地 Linux 6.18 `drivers/regulator/qcom-rpmh-regulator.c` 的资源表给出的
输入组名称分别是 `vdd-l3-l5`、`vdd-l1-l12`、`vdd-l2-l7`；这些只是驱动的
输入组命名，**不提供 M2181 实际接到了哪个 SMPS/外部电源的证据**。
不照搬 HDK wiring，也不新增虚构的 fixed regulator。

## USB / Type-C：原厂策略依赖不能由固定 peripheral 替代

- Type-C 当前 data role 为 device、power role 为 sink、port type 为 dual，
  power-operation mode 为 default；USB role switch 为 device。
- 修正后的 `usb-controller-state-corrected-01.txt` 显示真实
  `a600000.dwc3` UDC 为 configured，当前和最大速度均为 high-speed。
  `dummy_udc.0` 为 not attached，不能将它当作实体控制器。
- 同一快照 `is_a_peripheral=0`，原样保留，不拿这个单一属性否定 configured
  状态，也不臆测 vendor 语义；缺少的 power_supply USB 属性没有返回值。
- `firmware-services-01.txt` 确认原厂 PMIC glink、`ucsi_glink`、
  `qti_battery_charger`、`altmode-glink` 已绑定。
- live FDT 的 PMIC glink 指向 `PMIC_RTR_ADSP_APPS`、ADSP 和
  `msm/adsp/charger_pd`。本次 remoteproc class glob 没匹配到节点，不能据此
  断言 ADSP 未运行；原厂可能使用不同的子系统框架。

当前实验 DTS 固定 `dr_mode="peripheral"`，没有 glink/Type-C 连接器策略，
且禁用了主线 ADSP remoteproc。**尚无证据表明这种组合仍会维持原厂 Type-C、
充电保护和固件服务**；也没有证据证明它一定会失效。不能靠一次原厂系统下
的 sink/device 快照解除这项跨内核安全门槛。

## debugfs 和不写分区启动替代路径

已读取并成功 gzip 解码实际 `/proc/config.gz`：

```text
# CONFIG_DEBUG_FS is not set
# CONFIG_REGULATOR_DEBUG is not set
# CONFIG_KEXEC is not set
# CONFIG_KEXEC_FILE is not set
CONFIG_PSTORE=y
CONFIG_PSTORE_CONSOLE=y
CONFIG_PSTORE_RAM=y
```

`/proc/mounts` 没有 debugfs，且 `/sys/kernel/debug` 不存在。
因此此前 summary/supply_map 缺失不只是没有挂载：此内核根本未启用 debugfs，
不再尝试挂载来取这些文件。原厂内核也没有 kexec/kexec_file，不能把已有
root 当作直接 kexec 启动主线的通道。pstore 配置存在不证明主线 ramoops 的
保留区和重启后的日志可恢复性已经实测。

## 主线候选的实际服务缺口

本地 Linux 6.18 的 PMIC glink binding 已列出 `qcom,sm8350-pmic-glink`，
驱动也查询与原厂相同的 `tms/servreg : msm/adsp/charger_pd`，并创建 UCSI、
altmode、battery clients。因此不是“上游完全没有这项支持”，而是当前
M2181 最小候选没有将这条服务链整合进去。

`mainline-service-gap-01.json` 重新核对 review-01 的 kernel/ramdisk/DTB 输入
hash，并解析 boot 内实际嵌入的 ramdisk，确认没有 `.ko` 或 firmware 文件。
随后又将 boot 内 kernel 与现有 Image 逐字节核对，并用本地
`scripts/extract-ikconfig` 从这个 Image 提取配置：与构建 `.config` 完全一致，
记录在 `review-kernel-extracted-config-01.json` 和对应 txt。

其中 PMIC_GLINK、Q6V5_ADSP、PD_MAPPER、PDR_HELPERS、SYSMON、QRTR、
RPMSG_QCOM_GLINK_SMEM、TYPEC、TYPEC_UCSI、UCSI_PMIC_GLINK、
BATTERY_QCOM_BATTMGR 都是 `m`。现有 init 也没有加载这条模块链。
更正：本板 `qcom,sm8350-adsp-pas` 节点实际需要 Q6V5_PAS，不是上面列出的
非 TrustZone Q6V5_ADSP；原配置 Q6V5_PAS 同样为 m。后续已按正确驱动链
完成独立配置 staging，见 `notes/ADSP-SERVICE-STAGING-REVIEW.md`。
**只给 DTS 添上 glink 或 connector 节点，不会使当前 review-01 的这些模块
凭空进入 RAM 启动环境。** 不能跳过匹配固件、远端内存区、电源和完整依赖审查
就打开 ADSP；本轮不为绕过门槛修改配置或候选镜像。

## 剩余门槛与下一步边界

1. 三路 USB PHY 的资源和软件电压得到实机支持；物理父电源和跨内核保留
   仍未知。继续寻找板级证据，而不是从 sysfs 反推未暴露的物理连线。
2. 原厂的 glink/UCSI/charger 服务是需要纳入交接审查的实际运行路径；
   先核对所用主线固件传输与 ADSP/charger 服务可用性，不能只固定 DWC3 角色。
3. root 已提供完整当前槽读回件，但未建立临时 boot、完整 fixup/placement
   或 mainline AVB 接受。kexec 替代在当前内核不可用；继续审查已有 ABL
   临时启动入口与恢复材料，不为验证命令而发送 NO-GO 镜像。
4. `dts/sm8350-meizu-m2181-usb.dts` 和 review-01 镜像本轮不修改、不重打包、
   不刷入。没有新证据支持补全 wiring，保持 **NO-GO**。

## 采集错误的保留与解释

原始 `usb-controller-state.txt` 因多一个 `done` 报 shell syntax error，
未覆盖；只在新编号文件内改正后重采。部分远端调用返回码为 0，但 stdout
带有报错，因此 manifest 中 exit=0 不等于查询成功。
`regulator-summary.txt` / `regulator-mappings.txt` 的不存在报错同样保留。
查询命令和 stderr 分别在原 manifest、additional-query manifest 和各旁文件。
