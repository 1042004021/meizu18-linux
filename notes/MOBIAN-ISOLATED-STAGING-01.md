# Mobian isolated rootfs staging plan (host-only, 2026-11-24)

Status: **plan only, not executed**. This note adds no staging image, performs no
archive extraction, and issues no device command. It is the concrete host-only
design for the next rootfs step after `notes/MOBIAN-USERSPACE-STAGING-01.md`.

Scope: a writable, isolated Mobian user-space staging image for M2181, with the
donor boot chain removed, a new root UUID, no automatic graphical boot, and
deterministic first-boot console access. Kernel, DTB, initramfs, boot packaging,
display work, and all device operations remain outside this plan.

## 0. Hard boundaries

### USB handoff review (2026-11-25)

`initramfs/init` already binds ACM and ECM together and assigns `192.168.77.2/24`
to `usb0`. Its PID 1 also loops around `getty -n -l /bin/sh` on `ttyGS0`.
A future `switch_root` needs an explicit PID 1 path that hands `ttyGS0` to
one new console reader after the initramfs reader exits. Starting `switch_root`
from the interactive shell would leave the PID 1 loop in place. The runtime
gate should verify both configfs links, UDC binding, `usb0` address and host
carrier, and exclusive ownership of the ACM stream before launching systemd.

The current diagnostic config builds NFS and loop support in, with NBD and
overlayfs as modules. The section 10 UUID recipe describes a future local
ext4 root. A RAM or ECM-backed trial needs its own root selection, writable
state budget and rollback path. The existing policy overlay is still unapplied.

**Main review gate (2026-11-24): host-only plan, not a deployment recipe.**
The first successful five-second SETCRTC did not verify visible output or
repeatability. Do not boot this rootfs, enable its graphical session, or use the
deployment/growfs examples on the phone. No phone data filesystem may be
mounted, resized, or written under this plan. For an initial RAM/USB-network
root, an ext4 UUID is an artifact identifier, not necessarily a boot selector;
review root selection and fstab against the transport actually used. Do not
create or retain plaintext credentials. Keep accounts locked in any host-only artifact until the
console login and initramfs USB handoff are reviewed. In particular, an existing
bound UDC does not prove that the inherited gadget has both ACM and ECM or that
`ttyGS0` is free for a second reader.

Allowed in this plan:

- Read-only inspection of `build/mobian-rootfs-review-01/rootfs.raw.img` with
  `debugfs`, `dumpe2fs`, `e2fsck -n`, `sha256sum`, `stat`.
- One block copy of that already-verified raw image to a new staging file.
- `tune2fs`, `resize2fs`, `e2fsck -n`, `debugfs -w` **only on the staging copy**.
- Writing small host-generated files (units, scripts, fstab, machine-id) into
  the staging copy.
- `mke2fs` on a small synthetic test image and host unit tests.

Forbidden here:

- `sudo`, `mount`, loop devices, `chroot`, `namespace` tricks, `systemd-nspawn`.
- `fastboot`, `adb`, serial access, SSH to a phone, slot changes, flashing.
- Extracting the tar.xz, `debugfs rdump` of the whole rootfs, `e2image` dumps,
  or any other large extraction.
- Any write to `rootfs.raw.img`, `rootfs-donor.img`, the tar.xz, its signature,
  or the archive directory. The donor image is the rollback source.
- Network access; this plan is fully offline.

The only large write in this plan is a 5.59 GiB file copy of an existing raw
ext4 image (plus read-only SHA256 passes). That is not archive extraction. If
that copy is undesirable, the correct fallback is to stop and ask, not to edit
the donor or re-extract the archive.

## 1. What the existing review established

Evidence paths are under `build/mobian-rootfs-review-01/`.

