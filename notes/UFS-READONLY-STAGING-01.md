# UFS 只读识别准备（尚未探测硬件）

用户授权继续后，当前成功内核/Alpine/SSH实例保持运行，无刷写/重启。
SSH读取/proc/partitions为空，当前无SCSI host。现有UFS Qualcomm与QMP UFS
驱动为模块，需独立构建改为内置；不把编译等同实机识别。

## 原机依据

captured live FDT：host01d84000，PHY01d87000，stream0xe0/mask0，复位GPIO203
active-low，2 lanes。主线sm8350 pinctrl实际203为专用UFS_RESET，不能拿
别的板GPIO210例子直接复制。原厂引用ldob5/6为PHY、ldob7/9为host；对应
约束逐值复制到禁用的staging节点。原厂快照ldob5=880000/on、ldob6=1200000/
off、ldob7=2504000/on、ldob9=1200000/on。L6在快照关闭，因此不能用固定
always-on占位假装已经有PHY电源。原厂vdd-hba为GDSC，vccq-parent引用
S12=1256000初值，但不能据软件引用冒充物理上游完整拓扑。

## 已准备的本地改动

- dts/studies/sm8350-meizu-m2181-ufs-staging-01.dts：使用原机供电引用/
  电压约束/GPIO203，保持host/PHY/新regulator provider全部disabled。
  没启用TLMM，没有改成功USB的固定电源/供应者，不制造新固定电源。
- sources/linux-6.18/drivers/scsi/sd.c：本地opt-in参数sd_mod.force_ro=1，
  从第一次与后续scan将SCSI block disks标为只读。默认关闭，不修改媒体WP。
  这不是任意SCSI passthrough/UFS管理指令的保护，不能宣称绝对禁止底层写。
  后续不会挂载分区或发送写入/擦除/format/unmap命令。
- 独立build/kernel-ufs-readonly-01/：SCSI_UFS_QCOM=y、PHY_QCOM_QMP=y、
  PHY_QCOM_QMP_UFS=y（必须启用parent QMP，否则olddefconfig将子项降回m）。
  强制cmdline添加sd_mod.force_ro=1。保持initramfs自动ACM+ECM成功设置。
- build/ufs-readonly-staging-01/保存禁用DTB、配置/编译日志。

构建后台shell sh_20182373d001o1UNPsTFJJvp1I，等待自动通知，不轮询或重开。
尚未打包新的boot，不刷入仅编译好的inert候选来耗一次测试。下一步完成
PMIC/RPMh资源与上游依赖核对、读操作边界和可恢复实验，再设计启用候选。
RAM SSH仍可直接使用；密钥与命令见notes/RAM-ALPINE-SSH-SUCCESS.md。

## 编译/链接与原机交叉核对完成

上述后台构建已成功35.079秒，不要重启同一构建。Image41114112 bytes，
runtime41943040 bytes，SHA256
0e321a4733930d05e6c646e3415b847e6e2d465c6354cb65c7fb4b30345f112f。
实际嵌入IKCONFIG与build config逐字节一致；vmlinux包含qmp_ufs_probe、
ufs_qcom_probe、sd_force_ro、__param_str_force_ro。linked-verification.json
保存结果。仍未打包/刷写/UFS硬件探测。

stock-correlation.json核对四路供电min/max原字节与staging一致，复位GPIO203
active-low来自真实FDT。主线TLMM基址f100000与原厂f000000的差异通过另一个
厂商公开lahaina驱动参考解释：vendor UFS_RESET offset1d8000，mainline
offsetd8000，两者均指物理f1d8000控制/f1d8004输出、bit0。参考Git blob和
SHA256记录在reference-pinctrl-source.json，不冒充Meizu精确源码。

标准UFS启动会SET fDeviceInit并配置运行时属性/WriteBooster/BKOPS等；
“块只读”不等于总线没有写/管理命令。继续设计实验时需明确这一区别，
不设置永久媒体写保护、不格式化/擦除/写分区。物理parent supplies未由
资源组名证明，ldob6原快照关闭，不能新造fixed regulator跳过。
此轮当前成功SSH实例保持，无新增设备写入/重启。

## 启用探测候选已准备，尚未实机

dts/sm8350-meizu-m2181-ufs-probe-01.dts只在staging上启用四LDO provider、
TLMM/GPIO203、UFS host/PHY；L5/L6/L7/L9采用原厂捕获操作点
880000/1200000/2504000/1200000uV，不新增fixed regulator或GPIO。
不是完整物理parent wiring证明，实际PMIC/RPMh handover仍未测。

加入新phandle标签导致dtc重编号，首次原始字节比较主动拒绝，尚未打包
该失败版。随后固定所有原成功树phandle值，probe-pinned.dtb只在host/
PHY/TLMM发生预定属性变化，USB/RAM等原节点字节不变，reserve map不变。
保留两份编译树/警告/语义检查结果，不掩盖首次拒绝。

build/ufs-probe-01/boot_b-ufs-probe-01.img，SHA256
98a83713fa0abc780b716fbc93845e557265f0e021f74a33c9b4bbf031aebc3e。
实际内核runtime41943040，DTBoffset2980000，不在BSS内。自动ACM/ECM
initramfs不变，cmdline含sd_mod.force_ro=1，独立AOSP解包kernel完全一致。
尚未刷入；下一步需用户现场进入fastboot，只刷boot_b并启动，短命令立即
返回，保留成功network镜像回退。必须先读取sd_mod参数和每块盘RO状态，
之后只读GPT/容量/厂商与已知备份hash，不挂载文件系统，不写分区/擦除。
当前Alpine/Dropbear在RAM，重启后丢失，成功boot自身仅自动ACM/ECM；
先用串口收日志，必要时重新部署RAM SSH，不能声称SSH会自动重启恢复。

## 首次实机失败，已回退成功网络版

用户现场确认fastboot后仅刷UFS-probe boot_b、reboot均OKAY；用户随后报告
“好像无限重启了”。未取得UFS日志、磁盘/RO/GPT结果，不能认为只读识别成功，
也不能确定是电源/PHY/reset/init导致。电脑已见fastboot，未断言自动进入。

仅刷回已验证network版boot_b，输入SHA256
01dab033911058404daf7bf00c648e9f1b134631fea69990eaa6ff593afa8d3a，全部OKAY，
未切槽。当前成功gadget再次枚举1d6b:0104 serial=m2181-mainline-debug，ttyACM0
存在。rollback-network-01.txt和rollback-usb-observation.json保留证据。
重枚举后ACL丢失；GTK askpass仅为ttyACM0授ACL，后台
sh_2018c6b50001gC4Xb3tFyuR606，等待自动通知。下一步从当前主线挂载RAM中的
pstore虚拟文件系统并读取失败日志，禁止重复刷同一UFS版或先猜电气根因。
此试验没有挂载手机文件系统或发送人为分区写命令，但UFS正常初始化仍
包含管理命令，不能声称底层绝无写入。RAM Alpine/SSH此前重启已丢失。
