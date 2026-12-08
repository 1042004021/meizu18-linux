# Meizu 18 mainline bring-up

## Current display work: supplier takeover isolated (November 26, 2026)

Linux 6.18 USB ACM/ECM and RAM userspace are established milestones; visible
mainline display output is still unverified. The first logo-loss boundary was
isolated to fixed-regulator supplier activation, before MDSS/DSI/KMS. Independent
VDDIO and VDDR comparisons adding only `regulator-boot-on` retained the firmware
logo according to the user's stage-by-stage observations. This supports a supply
takeover hypothesis, not a measurement of physical GPIO voltage or a KMS fix.

The continuation has now loaded VCI with `regulator-boot-on` once in the same
boot: overlay6/apply0, fixed-regulator bound, six helpers loaded, DRM version
only at the VCI checkpoint. **The user confirmed the logo remains visible after
VCI.** DISPCC has since been activated separately: overlay7/apply0, driver bound,
auto/suspended. The user confirmed its logo remained visible too. A subsequent
MDSS-only status overlay also populated its implicitly available DPU child;
with every output interface still disabled, the existing MSM probe passed a
NULL component match into the component framework and Oopsed. USB remains
responsive, but that Oops boot was not a healthy test baseline. A minimal
NULL/error-match guard passed 15 ASan/UBSan cases and ARM64 build/audit. After a
user-assisted clean restart, boot `241319c7-3158-48bb-b291-d742c1ab7d9c` restored
the logo-visible supplier/DISPCC baseline and validated the guarded MDSS/DPU
stage: normal -ENODEV rejection, no Oops, MDSS/DISPCC auto/suspended, DRM version
only. The user confirmed the logo remains visible. New guarded MSM is loaded in RAM.
The next PHY-only stage has now run once in that same boot: overlay9/apply0,
`msm_dsi_phy` bound, PLL initialization and PM release returned 0, twenty modules,
taint4096 and no new Oops. PHY/MDSS are auto/suspended; DISPCC is now observed
auto/active, not assumed suspended. **The user confirmed the logo remains visible
after the PHY-only stage.**
The next prerequisite was isolated as REFGEN supplier registration. The exact
frozen module has now been loaded once: `88e7000.regulator` bound, regulator
`refgen` registered, twenty-one modules, unchanged boot ID/taint4096, and complete
pre/post dmesg identical with no new faults. **The user confirmed the logo remains
visible after the REFGEN-only stage.**
The next DSI/panel-description status overlay has run once: overlay10/apply0,
twenty-two modules, unchanged boot ID/taint4096 and no new Oops. **DSI is not
bound**: deferred probe reports its unbound DPU supplier is not ready. No MIPI
panel device exists yet and no panel driver is loaded. The panel description was
made available for later host enumeration, not panel power-up. DPU has not been
reprobed; a single explicit guarded reprobe is the next host-reviewed candidate,
not an executed result. **The user confirmed the logo remains visible after the
DSI status-overlay stage.** No connector/KMS.
After that visual checkpoint, one explicit guarded DPU reprobe has now unblocked
DSI: both platform drivers are bound, deferred probe is empty, and the MIPI panel
device exists without a driver. Component debugfs confirms the aggregate is not
bound and its match is not registered; DRM is still version only. Boot ID,
twenty-two modules and taint4096 are unchanged; complete dmesg has no new Oops.
**The user confirmed the logo remains visible after DPU reprobe/DSI binding.**
No panel driver or modeset at that checkpoint.
The next panel-driver registration would also trigger aggregate/DRM initialization,
so it must not be described as a pure panel-only step.
See `notes/DISPLAY-DPU-REPROBE-STAGE-01.md`.
That panel/aggregate stage has now completed with the exact frozen original panel,
allow_power=N and auto_client=N. Panel and aggregate/component are bound, card0 and
DSI-1 are registered, both CRTCs are disabled, all plane FBs are zero, deferred is
empty, and complete dmesg has no new faults or panel prepare/command markers.
The same boot now has twenty-three modules and taint4096; DPU/DSI/PHY/MDSS are
auto/suspended and DISPCC remains auto/active. This did initialize DRM/KMS objects
and hardware, but did not issue a userspace modeset. **The user confirmed the logo
remains visible after panel/aggregate binding.** See
`notes/DISPLAY-PANEL-BIND-STAGE-01.md` before any probe.
See `notes/DISPLAY-DSI-STAGE-01.md`,
`notes/DISPLAY-REFGEN-STAGE-01.md`,
`notes/DISPLAY-PHY-STAGE-01.md`,
`notes/DISPLAY-PIPELINE-STAGES-01.md` and
`notes/MSM-COMPONENT-MATCH-GUARD-01.md` before continuing.
No reboot, flash, slot change or phone data filesystem operation was performed.
See `notes/DISPLAY-VCI-PRESERVE-01.md` and the latest section of
`notes/RECOVERY-CURRENT-STATE.md` before continuing. Older entries below describe
historical states and must not override this current checkpoint.

### Controlled output trials after the logo-preserving stages

The subsequent connector query ran once successfully (DSI-1, fixed
1080x2400@60); the continuation screenshot confirms the user still saw the logo.
One five-second dark-bar KMS trial then completed and cleaned up in software, but
the user reported a black screen and requested solid red. The userspace tool now
has explicit `--solid-red` (XRGB8888 0x00ff0000); default bars and the five-second
limit are unchanged. All 36 sanitizer mock scenarios passed, including checks of
every visible pixel and untouched pitch padding. No kernel/module/DT change.

The requested solid-red trial and one further explicitly user-authorized repeat
have now run in that same boot, with the same 830 Mb/s link and initial
brightness1365. Each enable/disable and cleanup returned0;
complete dmesg has no new faults/timeouts. Both CRTCs are off, all plane FBs zero,
panel gate and auto client are N, and DPU/DSI/PHY/MDSS are auto/suspended.
**The user has now explicitly confirmed the repeat remained black during the
five-second observation window.** The first red trial still has no separately
reported optical result; do not backfill it. Neither software completion nor
IRQ counts establish panel acceptance or visible output. Do not
repeat any one-shot wrapper. See `notes/DISPLAY-CONTROLLED-PATTERNS-01.md` and
`build/display-solid-red-repeat-01/status.json` for the latest checkpoint.