| Item | Evidence | Value / consequence |
| --- | --- | --- |
| Signed archive | `build/mobian-materials-01/*`, existing notes | `mobian-sdm845-phosh-13.0.tar.xz`, 1,406,805,408 bytes, signed SHA256 `32236dc0...678f0`. Do not re-download. |
| Sparse donor member | `manifest.json` | `mobian-sdm845-phosh-20251002.rootfs.img`, 4,221,440,856 bytes, SHA256 `d3065b37...a1bd`. |
| Unsparse result | `unsparse-report.json` | 5,998,936,064 bytes, 11,468 chunks (5,729 RAW / 5,739 FILL), SHA256 `5f1911a4...4974`. Header checksum is 0 and no CRC chunks were verified: do not claim embedded CRC validation. |
| ext4 geometry | `inspection/ext4-header.txt` | 4 KiB blocks, label `rootfs`, UUID `6cad760a-7957-4d99-896d-7adf1845e68b`, 1,464,583 blocks, 472,508 free blocks, state clean. |
| Read-only check | `inspection/e2fsck-report.json` | `e2fsck -f -n` return code 0, no repairs. |
| User space | `inspection/usr-os-release.txt`, `inspection/packages.txt` | Debian 13.1 trixie arm64; systemd 257.8, Phosh 0.46.0-3, Phoc 0.46.0-1, mobian-base/phosh 0.5.3. |
| Donor boot chain | read-only `debugfs` listing | `/boot` contains `vmlinuz-6.12-sdm845` (11,239,833 B), `initrd.img-6.12-sdm845` (18,434,733 B), `System.map-6.12-sdm845`, `config-6.12-sdm845`; `/usr/lib/modules/6.12-sdm845`; `/usr/lib/linux-image-6.12-sdm845/qcom/*.dtb`. |
| fstab | `inspection/fstab.txt` | One root line using the donor UUID and `x-systemd.growfs`. Must be replaced. |
| Default target | `inspection/default-target-vendor.txt` | `/usr/lib/systemd/system/default.target -> graphical.target`. There is no `/etc/systemd/system/default.target`, so an `/etc` override is required. |
| Display manager | `inspection/display-manager.txt` | `/etc/systemd/system/display-manager.service -> /usr/lib/systemd/system/greetd.service`. |
| Greeter chain | read-only `debugfs` | `/usr/lib/systemd/system/greetd.service.d/phrog.conf` replaces the greeter with `/usr/libexec/phrog-greetd-session`; the package default `config.toml` is only a fallback. |
| Phosh | `inspection/phosh-service.txt` | `Restart=always`, `WantedBy=graphical.target`, `Conflicts=getty@tty1.service`. Not statically enabled, but must be masked against accidental start. |
| First-boot hazards | read-only `debugfs` | `qbootctl.service` is enabled and runs `qbootctl -m` (writes boot-slot metadata). `droid-juicer.service` is enabled and has `ExecStartPost=/usr/sbin/reboot`. |
| Donor phone services | read-only `debugfs` | `rmtfs`, `pd-mapper`, `qrtr-ns`, `tqftpserv`, `q6voiced`, `qcom-modem-setup`, `bootmac-bluetooth`, `mobile-usb-gadget`, `mobile-usb-network-setup` are enabled. They target sdm845/Android and are not valid for M2181. |
| Networking | read-only `debugfs` | NetworkManager and `NetworkManager-wait-online` enabled; `system-connections/` empty. `mobile-usb-network-setup` would create a USB connection if left enabled. |
| Remote access | read-only `debugfs` | **No `sshd` and no `/etc/ssh/sshd_config`.** Do not assume SSH. The usable staging console is USB ACM plus a getty. |
| Identity | read-only `debugfs` | `/etc/hostname` = `mobian`; `/etc/machine-id` = `uninitialized`; root is locked (`root:*`); `mobian` has a donor password hash. Do not reuse the donor identity or hash. |
| Host space | `df -Pk /home/elder/satam2` | About 10.54 GiB free (11,054,704 KiB), 91% used. The review directory is already 9.6 GiB. |

Corrections to earlier inspection notes:

- `inspection/systemd-default.txt` contains no data. Do not use it; the usable
  evidence is `inspection/default-target-vendor.txt` plus a fresh `debugfs stat`.
- `inspection/os-release.txt` is empty; use `inspection/usr-os-release.txt` and
  the package database instead. The exact cause of the empty capture is not
  established and does not indicate filesystem damage.
- `debugfs cat` on a symlink can report a short read. For symlinks, use
  `debugfs -R 'stat <path>'` and read `Fast link dest`, not `cat`.
- `phosh.service` is not currently enabled; `greetd`/`phrog` is the enabled
  graphical path. Masking only phosh is insufficient.

## 2. Outputs and directory layout

Planned new tree (created only when execution is approved):

```
build/mobian-isolated-staging-01/
  README.md                         # short run log / state
  staging.img                       # 5,998,936,064-byte ext4 copy, new UUID
  staging.img.sha256
  manifest.json                     # hashes, UUIDs, policy, flags
  overlay/                          # host-side files, reviewed before injection
    etc/fstab
    etc/fstab.growfs                # deployment variant, not injected yet
    etc/hostname
    etc/hosts
    etc/machine-id
    etc/shadow                      # donor service entries; root/mobian locked
    usr/local/sbin/m2181-usb-gadget
    usr/local/sbin/m2181-first-boot
    etc/systemd/system/m2181-usb-gadget.service
    etc/systemd/system/m2181-first-boot.service
  logs/
    phase0-preflight.txt
    phase1-copy.txt
    phase2-exclusions.txt
    phase3-inject.txt
    phase4-services.txt
    phase5-uuid-growfs.txt
    verify.json
  work/
    new-uuid.txt
    removed-paths.txt
    pre-fstab.txt
```

`work/` inherits `umask 077`. Process donor shadow without saving or logging
an unmodified copy. Keep the replacement overlay private and uncommitted.

`staging.img` is an ext4 filesystem image, **not** a Meizu flash image and not
an Android boot image. The path deliberately does not contain `boot` or `flash`.

## 3. Space budget and preflight

Current geometry:

| Quantity | Value | GiB |
| --- | --- | --- |
| Raw staging copy | 5,998,936,064 bytes | 5.587 |
| Used blocks (991,875 x 4096) | 4,062,720,000 bytes | 3.784 |
| Free blocks (472,508 x 4096) | 1,935,392,768 bytes | 1.803 |
| Donor `/boot` files | 34,454,765 bytes | 0.032 |
| Donor modules package | 73,028 KiB installed | 0.070 |
| Donor DTBs | not yet measured exactly | about 0.01 |
| Expected exclusion saving | about 0.11 GiB | |
| Expected free after exclusions | about 1.91 GiB | |

Host-space rules:

- Require at least **7.0 GiB free** before starting the copy (7,340,032 KiB).
  Current free space passes. Abort if below.
- After the copy, require at least **1.0 GiB free** on the host. Current free
  space should leave about 4.9 GiB, so there is no need to delete evidence.
- Create only one staging copy. Do not make a second copy for experiments, and
  do not materialize an 8 GiB host image. Use on-device `growfs` or an offline
  resize when the final partition size is known.
