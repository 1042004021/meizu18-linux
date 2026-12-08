# M2181 panel true power-off / wake investigation (2026-11-30)

## Corrections after sampling audit (2026-11-30)

The earlier DDIC-only conclusion and "hardware trace is required" boundary
below are withdrawn. The old regdump read disabled DSI1 (0xae96000), not active
DSI0 (0xae94000), and missed the real DSC encoder/controller subblocks.
DSI6G register names also require the +4-byte shift after HW_VERSION.
See `build/regdump-02/README.md` and its preserved raw evidence for the
corrected 267-register comparison and the remaining, unproven hypotheses.

`regulator_disable()` return values are not measurements of physical rail
voltages. "True power off" in earlier entries only established the software
disable path, not verified electrical power removal.

Before the audited follow-up below, there was no valid recorded full-reset
test with the additional standard post-on PPS disabled: the first image
changed DTB bootargs ignored by CONFIG_CMDLINE_FORCE. The later controlled
PPS-disabled test was performed and was also physically black; see the final
section and `build/panel-pps-off-01/README.md`.

## Goal

Make short press on the power key a *real* panel power-off (not just an OLED
black frame), with a working wake that re-initializes the panel.

## What was verified

### Working baseline

- Bootloader handoff: `panel_meizu_m2181.allow_power=0`,
  `skip_panel_init=Y`. The kernel never resets or initializes the panel; the
  bootloader's image stays visible. Brightness writes are ignored by
  `meizu_brightness()` because `ctx->powered` is false.
- `boot_a-cpufeatall-max8.img`, SHA
  `6e0c7fffb5b73e409fc9dcc445eaf595c3cf7f1d0c79a4092d08c0111d3cea3c`.
  This is the recovery image.

### Full kernel panel init was black in the configurations tested

Images/experiments tried (all boot; SSH stays up):

| Image | cmdline / mode | Result |
|---|---|---|
| `boot_a-panelinit-max8.img` | Parameters changed only in DTB | CONFIG_CMDLINE_FORCE ignored them; not a full-init/PPS-off test |
| `boot_a-panelinit2-max8.img` | Effective built-in allow_power=1, skip_panel_init=0, 120 Hz | Full init with extra PPS still enabled; user reported black |
| `boot_a-panelinit60-max8.img` | same + `timing_120=0` (60 Hz) | 35 commands ret=0; DSI 181.2 MHz; panel black |
| `boot_a-cmdonly-max8.img` | `allow_power=1 init_mode=2` | commands only, no reset; panel visible from handoff; unprepare skipped |
| `boot_a-cmdonly-off-max8.img` | mode 2 + `meizu_unprepare` cbnz patched to NOP | Three regulator disables return 0; physical rail voltages unmeasured; commands-only wake did not restore |
| `boot_a-dpms-max8.img` | `allow_power=1 skip=Y` | DPMS off/on succeeds, but panel keeps the last frame (no visible off) |

Additional runtime tests on the mode 2/NOP image:

- Set `init_mode=0` at runtime, DPMS off/on: true power off, then full
  reset+init on wake (reset pulse, 35 commands ret=0, PPS ret=132); panel
  still black.
- `reset_delay_ms=120`: same, black.
- Second warm init cycle: same, black.
- After full init, manually send DCS `on` + brightness 1365 through
  `m2181_panel_backlight`: still black.

### Static comparison with stock

- Stock panel node (1080x2400, `timing@1` default, 120 Hz):
  clockrate `0x5705d500` (≈1.46 GHz), phy-timings
  `[03 1b 06 07 11 1a 07 07 06 02 04 00 15 0c]`,
  `mdp-transfer-time-us = 0x38a4`, TE GPIO 0x52.
- Local driver's `meizu_on_commands` matches the stock `timing@1` on-command,
  including the vendor 0x9e PPS. The PPS check passes.
- Supply entry order/voltages match: vddio 1.8 V, vddr 1.8 V, vci 3.0 V;
  enable/disable delays match the stock supply table.
- Reset sequence matches stock `<1 10 0 10 1 10>` (10 ms steps).
- DSI link rate matches stock 120 Hz clock; 60 Hz test also matched.
- No DSI error / underflow / PLL failure in dmesg after the black full-init
  state. The DPU still prepares framebuffers (`M2181_FB: prepare done`).
