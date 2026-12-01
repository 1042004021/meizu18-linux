# Flash and restore Meizu 18 (M2181) with Fastboot

[简体中文](flash.zh-CN.md) · [Project home](../README.md)

| Current handset state | What to deploy |
| --- | --- |
| Unlocked M2181 with slot A active and an existing compatible Mobian root filesystem | Flash only `boot_a` and retain the existing `userdata`. The tested procedure below applies. |
| Stock Flyme, first Mobian installation | Deploy the boot image and the Mobian ext4 root filesystem. This project's initramfs mounts `/dev/sda22`, labeled `userdata`, as root. Overwriting that partition erases Flyme user data. Back it up offline first. |

The daily `boot.img` contains the kernel, device tree and initramfs. Prepare the Mobian root filesystem separately. Flashing `boot_a` alone or erasing `userdata` does not complete a first installation. The clean root filesystem has been built on the host. Deploying that build to the handset's `userdata` and booting it still needs end-to-end validation. [Mobian root filesystem guide](mobian.md)

## Prepare images and a recovery backup

- Install Android SDK Platform-Tools, use a USB data cable and charge the phone before testing.
- Build `build/boot-a-development.img` or reproduce `build/boot-a-daily.img`. Both images should be 100,663,296 bytes. The development config starts CPU0 and the daily image starts all eight cores. [Build guide](build.md)
- Save a full copy of the **currently bootable `boot_a`** to the host as the rollback image. With existing root SSH access, read it while Mobian is still running. Replace `phone` with its SSH address and write the backup to a new file. Keep separate backups of `boot_b`, GPT, `userdata` and the boot-success policy.

```sh
mkdir -p local
(set -C; ssh root@phone 'cat /dev/disk/by-partlabel/boot_a' > local/boot-a-before.img)
ssh root@phone 'sha256sum /dev/disk/by-partlabel/boot_a'
sha256sum local/boot-a-before.img
wc -c < local/boot-a-before.img
```

Confirm that the two SHA-256 values match and that the backup is `100663296` bytes. Check the size and recorded checksum of the image to flash. The reference daily image SHA-256 is `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`. Use the recorded checksum for your specific development build.

## Confirm the target and flash

Enter bootloader Fastboot on the phone and keep it connected over USB. Replace `YOUR_SERIAL` with the target's serial shown by `fastboot devices`.

```sh
fastboot devices
serial=YOUR_SERIAL
fastboot -s "$serial" getvar product
fastboot -s "$serial" getvar is-userspace
fastboot -s "$serial" getvar current-slot
fastboot -s "$serial" getvar slot-successful:a
fastboot -s "$serial" getvar slot-unbootable:a
fastboot -s "$serial" getvar partition-size:boot_a
```

The tested values were `product: M2181`, `is-userspace: no`, `current-slot: a`, `slot-successful:a: yes`, `slot-unbootable:a: no`, and `partition-size:boot_a: 0x6000000`. Stop if these checks fail or if the rollback image has yet to be verified. This procedure uses the existing active slot and boot-success policy.

Flash the selected image. Wait for `OKAY` on both `Sending 'boot_a'` and `Writing 'boot_a'` before rebooting.

```sh
fastboot -s "$serial" flash boot_a build/boot-a-development.img
```

```sh
fastboot -s "$serial" reboot
```

## Check boot and restore

USB SSH uses `192.168.77.2` on the phone and `192.168.77.1/24` on the host. After logging in, check `findmnt /`, `cat /sys/devices/system/cpu/online`, `systemctl is-active phosh-test` and `sha256sum /dev/disk/by-partlabel/boot_a` to identify the root filesystem, online CPUs, desktop service and boot image. Allow about 45 seconds for Wi-Fi association under the reference configuration.

If the phone fails to boot, SSH remains unavailable, or the test is finished, return to bootloader Fastboot. Repeat the device and slot checks, then flash the verified rollback image. Reboot once both `Sending` and `Writing` report `OKAY`.

```sh
fastboot -s "$serial" flash boot_a local/boot-a-before.img
```

```sh
fastboot -s "$serial" reboot
```

After restoring, recheck the `boot_a`, `boot_b` and boot-success policy SHA-256 values, along with USB SSH, Phosh and Wi-Fi. In the handset test, Fastboot loaded the development image into `boot_a`. After it booted, the verified daily image was written back from within Mobian, and all eight cores came online after reboot. [Handset test results](build.md#handset-boot-test)
