# 首启后 USB 网络增量（2026-11-22）

用户明确同意执行“固化首启基线、读日志、增加USB网络”计划。
本轮未刷写、未重启、未挂载手机存储，保持同一主线运行实例。

## 已完成

- `build/mainline-next-01/known-good/` 保存成功boot镜像/manifest/证据摘要/
  DT与init/入口源文件快照以及完整文件哈希。成功镜像SHA256仍为
  `67cd6135fc1e1b6c8e079b3ee4e0ba82ce11377871f031de134d2da60b702424`。
- 当前实例uptime首次检查约7分钟、后续超过11分钟，单CPU0在线，
  devices_deferred无条目；/proc/iomem已保存，内核实际code从a0280000开始，
  有misaligned警告。未在本轮改动内存布局/电压/内核配置。
- 虚拟看门狗实际日志 `status=0 control=0x0`，没有开启，不将运行归功于喂狗。
- 新 `tools/mainline_serial.py` 用唯一begin/end+base64短时串口采集，保存raw
  transcript，不把echo误作返回。每条命令最多10秒，常用2–4秒；无设备轮询。
- 上传 `initramfs/enable-usb-network.sh` 到手机 `/run`，分块传输并核对SHA256
  `bb2a676e2dbd93836c49785bb1e1e49432cbfcde52bb4974808b96fabb6fca5d`。
  原shell长行发送曾截断，无额外分区操作；已恢复串口并改为短块，最终核对正确。
- detached脚本保留ACM、新增ECM、一次USB重绑定，设置手机usb0=192.168.77.2/24。
  脚本失败会尝试回退ACM-only。主机真实枚举新的ECM接口
  `enp9s0f3u1i2`，MAC `02:18:00:00:00:01`，UP/LOWER_UP；原ACM仍ttyACM0。
  本次重绑定不是reboot，USB网络脚本尚未打入可刷镜像。

## 当前阻塞/接续

电脑接口目前只有IPv6 link-local，无192.168.77.1地址；当前elder缺少主机
网络配置权限，sudo需要密码。重新枚举后ttyACM0旧ACL也失效，os.access=false。
需要用户仅在主机配置：

```sh
sudo ip addr replace 192.168.77.1/24 dev enp9s0f3u1i2
sudo ip link set enp9s0f3u1i2 up
sudo setfacl -m u:elder:rw /dev/ttyACM0
```

不改默认路由、不改有线网、不启用转发，不扩大手机存储范围。
随后一次ping验证、从串口核对手机usb0与日志、通过USB网络传小文件并比对
两端SHA256。此刻尚未验证IP互通/文件传输，不宣称网络已完全可用。
BusyBox有nc/setsid，但无httpd applet；可用nc短时文件传输，不启动开放shell。
暂不重启，先完成当前实例网络验证并保存新基线。

## 已完成主机授权与双向数据验证

用户明确要求 agent 使用 askpass 配置主机并自行输入密码。初次 Tk askpass
因缺少 libtk8.6.so 未打开，sudo未执行；改为已安装GTK4密码框后成功。
密码仅写入sudo askpass pipe，没有进入聊天、文件或操作日志。
`host-network-setup-gtk.json` returncode=0，电脑USB网卡192.168.77.1/24，
elder ttyACM0 ACL重新授予；没有改默认路由/其他网卡/手机分区。

双方各3次ping均0%丢包，RTT约0.1–0.4ms。手机usb0确认为192.168.77.2/24，
USB configured，ACM shell仍可用。用仅绑定USB地址的一次性nc连接测试1MiB
随机文件，电脑源/手机RAM/电脑回传SHA256完全一致：
`22dbd3f0e91a6d737ef7b08018fa3a4fbd5b7ea553a7ab4f4545e9c2eead0c76`。
发送约0.0234秒、回传约0.0388秒，仅是本次小文件时间，非吞吐基准。
证据 `build/mainline-next-01/transfer-success.json`、双端ping、串口raw及
源/回传文件，手机文件仅写 `/run/usb-transfer.bin`。没开网络root shell。
第一次分开工具调用导致一次性8秒listener超时，保留失败记录；同一个短
脚本完成receiver启动/连接/哈希/回传后成功，不把失败算通过。

修正网络脚本的BusyBox兼容性：不支持 `ip -brief`，地址配置改成查询后
`ip addr add`，输出用 `ip addr show`。修正版SHA256
`b18ff9b0009c9068eb841cf494bee27a89884011dbae57241ceb09d7f6776c99`，
已同步至手机 `/run/enable-usb-network-fixed.sh` 并核对，未重复rebind。
当前网络是旧脚本已经配置成功的运行状态。修正版尚未内置到boot镜像。

最终检查uptime约20分钟、USB configured、usb0 UP/LOWER_UP、deferred无项。
阶段交付已完成：root串口 + USB网络互通 + 双向文件哈希一致。
后续优先把网络启动整合到新候选并修内核对齐警告，保存ACM-only成功
镜像作为回退，再安排受控重启验证；这次未做重启，不虚报重复启动成功。