- Local DTS has no TE GPIO / panel-phy-timings / mdp-transfer-time properties;
  mainline msm does not parse the downstream `qcom,platform-te-gpio` or
  `qcom,mdss-mdp-transfer-time-us`.

## Current conclusion / boundary

The software disable/enable and command-transfer paths execute, but full-init
output has not been recovered in the tested configurations. Supply/reset,
command sequencing, PPS placement, DSI/DPU/DSC and panel state remain open
possibilities. Matching a command table or selected final-state registers
does not exclude transfer/timing/power-sequencing defects. Correct sampling
and single-variable tests take precedence over additional blind permutations.

## Artifacts

- `build/panel-init-01/` through `build/panel-init-06/`: images, DTBs,
  manifests, flash scripts (all SHA-verified).
- `build/panel-backlight-01/`: `m2181_panel_backlight.ko`, a DCS command
  module (`command` parameter: 0..4095, off, on, sleep, wake).
- `build/powerkey-01/`: power-key daemon (DCS/DPMS/backlight modes) and
  power menu.
- Phone backup: `/root/boot_a-before-panelinit-20261130.img` (max8 SHA
  `6e0c7fff…`).

## Current state at end of session

- `boot_a` is `boot_a-cmdonly-off-max8.img` (mode 2 + unprepare NOP), SHA
  `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`.
  It boots with the bootloader handoff display; `init_mode=2` at boot.
- Software regulator-disable paths execute, but physical rail removal is not
  measured; wake with the tested full/commands-only init stayed black.
- The boot-success policy still points at max8 (`6e0c7fff…`), so
  `m2181-boot-success` reports an unreviewed image; the A slot itself is
  still marked successful.
- Power key currently uses DCS `off`/`on` (OLED black, not a true panel
  power-off); this was rejected by the user as not real screen-off.

## Register-level comparison (2026-11-30 late)

**Superseded/invalid exclusion evidence: wrong DSI controller and incomplete
DSC coverage. Retained below only as a record of the earlier capture.**

Built `build/regdump-01/m2181_regdump.ko` (read-only debugfs
`/sys/kernel/debug/m2181_regs`). It dumps DSI CTRL/PHY/LANE/PLL and the
SM8350 DPU CTL0/CTL1/INTF1/PP0/PP1/DSC blocks.

Compared the working bootloader-handoff state with the black full-init state:

- `dsi_ctrl`: 0 differences (256 registers)
- `dsi_phy`: 0 differences (128 registers)
- `dsi_lane`: 0 differences (160 registers)
- `dsi_pll`: only 3 volatile status/counter differences (0x1bc, 0x1c4, 0x1f4)
- `dpu_ctl0/ctl1/pp0/pp1/dsc`: 0 differences
- `dpu_intf1`: only `INTF_FRAME_COUNT` (0x0ac) and
  `INTF_TEAR_INT_COUNT_VAL` (0x298), i.e. dynamic frame/TE counters
  (handoff 520 frames vs 3 after full init)

These old captures do not establish equality of the active DSI/DSC state and
do not localize the cause to DDIC. Sending DCS sleep-out (0x11), display-on
(0x29) and brightness 1365 after full init did not recover physical output.

## Next data needed

First use corrected active-controller/DSC sampling and isolate the additional
post-on PPS diagnostic. Original Android sleep/wake software tracing and
bootloader traces remain possible sources of evidence, not prerequisites
already proven necessary.

## Bootloader / DTBO inspection

- `xbl_a` and `abl_a` contain display code (`DisplayDxe`, `MDP_GetDisplayBootConfig`,
  `Displaylib: Specific display panel power up`), but no plain panel command
  table; XBL is compressed UEFI firmware.
- `dtbo_a` is a DTBO with eight FDT overlays. The first overlay contains
  `qcom,mdss_dsi_meizu_amoled_3k_cmd` but with 1080x2340 timing
  (`panel-height = 0x924`, clock 0x25500080). It also has a 2k (1080x2160)
  node and other panels.
- The live stock FDT has the same panel name at line 26756 with 1080x2400
  timing (`0x960`, clock 0x3178cb80/0x5705d500). The stock bootargs select
  `msm_drm.dsi_display0=qcom,mdss_dsi_meizu_amoled_3k_cmd: dis_id=02B700`
  with `androidboot.dtbo_idx=7`.
