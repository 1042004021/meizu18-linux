# M2181 Wi-Fi: WCN6851 hw1.1 findings (2026-11-29)

## Hardware identity
- PCI 17cb:1103, TCSR_SOC_HW_VERSION raw 0x400c0110 => major 1, minor 0x10.
- This is **WCN6851 hw1.1**, not WCN6855 hw2.0/hw2.1 (upstream added
  ATH11K_HW_WCN6855_HW11 in 2026, fw dir WCN6855/hw1.1).
- Debug tree now has hw1.1 params + MSI config + MHI case; use
  `force_hw_rev=3` (1=hw2.0, 2=hw2.1).

## Firmware reality
- Only SENTINEL/eval `amss.bin` 3a8cbd1d (WLAN.HSP.1.1-01651, eval_v1,
  2021-02) passes MHI BHI on this chip and reaches Mission.
- Production/linux-firmware images (03125-3.6510.x, 01720.1) and amss20
  (eval_v2) all fail at MHI -110 (rejected by secure boot).
- Patching the signed eval image (even one instruction) also fails MHI
  -110: image signature is verified.
- Flyme's working firmware at the 11/21 readback was
  `WLAN.HSP.1.1.c3-00248-QCAHSPSWPL_V1_V2_SILICONZ-1.453857.2`
  (2021-11-25). It is NOT in modem_a/b (both 01651, mtime 2021-04),
  not in vendor_a/odm/super (raw grep), not in the 10.5.0.1A OTA
  payload (no modem partition).
- The old B-slot vendor/modem was overwritten; current super metadata
  has vendor_b/system_b extents = 0 in all 6 metadata copies.

## Crash with 01651 eval firmware
- Boots to Mission, then asserts exactly ~2.597 s after mode 0 **or**
  mode 7 (cold boot cal). The dump includes `Thread create: can't allocate
  pTcb`, an already-in-use mutex at `platform_init:58`, and assertion record
  `Asserted in:0x188fda0:0x188ff78, line#450`. Disassembly/DWARF confirms
  line 450 is the XOR-mismatch assertion in `BdfCheckSum`; `0x188fda0` is
  the assertion-call return PC (it coincides with the next function's symbol
  address), and `0x188ff78` is the caller return site just after
  `RegBdfInit`'s checksum call. This is direct evidence of checksum failure,
  not a `BdfInit` re-entry.
- The RDDM contains an exact copy of the 59,844-byte `bdwlan.elf` that the
  host sent, including its `.data` section (16-bit XOR = 0xffff). Therefore
  a corrupted QMI transfer is not currently supported by the dump evidence.
- The 24,310-byte `regdb.bin` in the failing probes is reproducible from the
  upstream mirror and matches logged SHA-256 `e1b774b1…`. Its first `0x4b94`
  bytes XOR to `0xd2ea`, not `0xffff`; the 19,348-byte 01720 candidate is
  exactly `0x4b94` bytes and XORs to `0xffff`. The old debug ELF's
  `RegBdfInit` passes length `0x4b94` and a global pointer to `BdfCheckSum`;
  that routine asserts with source line `0x1c2` (450) when the XOR is not
  `0xffff` (or the length is zero); `0x1ad` (429) is the separate odd-length
  assertion. These are assertion line numbers, not return codes.
  This makes the REGDB checksum failure a strong direct explanation for the
  assertion. The pointer is now identified: the RDDM's Q6 state has REGDB
  pointer `0x01969840` at table slot `0x1624cbc`, while the remote-memory
  allocation record at offset `0x160` records address `0x01969840`, size
  `0x5f00` (allocator-rounded from 24,310 bytes), and type 7. This is the
  firmware allocation used for QMI BDF type 4 / REGDB; the matching firmware
  code routes QMI type 4 to allocator region 7.
- Mapped all seven REGDB fragments from the pageable virtual buffer into the
  RDDM's Q6-SRAM pages; every fragment matches the host's 24,310-byte file
  byte-for-byte. Thus downloaded data is intact, but its fixed first `0x4b94`
  bytes XOR to `0xd2ea` and trigger the line-450 assertion. The 19,348-byte
  01720 candidate is exactly `0x4b94` bytes and passes (`0xffff`). This
  establishes an incompatible REGDB checksum as the immediate crash cause
  for these probes, not a corrupted QMI transfer.
- The duplicate mutex and thread-allocation diagnostics remain unexplained;
  they may be separate or secondary symptoms. Do not change phone state until
  it is available again.
- `REGDBBDF_STRUCT` is exactly `0x4b94` bytes (DWARF): `checksum` u16 at
  `0x00`, country table at `0x02`, domain pairs at `0x241a`, 2G rules at
  `0x2b22`, 5G rules at `0x2ce4`, 2G domains at `0x3770`, 5G domains at
  `0x3a40`, `regDbEnable` u8 at `0x4760`, `regDbVersion` u8 at `0x4761`.
  Firmware `RegulatoryDbPtrAttach` reads `regDbEnable`; if it is zero it
  ignores the downloaded tables and takes the board-BDF fallback. It does not
  appear to gate on `regDbVersion`.