Host-only boundary analysis now separates the last logo-visible connector query
from the subsequent KMS takeover failure; no exact optical-loss timestamp is
available. The selected stock panel requests `delay_until_first_frame` brightness
updates, whereas the current nonzero init and generic enable brightness writes
are before kickoff. A post-first-frame same-value brightness update was identified
as a timing candidate and tested as described below, separate from the still-untested
standard post-on PPS delivery difference. The full-screen column/row window is present in the exact
stock command table. No further device command or driver change was made during
this analysis. See `notes/DISPLAY-BLACK-BOUNDARY-ANALYSIS-01.md`.

The user then authorized the post-first-frame brightness comparison. One further
five-second pure-red trial observed PP0 TXdone3→4 and an active/unblank CRTC89,
then wrote the same1365 brightness once, about40ms after the hold began. The
write, worker, KMS and cleanup returned0; no new faults/timeouts. Early brightness
writes were retained, so this is an appended update rather than a fully deferred
brightness strategy. **The user explicitly confirmed this trial remained fully
black.** The extra same-value update was insufficient to restore visible output,
but it does not exclude every deferred-brightness strategy or establish a PPS result.
No driver/module/DT change. The user then stopped work until tomorrow; no further
device access or background trial was scheduled. Resume from
`notes/NEXT-SESSION-2026-11-27.md` with a fresh state check, not an old wrapper rerun.
See `notes/DISPLAY-POST-FRAME-BRIGHTNESS-01.md` before any further test.

## RAM userspace: Alpine and authenticated SSH verified

Alpine 3.23.8 aarch64 now runs in /run/alpine on the real phone. Dynamic musl
programs and apk work, and a Dropbear server provides key-authenticated SSH on
USB IPv4 port2222. Strict host-key verification uses a key obtained over the
existing serial channel. No phone storage was mounted or written and no new
boot image was flashed. This RAM environment is lost on reboot. See
notes/RAM-ALPINE-SSH-SUCCESS.md and build/ram-userspace-01/ssh-verification.txt.

## Repeat boot: automatic ACM+ECM and aligned kernel verified

The new boot_b image actually boots into the root shell with USB serial and
network configured automatically. Kernel code starts at a0200000; the old Image
misalignment warning is absent. A USB-only NetworkManager static profile retains
the host IPv4 address. Bidirectional ping has zero loss and a new 1MiB RAM
roundtrip matches SHA256. Both successful images are frozen; the running instance
is retained. See notes/AUTO-USB-NETWORK-BOOT-SUCCESS.md and
build/firstboot-usb-network-01/boot-success.json. No extra peripherals or phone
storage were enabled in this milestone.

## USB networking and file transfer verified (November 22, 2026)

The same mainline instance now provides ACM plus ECM without reflashing or
rebooting. Host 192.168.77.1 and phone 192.168.77.2 exchange pings with zero
loss. A 1 MiB file transferred host-to-phone RAM and back matches SHA256 at all
three points. Root serial remains usable; uptime reached 20 minutes. Evidence:
build/mainline-next-01/transfer-success.json and notes/USB-NETWORK-FIRST-RUN.md.
Networking is currently a RAM-only runtime addition, not yet part of the frozen
known-good boot image; repeat boot and automatic network setup remain to verify.

## Confirmed mainline hardware boot: USB root shell (November 22, 2026)

Linux 6.18.0-m2181-bringup now boots on the actual M2181 into a RAM-only
initramfs. USB ACM enumerates as 1d6b:0104, serial m2181-mainline-debug.
Real serial commands returned aarch64 uname, uid=0 gid=0 and PID1=init.
Complete kernel logs confirm Run /init, INIT_REACHED, UDC_FOUND and GADGET_BOUND;
the baseline at 263.87s uptime reports configured/high-speed USB and RAM-only
mounts. See notes/MAINLINE-FIRST-BOOT-SUCCESS.md and
build/firstboot-usb-deps-01/firstboot-success.json for preserved evidence.
The frozen Meizu logo is an unimplemented display handover, not proof of a hang.
This is a single-CPU debug milestone, not a complete phone OS; display, storage,
charging, DSP, networking and stock Android recovery remain unresolved.

## Current recovery warning and direct-kernel experiment (November 22, 2026)

Real B-slot mainline attempts have now occurred, but no mainline boot success
is established. Firmware fallback selected A; repeated original-image restores
and a previously successful stock-payload control did not recover Android on
the latest attempts. Fastboot is stable. Read `notes/RECOVERY-CURRENT-STATE.md`
before any device action; older no-write/no-reboot claims below are historical.
The user's priority is direct Linux boot, not further recovery-menu checks.
`notes/FIRSTBOOT-BUILTIN-01.md` describes the next boot_b-only experiment with
a built-in RAM initramfs and self-contained DTB entry shim, not a bootloader patch.

## Latest hardware milestone: Magisk root and verified partition readback (November 21, 2026)

Following explicit user authorization, the user-patched stock boot was flashed
only to `boot_b`; Android booted normally in slot B and Shell root was confirmed
after the user granted access. See `notes/MAGISK-ROOT-INSTALL-2026-11-21.md`.

Subsequent **read-only** acquisition now provides actual ABL A/B, active-slot
boot/vendor_boot/DTBO/vbmeta backups and the live FDT. Crucially, installed B-slot
ABL independently decompresses to the exact EFI previously studied:
`187ade1e95342cae4334b6a860e28b8761ed92bd121037af5c59a34007aa4f92`.
The installed active-slot ABL identity gate is therefore resolved; earlier
statements that it remained unknown describe the preceding milestones.

`notes/PHONE-ROOT-READBACK-2026-11-21.md` records the actual three live-FDT RAM
ranges and hash-verified evidence in `build/phone-root-readback-01/`. These are
kernel-visible FDT observations, not raw RAM-protocol responses. A-slot ABL
differs and must not be assumed equivalent. No mainline kernel has been booted;
full fixups/placement, a recoverable experimental boot route and electrical
safety remain unresolved. Mainline review-01 stays **NO-GO**.

Further read-only runtime correlation confirms the stock USB2 PHY consumers
and the three reported rail voltages (0.88 V, 1.8 V, 3.072 V), plus configured
high-speed UDC in device/sink mode. It does not establish parent-rail wiring or
firmware vote retention. Stock UCSI/charger/altmode glink drivers are bound;
their service continuity is not implemented by the current peripheral-only
mainline tree. Actual stock config has DEBUG_FS and KEXEC disabled, ruling out
debugfs mounting and stock-kernel kexec as immediate shortcuts. See
`notes/PHONE-USB-POWER-RUNTIME-2026-11-21.md`; no further phone writes or reboot.