- The active 1080x2400 node matches the driver's `meizu_on_commands`; the
  DTBO 1080x2340 node is a different variant/display ID and is not the
  active 02B700 panel.
- This table comparison alone does not establish the actually transmitted
  sequence, additional packets, flags, delays or correct electrical state.

## Trace preparation

- XBL/ABL strings show the bootloader has UART display logging
  (`console=ttyMSM0,115200n8`, `MZ_VERSION_DISPLAY`), but the phone does not
  expose that UART in Linux.
- Hardware DSI capture or DisplayDxe decoding are escalation options only;
  neither is currently established as the only remaining debugging path.

## Audited extra-PPS-disabled test and restoration

User authorized “现在测试” after initially declining the proposed flash.
Prepared a candidate differing from the pre-test image in exactly one byte:
`post_on_pps_test` default 1 → 0. Cmdline/DTB/ramdisk/CPU patches were unchanged.

- Before/test image SHA:
  `101360089dba7660423cb2d805d4d61cd50db3bd086473e7482cb79a95fdd43b`.
- PPS-disabled candidate SHA:
  `f66bfc024aac344ab6757cb209ee8fe9d3302f871b88692430fcb2aaf9ea6898`.
- Candidate boot: `3882e87c-55c9-43d2-8161-df4a0536b80c`.
- Read-back verified post_on_pps_test=N; full init used init_mode=0 and a
  10-ms reset delay. Kernel log recorded successful command transfer and
  prepare completion, with no additional post-on PPS transfer.
- User confirmed **“仍然黑屏”**, explicitly about physical output before any
  recovery reboot. Disabling this extra packet alone is not a fix.
- Corrected 267-register before/after comparison differed only in
  INTF_FRAME_COUNT and packed TE read-pointer frame/line count. This is an
  end-state comparison, not proof of correct transfer timing or panel output.

Restored the exact pre-test image, verified boot_a SHA back to `10136008…`,
then rebooted. Restored boot ID:
`fc4ea7bb-b11a-4d9b-b015-b1bc7a4a47a0`. Read-back verified init_mode=2,
post_on_pps_test=Y, dpms=On, CPUs 0-7, and active Phosh/power-key/panel-helper
services. Boot-success policy contents matched the pre-test checksum.
The user subsequently confirmed “现在亮屏了 你接着弄”. B/GPT/boot-success policy
were not written.

Raw evidence, scripts, manifests and restoration results are preserved in
`build/panel-pps-off-01/`. Next useful work is controlled observation of fresh
frame/TE progress and isolated sleep/link/reset/power transitions, not another
DDIC-only conclusion based on equal final-state registers.

## Isolated DCS sleep and validated compositor redraw

The first isolated test kept DRM, reset, regulators and brightness unchanged:
display-off, 50 ms, sleep-in, 4.16 seconds, sleep-out, 160 ms, display-on.
All transfers returned success, but the user confirmed “黑了没恢复”. A recovery
timer rebooted into `e46dfc59-330f-4bb2-ac2f-709cfa9b45e8`. The unchanged frame
counter in that run was inconclusive by itself because a healthy command-mode
desktop can idle without new submissions. FlashArea was unimplemented; the
first post-sleep ShowOSD attempt did not execute before recovery.

In the resumed session, the healthy-screen ShowOSD control succeeded. The
0.5-second idle control had no new frames, then the OSD advanced frame count
by four. The user requested a repeat and confirmed “亮屏并看到提示”.

One guarded follow-up retained the same DCS sequence and issued ShowOSD
immediately after display-on. Frame count advanced `0x311 -> 0x313 -> 0x314`,
and both the OSD and DCS calls returned success. Nevertheless, the user
confirmed **“仍然黑屏”** before reboot. A missing ordinary redraw alone is not
the explanation for the failed sleep/wake in this configuration. Advancing
host counters still do not prove correct panel reception or decoding.

No boot-image or policy write occurred. Recovery reboot:
`3f0dff11-9724-467b-b787-9191f0113b4b`; Wi-Fi SSH, CPUs 0-7 and all three
services were verified, with unchanged boot_a/policy checksums, no diagnostic
module loaded, and no pending recovery timers. Physical output after this
latest reboot has not yet received a new user confirmation.

Evidence is under `build/panel-sleep-isolate-01/` (`osd-healthy*.json` and
`sleep-osd-*`). The captured stock on-table also has an FC-unlocked F3=C0
write shortly after sleep-out, which the bare DCS wake omits. Its meaning is
undocumented here; it is a candidate for a bounded runtime prefix test, not
an established cause or verified fix.

