# RAM Alpine 与 SSH 已运行（2026-11-22）

在已成功的自动ACM+ECM/对齐修复主线实例中完成，无新刷写/重启。
实际通过USB网络传入Alpine 3.23.8 aarch64 minirootfs，位于手机
`/run/alpine`（RAM tmpfs）。动态musl loader、shell、apk-tools3.0.9均实测。
rootfs来源/大小/sha256见build/ram-userspace-01/manifest.json，官方HTTPS
发布清单与独立checksum文件一致；未声称对rootfs另做PGP签名认证。

通过主机下载、USB传入本地APK，手机chroot中apk安装dropbear及3项依赖。
apk未使用--allow-untrusted；因有意安装到临时RAM环境，使用
--force-non-repository允许下次重启丢失。包版本/来源/哈希和完整安装日志
均在同目录。未配置手机互联网转发或默认路由。

SSH服务器为Dropbear2025.88，chroot内运行，监听192.168.77.2:2222，
禁用密码登录、本地/远端端口转发。主机生成专用ed25519登录密钥，私钥
build/ram-userspace-01/host-login-ed25519（0600）；不打印/上传私钥。
手机服务端host key来自内核随机源，公钥通过已建立串口读取并固定到
build/ram-userspace-01/known_hosts；SSH采用StrictHostKeyChecking=yes。
实际SSH执行返回M2181_ALPINE_SSH_OK、3.23.8、Linux6.18.0、uid0、apk版本，
见ssh-verification.txt（returncode0）。

电脑再次进入：

```sh
ssh -F /dev/null -i build/ram-userspace-01/host-login-ed25519 \
  -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile=build/ram-userspace-01/known_hosts \
  -p 2222 root@192.168.77.2
```

服务器只存在于当前RAM实例，重启丢失；成功boot镜像并未内置Alpine/SSH。
原PID1与ACM调试shell不变，chroot仅额外挂载proc与devtmpfs，无手机存储。
这是更完整用户空间/包管理器/SSH通道成功，不是桌面、存储或Docker成功。
后续可经SSH传输/读日志、准备只读UFS支持；不得直接挂载或写Android数据。