The subsequent read-only ADSP study confirms stock msm_subsys reports ADSP
ONLINE. Installed split ADSP firmware has been hash-verified; its relocatable
load span exactly fits the actual 37 MiB reservation. Installed battmgr metadata
names charger_pd / instance 74, matching the local SM8350 PD mapper. These resolve
specific firmware/layout/service-locator questions, not PAS acceptance, runtime
handover or electrical safety. See `notes/PHONE-ADSP-SERVICE-2026-11-21.md`.

Host-only service staging now exists separately in `build/adsp-service-staging-01/`:
a resolved built-in dependency configuration, an inert firmware-only archive
(no init), and a DTB keeping PAS/glink/APR/FastRPC disabled. The correct SM8350
loader is QCOM_Q6V5_PAS, not the non-TrustZone QCOM_Q6V5_ADSP. Semantic DT audit
permits only five expected property changes and no new dtc warnings; original
review-01 artifacts remain unchanged. No new Image or boot image was built.
Full regression now passes 114 tests. See `notes/ADSP-SERVICE-STAGING-REVIEW.md`.

## Earlier continuation: pinned FDT caller audit and RAM auxiliary helper (November 21, 2026)

`notes/ABL-FDT-CALLER-HOST-STUDY.md` records complete byte verification of the
original FDT caller `[0x229a0, 0x241c8)`: 1546 instructions, 263 direct call sites,
42 unique direct targets and four indirect call sites. The dependency inventory
is not an execution allowlist; several postprocessors remain prefix-only reviews.

A separate bounded original RAM auxiliary helper study now checks protocol
revision and dispatches method `+0x20` under explicit synthetic inputs. The old
reader fixture is insufficient for this method and remains unchanged. Runtime
display variables, additional protocols, timer dependencies and in-place FDT
backing capacity have been identified as further caller requirements. No full
caller, hardware protocol, image placement or boot was executed.

Complete isolated suite: **106 passing tests**, retained in
`notes/continuation-host-tests-fdt-caller-aux.log`. No device commands, writes or
candidate repackaging; review-01 remains **NO-GO**.

## Earlier continuation: original RAM reader, writer and native caches (November 21, 2026)

`notes/ABL-RAM-HOST-STUDY.md` records the next host-only boundary: original
64-bit `/memory/reg` replacement/append, original two-phase RAM protocol reader,
and its cached wrapper. The protocol responses and ranges are explicitly
synthetic, not the phone's RAM map. A same-instance reader → cache hit → separate
writer study preserves every other node/property and FDT reserve-map entry.

Important correction: original FDT path lookup itself builds the node-offset
list at `0x74e88`; earlier claims that this list remained unpopulated were too
strong. New study-03 writer / study-02 RAM-reader evidence primes the cache via
original lookup and independently checks adjusted offsets using original
uncached libfdt lookup. No hand-built cache or expanded error-path allowlist is
used. That milestone's complete suite had **92 passing tests**, retained in
`notes/continuation-host-tests-memory-ram.log`.

The original full-fixup caller, normal boot, actual RAM acquisition, placement,
AVB and hardware safety remain unverified. No device commands or candidate
repackaging occurred; review-01 stays **NO-GO**.

## Earlier continuation: original ABL overlay and bundle-selector execution (November 21, 2026)

`notes/ABL-OVERLAY-HOST-STUDY.md` records original matching OTA instruction
execution with explicitly mocked external services, not hardware boot. The
11-case full-mainline matrix in `build/abl-overlay-engine-study-02/` establishes
two differences from upstream fdtoverlay: original ABL requires base symbols /
overlay fixup scaffolding here, and copies overlay-root model/compatible even
outside an empty fragment. Study-03 therefore completes but is not a no-op.

Corrected `build/dtbo-noop-study-04/` copies mainline model/compatible into the
overlay roots while preserving every numeric selection property and table
metadata field. All eight independently pass original-engine node/property /
reservation invariance. Its 3216-byte study image has SHA256
`ad99f6a5966407d48036f60a6b1367fe9f96a7ba1e6f6a668563fedd2add7ad6`.
Complete stock-root byte identity is deliberately **not** claimed for this version.

`tools/emulate_abl_selector.py` additionally executes the full DTB-bundle
selector and real FDT property lookups with hypothetical getters. A bare
mainline tree is not selected; a separate symbols + single stock MSM-record
fixture is selected conditionally, with exact-match flag still zero and no PMIC
or Meizu getter calls. Corrected overlay-07 separately preserves this fixture
in `build/abl-overlay-engine-study-03/`. The later same-instance study
`notes/abl-selected-overlay-study-02.json` also executes the original DTBO-table
selector and native linked-list append/cleanup: base index 0, overlay index 7,
exact flag 0, unchanged semantic tree/reservations. This is a manually driven
host sequence with hypothetical getters, not the normal-boot caller or live
partition loading. No installed ABL, actual hardware getter, AVB, RAM
fixups/placement or electrical-safety success is claimed. Review-01
remains **not flash ready**. No device command was issued during this work.
That milestone's isolated-environment suite had **65 passing tests**; retained
log: `notes/continuation-host-tests-selected-overlay.log`. This includes all
eight original-matcher before/after score comparisons for corrected no-op roots.

## Earlier continuation: conditional matcher and no-op DTBO study (November 21, 2026)

The previously unfinished Unicorn regression incorrectly expected sixteen zero
PMIC cells to satisfy the exact-match mask. Original matcher instruction execution
does not support that expectation. `tools/study_abl_pmic_counts.py` reproduces a
1–16-cell sweep with explicitly hypothetical getters; none of these fixtures
passes the mask. At sixteen cells, the store at RVA `0x212d4` for PMIC index 15
overlaps the scratch score and clears its low 32 bits in this fixture. The report
`notes/abl-pmic-count-study.json` includes the before/after instruction trace.
This is a conditional mocked-service result, not a phone identity, a complete
selector execution, or proof that all possible inputs fail the mask.

`build/dtbo-noop-study-02/manifest.json` records a host-only alternative: eight
overlays retaining stock root/table selection metadata but applying an empty
root fragment. All eight merge locally without changing mainline nodes,
properties or FDT reserve-map entries. The study image is 3056 bytes, SHA256
`465f46bdd1d3125fddf4928aed4da802608015dbdb00a21b063b36436a5f56a4`.
The 24 MiB stock partition contains a 1999791-byte declared DTBO table and a
tail with AVB footer magic; that tail is explicitly excluded, not transplanted
as a purported valid signature. `build/dtbo-noop-study-01/` is an incomplete
failed host run (missing local libfdt runtime search path), not a candidate.

