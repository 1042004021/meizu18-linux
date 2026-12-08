# 面板文本控制台（fbcon）实测成功（2026-11-26 深夜）

## 结果

加载显示栈时改用 `fbdev=1 m2181_auto_client=1`，内核 DRM fbdev 模拟 + fbcon 接管面板，
**屏幕上出现滚动的内核日志文本**（用户描述：“一直在跑命令行，什么 before after 的”，
正是我们驱动里的 `... before/after` 调试行）。

这证明：

- 主线不只可以画纯色，还能把 **文本控制台** 输出到这块屏；
- fbcon / VT / 8x16 字体该有的都有（`FRAMEBUFFER_CONSOLE=y`、`FONT_8x16=y`）；
- 120 Hz、交接式初始化这条显示路径对文本同样有效。

## 代价与副作用

启用 `m2181_auto_client=1` 后，USB 重新枚举，新的 ACM 节点没有 shell 在监听
（CDC 接口都在、ECM 网络仍通，但串口命令无人接收）。因此本次测试后失去了串口控制，
需要重启恢复。

这算一个重要经验：**自动 DRM 客户端/fbcon 接管会让 USB gadget 重枚举**，
以后要么在加载前安排好重连与 shell 重启，要么改用用户态绘制文本。

## 记录

- 包：`build/display-mobian-01/mobian-terminal.tar`
- 脚本：`display-terminal-up.sh`（fbdev=1、auto_client=1）
- 现象：面板显示内核日志文本滚动
- 串口：重枚举后无 shell（未发任何后续命令，避免瞎试）

## 下一步选项

1. **用户态文本渲染**（推荐）：不改 `auto_client`，用现有 KMS 工具在 dumb buffer 里
   画 8×16 字体的“终端”画面并连续推送。USB 串口保持可用，可随时控制。
2. **fbcon + 屏上 shell**：修复 gadget 重枚举后的 shell 重连，再把 `sh` 绑到 `/dev/tty1`，
   由串口写入命令、屏幕显示输出。更接近真实终端，但需要处理 USB 稳定性。
3. 减少驱动调试日志（`M2181_*` 那批 before/after），让控制台可读。