- The exact 19,348-byte ChromiumOS-era candidate is saved at
  `build/wifi-regdb-01720-01/regdb.bin` (SHA-256 `5b4a86f6…`, XOR `0xffff`).
  Its `regDbEnable` is **0** and `regDbVersion` is `0x20`, so it reaches the
  BDF fallback rather than using its tables; the fallback regulatory domain
  is nevertheless valid (`iw reg get` reports self-managed US).
- **Confirmed on hardware (boot `e022983e…`, 2026-11-29):** replacing only
  `ath11k/WCN6855/hw1.1/regdb.bin` with the 19,348-byte candidate, then
  reloading the same debug modules (`force_hw_rev=3`), removes the checksum
  assertion. Firmware reaches WMI/HTC, `wlp1s0` registers, and `iw scan`
  returns real APs. No RDDM is produced. This confirms the incompatible
  24,310-byte REGDB (not the QMI transfer) was the immediate crash cause.
- The firmware leaves the netdev MAC as `00:00:00:00:00:00`; setting the OEM
  MAC `90:f0:52:ae:28:b6` (from the Flyme `cnss: Sending WLAN mac req` log)
  allows `ip link`, scanning, and association.
- First association attempt failed before the 4-way handshake with
  `failed to allocate michael_mic shash: -2` and
  `failed to setup dp for peer ... (-2)`. This was a missing crypto module,
  not a wrong PSK. Loading the exact `michael_mic.ko` built from
  `kernel-display-light-diagnostic-01` (whose `Image` byte-matches
  `boot_a-bat1.img`) fixed it.
- **End-to-end verified:** WPA2-PSK association to `MI-R3G_5G_E683`
  (5 GHz, ch36, -35 dBm) completes; `systemd-networkd` DHCPs
  `192.168.2.229/24` via `192.168.2.1`; a fresh SSH from the host's wired
  `192.168.2.171` to `192.168.2.229:22` succeeds. `SSH_CONNECTION` and `ss`
  confirm the session is on `wlp1s0`, not `usb0`.
- **Cold boot verified (boot `881c1079…`):** `m2181-wifi.timer`
  (`OnBootSec=25s`) starts `m2181-wifi.service`; the r8 PCIe power probe takes
  about 17 s, then the debug ath11k modules load, the MAC is applied, WPA2
  association completes, and networkd DHCPs the same `192.168.2.229/24`. A
  fresh host→phone SSH over Wi-Fi succeeds again
  (`SSH_CONNECTION=192.168.2.171 … 192.168.2.229 22`), with no RDDM or
  `michael_mic` errors.
- **Phosh icon fixed:** Phosh 0.24 uses NetworkManager via `libnm`; the image
  had `libnm0` but no NetworkManager, so the quick-settings Wi-Fi tile stayed
  crossed out. Installed `network-manager` 1.42.4
  (`--no-install-recommends`) and moved `wlp1s0` to NM with a keyfile
  connection; `usb0` is `unmanaged-devices=interface-name:usb0` so USB SSH is
  untouched. `systemd-networkd` is stopped/disabled and its
  `10-wlp1s0.network` was renamed `.disabled`. The status-bar and
  quick-settings Wi-Fi icons now show the real connected state
  (`screen2.png`/`screen3.png`).
- **NM cold boot verified (boot `490b8978…`):** NM auto-connects
  `wlp1s0` to `MI-R3G_5G_E683`, completes WPA2 and DHCP
  `192.168.2.229/24`; `nmcli networking connectivity check` returns `full`,
  NM state is `CONNECTED_GLOBAL`, and a fresh host→phone SSH over Wi-Fi
  succeeds. The phone clock was aligned to the host to let apt validate the
  mirror Release files.
- Persistent pieces: `michael_mic.ko` installed under
  `/lib/modules/6.18.0-m2181-bringup` with `depmod`;
  `/etc/NetworkManager/NetworkManager.conf` (keyfile, usb0 unmanaged);
  `/etc/NetworkManager/system-connections/MI-R3G_5G_E683.nmconnection`;
  `/usr/local/sbin/m2181-wifi-up` (modules + MAC + start NM);
  `m2181-wifi.service` (static) and `m2181-wifi.timer` (enabled);
  NetworkManager enabled.
- Artifacts: `build/wifi-regdb-01720-01/{probe-run1.json,associate-run1.json,associate-retry1.json,persist-run1.json,enable-timer1.json,bringup-scan2.txt,preflight.json}`.
- Eliminated: nm_modem, CE2 nbytes 3200, MHI channels 0/1/4/5,
  cal_done/mem_cfg_mode, pin connect result, DMA address range,
  cold-boot-cal timing, BDF variants (bdwlan.elf/e0f/old board.bin),
  hw2.0/2.1/1.1 params.

## Next
- Wi-Fi cold boot and the Phosh icon are verified; USB can be disconnected.
  Optional cleanup: remove the duplicate `/root/m2181-wifi-psk.conf` and
  `/root/michael_mic.ko`, and keep the NM keyfile + timer/service as the
  single bring-up path.
- Obtain the signed c3-00248 (1.453857.2) hw1.1 firmware: full Flyme
  ROM/线刷包 with modem.img, or a pre-11/27 partition backup.