This is **not flash ready**. It would add a third modified partition, DTBO,
and require restoring stock DTBO before stock Android. No partition scope was
changed on the device. Base selection, installed ABL behavior, AVB acceptance,
placement/RAM fixups and electrical safety remain unresolved. No phone command
was issued in this continuation. The older 28-test count below is historical;
that milestone's full suite had **40 passing tests**, including Unicorn checks.

Reproduce with the existing isolated host environment:

```sh
/tmp/opencode/m2181-abl-venv/bin/python -m unittest discover -s tests -v
/tmp/opencode/m2181-abl-venv/bin/python tools/study_abl_pmic_counts.py \
  --environment notes/abl-matcher-hypothetical-environment.json \
  --out notes/abl-pmic-count-study.json
# Use a fresh output directory; existing study directories are not overwritten.
python3 tools/prepare_noop_dtbo_study.py --out build/dtbo-noop-study-reproduce
```

## Latest: review-only v3 packaging candidates (November 21, 2026)

The user authorized host preparation of boot/vendor_boot candidates and a write
plan, **not actual flashing**. `build/boot-candidates-v3-review-01/` now contains
`boot-review-only.img` (41054208 bytes) and `vendor_boot-review-only.img`
(77824 bytes), plus a manifest and SHA256SUMS. Earlier statements below saying
no boot image was packaged describe the previous milestone, not current status.

`tools/prepare_boot_candidates.py` encodes explicit little-endian AOSP v3
layouts from `tools/aosp/bootimg.h`. The cached mkbootimg cannot run because its
gki import is absent; it was not modified or used to claim packaging provenance.
The candidates retain stock OS/address metadata as unverified format inputs,
use the USB kernel/debug initramfs, a valid empty vendor archive and the
unmodified mainline DTB. Independent AOSP unpacking and payload read-back pass.
The mainline DTB lacks established ABL selector properties; stock DTBO handling,
load placement, RAM fixups, AVB acceptance and hardware safety remain unresolved.
These files are **not flash ready**, and no phone operation was performed in
this packaging phase. `notes/BOOT-VENDOR-WRITE-REVIEW.md` contains the proposed
two-partition scope and restore candidates, with no slot switch/AVB/data changes.
The host regression suite now contains **28 passing tests**.

### ABL selector and Meizu-variable follow-up

`tools/audit_abl_dtb_selector.py` and `notes/stock-abl-dtb-selector.json`
record bounded original-byte checks, not firmware emulation. The bundle selector
requires a nonzero score and `(0x00f5555555550000 & ~score) == 0` before setting
the flag at RVA `0x65e08`. Its reader at `0x1f048` returns `(~flag)&1`; the
normal boot caller uses that result to decide whether to call the stock overlay
selector at `0x1d4fc`. This establishes a gate for that call, not a guarantee
that all DTBO loading/application is suppressed. A single DTB is not a bypass.

The matcher reads `qcom,msm-id`, `qcom,board-id`, `qcom,pmic-id`,
`qcom,pmic-id-size` (default four cells) and `meizu,board-id`. Missing MSM
metadata is not an immediate proven rejection: parsing continues. Absent PMIC
metadata bypasses the observed PMIC scoring loop. Illustrative bitsets in the
report are not computed hardware scores or a complete matcher model.

The first Meizu cell is compared against getter `0xd668`, referencing the
UTF-16LE firmware-variable name `meizu_project_id`; the second uses `0xd5a8`
and `meizu_hw_id`. Both reference the same vendor GUID and make an indirect
table call consistent with UEFI GetVariable, with a four-byte buffer initialized
to zero. Runtime values and successful retrieval are **not established**.
Consequently stock base `<3 0>` or overlay `<1 0xf>` cannot simply be assumed
to be the runtime identity or sufficient to skip the overlay selector.

Reproduce the host checks:

```sh
python3 -m unittest discover -s tests -v
python3 tools/audit_abl_dtb_selector.py --out notes/stock-abl-dtb-selector.json
```

## Safety and status

Builds and artifact checks run on the host. The reconnected phone has also been
queried through ordinary, read-only ADB and user-authorized bootloader fastboot
variables. It was returned to fully booted stock Android on slot `_b` after the
inspection. No phone partitions have been written,
erased, or switched. Root on Flyme is not required for this phase. No mainline
hardware boot success is claimed.

First milestone: upstream ARM64 kernel, RAM-only initramfs, USB ACM root shell
and ECM networking. Display, modem, Wi-Fi, storage, charging policy and Docker
userspace are outside the first-boot milestone. A USB debug shell is not a
working Docker system.

## Verified local artifacts

- Matching Flyme 10.5.0.1A firmware: official MD5 recorded in
  `firmware/Flyme-10.5.0.1A/download-info.json`.
- Full-OTA extraction checks operation SHA256 and partition SHA256; successful
  partition results are in `firmware/Flyme-10.5.0.1A/images/extraction-info.json`.
- Stock boot and vendor_boot headers are **v3**. Boot header reports Android 11
  and patch level 2022-11, whereas OTA metadata identifies Android 13. These are
  different metadata sources; do not silently replace one with the other.
- Stock vendor_boot contains a concatenated DTB bundle; DTBO contains eight
  board overlays. Three base FDTs are substantial SoC trees; the fourth is tiny
  metadata. See `stock-device-tree-index.json`.
- The baseline is pinned **Linux v6.18**, commit
  `7d0a66e4bb9081d75c82ec4957c50034cb0ea449`, not a claim of latest release.
  The archive was downloaded from the Tsinghua kernel mirror, matched against
  kernel.org's HTTPS checksum list, then extracted to `sources/linux-6.18/`.
  Archive SHA256: `9106a4605da9e31ff17659d958782b815f9591ab308d03b0ee21aad6c7dced4b`.
  See `sources/linux-6.18-source.json`. This checksum check alone does not
  constitute PGP signature verification or an independent Git tree comparison.
- Alpine ARM64 static BusyBox binary SHA256:
  `198f6f675a49ac734082e054b823d3e2e947180ca2f632852ae1c09e950fd676`.
  The APK control stream's RSA/SHA1 signature was verified with the official
  Alpine public key obtained over HTTPS. Its signed `.PKGINFO` datahash matched
  the compressed data stream SHA256. This does not imply APKINDEX was separately
  authenticated. Signature, key, APK and control stream are in `tools/busybox/`.

## Board identity evidence, not a live final-DT dump

### Reconnected-phone evidence (November 19, 2026)

