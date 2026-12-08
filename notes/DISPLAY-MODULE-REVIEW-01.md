# 手动显示模块：编译、符号闭包与加载边界

## 本轮完成，未操作手机

独立 `build/kernel-display-modules-01/` 的 Image+modules 构建成功，
511.161秒。配套内核Image SHA256：
`217f8f95146c0b747875e0a4c36a40bef1c9d1b6fa5777046dd98ace5d03d98d`。
不是当前设备上的内核；同名release不能证明与旧build ABI兼容。

新工具 `tools/prepare_display_module_review.py` 根据真实modinfo递归闭包，
校验AArch64、vermagic、全部undefined符号在matching Module.symvers中的
导出及其依赖模块。最终12模块/1284项required export references通过：

```
dispcc_sm8250
drm_kms_helper
cec
drm_display_helper
panel_meizu_m2181
drm_exec
drm_gpuvm
gpu_sched
drm_client_lib
mdt_loader
ubwc_config
msm
```

这是依赖拓扑，不是安全硬件执行顺序。最终评审归档在
`build/display-module-review-03/display-modules-review.tar.gz`，SHA256
`7338696d22c048bd98e426cafe5e653fe5d974d7685b364356ecca00276837ce`。
每个归档模块重新提取校验hash，归档没有init/autoload/启动脚本。
完整source hashes/验证结果见同目录verification.json。

## 新发现并修复的真实MSM返回值差异

原始MSM `dsi_cmds2buf_tx()` 返回包含header/alignment的DMA packet长度，
可能大于payload。驱动之前要求ret==tx_len会错误拒绝成功传输，现改为
ret<0保留错误、ret<tx_len拒绝短写，允许较大的成功返回。
真实C mock增加DMA packet返回长度测试，ASan+UBSan通过；70项逐位置
负返回/短写测试仍通过。最新panel .ko hash：
`22f1ceee84c41cc00452635dcdc9d1f8257b2e264711992df86e6f571cdd8ee6`。
模块修复后增量Image+modules再编译成功10.274秒，内核Image不变（驱动为m）。
旧review-02归档保留但已被review-03取代，不要加载旧panel。

## 首次实机阶段边界（尚未执行）

1. 不将这组模块加载到旧成功内核。先设计配套kernel/安全DT/USB基线，
   串口+网络确认后才考虑后续步骤。不要使用未知模块autoloader。
2. DRM helpers加载是代码依赖准备；GPIO fixed-regulator、DISPCC、MSM加载
   可能马上probe并写寄存器，不能把它们当纯只读检查。
3. panel加载默认allow_power=0；MSM首次计划使用no_gpu=1、fbdev=0，避免
   GPU初始化/自动fbcon modeset。但这也不拦截MDSS/DSI供应者初始化。
4. GPIO25/26/27 regulator节点若在启动时已enabled，其probe可能改变GPIO，
   **因此单纯把MSM/panel做模块不足以保证先建立debug**。必须把这些供应者
   也纳入受控激活方案，或在明确可恢复窗口测试，不复用UFS host gate
   可以防止供应者前置动作的错误假设。
5. 只有实际DRM connector/mode、PPS比对成功和人工放行后才尝试画面；
   不能把fbdev=0或allow_power=0的黑屏/旧logo当失败/成功证明。

无新boot打包、刷写、重启、设备命令。用户在休息、暂不能协助进fastboot，
保持其留下的fastboot，不消费这次恢复入口。当前最后设备内容是原厂
B启动链恢复，不是已运行的Linux；原厂仍不可启动，恢复原因未解决。

## 最终修订：review-05 取代 review-03/04

补齐stock电源表明确要求的VCI pre-off5ms/post-off5ms，保留VDDIO
pre-off5ms，实际C fault-injection新增关电事件顺序检查。另新增
reset_output跟踪，供电/方向设置失败前不对未配置输出的reset脚set_value。
真实C发送/电源测试分别见display-transport-host-04、display-power-host-06，
ASan/UBSan通过。原先mock记录数组容量错误保留在旧失败记录，已修fixture。

最新panel .ko SHA256：
`cc9c927a3ecde46ac33a621680e815c3fc2be46044ef65f977f99247b0f17091`。
最终包build/display-module-review-05/display-modules-review.tar.gz SHA256：
`1babb42d6ccc79a7fd61256c423f5b9176b46dbc02759136163216c3c6a3759a`。
增量Image+modules编译成功8.230秒，matching kernel hash不变。
12模块/归档提取hash/符号闭包、16focused tests、checkpatch0/0再次通过。

tools/display_module_plan.py只生成JSON人工审查计划，不是可执行脚本，
不自动加载、不放行allow_power、不做modeset、不生成刷写/卸载命令。
计划分helpers和硬件风险边界，参数从真实modinfo核对；不能把其列举顺序
当作实机已验证的binding顺序。生成物manual-review-plan.json。

本阶段完成的是可审查模块包，不是已准备好的点屏镜像。未创建boot候选，
没有向手机发任何命令。下一步设计GPIO regulator/DSI supplier的受控激活
方式（保持disabled到debug就绪，或采用完整可恢复实机窗口），确认后才
打包和加载。不为消除静态引用开启额外DSI1/DP/USB3，不在用户无法按键时
试刷或自动解除panel gate。