- Use the workspace for logs and small files; never use `/tmp` for the image.
- If a later step needs more host space, stop and ask. Do not remove the donor
  archive, donor image, or reviewed raw image.

## 4. Phase 0 -- freeze and verify the source (read-only)

Set variables and record evidence:

```sh
set -eu
cd /home/elder/satam2/meizu18-linux
export LC_ALL=C
S=build/mobian-rootfs-review-01/rootfs.raw.img
D=build/mobian-isolated-staging-01

stat -c 'path=%n size=%s inode=%i mtime=%Y' "$S"
sha256sum "$S"
dumpe2fs -h "$S" | grep -E \
  'Filesystem volume name|Filesystem UUID|Filesystem state|Block count|Free blocks|Block size'
e2fsck -f -n "$S"
sha256sum build/mobian-materials-01/mobian-sdm845-phosh-13.0.tar.xz
command -v debugfs tune2fs resize2fs e2fsck dumpe2fs mke2fs \
  sha256sum python3 openssl systemd-id128
```

The last command is a host-tool preflight. All of these are used without root
except the synthetic `mke2fs` test, which was verified as a normal user.

Run the phases in one shell session, or re-export `S`/`D` and reload
`NEW_UUID` from `work/new-uuid.txt` in each new session.

Expected source facts:

- size `5998936064`
- SHA256 `5f1911a4d542821d596476f62f5b34d82754aaed293e2305021878fa09b34974`
- UUID `6cad760a-7957-4d99-896d-7adf1845e68b`
- filesystem state `clean`
- block count `1464583`, free blocks `472508`, block size `4096`
- `e2fsck` exit 0, no `FIXED`, no corruption report
- archive SHA256 `32236dc00d75be10f6cb8077138305174452d9f129dc595b89f9df0d36b678f0`

Stop if any value differs. Do not re-extract the archive. If the raw image is
missing, this is a blocked state, not permission to untar.

Record the source hash again after all staging work. The donor must remain
byte-for-byte unchanged. Never open the donor with `debugfs -w`.

## 5. Phase 1 -- create the staging copy and new identity

```sh
umask 077
mkdir -p "$D"/{logs,overlay,private,work}
cp --reflink=never --sparse=always --preserve=mode,timestamps \
  "$S" "$D/staging.img.partial"
sync
mv "$D/staging.img.partial" "$D/staging.img"
chmod 0600 "$D/staging.img"

tune2fs -U random -L m2181-mobian "$D/staging.img"
NEW_UUID=$(dumpe2fs -h "$D/staging.img" 2>/dev/null |
  awk -F': *' '/Filesystem UUID/{print $2}')
test -n "$NEW_UUID"
test "$NEW_UUID" != 6cad760a-7957-4d99-896d-7adf1845e68b
printf '%s\n' "$NEW_UUID" > "$D/work/new-uuid.txt"
dumpe2fs -h "$D/staging.img" | grep -E \
  'Filesystem volume name|Filesystem UUID|Filesystem state|Block count|Free blocks'
e2fsck -f -n "$D/staging.img"
sha256sum "$D/staging.img" | tee "$D/staging.img.sha256"
```

The hash written in phase 1 is an intermediate value. Recompute and overwrite
`staging.img.sha256` after the last mutation (end of phase 4/5) and use that final
value in `manifest.json` and `verify.json`.

Rules:

- `--reflink=never` is intentional. Even on a filesystem with reflink support,
  the staging image must not share extents with the donor.
- `cp` copies the whole 5.59 GiB image. This is the only planned large I/O.
- The new UUID is generated once and recorded. It is the identity used by fstab
  and by the external kernel command line. Do not generate a second UUID later.
- Label `m2181-mobian` is short and distinct from the donor label `rootfs`.
- Do not run `tune2fs` on the donor.
- A staging helper must refuse to operate if its `--image` path resolves to
  `rootfs.raw.img`, `rootfs-donor.img`, or any path outside the new tree.

## 6. Phase 2 -- remove the donor kernel and DTBs

This is the core isolation step. Remove, from the staging copy only:

1. `/boot/config-6.12-sdm845`
2. `/boot/vmlinuz-6.12-sdm845`
3. `/boot/System.map-6.12-sdm845`
4. `/boot/initrd.img-6.12-sdm845`
5. `/usr/lib/modules/6.12-sdm845/` recursively
6. `/usr/lib/linux-image-6.12-sdm845/` recursively
7. Any other `vmlinuz*`, `Image`, `Image.gz`, `zImage`, `System.map*`,
   `initrd.img*`, `initramfs*`, `*.dtb`, `*.dtbo`, or `*.dtb.gz` found under
   `/boot`, `/usr/lib`, or `/lib`.
8. Any remaining child of `/usr/lib/modules/` (policy: no donor modules at all).
9. `/var/lib/initramfs-tools/6.12-sdm845` if present (stale generation state).

Keep `/boot` and `/usr/lib/modules` as empty directories. Do not copy any M2181
kernel, DTB, or module into this image in this phase.

Deletion mechanics:

- Single files and symlinks: `debugfs -w -R 'rm <path>' <staging.img>`.
- Directories: `debugfs rm` is not recursive. Use a reviewed host helper
  (`tools/mobian_stage.py`, planned) that enumerates with
  `debugfs -R 'ls -p <dir>'`, removes children first, then `rmdir`.
- `ls -p` output is machine-readable:
  `/inode/mode/uid/gid/name/size/`; skip `.` and `..`; preserve names with
  spaces; never shell-expand names from the image.