`phone-reconnected-readonly.json` records ordinary shell-UID ADB queries while
the phone remained in Android. No reboot, root request or partition write was
performed. Read-back confirms Flyme 10.5.0.1A, slot `_b`, flash lock `0`, orange
verified-boot state, and `ro.board.platform=lahaina`.

- `/sys/devices/soc0/`: `soc_id=415` (`0x19f`), `machine=SM8350`,
  `revision=2.1`, `hw_platform=MTP`.
- `phone-dtb-index-readonly.json` records the later four-property ordinary ADB
  query at `2026-11-19T13:56:29.330172+00:00`: `ro.boot.dtb_idx=2`,
  `ro.boot.dtbo_idx=7`, `ro.boot.slot_suffix=_b`, `sys.boot_completed=1`.
  These are runtime-reported selection indices, not a live DT or partition dump.
- `ro.boot.dtbo_idx=7` supplies a runtime-reported overlay-selection index.
  In the matching extracted firmware, overlay 07 identifies Meizu M2181 with
  `meizu,board-id=<1 0xf>` and `qcom,board-id=<0x10008 0>`.
- Stock base-02 identifies Lahaina V2.1 and includes SoC ID `0x19f` with revision
  `0x20001`. The later `ro.boot.dtb_idx=2` corroborates this hardware-consistent
  pairing, beyond the original inference from SoC revision. The final applied
  DT and RAM map still have not been read. `ro.revision=0` is a separate Android
  property and is not taken as the Meizu board revision or SoC revision.
- Base-02 + overlay-07 merged successfully; its selected USB/UFS properties and
  static reserved map match base-01 + overlay-07 exactly. The experimental DTB
  also passes against this candidate: 23 stock static ranges covered and 27
  non-overlapping compiled reservations. See `stock-runtime-v21-overlay07.json`
  and `build/dtb/audit-runtime-candidate.json`.
- `/sys/firmware/devicetree/base/` exists, but its identity and memory properties
  are permission-denied to the ordinary shell. `/proc/cmdline` is also denied;
  `/proc/bootconfig` is absent. Actual final DT contents and RAM fixups remain
  unverified. No further permission-bypass attempts were made.

### Authorized bootloader inspection and return to Android

The user authorized a reboot into bootloader for read-only queries only.
`phone-fastboot-readonly.json` records the queries and return to stock Android;
final ordinary ADB read-back confirmed slot `_b` and `sys.boot_completed=1`.
No flash, erase, slot change, OEM command or experimental boot was attempted.

- Dedicated `getvar product` returned `M2181`; `getvar all` also contains a
  separate `lahaina` product value. Hardware revision is `20001`.
- `is-userspace=no`: this was bootloader fastboot, not Android userspace fastboot.
  Current slot is `b`, slot count is 2, `unlocked=yes`, `secure=yes`; both slots
  report successful and not unbootable.
- `boot_b` and `vendor_boot_b` are each `0x6000000` (96 MiB); `dtbo_b` is
  `0x1800000` (24 MiB). Maximum download size is `805306368` (768 MiB), which
  is **not** a measurement of installed RAM or a safe kernel placement map.
- This host fastboot returned process exit 0 even when the device reported
  `FAILED` for `has-slot:vendor_boot` and `has-slot:dtbo`. The evidence records
  `query_success` and `reported_remote_failure` separately; do not interpret
  exit status alone as a successful query.
- These variables do not establish `fastboot boot` support. Further disruptive
  device experiments require separate authorization.

### Matching-firmware ABL static evidence

The matching OTA's `abl` partition was extracted with operation and final
partition SHA256 validation. This is firmware evidence, **not** a read-back of
the phone's installed ABL. See `stock-abl-static-analysis.json` and
`firmware/Flyme-10.5.0.1A/bootloader-analysis/`.

- ABL: 167936 bytes, SHA256
  `22cf16a976e1a64131dc71a55169c54c6ae9604e83773d0eda1d73e795cbb3c8`.
- An LZMA_ALONE stream at `0x3078` decompressed with a 16 MiB output bound and
  verified EOF to 487624 bytes. Its extracted ARM64 PE32+ `LinuxLoader.efi` is
  487424 bytes, SHA256
  `187ade1e95342cae4334b6a860e28b8761ed92bd121037af5c59a34007aa4f92`.
- Exact printable strings include `continue`, `download:`, `getvar:`, `flash:`,
  `erase:`, `reboot-bootloader` and `set_active`, but not exact `boot` or `boot:`.
  Strings alone cannot prove presence or absence of support.
- `llvm-objdump` rejects the original EFI's debug directory as uneven-sized.
  Disassembly succeeded on a **host-analysis-only derived copy**, with just the
  8-byte PE debug-directory entry zeroed (file offset 3856); executable sections
  were not changed. The source hash was checked first and the original retained.
  `build/abl-analysis/disassembly-copy-provenance.json` records both hashes and
  the exact metadata change. This derived EFI is **never for device use**.
- Subsequent static inspection identified a registration function at EFI RVA
  `0x16874`: it allocates a 32-byte command record, stores the command pointer,
  length and callback, and links it into the list at RVA `0x65a78`.
  The loop at `0x16674..0x16698` registers **20** string/callback pairs from
  `0x50e48..0x50f88` (exclusive end). The loop's exact instructions were checked
  against the original EFI, not just the disassembly copy.
- A direct B/BL scan of the EFI `.text` range `0x1000..0x5d000` identified the
  table-loop call and **16** further direct registration calls in the OEM
  initializer. Static address decoding recovered their command/callback pairs.
  None of these **36 observed registrations** is `boot` or `boot:`. This is
  stronger evidence than the string search but is **not an exhaustive proof**:
  indirect calls, computed strings, alternate registration paths and live ABL
  identity remain unverified. Details are in `stock-abl-command-registration.json`.
- No firmware was executed, no OEM command was issued, and no analysis copy was
  sent to the phone. A missing temporary-boot command is not a reason to flash
  a partition, change AVB settings, switch slots or install root.

Temporary-boot support remains unconfirmed. No boot image is packaged and no
boot command is authorized by this note.

### Dispatcher follow-up and next decision gates

`stock-abl-dispatch-analysis.json` follows the ordinary command dispatcher in
the matching firmware EFI. Nineteen instructions were checked against the
original EFI bytes. At `0x1566c` the dispatcher walks the list headed at
`0x65a78`, compares the received command with each registered command using its
stored length, and invokes the matching callback at `0x156a0`. The unmatched
path reaches the literal `unknown command` and failure helper `0x13d44`.
A host-only prefix model of the 36 observed registrations matches `continue`,
`download:` and `getvar:`, but not `boot` or `boot:`. This is not firmware
execution, and does not exhaust earlier special cases or dynamic registration.
It strengthens the reason **not to assume ordinary fastboot temporary boot**.