## Bounded vendor sleep-out prefix and timing ambiguity

The five stock records FC 5A 5A / 11 / B0 06 F3 / F3 C0 / FC A5 A5, with
post-waits 0/15/0/15/135 ms, were verified against the selected stock live
FDT and implemented in a temporary, one-shot loadable module. Insertion
sends no packets. The test changes neither reset, rails, brightness, DPMS,
DSC configuration, mode flags, boot partitions nor startup policy.

First prefix run on `3f0dff11-9724-467b-b787-9191f0113b4b` transferred all five
packets successfully (channel 0, LP flags) and submitted new OSD frames.
Although the initial user answer was “正常亮回”, the timer-cancellation
precondition found a changed boot. The guard had already rebooted at
2026-11-30 03:58:30 UTC into `db55a4f9-ca47-4c41-8210-b737588d9036`. The user
clarified “重来一次 我只看到了结果”. **That first run is physically inconclusive;
do not count it as a successful wake or a negative.**

The repeat protocol requires a short power tap on a visible ready prompt
before testing, then a second short tap after physical wake. The temporary
listener records monotonic key timestamps without grabbing the device; the
normal daemon is paused and both logind power actions remain ignore. Only
a valid post-display-on down/up pair cancels the guard directly on the phone,
so chat latency cannot turn recovery-reboot output into a claimed wake.
No start tap means no display command sequence is sent. Files and execution
evidence are under `build/panel-wake-prefix-01/`; physical results remain to
be determined from its run02 events and subsequent read-back.

### Follow-up protocol corrections (session continued 2026-12-01)

- Prefix run02: no start tap was recorded, so no DCS test cycle occurred.
- Prefix run03: a 182-ms start tap was received, but another native power-key
  handler simultaneously caused DPMS Off, the complete stock off-table and
  regulator disables. The test aborted before sending its own prefix. This
  is a contaminated precondition, not a failed prefix wake. Recovery reboot
  was verified into `b746fba0-1129-4990-85fd-1649f8143913`.
- The custom daemon source does not grab the PMIC power key; logind ignore
  therefore does not establish sole ownership of the key. The competing
  native handler is consistent with Phosh, but its exact calling process
  has not been traced. Future production key integration must account for it.
- The revised test temporarily grabs only the PMIC power event device to
  prevent this interference, releasing it and restoring the daemon afterwards.
- Run04 received no start tap within the window and sent no DCS test commands.
  The user later clarified that they saw Ready but had not yet pressed.
  Subsequent presses fell outside the test and were logged by the original
  daemon; the user reported a black/abnormal screen. This is not run04 evidence.
- Recovery was requested again. The next harness uses a visible automatic
  ten-second countdown instead of asking the user to press a start key; only
  a post-wake tap is requested as physical confirmation. No experimental
  display/key path has been installed as a persistent service.

### Valid automatic prefix test: negative, then recovery verified

After the user confirmed a healthy screen on
`a605af7c-686f-4565-9246-e54e9567d4e6`, run05 used an automatic ten-second
countdown, not a start key. The PMIC key was temporarily grabbed to prevent
native DPMS handling. Display-off/sleep-in, the captured five-record wake
prefix, display-on and ShowOSD completed; DPMS stayed On and brightness was
unchanged. Frame count advanced `0x2ae -> 0x2b0 -> 0x2b1`, but the user
reported **“黑屏没恢复 没再按”** during the live observation prompt. This is a
valid negative. The earlier ambiguous “正常亮回” must not be treated as a fix.

Among 267 register comparisons, DCE0 ENC_INT_STAT also changed `0x1f0 ->
0x3f0`. The healthy OSD controls already contained `0x3f0` on both active
encoders, so that delta is not a newly established display fault.

The input grab was released and the original daemon restored. Recovery
reboot was verified into `c405ea01-c051-42a6-9031-175e57fd8602`: Wi-Fi SSH,
CPUs 0-7 and all three services active, boot_a/policy checksums unchanged,
temporary modules unloaded, and no remaining recovery timers. A new physical
screen confirmation after this final reboot has not yet been obtained.