- Symlinks are removed with `rm`; never `cat` a symlink to test it.
- Append every removed path to `work/removed-paths.txt`; log counts, not one
  log line per module file.
- Run `e2fsck -f -n` after each batch. If it reports anything other than clean,
  stop; do not "repair" blindly. The donor is still intact and the staging copy
  can be recreated.

Expected result after removal:

- `/boot` exists, empty.
- `/usr/lib/modules/6.12-sdm845` missing; `/usr/lib/modules` empty.
- `/usr/lib/linux-image-6.12-sdm845` missing.
- No `.dtb`/`.dtbo` anywhere in the image.
- Free blocks increase by roughly 20,000--40,000 (about 0.08--0.16 GiB); block
  count and inode count do not change.
- The donor UUID is still present in fstab at this point; it must be replaced in
  phase 3 before the image is ever used.

Package-database caveat: the donor `linux-image-6.12-sdm845` package remains
recorded as installed in `/var/lib/dpkg/status`. That is expected after file
removal. Do not run `apt`, `dpkg --configure`, or an upgrade in this stage. A
future in-image purge of `linux-image-6.12-sdm845` must be a separately reviewed
step. Record this expected inconsistency in `manifest.json`.

`/usr/lib/firmware` is **not** removed in this phase. It is not a kernel, DTB, or
module, and no M2181 firmware decision is part of this task. Its donor-specific
contents are simply unused.

## 7. Phase 3 -- inject host-side configuration

All files below are generated under `D/overlay/`, reviewed as text, and then
written with `debugfs -w -f <command-file>`. Example command file:

```
rm /etc/fstab
write /home/elder/satam2/meizu18-linux/build/mobian-isolated-staging-01/overlay/etc/fstab /etc/fstab
sif /etc/fstab mode 0100644
sif /etc/fstab uid 0
sif /etc/fstab gid 0
```

`write` does not preserve the desired mode/owner; always follow with `sif`.
For a new directory, run separate commands such as `sif /var/lib/m2181 mode
040755`, `sif /var/lib/m2181 uid 0`, and `sif /var/lib/m2181 gid 0`.

### 7.1 fstab

Read the recorded value first: `NEW_UUID=$(cat "$D/work/new-uuid.txt")`.

Staging variant (injected):

```
# M2181 isolated staging root; UUID must match tune2fs output.
UUID=<NEW_UUID> / ext4 defaults,noatime 0 1
```

Deployment variant (kept as `overlay/etc/fstab.growfs`, **not injected** now):

```
UUID=<NEW_UUID> / ext4 defaults,noatime,x-systemd.growfs 0 1
```

No donor UUID, no boot/ESP entry, no swap. `<NEW_UUID>` above is a placeholder;
write the actual value from `work/new-uuid.txt`, never the literal angle
brackets. `noatime` reduces writes during bring-up. The staging image is
writable; a read-only test variant, if wanted, must use a separate reviewed
fstab with `ro`.

### 7.2 Identity

- `/etc/hostname`: `m2181-mobian\n`, mode `0444`.
- `/etc/hosts`: keep the donor loopback lines and add
  `127.0.1.1 m2181-mobian`; mode `0644`.
- `/etc/machine-id`: generate a new 32-hex value with `systemd-id128 new`
  (or `cat /proc/sys/kernel/random/uuid | tr -d -`); write with trailing
  newline; mode `0444`. Do not keep `uninitialized` and do not reuse any donor
  identity.
- `/etc/shadow`: preserve the service-account entries, keep root locked and
  replace the donor `mobian` hash with a locked marker. Write back with mode
  `0640`, uid 0, gid 42 (`shadow`). No password is generated for this phase.
- `/etc/localtime` stays UTC and `/etc/default/keyboard` stays `us`; first-boot
  prompts are not wanted.
- Do not create an SSH host key or `sshd_config`; SSH is not installed.

### 7.3 USB console and network services

The donor `mobile-usb-gadget` creates only ECM and relies on NetworkManager;
the donor `mobile-usb-network-setup` creates a NetworkManager connection. Both
are replaced with two small, reviewed units/scripts:

`/usr/local/sbin/m2181-usb-gadget`:

- `mkdir` a new configfs gadget `m2181-staging` only if no real UDC is already
  bound; if a gadget is already configured by the initramfs, exit 0.
- Select the first non-`dummy` UDC, retry for up to 15 seconds, and log to
  `/dev/kmsg` and `/run/m2181-usb-gadget.log`.
- Set VID/PID `0x1d6b` / `0x0104`, composite class `0xEF`/`0x02`/`0x01`,
  USB strings, and MaxPower 100.
- Add ACM (`acm.usb0`) and ECM (`ecm.usb0`), with ECM host/device MACs
  `02:18:00:00:00:01` / `02:18:00:00:00:02`.
- Bind the UDC; set `usb0` to `192.168.77.2/24` and up if present.
- It must not touch block devices, UFS, partitions, or the boot control.
- Failure is non-fatal: log and exit 0 so boot and tty1 continue.

`/usr/local/sbin/m2181-first-boot`:

- `ConditionPathExists=!/var/lib/m2181/first-boot.done`.
- Append to `/var/log/m2181-first-boot.log` and `/dev/kmsg`:
  `date`, `uname -a`, `/proc/cmdline`, root source from `/proc/mounts`,
  `df -h /`, and the expected new UUID.
- Wait up to 10 seconds for `usb0` (or `usb1`), then set the static address if
  not already set. Do not use DHCP, DNS, or NetworkManager.
