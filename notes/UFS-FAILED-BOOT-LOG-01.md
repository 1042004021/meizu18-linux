# 首次UFS探测失败：真实ramoops日志与后续方案

成功回退自动network版后，用户GTK授权串口ACL。当前内核挂载pstore虚拟
文件系统，未挂载任何手机磁盘。取得19856字节console-ramoops-0，保存在
build/ufs-probe-01/failed-console-ramoops-0.txt及.raw。捕获的cmdline包含
sd_mod.force_ro=1，确认为失败UFS候选，而非当前回退内核的普通日志。

日志事实：0.161秒四LDO分别设置880000/1200000/2504000/1200000uV；
SMMU初始化完成，0.176秒1d84000.ufshc加入IOMMU group0。后面常规initcalls
继续至0.234931秒Demotion targets信息后中断，没有panic/oops/调用栈，
没有UFS盘枚举，也没有进入/init。不能据“最后一行”认定故障就在该函数，
没有证据区分PMIC、host、PHY、reset或异步probe的具体原因。

目前保持成功network版运行，原UFS失败版已回退，不能再重复自动probe。
正在准备受限主机驱动hold gate：ufs-qcom.c新增opt-in参数
ufs_qcom.hold_probe=1，进入probe立即返回-ENODEV（不是EPROBE_DEFER，避免
自动循环）。此门位于ufshcd_pltfrm_init前，不执行host/PHY初始化。
默认false，成功旧构建输出不覆盖。注意platform bus供应者/域attachment
仍可能发生在probe之前，gate不能承诺阻止一切硬件动作。

独立kernel-ufs-held-01构建，后台sh_2018ed48a0017NpA8U1fsQeDZZ，等待自动
完成通知，不轮询/重开。候选计划沿用已核对UFS DT和block RO，只改驱动
gate/cmdline，先取得串口，再从debug userspace明确解除gate并reprobe一次。
如gate之前仍复位，则保留新ramoops定位，不猜根因、不扩大写入范围。
尚未打包/刷该候选，当前实际boot仍成功network版。后续真正触发UFS前需
确认串口日志采集启动，并记清仍含UFS管理命令、无文件系统挂载或分区写。

独立held构建已成功34.916秒。实际嵌入config包含ufs_qcom.hold_probe=1和
sd_mod.force_ro=1，hold参数符号已链接，initramfs与成功自动网络版一致。
DTB与失败UFS候选逐hash相同，仅kernel代码/参数变化。新boot输入
build/ufs-held-probe-01/boot_b-ufs-held-01.img，SHA256
c29aa66175f6987656c9ba1f9798df02f64eb8acb55cfd7edf7ae1b3439de856。
AOSP解包kernel一致、DTB在实际runtime41943040之后。尚未刷入，下一步
需用户进fastboot只刷boot_b，立即返回。若起串口，先读gate参数/日志/
devices_deferred，不直接放行UFS；若仍复位，gate不能阻止前置supplier动作。