### Reproducible RAM-fixup and pre-dispatch follow-up

`tools/audit_abl_followup.py` generates `stock-abl-followup-analysis.json` using
only local files and local libfdt. It verifies the original EFI identity and
checks **1152 instruction words** in six bounded disassembly ranges against the
unmodified EFI bytes, plus selected call targets, string references and words.
The original EFI's relevant section RVAs equal file offsets. This is static
inspection, not execution or exhaustive control-flow verification.

- At `0x22b8c`, the code calls the path-lookup function `0x312c0` with `/memory`
  and saves the returned node offset. It separately looks up `/`, reads root
  `#address-cells` and `#size-cells`, and requires equal counts of either 1 or 2.
- The call `0x22d58 -> 0x1adc0` retrieves RAM records through a cached wrapper.
  Its miss path calls `0x1ac08`, locating a firmware protocol and invoking the
  method at protocol offset `0x18`, first for the count and then for data in an
  allocation of `count << 4` bytes. Iteration uses 16-byte records. Actual
  addresses/counts are runtime firmware data and were **not recovered**.
- The one-cell path calls `0x224e0`; the two-cell path loads two 64-bit values
  and calls `0x22740`. The writers reference `reg`, byte-order conversions and
  separate first/subsequent-record property update/append paths. This establishes
  a RAM-update mechanism in this firmware, **not** successful fixup of our DTB.
- Local libfdt resolves both `/memory` and `/memory@80000000` in the compiled
  experimental DTB to offset `4360`; explicit `/memory@0` returns not found.
  Both root cell counts are 2. The embedded path-lookup code also contains
  prefix/NUL/`@` handling at `0x314b0..0x314f4` and `0x31648..0x31688` consistent
  with omitted-unit-address lookup. This is not an execution test of ABL.
  **Do not rename the memory node merely because ABL requests `/memory`.**
- Bounded pre-dispatch inspection found command-related literals `download`,
  `flash`, `erase` and `getvar:partition-type`. The observed deferred-event
  callback at `0x16bec` calls the same dispatcher at `0x16c24`, rather than an
  identified alternative kernel-start routine. A repeated direct B/BL scan
  still finds 17 registration references (one table loop plus 16 OEM calls).
  No separate temporary-boot path was identified. Indirect/computed references,
  other paths, and installed ABL identity remain unresolved; absence is not
  exhaustively proven.

The new audit does not modify the DTB, EFI, kernel inputs, or build artifacts.
Its readiness flags remain false. Reproduce it without phone access:

```sh
python3 tools/audit_abl_followup.py --out notes/stock-abl-followup-analysis.json
python3 -m unittest discover -s tests -v
```

### V3 DTB-source follow-up (November 21, 2026)

`tools/audit_abl_bootflow.py` adds a host-only, reproducible audit of the
matching OTA's v3 boot-image layout and selected ABL DTB-source operations.
`stock-abl-bootflow-analysis.json` records **307 original instruction words**
checked in nine bounded ranges, selected words, eight BL targets and two string
references. This is not firmware execution, exhaustive data-flow verification,
or a read-back of installed ABL.

- At `0x1c904..0x1c930`, ABL reads boot header version at offset `0x28`;
  versions above 2 branch to the observed `vendor_boot` image-list lookup.
  Its missing-image branch references
  `UpdateBootParamsSizeAndCmdLine: Failed to find vendor_boot image`.
- The v3 path saves the vendor image base and reads its page size at `0xc`
  and vendor ramdisk size at `0x18`. At `0x1d470..0x1d4b0`, it computes
  `(ceil(vendor_ramdisk_size / page_size) + 1) * page_size` and reads DTB size
  from vendor header offset `0x834`. The observed call at `0x1d4d8` passes the
  vendor image base, DTB-region end and DTB offset to selector `0x20640`.
  The inspected selector loop checks FDT headers and bundle bounds.
- Both extracted image hashes were rechecked against the earlier verified
  extraction records. The v3 parser locates the stock vendor DTB bundle at
  byte **716800**, length **1419704**, SHA256
  `9a0caa083c305b5557f283eb5b02b4d7cec6beb0e3346f4bb6488a8cb06503d8`.
  It matches the previously unpacked bundle byte-for-byte by hash and contains
  the three SoC trees plus the tiny metadata FDT. The V2.1 tree remains index 2.
- This establishes a vendor_boot DTB source in the **inspected normal path**,
  not a usable custom-DTB or nonpersistent-boot route. Replacing only the v3
  boot kernel does not demonstrate delivery of our experimental DTB. Appending
  a DTB to Image is neither demonstrated here nor exhaustively ruled out in
  every other path. No boot image was packaged or sent to the phone.
- The audit also verifies the `continue` registration pair at `0x50ef8` and
  callback at `0x18a38`. The callback zeroes a new boot context, passes it to
  `0x1b00`, checks the result and on the observed success path calls the common
  boot function `0x1c620`. It does not demonstrate booting a downloaded RAM
  image. Callees and indirect/global data sources are not exhaustively resolved;
  do not use download + continue as an assumed temporary-boot workaround.

Reproduce without phone access:

```sh
python3 tools/audit_abl_bootflow.py --out notes/stock-abl-bootflow-analysis.json
python3 -m unittest discover -s tests -v
```

The next work is gated, not another kernel build:

1. Establish an actual nonpersistent boot entry, if any, and its image/DT
   handling. The host fastboot client's command list is not proof of device
   support. Do not issue a boot or OEM command as an unapproved probe.
2. Resolve how the experimental mainline DTB would reach the kernel and how
   its memory nodes are fixed up. The static RAM-update path above narrows this
   question but does not answer it for a custom DTB. AOSP's boot-image-header documentation places
   the DTB in `vendor_boot` for header v3, not in the v3 boot header. Merely
   replacing the kernel in a v3 boot image does not establish a path for our
   DTB. Neither the firmware's zero memory placeholder nor fastboot's download
   buffer limit supplies a verified RAM map. Official format reference:
   https://source.android.com/docs/core/architecture/bootloader/boot-image-header
   This format reference does not establish this Meizu ABL's temporary-boot
   behavior.