- Check that `/boot` has no kernel/initrd and that
  `/usr/lib/modules/6.12-sdm845` and `/usr/lib/linux-image-6.12-sdm845` do not
  exist; log the result.
- Write `/var/lib/m2181/first-boot.done` and exit 0.
- Explicitly forbidden in this script: `reboot`, `poweroff`, `fastboot`,
  `flash`, `mount`, `umount`, `resize2fs`, `mke2fs`, `sgdisk`, `parted`,
  `qbootctl`, and any write to `/dev/block/*` or `/dev/sd*`. Reading
  `/proc/mounts` is allowed and is not a mount operation.

Units:

```
# /etc/systemd/system/m2181-usb-gadget.service
[Unit]
Description=M2181 USB ACM+ECM staging console
Requires=sys-kernel-config.mount
After=sys-kernel-config.mount local-fs.target
Before=getty.target
[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=20
ExecStart=/usr/local/sbin/m2181-usb-gadget
[Install]
WantedBy=multi-user.target
```

```
# /etc/systemd/system/m2181-first-boot.service
[Unit]
Description=M2181 first-boot inventory and USB address
ConditionPathExists=!/var/lib/m2181/first-boot.done
ConditionPathIsReadWrite=/var/lib/m2181
After=local-fs.target m2181-usb-gadget.service
Wants=m2181-usb-gadget.service
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/m2181-first-boot
[Install]
WantedBy=multi-user.target
```

Create `/var/lib/m2181` mode `0755`; create `/etc/systemd/system/getty.target.wants`
if absent (it is absent in this image); add:

- `getty@tty1.service -> /usr/lib/systemd/system/getty@.service`
- `serial-getty@ttyGS0.service -> /usr/lib/systemd/system/serial-getty@.service`

The first gives a local VT login; the second gives the USB ACM login. Neither
requires a graphical target. Host-side `192.168.77.1/24` configuration, USB
permissions, and the actual serial terminal are outside this host-only plan.

### 7.4 File modes summary

| Path | Mode | Owner | Notes |
| --- | --- | --- | --- |
| `/etc/fstab` | 0644 | root:root | no growfs in staging |
| `/etc/hostname` | 0444 | root:root | `m2181-mobian` |
| `/etc/machine-id` | 0444 | root:root | new 32-hex |
| `/etc/shadow` | 0640 | root:shadow (42) | mobian hash replaced; root `*` |
| `/usr/local/sbin/m2181-*` | 0755 | root:root | absolute paths in units |
| `/etc/systemd/system/m2181-*.service` | 0644 | root:root | reviewed text |
| `/var/lib/m2181` | 0755 | root:root | first-boot marker/log |
| `/etc/systemd/system/<unit>` masks | symlink | root:root | target `/dev/null` |

## 8. Phase 4 -- systemd policy

Create `/etc/systemd/system/default.target -> /usr/lib/systemd/system/multi-user.target`.

This overrides the vendor default (`graphical.target`) without editing
`/usr/lib`. Do not use `systemctl set-default`; the image is not mounted.

### 8.1 Mask

Mask means create `/etc/systemd/system/<unit> -> /dev/null` **and** remove any
enabled `.wants` symlink. Mask all of these:

| Unit | Current evidence | Reason |
| --- | --- | --- |
| `display-manager.service` | symlink to greetd | no automatic display manager |
| `greetd.service` | enabled via display-manager alias; phrog drop-in | starts graphical greeter on VT7 |
| `phosh.service` | `Restart=always`, `WantedBy=graphical.target` | prevent accidental Phosh |
| `plymouth.service` and `plymouth-*` | pulled by graphical path and vendor wants | no early DRM/graphics; display is separate |
| `systemd-repart.service` | vendor-enabled; `systemd-repart --dry-run=no` | no partition changes on a phone image |
| `qbootctl.service` | enabled; `qbootctl -m` | **would write A/B slot metadata** |
| `droid-juicer.service` | enabled basic target; `ExecStartPost=reboot` | **reboots on first boot**; Android firmware extraction |
| `qcom-modem-setup.service` | enabled under ModemManager | sdm845 modem setup |
| `rmtfs.service` | enabled multi-user | sdm845 remoteproc |
| `pd-mapper.service` | enabled multi-user | sdm845 remoteproc |
| `qrtr-ns.service` | enabled multi-user | sdm845 QMI stack |
| `tqftpserv.service` | enabled multi-user | sdm845 firmware service |
| `q6voiced.service` | enabled multi-user | sdm845 voice service |
| `mobile-usb-gadget.service` | enabled; ECM-only donor gadget | replaced by `m2181-usb-gadget` |
| `mobile-usb-network-setup.service` | enabled; creates NM connection | replaced by static first-boot setup |
| `NetworkManager.service` | enabled multi-user | no DHCP/scanning in staging |
| `NetworkManager-wait-online.service` | enabled network-online | boot delay, no network |
| `wpa_supplicant.service` | enabled multi-user | no Wi-Fi |
| `avahi-daemon.service` / `.socket` | enabled | mDNS not needed |
| `vnstat.service` | enabled multi-user | stats daemon/writes |
| `ModemManager.service` | enabled multi-user | no modem |
| `bluetooth.service` | enabled bluetooth target | no Bluetooth |
| `bootmac-bluetooth.service` | enabled bluetooth target | reads Android MAC; not valid |
| `e2scrub_reap.service` | enabled multi-user | scrub on image/USB is inappropriate |
| `e2scrub_all.timer` | enabled timer | same |