This phase did not flash any boot image or install a production display/key
change. The next candidate is an explicitly separate examination of captured
DSC-enable/vendor-PPS ordering before wake, with rails/reset retained; neither
loss of DSC state on sleep nor the sufficiency of replaying those two records
is established. It should not be confused with the already-negative extra
standard PPS test after a full reset.

## Located 9008 package and extracted actual display module (2026-12-01)

The user's corrected package directory is
`/run/media/elder/sata/BaiduNetdiskDownload/MEIZU18(181Q)9.0.2.1A/`, not the
separate `hdd` volume. It contains rawprogram/patch XML, XBL/ABL, boot,
vendor_boot, DTBO, and split unsparse super images. Version file identifies
Flyme 9.0.2.1A (inside ID `11-20210425155631`); kernel is
`5.4.61-qgki-g393cc1c2`. This is older than the available 10.5.0.1A OTA.

Host-only evidence is preserved under `build/stock-9008-display-01/`:

- Unpacked boot/vendor_boot, all package/OTA base FDTs and overlays, source
  fingerprints, rawprogram mapping, and comparison against the captured live
  stock FDT. The 10.5.0.1A overlay at table index 7 matches the live panel's
  timing properties. Do not mistake an inactive variant for the selected panel.
- The 9.0.2.1A entry-7 M2181 1080x2400 60/120-Hz on-tables have exactly six
  extra vendor records after compression-enable/vendor PPS and before the
  FC sleep-out prefix: `F0 5A 5A / B0 A9 96 / 96 08 D9 54 00 00 8E 55 /
  B0 28 98 / 98 00 8F 00 AB 55 / F0 A5 A5`. Removing only these makes each
  old on-table equal to the captured-live counterpart. Complete off-tables
  and first two compression/PPS records match. No old-table replay occurred;
  the difference is not an established root cause or recommended fix.
- Checksummed LP metadata and rawprogram ranges show `super_5.img` is exactly
  vendor_a. Read-only debugfs extraction recovered the actual package module
  `/lib/modules/5.4-gki/msm_drm.ko`, 3,840,448 bytes, SHA-256
  `5b0394e0b255417b5657612e3e57eea8551a8a1efe8c1607bad3ed2ddb34748d`.
  An independent read reproduced the hash. It retains ELF symbols and
  relocations, unlike relying solely on a different manufacturer's source.
- Static disassembly confirms an ordinary enable path sends on-command set 1
  and then conditionally calls `dsi_panel_update_pps`; relocated map slot 17
  identifies dynamically generated PPS. That helper constructs a 128-byte PPS.
  This supports the existence/order of a separate standard PPS path in this
  older driver, not its actual use or electrical outcome on the current boot.
- All 13 recorded checks passed; fingerprinted package inputs are unchanged.
  XBL/ABL were inventoried but DisplayDxe was not decoded in this phase.

No phone access, flash, DSI command, old-module loading, boot/policy change,
or production-driver edit occurred. The pending `panel-wake-dsc-01` draft was
not changed, built, or deployed. Continue offline host/controller/power-path
comparison before deciding on the next guarded physical test.

Follow-up evidence in `build/stock-9008-display-01/power-link-order.md`:
the ordinary Flyme 9 path for the matched panel configuration powers and
resets the panel before bringing up DSI PHY/host. Mainline starts the host
first, as corroborated by archived kernel logs. Flyme also shuts down the
link before panel post-unprepare in its full disable path. This is a separate
testable timing difference from the DCS-only wake failure. The seven-record
DSC prefix module now builds locally and matches the captured raw prefix at
60 and 120 Hz. See the physical result below.

## Seven-record DSC wake result

Run 01 completed on boot `c9a9f80a-9158-43f3-a6a1-61150121c630`. All seven
LP records, DCS display-on and Phosh ShowOSD completed. DPMS was On,
brightness remained 1365, and FRAME_COUNT advanced from `0x2af` just before
ShowOSD to `0x2b2`. Across 267 sampled registers, only frame and tear
counters differed. The user selected option 3 and reported persistent black
on the physical panel during this boot.

The timer rebooted to `29e43814-0f55-4451-8653-0eb2f019c124`. Wi-Fi SSH
verified CPUs 0–7, DPMS On, all three display services active, both baseline
hashes matching, diagnostic modules unloaded, and the timer inactive.
Physical output on the recovery boot has not been reported. Run and recovery
records are in `build/panel-wake-dsc-01/run-01/`.