3. If no usable nonpersistent route can be established, report the conflict
   with the no-partition-writes constraint. Any alternative that writes a boot
   partition requires a separately reviewed restore/recovery plan and explicit
   authorization. An unlocked state and two successful slots are not by
   themselves a recovery guarantee. Do not silently switch to Android-hosted
   Docker, root installation, slot switching, or persistent flashing.
4. Only after boot-chain, DT/RAM, peripheral safety and recovery gates are met,
   seek authorization for a bounded first hardware boot. Its acceptance test
   is a RAM-only USB serial shell, then USB networking, not Docker. Docker
   userspace and a minimal container test follow a stable Linux bring-up.

No phone operation is needed for the current host-side investigation. Current
artifacts remain explicitly not ready for a hardware boot.

### Firmware comparison

`stock-board-v2-all-overlays.json` records successful base-01 merges with all
eight overlays after extending fdtoverlay's timeout to 180 seconds. All seven
production overlays (01..07) have identical selected USB/UFS properties and
static reserved-memory maps. This does **not** establish which overlay this
phone uses or prove other base/overlay combinations invalid. The older
three-overlay sample report is retained as historical evidence.

For these samples:

- DWC3 at `0xa600000` is limited to high-speed USB by stock board fragments.
- USB2 PHY at `0x088e3000` uses PM8350 L5 (880000–888000 uV), PM8350C L1
  (1800000 uV), and PM8350 L2 (3072000 uV).
- UFS reset is GPIO 203, active-low. UFS remains disabled for first boot.
- Ramoops: `0x9f800000`, size `0x200000`; Meizu version data: `0x9fa00000`,
  size `0x1000`. Retain both until runtime evidence says otherwise.
- Several remoteproc reservations differ from the upstream generic SM8350
  map. Do not use an HDK reserved-memory map unchanged on this phone.
- Stock `/memory/reg` is zero-filled before bootloader fixup. Do not infer RAM
  size from that placeholder or copy another phone's memory size.
- Stock chosen bootargs identify a possible GENI early console at `0x98c000`;
  this does not establish access to a physical UART.

Production input-overlay `meizu,board-id` pairs, in overlay order 01..07:
`<1 1>`, `<1 3>`, `<1 2>`, `<1 6>`, `<1 4>`, `<1 5>`, `<1 0xf>`.
Overlay 00 identifies `<3 0>`; it is not used as the production-board reference.

Overlay root identity fields are selection metadata, not necessarily applied
root properties: standard fdtoverlay applies `fragment@*/__overlay__` contents.
Use each input overlay's `meizu,board-id`, not the retained base-root ID, when
labeling a sample. The matrix tool records both separately in new reports.

## Experimental build and audit status

- `dts/sm8350-meizu-m2181-usb.dts` compiles against the pinned v6.18 includes
  without patching the upstream source. It is an experimental USB2-peripheral
  tree, not an upstream-supported board or a boot-ready image.
- `build/dtb/audit.json` passes the current offline checks: all **23** nonzero
  stock static reserved-memory ranges are covered; the **27** compiled ranges
  do not overlap. USB2 PHY supply handles/voltages match the stock evidence.
  UFS, remoteprocs, GPU, display and the second USB controller stay disabled.
  DTC still emits inherited disabled I2C/SPI unit-address and DSI address-cell
  warnings. Device-tree schema validation has not been performed.
- USB configuration: **31** fragment requirements pass. A separate audit-only
  platform/gadget dependency checklist raises the total to **65**, all built-in.
  `build/kernel-usb/config-audit.json` and `platform-audit.json` record these
  checks. The uncompressed **6.18.0-m2181-bringup Image has compiled** and passed
  ARM64 header inspection. File size: **40393216 bytes**; required runtime image
  span from the header: **41222144 bytes**; little-endian, 4 KiB pages.
  Image SHA256: `26e6d843a9fa52675a9133d56a4d27a4cbe50f5c09a9755ebaf3d9a74c738ce9`.
  Extracted embedded IKCONFIG matches the resolved `.config` (**9635** symbols).
  No boot image has been packaged and no device boot has been attempted.
- The initial compilation completed all make targets but the wrapper exited
  127 afterward: adding the config-only branch while the shell script was
  running shifted its read offset. That original failure log is retained as
  `notes/kernel-usb-build.log`. The workflow is now parsed as a function before
  execution. A subsequent incremental run completed with **exit status 0**,
  produced `Image.sha256`, and preserved the exact same Image hash. Its log is
  `notes/kernel-usb-incremental-verify.log`. Do not edit running build scripts or
  regenerate an active build's `.config`.
- Docker configuration: **98** merged fragment requirements pass after adding
  v6.18's legacy iptables dependencies, explicit nftables protocol families,
  raw/mangle tables and built-in IPv6 (needed for a built-in bridge). Including
  the platform checklist, **132** requirements pass. See
  `build/kernel-docker/config-audit.json` and `platform-audit.json`.
  The separate Docker-profile **6.18.0-m2181-bringup Image has compiled**;
  `notes/kernel-docker-build.log` ends with successful host completion, and
  `Image.sha256` verifies. File size: **41613824 bytes**; runtime header span:
  **42401792 bytes**; little-endian, 4 KiB pages. Image SHA256:
  `b2b68c451e94e6c07aa17fb1c9f66113b407343bab6eea4dcc0b106253ed78fa`.
  Embedded IKCONFIG and resolved `.config` match byte-for-byte (**9705** symbols).
  **Moby's runtime checks have not run, and no container has been started.**
- Current initramfs: **654394 bytes**, SHA256
  `a48621065f7c75a23ea5b9a205efffee9c52067f6eb6b2ab1ca5b13d7b1ce26a`.
  It has passed repeated-build hash checks and archive/ELF metadata checks.
- **24** host-only regression tests pass. These cover synthetic OTA operations,
  protobuf rejection, ELF/newc metadata, FDT roundtrip, reserved-range coverage,
  configuration mismatch detection, ARM64 Image header parsing, bounded ARM64
  branch/address decoding, disassembly mismatch rejection and local libfdt's
  omitted-unit-address lookup without modifying the compiled DTB, plus v3
  boot/vendor layout, bundle iteration, malformed/truncated input rejection,
  local material mismatch detection and workspace path containment. Synthetic
  header tests do not establish that a kernel Image has finished compiling.
- `build/usb-artifacts.json` records 14 input/artifact hashes, compiler/linker
  versions, the successful USB build log, Image header, config consistency and
  remaining blockers. All readiness/hardware-boot flags remain false.