Also remove the matching DBus alias symlinks so bus activation cannot start a
masked unit: `dbus-org.freedesktop.ModemManager1.service`,
`dbus-org.bluez.service`, `dbus-fi.w1.wpa_supplicant1.service`,
`dbus-org.freedesktop.nm-dispatcher.service`,
`dbus-org.freedesktop.Avahi.service`.

Remove the vendor want links that would pull masked early-graphics/first-boot
units anyway:

- `/usr/lib/systemd/system/multi-user.target.wants/plymouth-quit.service`
- `/usr/lib/systemd/system/multi-user.target.wants/plymouth-quit-wait.service`
- `/usr/lib/systemd/system/sysinit.target.wants/plymouth-start.service`
- `/usr/lib/systemd/system/sysinit.target.wants/plymouth-read-write.service`
- `/usr/lib/systemd/system/sysinit.target.wants/systemd-firstboot.service`
- `/usr/lib/systemd/system/sysinit.target.wants/systemd-repart.service`

Keep the vendor `multi-user.target.wants/getty.target` link: it is what starts
the login prompts. Do not remove `sysinit.target.wants/sys-kernel-config.mount`.

`systemd-firstboot.service` is already `/dev/null` in `/etc/systemd/system`;
leave the mask. Removing its vendor want and pre-seeding hostname/machine-id
makes it inert even if a later image unmasks it.

### 8.2 Disable (remove timer/wants link only)

- `apt-daily.timer`, `apt-daily-upgrade.timer`: offline, avoid writes.
- `fwupd-refresh.timer`: offline.
- `man-db.timer`, `dpkg-db-backup.timer`: deterministic staging.
- `fstrim.timer`: USB/loop discard is not meaningful; re-enable later for UFS.

These are not security-critical; masking is optional. Removing the links is
enough and keeps the units available for a deliberate later enable.

### 8.3 Keep

- `console-setup.service`, `keyboard-setup.service`: console behavior.
- `systemd-resolved.service`: local resolver; no network needed.
- `systemd-timesyncd.service`: will fail gracefully offline; useful later.
- `systemd-pstore.service`: preserve pstore evidence for the separate display
  work.
- `remote-fs.target`: harmless with no remote mounts.
- `getty-static.service`: vendor unit only starts tty2--tty6 when D-Bus is
  absent; D-Bus is present, so it will not create a getty. The explicit
  `getty@tty1` and `serial-getty@ttyGS0` links are the actual staging consoles.

### 8.4 Add

- `m2181-usb-gadget.service` (multi-user wants)
- `m2181-first-boot.service` (multi-user wants)
- `getty@tty1.service` (getty.target.wants)
- `serial-getty@ttyGS0.service` (getty.target.wants)

Do not enable `graphical.target`, `phosh.service`, `greetd.service`, or
`plymouth-*`. A later display-enable change must remove the masks, set the
default target to `graphical.target`, and re-check the `greetd` -> `phrog` ->
`phosh` chain; that is explicitly outside this task.

## 9. Phase 5 -- root UUID, offline resize, and growfs policy

```sh
NEW_UUID=$(cat "$D/work/new-uuid.txt")
test -n "$NEW_UUID"
```

The new UUID is the single source of truth for:

- ext4 superblock (`tune2fs -U random`)
- `/etc/fstab` (`UUID=<NEW_UUID>`)
- the external boot command line (`root=UUID=<NEW_UUID> rootfstype=ext4
  rootwait rw`)
- `manifest.json` and the parent's initramfs build inputs

Policy table:

| Boot target | fstab growfs | Action |
| --- | --- | --- |
| Staging file, loop/USB partition exactly 5,998,936,064 bytes | no | Keep `defaults,noatime` |
| Partition larger, size known and host space explicitly approved | no | Optional offline `truncate`/`resize2fs` before writing |
| Partition larger, size known only on device | yes | Inject `fstab.growfs`; root must be rw; `systemd-growfs@.service` is present |
| RAM/overlay/NFS root | no | growfs would fail or be meaningless |
| Read-only root | no | growfs cannot write |

Staging default is **growfs disabled**. This avoids an unexpected online resize
when the image is tested from a USB partition or a loop-like environment. The
default host workflow does **not** materialize an 8 GiB image; an offline resize
is allowed only with enough free host space and explicit approval.

If offline resize is chosen, grow only; do not shrink without a separate review
(shrinking has different failure modes and is not needed here):

```sh
# staging image only; no mount
e2fsck -f -n "$D/staging.img"
truncate -s <TARGET_BYTES> "$D/staging.img"
resize2fs "$D/staging.img"
e2fsck -f -n "$D/staging.img"
dumpe2fs -h "$D/staging.img" | grep -E 'Block count|Free blocks'
```

`resize2fs` on an image file works without root here; it is still an offline
filesystem operation and must be tested on a synthetic image first. Do not
promise host-side growfs behavior on the device; only the fstab token and unit
presence are host-verifiable. Actual growfs is a device test, not this plan.

If `x-systemd.growfs` is used, it must be the only difference between the two
fstab variants, and the deployment image must use a partition at least as large
as the filesystem. Do not combine `growfs` with `ro`.

## 10. Phase 6 -- kernel, DTB, and initramfs boundary

This rootfs contains **no** donor boot chain and **no** M2181 boot chain:

- No `/boot/vmlinuz*`, `initrd.img*`, `System.map*`, `config-*`.
- No `/usr/lib/modules/<version>` and no `/usr/lib/linux-image-*`.
- No `*.dtb`/`*.dtbo` donated by sdm845.
- No `boot.img`, `vendor_boot.img`, `dtbo.img`, or AVB/vbmeta material.

The parent supplies, outside this image:

- M2181 mainline `Image` from the reviewed kernel build.
- M2181 DTB (the parent's selected `build/dtb/...` artifact).
- A minimal initramfs generated from project tooling, not the donor
  `initrd.img-6.12-sdm845`.

Initramfs contract (mandatory before any boot attempt):

1. Mount proc/sys/dev; optionally mount configfs and create the M2181 ACM+ECM
   gadget before `switch_root`.
2. Resolve root by the new UUID, mount ext4 with `rootwait`, verify the
   filesystem UUID, log `M2181_ROOT_UUID=<uuid>` and
   `M2181_ROOT_MOUNTED=...` to kmsg.
3. `switch_root` into the staging image. Do not replay the donor journal or
   mount the donor image.
4. Pass the command line `root=UUID=<NEW_UUID> rootfstype=ext4 rootwait rw`
   (plus the parent's console arguments). Do not use a donor UUID, label, or
   `PARTUUID`.

Module policy for the first staging boot: keep M2181 modules in the initramfs
and load the known list explicitly; do not install donor modules into the
rootfs. A later module-install step may copy the parent's reviewed modules into
`/usr/lib/modules/<our-vermagic>` and generate metadata offline, but that is a
separate change. This plan does not claim `depmod` or `modprobe` success on
arm64 from the x86 host.

No boot image is produced by this plan. No display configuration (`phoc.ini`,
Phosh, GPU, panel) is changed.

## 11. Phase 7 -- verification gates

Run after every mutation batch and once more at the end.

### 11.1 Read-only structural checks

| ID | Check | Expected |
| --- | --- | --- |
| V1 | `stat -c %s staging.img` | `5998936064` (or the recorded resized size) |
| V2 | `file staging.img` | raw ext4 filesystem, not Android sparse |
| V3 | `dumpe2fs -h` UUID | equals `NEW_UUID`, not `6cad760a...` |
| V4 | `dumpe2fs -h` state | `clean` |
| V5 | `e2fsck -f -n` | exit 0, no repairs |
| V6 | `debugfs ls -p /boot` | only `.` and `..` |
| V7 | `stat /usr/lib/modules/6.12-sdm845` | not found |
| V8 | `stat /usr/lib/linux-image-6.12-sdm845` | not found |
| V9 | recursive name scan under `/boot`, `/usr/lib`, `/lib` | no `*.dtb`, `*.dtbo`, `vmlinuz*`, `initrd.img*`, `System.map*`, `config-*` |
| V10 | `/usr/lib/modules` listing | empty |
| V11 | donor image SHA256 before/after | identical `5f1911a4...4974` |
| V12 | archive SHA256 | identical `32236dc0...678f0` |

### 11.2 Configuration checks

| ID | Check | Expected |
| --- | --- | --- |
| V13 | `/etc/fstab` | exactly one root line with `NEW_UUID`; no `6cad760a`; no growfs in staging |
| V14 | `/etc/hostname` | `m2181-mobian` |
| V15 | `/etc/machine-id` | 32 lowercase hex, not `uninitialized`, not donor |
| V16 | `/etc/shadow` | root and mobian are locked; donor mobian hash absent |
| V17 | Credentials | No generated or retained plaintext credential file |
| V18 | `/usr/sbin/sshd` | absent; no accidental SSH claim |
| V19 | `default.target` fast-link target | `/usr/lib/systemd/system/multi-user.target` |
| V20 | `display-manager.service`, `greetd.service`, `phosh.service` | each masks to `/dev/null` |
| V21 | `qbootctl`, `droid-juicer`, `qcom-modem-setup`, `systemd-repart`, donor remote services | each masked and absent from enabled wants |
| V22 | `m2181-usb-gadget.service`, `m2181-first-boot.service` | enabled in `multi-user.target.wants` |
| V23 | `getty@tty1`, `serial-getty@ttyGS0` | enabled in `getty.target.wants` |
| V24 | first-boot script text | no executed command tokens `reboot`, `poweroff`, `fastboot`, `flash`, `mount`, `umount`, `resize2fs`, `qbootctl` (reading `/proc/mounts` is allowed) |
| V25 | `manifest.json` flags | `phone_operations=false`, `device_operations=false`, `sudo_used=false`, `mount_used=false`, `donor_modified=false`, `archive_modified=false`, `large_extraction=false` |
| V26 | vendor early-boot wants | no `plymouth-*`, `systemd-firstboot`, or `systemd-repart` symlink under the vendor `.wants` directories |

`debugfs cat` on a symlink is not valid; read symlink targets with
`debugfs -R 'stat <path>'` and parse `Fast link dest`. Use `LC_ALL=C` for stable
output.

### 11.3 Host-side script checks

Planned `tools/audit_mobian_staging.py` (read-only):

- Accepts `--image`, `--donor`, `--archive`, `--manifest`.
- Refuses `--image` equal to donor or archive paths.
- Walks the image with `debugfs -R 'ls -p <dir>'` and records names/modes.
- Treats symlinks via `stat`/`Fast link dest`.
- Enforces V1--V26 and writes `logs/verify.json` plus a non-zero exit on any
  failure.
- Never invokes `mount`, `sudo`, `fastboot`, `adb`, or a device path.

Planned `tools/mobian_stage.py` (writes only staging):

- `--image` must be inside `build/mobian-isolated-staging-01/`.
- `remove-tree <path>` and `remove-all-dtb` implement recursive removal via
  `ls -p`.
- `inject --overlay <dir>` writes files and applies modes via `sif`.
- `mask <unit>`, `disable <unit>`, `enable <unit>`, `set-default <target>` use
  only symlink operations.
- A `--dry-run` prints the exact debugfs command file; no writes.
- Refuses to open a filesystem whose `dumpe2fs` state is not `clean`.

Test both helpers against a 64 MiB synthetic ext4 image built with
`mke2fs -q -t ext4 -d <seed-dir> test.img 64M` (no root). Include tests for:
name with spaces, symlink mask, recursive module tree removal, UUID/fstab
rewrite, file modes, refusal to touch a donor path, and idempotent `--dry-run`.
Only after those tests pass should the real staging copy be mutated.

### 11.4 Evidence and definition of done

`logs/verify.json` must include:

- staging SHA256, source SHA256 before/after, archive SHA256
- old UUID, new UUID, block counts/free blocks
- exclusion counts/top-level paths
- masked/disabled/enabled unit lists
- fstab policy (`growfs: disabled-staging`)
- all check IDs with `pass`/`fail`
- the operation and integrity flags, including `large_extraction=false`

Suggested `manifest.json` shape (filled only after a real run):

```json
{
  "plan": "MOBIAN-ISOLATED-STAGING-01",
  "executed": true,
  "source_raw_sha256": "5f1911a4d542821d596476f62f5b34d82754aaed293e2305021878fa09b34974",
  "source_raw_sha256_after": "5f1911a4d542821d596476f62f5b34d82754aaed293e2305021878fa09b34974",
  "archive_sha256": "32236dc00d75be10f6cb8077138305174452d9f129dc595b89f9df0d36b678f0",
  "staging_sha256": "<final>",
  "staging_bytes": 5998936064,
  "old_uuid": "6cad760a-7957-4d99-896d-7adf1845e68b",
  "new_uuid": "<new-uuid>",
  "label": "m2181-mobian",
  "growfs_policy": "disabled-staging",
  "masked_units": ["..."],
  "disabled_units": ["..."],
  "enabled_units": ["m2181-usb-gadget.service", "m2181-first-boot.service"],
  "exclusions": {"boot_files": 4, "module_trees": 1, "dtb_count": 0},
  "phone_operations": false,
  "device_operations": false,
  "sudo_used": false,
  "mount_used": false,
  "donor_modified": false,
  "archive_modified": false,
  "large_extraction": false
}
```

Definition of done for this host-only phase: V1--V26 pass, synthetic tests pass,
donor and archive hashes unchanged, and no device operation occurred. A clean
`e2fsck` is a host filesystem check, not proof that the image boots on M2181.

## 12. Phase 8 -- handoff, rollback, and future display enablement

Handoff to the parent:

- `manifest.json` with the new UUID and all hashes.
- `staging.img` and `staging.img.sha256`.
- The reviewed overlay files and unit texts.
- `logs/verify.json` and `logs/phase*.txt`.
- A one-line statement: no device, serial, adb, fastboot, sudo, mount, or
  network action was performed.

Rollback:

- All service decisions are reversible symlink/unit changes. No GUI or network
  package is removed in this phase; only the donor kernel/DTB/initrd files are
  deleted from the staging copy.
- Donor raw is untouched; recompute its hash if in doubt.
- If staging is corrupt, delete only `build/mobian-isolated-staging-01/` and
  recreate it from the donor raw. Do not "repair" the donor.
- Never delete the archive, donor image, or reviewed raw to make room without
  explicit approval.

Future graphical enablement (separate task, after this phase and after the
parent's display verification):

- Remove the `/dev/null` masks for `display-manager`, `greetd`, and `phosh` in a
  reviewed change.
- Set `default.target` to `graphical.target`.
- Keep `getty@tty1` available as the Phosh conflict fallback.
- Re-check the `greetd` drop-in (`phrog`) and the Phosh `Restart=always`
  behavior before enabling. Do not combine this with kernel/display changes.

## 13. Open decisions (must be confirmed before execution)

1. Console credential: accounts remain locked in the host-only artifact.
   Review a separate login policy before any first boot; no root autologin.
2. Final root partition size: unknown until UFS work. Default is a 5.59 GiB
   image plus growfs at deployment; host will not materialize 8 GiB.
3. Whether to keep donor GUI packages installed but masked (recommended) or
   remove them to save space. No removal is planned now.
4. Whether to prune donor `firmware-qcom-soc` (about 298 MiB) later. Not part of
   this phase.
5. Whether to remove the `qbootctl` binary as defense in depth after masking its
   unit. Not assumed here.
6. Whether SSH should be added later from a verified local package. Not in this
   phase; no `sshd` exists in the donor.

## 14. Explicit non-claims

- This is not a bootable M2181 image yet.
- This is not a Meizu flash image, Android boot image, or AVB/vbmeta payload.
- The donor sdm845 kernel, DTBs, modules, and initrd are not used and are
  removed from the staging copy.
- No display, GPU, panel, touch, UFS, modem, Wi-Fi, Bluetooth, or power-management
  behavior is validated here.
- `e2fsck` clean and static systemd checks do not prove first-boot success.
- `x-systemd.growfs` is only a policy token here; actual growfs is a device test.
- The unsparse report has no verified embedded CRC; integrity comes from the
  signed archive and host SHA256 records, not from the sparse header.
