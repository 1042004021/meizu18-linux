# 显示接管 staging（未刷入）

当前成功主线仍关闭MDSS/DSI，只保留固件Meizu第一屏。当前运行实例不动。

## 已确认的原厂显示选择

原厂 live FDT 的 bootargs 明确给出：

```text
androidboot.mz_drm.display0=qcom,mdss_dsi_meizu_amoled_3k_cmd
```

这比在多个候选面板中猜测可靠。匹配节点为原厂
`/soc/qcom,mdss_mdp@ae00000/qcom,mdss_dsi_meizu_amoled_3k_cmd`，状态为
okay，面板为 OLED、DSI command mode、4 lanes、DSC。原厂 timing/default
选择和完整 DSI on/off/timing-switch 命令已保存到
`build/display-staging-01/stock-panel-extract.json`，来源 live-fdt SHA256
`2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446`。

原厂 panel power GPIO 证据：

- `display_panel_avdd_default`: GPIO27, output-high, 8mA
- `display_panel_vddio_default`: GPIO25, output-high, 8mA
- `display_panel_vci_default`: GPIO26, output-high, 8mA
- panel reset / TE 等引用和原厂 pinctrl 节点已保留在抽取报告，不据此
  假造新的上游 PMIC parent supplies。

## 为什么暂不刷

当前 pinned Linux 6.18 config 已有 Qualcomm MSM DPU/DSI 驱动选项，但 DRM
panel 驱动树中没有直接匹配 `meizu_amoled_3k_cmd` 的 Meizu panel driver；
原厂命令序列包含 DSC、gamma、DFPS、sunny-screen/AOD 等专有状态，不能把
一个 generic panel 节点或所有原厂面板候选一起启用当作安全实现。

此外显示启动需要正确的 MDSS/DISPCC/DSI PHY/面板电源/复位/DSC 依赖，
这些会主动改变供电和面板状态，风险显著高于已验证的USB debug。必须先
写一个受限、可回退的 DRM panel binding/driver，只选择上述实际面板，保留
ACM+ECM，禁用所有其他 panel nodes；第一次候选仍不碰UFS/Android存储。

显示失败也必须区分既有低电压花屏：用户确认该问题在本项目之前、9008
刷机后仍存在。显示staging不把它当本项目新回归。

当前结论：原厂面板身份和命令数据已提取，但没有打包/刷入显示候选，
`hardware_boot_ready=false`，需要后续实现和主机回归后再请求实机窗口。