- `build/docker-artifacts.json` records 22 input/artifact hashes, including the
  successful Docker build log, platform/config audits, embedded config and
  compiler evidence. The manifest was read back and all hashes rechecked.
  Hardware-boot readiness, hardware-tested and Docker-runtime-tested flags are
  false. The older USB manifest's generic runtime-board blocker predates the
  new ADB evidence; final DT selection and RAM fixups still remain unverified.

Parent PMIC supply routing is deliberately incomplete, and Type-C role/attach
behavior is unvalidated. The tree relies on firmware-established parent-rail
state and ignore-unused boot arguments for this experiment. RAM remains a
zero-sized inherited placeholder pending verified bootloader fixups. None of
these offline checks resolves those hardware/boot-chain blockers.

## Local reproduction

Run from `/home/elder/satam2/meizu18-linux`:

```sh
sh -n initramfs/init
python3 tools/build_initramfs.py
bsdtar -tvf build/initramfs/m2181-usb-debug.cpio.gz
python3 -m unittest discover -s tests -v
sh tools/build_dtb.sh
python3 tools/audit_dtb.py
python3 tools/stock_board_matrix.py --bases 1 --overlays 0 1 2 3 4 5 6 7 --timeout 180 --report notes/stock-board-v2-all-overlays.json
```

Configuration/build commands (only when no build is using that output directory):

```sh
CONFIG_ONLY=1 sh tools/build_kernel.sh docker
sh tools/build_kernel.sh usb > notes/kernel-usb-build.log 2>&1
sh tools/build_kernel.sh docker > notes/kernel-docker-build.log 2>&1
```

Read-only audits do not regenerate `.config` and can run during compilation:

```sh
python3 tools/audit_config.py --config build/kernel-usb/.config --fragment config/usb-bringup.fragment --fragment config/usb-platform-requirements.fragment --report build/kernel-usb/platform-audit.json
python3 tools/audit_config.py --config build/kernel-docker/.config --fragment config/usb-bringup.fragment --fragment config/usb-platform-requirements.fragment --fragment config/docker.fragment --report build/kernel-docker/platform-audit.json
```

After a successful Image build, inspect the uncompressed ARM64 boot header:

```sh
sha256sum -c build/kernel-usb/Image.sha256
python3 tools/audit_image.py build/kernel-usb/arch/arm64/boot/Image --report build/kernel-usb/image-audit.json
sh sources/linux-6.18/scripts/extract-ikconfig build/kernel-usb/arch/arm64/boot/Image > build/kernel-usb/embedded.config
sha256sum -c build/kernel-docker/Image.sha256
python3 tools/audit_image.py build/kernel-docker/arch/arm64/boot/Image --report build/kernel-docker/image-audit.json
sh sources/linux-6.18/scripts/extract-ikconfig build/kernel-docker/arch/arm64/boot/Image > build/kernel-docker/embedded.config
```

The header's runtime `image_size` is not the Image's file length: bootloader
placement must reserve the former. No load address or RAM map is inferred here.

The initramfs builder runs without root and encodes device nodes in newc; it
does not call mknod. Two builds matched byte-for-byte. Host tests cover protobuf
parsing, supported synthetic OTA operations and hash rejection, dtc/FDT
roundtrip, ELF/interpreter rejection, and newc metadata/data. Tests are **not**
hardware validation, fuzzing, or proof of complete parser safety.

The initramfs has an unauthenticated root login **only over USB serial**.
ECM address is `192.168.77.2/24`; a host may use `192.168.77.1/24`. No network
login daemon starts, and `/init` does not mount phone storage. Only use on a
trusted USB connection. Gadget identifiers are temporary bring-up values, not
an assigned product identity.

## Tool provenance

- `tools/aosp/`: LineageOS mirror `android_system_tools_mkbootimg`,
  `lineage-23.0`; original AOSP tool headers retained. Files came through GitHub
  content API because the raw and Googlesource hosts failed locally.
- `tools/src/dtc/`: dgibson/dtc v1.7.2. Built locally with
  `NO_PYTHON=1 NO_YAML=1 EXTRA_CFLAGS=-Wno-error=discarded-qualifiers` for
  fdtoverlay; this relaxes a host-compiler warning, not overlay validation.
  fdtoverlay needs `LD_LIBRARY_PATH="$PWD/tools/src/dtc/libfdt"`.
- `tools/host/usr/bin/bc`: locally extracted CachyOS package
  `bc-1.08.2-1.1-x86_64_v3.pkg.tar.zst`. Its detached signature was verified
  against the installed CachyOS keyring after dearmoring; signer fingerprint
  `882DCFE48E2051D48E2562ABF3B607488DB35A47`. No system package was installed.
  Package, signature and converted keyring remain in `tools/host-packages/`.
- `tools/update_metadata.proto`: ssut/payload-dumper-go mirror of the AOSP
  schema; source blob IDs for fetched references are in `source-downloads.json`.
- `sm8350-*-upstream.*` reference files were fetched from upstream master and
  are exploratory references, **not** guaranteed to equal the pinned v6.18
  source. Builds must use the pinned extracted source instead.
- Custom Python tools use the standard library only. They are development
  utilities, not general-purpose hardened parsers for untrusted firmware.

## Before any phone boot attempt

The Chinese first-boot/recovery draft is in `notes/FIRST-BOOT-PLAN.md`.
`tools/check_first_boot.py` rechecks all 14 USB-manifest files and five
OTA-extracted recovery candidates against their recorded sizes/hashes.
`notes/first-boot-preflight.json` records that local integrity passes, but the
decision remains **NO-GO**. OTA candidates are not installed-partition backups;
their availability does not establish an executable restore route. The checker
never contacts the phone and exit 0 means local integrity only, not permission
or readiness to boot. Physical recovery procedures and exact experimental
operations still need verification and explicit authorization.

1. Keep Image, resolved/embedded Kconfig, initramfs and DTB hashes paired when
   revising them. The USB host build and built-in dependency checks pass, but
   that is not a boot-chain or hardware validation.
2. Preserve the observed SoC revision 2.1 / hardware version 20001 and runtime
   DTBO index 7 evidence. Confirm final bootloader DT selection and memory
   fixups; the base-02 + overlay-07 candidate is not a live final-DT dump.
3. Establish whether `fastboot boot` is supported and whether a v3 temporary
   boot uses stock vendor_boot/DTBO. Unchanged stock vendor data is not a usable
   mainline DTS by itself. No boot command is authorized by this note.
4. Agree a recovery path before considering any persistent write. Do not
   disable AVB, write DTBO/vendor_boot/vbmeta, change slots, or erase userdata as
   an incidental part of diagnosis.
