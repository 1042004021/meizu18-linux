# Display hardware attempt, 2026-11-22

## Global UBWC skip A/B: same boundary, automatic Linux recovery

Parent independently reviewed the minimal diff, passed actual-C votes/reset
ASan/UBSan tests, built Image/modules (10.880s, Image unchanged), and verified the
13-module closure. Evidence in `build/mdss-ubwc-skip-live-01/` confirms only
skip_mdss_ubwc=Y, skip_core_reset=N, regbus_high=N; default core reset ran and
74000 votes returned0. Exact1080x2400@60 query passed before a single5-second
KMS attempt (PID201, persistent kmsg on).

USB re-enumerated; recovered Linux uptime43.27s with no RAM modules. Persistent
console ends1136.182844 at CTL_PREPARE write before, idx1/caps1/base15000/len1e8/
offd0. No write-after or panic. Global UBWC skip alone was insufficient; no
root-cause inference, successful panel prepare or visible Linux frame established.
No flash, slot change or phone data-filesystem operation. Preserve the failed
test and stop unchanged repetitions/combined skips. Next task is source-only
reset/exception/watchdog/pstore observability review, not another hardware skip.

## Completed reset-skip A/B: negative result, same CTL boundary

Evidence: `build/mdss-reset-ab-live-01/{setup-result.txt,mode-confirmation.txt,
launch.txt,post-test-ramoops.txt,result.json}`. Hardware confirmed skip-core-reset=Y,
regbus-high=N, explicit skip marker and default 74000 vote returning 0. A single
1080x2400@60, 5-second KMS attempt was launched with persistent kmsg enabled.
The phone reset and automatically recovered to Linux (uptime42.22s, RAM modules
gone). Last persistent marker: 2489.712139 CTL_PREPARE write before, idx=1
(CTL_0), caps_id=1, base=0x15000, len=0x1e8, off=0xd0. No write-after, panic,
successful SETCRTC, panel prepare or visible Linux pattern established.
Skipping the core BCR reset alone was insufficient; this does not prove the
write stalls or identify the root cause. No flash or slot switch in this test.
Do not repeat unchanged KMS or combine this flag with a new initialization skip.
Next shared-HW/VBIF/UBWC proposal is delegated for source-only review first.

## 2026-11-24: third controlled attempt narrows failure to commit_planes

User explicitly requested more testing. Loaded commit-diagnostic13-module package
and validated helpers in RAM; no flash, reboot command or slot change. Bundle
hash67b48517f1a3fe9c79f7db76d8b42c4aa030791db383441fd51b50ee66966af9 verified,
all payload/module hashes checked. Setup and explicit exact mode probe succeeded.
Single5-second --kmsg test launched with policy on and panel opt-in, PID187.

USB007→008, ACL lost. After restoration: uptime123s, no RAM modules or /run/client;
reset and automatic return to Linux established. Full37580-byte persistent
console saved in build/kms-commit-live-01/post-test-ramoops.txt, with stage-tail
and result.json. Atomic check and FB pin returned0; DPU PM/clock/VBIF/encoder
resume completed; initial commit lock/wait_flush and modeset_disables completed.
Last marker1848.979024 M2181_ATOMIC commit_planes before, without after, DSI
bridge/panel-prepare markers or panic. Actual scanout/DMA and root cause remain
unverified. No automatic repetition of this unchanged path.

Delegated next module-only dpu_crtc/dpu_plane/dpu_core_perf diagnostics and wrapper
tests to DeepSeek. Preserve current working USB/base inert boot and all evidence;
parent reviews/builds, child cannot touch device. This still is not a visible
Linux pattern success or a hardware-failure diagnosis.

## 2026-11-24: commit diagnostic package completed, no new light test

Build completed8.298s, Image identical f6615f48... . Reviewed13-module bundle
build/display-commit-diagnostic-modules-01, all14 archive members verified,
1302 required export references resolve. Archive hash:
820ab0c0527c0e2bd5b6b12742ee3e8c3ee1b226eca305a1db4c6a21481d3ac7.
MSM ko8fb2d1cbb6edb47b145df126781f86a2fc2efc38452fc2f318bc2009901421e3.
Independent actual-C helper test report display-commit-diagnostic-review-01
passes; commit tail/bridge are source-reviewed, not mocked. No generic DRM
entry/lock instrumentation and no claim of a completed fault fix.

No device action in package review. All agents/builds complete, no active
background task. Next single hardware retry requires user confirmation and
should use this archived matching module package plus logged KMS tool, not old
unlogged tests. No boot reflash is needed for the unchanged diagnostic Image.

## 2026-11-24: commit-path logging reviewed, host build started

Reviewed DeepSeek's four-file module-only diff. Added M2181-specific atomic check/
tail, FB IOVA prepare, DPU PM/clock/VBIF/encoder resume and DSI bridge milestones.
Hardware parameters, callback selection, return values and cleanup remain
unchanged; logging itself can perturb timing. Independent actual-C helper
regression passes ASan/UBSan in display-commit-diagnostic-review-01.
Full atomic commit tail and bridge pre-enable were not host-mocked; they are
diff-reviewed and still require compilation/hardware evidence. Generic DRM ioctl
entry and locks remain outside this module-only instrumentation.

Incremental build using kernel-display-light-diagnostic-01 started, shell
sh_20930722d0016epjSaTCK2M9jG, output display-commit-diagnostic-build-01. Preserve
old archived modules and await automatic completion. No new device action or
third modeset in this continuation.

## 2026-11-24: reviewed next diagnostic boundary

DeepSeek's read-only SETCRTC analysis was reviewed against actual MSM atomic,
framebuffer and DPU KMS code. The last marker precedes the userspace ioctl,
not a kernel entry/lock/return marker. IOVA prepare, DPU runtime power/clock
resume, plane/mixer MMIO and performance votes can precede DSI bridge enable.
No exact failure or bad-panel conclusion follows from missing DSI log entries.

Delegated a narrow, module-only logging task in msm_atomic.c, msm_fb.c,
dpu_kms.c and dsi_manager.c plus actual-C helper mock tests. No generic DRM
core changes, callback substitution, power behavior changes or device work.
This retains generic ioctl-entry/lock blind spots; do not claim the entire
14-point report is instrumented. Parent will review/build after completion.
No new KMS attempt, build or hardware change in this analysis continuation.

## Second manual KMS attempt, with persistent stage logging

User explicitly authorized one additional attempt ("在来"). Recovered existing
Linux USB; no flash, reboot command or slot change. Loaded logged13-module
review02 bundle in RAM, verified every payload/module hash, reused tested GPIO
restriction and overlay/populate helpers. Logs in build/kms-light-live-02.
Probe reconfirmed connector34 connected, exact1080x2400@60; panel gate initiallyN.
Controller saved prior kmsg policy, enabled on, then opted panel in and launched
one5-second KMS test. No automatic repeat. Launch didn't finish its framed response.

USB re-enumerated006→007. After host ACL restoration, uptime113s, modules empty,
/run/client gone: a reset occurred and phone automatically returned to Linux.
The new30496-byte persistent console contains the KMS markers (policy on).
CREATE_DUMB(handle1/pitch4352/size10444800), MAP_DUMB(offset4294971392), mmap,
dark-bar fill and ADDFB2(fb91) completed. Final marker:
3670.254374 SETCRTC enable crtc89 connector34 fb91 mode1080x2400@60.
No enable-success/hold/disable marker, new DSI host/PHY-enable/panel-prepare
marker or panic. Marker absence narrows investigation, not proof of an exact
unexecuted function or broken DPU. Visible Linux picture still not verified.

post-test-ramoops.txt, kms-stage-tail.txt and result.json preserve evidence;
result reports root_cause_established=false. No third KMS attempt performed.
The old RAM gates/modules are gone; base DT is inert again. Need not consume
fastboot access or reflash to read evidence. Delegated read-only SETCRTC/atomic/
MSM-DPU path analysis to DeepSeek for next narrowly instrumented diagnostic.

## Diagnostics host build reviewed; not yet retested on phone

M2181-only host/PHY/panel milestones compiled in independent
build/kernel-display-light-diagnostic-01, success15.344s. Image byte-identical
f6615f48... . Review archive build/display-light-diagnostic-modules-01 contains
13 modules/1302 export references, all14 archive entries verified; archive hash
bebf7183c4fe09a1c7bbc60f6d583869f2738484d3382ba99c145257fd9ea31c.
Independent actual-C power/transport/PHY tests pass in display-light-*-review-01.
No new module load, modeset, sysctl write, flashing or reboot in this host review.

Review blocker: devkmsg_write drops off/ratelimited records while returning length.
Actual phone printk_devkmsg is ratelimit (read-only evidence
kms-test-cross-01/kmsg-policy-after-recovery.txt). DeepSeek asked to make --kmsg
require read-only exact on-policy verification and test failures; program must
not silently set the sysctl itself. This remains a snapshot, not proof of final
pstore retention. Also pending wording fix: panel reset is active-low, so
logical1 means physical0/assert; current pulse high/low logs are ambiguous.

## First manual KMS attempt: flash observed, no confirmed test picture

The authorized 5-second KMS test executable hash
928fa74593c150c8fd7d43a77684830d01c43a849d04017d36ad21712dab7185
was transmitted to RAM, identical hash verified. First exec refused ETXTBSY due
to a leftover nc receiver holding the inode; no KMS calls from that exec. Gate
was restored0. Killed that receiver, copied executable to new inode and launched
--allow-modeset --hold-seconds5 with panel opt-in, PID702. USB then disappeared.
User observed one flash and suspected reset, then explicitly returned to fastboot.
Do not treat this as evidence of a visible Linux test pattern or successful
disable. No second KMS test was run.

Confirmed fastboot slot a and rebooted existing diagnostic boot_a, no new flash.
Recovered root USB and persistent console in
build/kms-test-cross-01/post-test-ramoops.txt, 29349-byte console entry. It ends
in pre-test USB wakeup diagnostics, without panic or test-stage markers. RAM
stdout file was lost: need explicit kmsg stage logging for next attempt. Current
base DT disabled, no RAM modules loaded, DRM card no longer instantiated.
Do not infer the exact failure at panel, DSI or DPU from this evidence.

Delegated diagnostics-only changes to DeepSeek, session
ses_df79f733dffet1yDjUA4mhBrDY, explicit --kmsg stages plus M2181-only host/PHY/
panel milestones; no changed hardware behavior or device operations. Parent
agent retains review and hardware control. Next test must not reuse this opaque
logging path. Also review close() framebuffer ownership: skipping explicit RMFB
on uncertain SETCRTC does not prevent DRM file-close framebuffer cleanup.

## Paused after successful explicit mode probe (2026-11-23)

User requested stop after this round. Completed only one explicit mode probe,
no modeset/panel opt-in. DeepSeek --probe changes reviewed, independent21-scenario
ASan/UBSan rerun build/drm-query-probe-host-review-01 passes. ARM64 dynamic-musl
binary hash50ab023566ce09e8cb86607d1f3e99e72536e7a3f97c64ecbc5f207314ab9e45,
compiled build/drm-query-probe-cross-01, loaded in phone RAM, hash verified.
Actual connector34 DSI connected, mode1080x2400@60, clock181200kHz,
hdisplay1080/hsync1180-1188/htotal1208, vdisplay2400/vsync2480-2488/vtotal2500,
65x144mm. PROBE_RC0, allow_power=N. Sysfs after-probe confirms mode/connected,
deferred empty, USB root still responsive. No framebuffer/modeset executed.
DRM registered at525s, probe uptime1554s (~17min since registration).
no GPU device found logged at1216s from first query open callback, not panic.

Pause now, no further tasks/builds/hardware changes. Phone not powered off,
current Linux RAM modules/overlays/tools remain until reboot. Persistent boot_a
diagnostic fc594a..., slot a. Next session manual KMS test pattern planning.

## Latest: DRM remains available with automatic client gated

Client-gate Image+modules built0/15.560s; Image identical f6615f48... . New13-module
closure includes REFGEN. build/display-client-gate-live-01 RAM bundle
abd128314ec1402141c6c002e9d115edfe7f8ee5384d408eb9efa8e67c12860b verified on phone.
setup.sh completed; explicit DISPCC/PHY/MDSS/DSI reprobes. Actual /dev/dri/card0,
renderD128, DSI-1 and writeback sysfs now remain present at uptime541 and570s,
registration at525s, no immediate reboot, deferred empty. panel allow_power=N,
auto_client=N. sysfs status unknown/modes empty, not panel-health conclusion.
No manual modeset/panel power enable. Need ioctl query for meaningful modes.

User requested DeepSeek code implementation with main-agent review. Exact model
workbuddy/deepseek-v4.1-flash, child ses_df79f733dffet1yDjUA4mhBrDY. Added
tools/check_meizu_drm_client_gate.py; actual C function4 scenarios ASan/UBSan
passes independently reviewed/rerun build/display-client-gate-host-review-01.
Child cleaned its own initial failed fixture directory; instructed retain future
failed evidence/new numbering. Next delegated read-only KMS query C tool, pending.
Main agent retains all hardware operations; child forbidden phone/sudo access.

## Latest live continuation, 2026-11-23, Mobian target

User explicitly authorized hardware testing and selected Mobian target. Fastboot
slot a confirmed, ONLY boot_a flashed diagnostic fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac.
Linux root/USB recovered. RAM bundle guard modules hash743d930aaaf4ed534837a70a2f58dec48abd2305a49909992711a6fd2e3e1751.
Long serial setup command truncated; resynced Ctrl-C and transferred short setup.sh
via phone nc. Stage0 population succeeds; stage1 supply acquire/cleanup succeeds;
stage2 explicitly refuses missing iface instead of entering PLL unsafely.
Explicit DISPCC drivers_probe resolves creation-time cycle, then actual guarded
PHY PLL registration completes, PM release0, MDSS/DPU drivers bind. Evidence
build/display-phy-guard-live-01/dispcc-reprobe.txt and driver-bindings.txt.

DSI deferred for REFGEN, not in previous ELF-based closure. Matching REFGEN ko
hash36ce93d178676fec2ef21cea4a4936fbf7423d6f9208ab59f3c09e93f2b437ee loaded,
DSI retry returned0. Later USB re-enumerated; persistent log proves DSI bind,
DPU revision0x70000000, MSM DRM registered minor0. Last message no GPU device
found, expected with skip_gpu; do NOT conclude it caused reset. Full persistent
console after-refgen-ramoops.txt. Phone recovered Linux, no RAM modules left.

Source review: fbdev param is unused in msm_fbdev.c beyond declaration, while
msm_drm_kms_post_init unconditionally calls drm_client_setup, potentially opening
DRM (load_gpu explains log) and auto display path. Added Meizu-only explicit
m2181_auto_client=false gate, retains polling/manual KMS, other boards unchanged.
Not yet proven reset fix. Added REFGEN as DT supplier root in review packaging.
Build kernel-display-client-gate-01 in progress sh_2085d4c5a0018bzZRsx7MKaIlT.
No manual allow_power or modeset performed. Do not claim screen lit or fully
stable DRM. Need new module package after build and repeat staged activation.

## Superseding device state, 2026-11-23

User reports restoring official firmware and still suspects a bad screen. This
does not establish a hardware diagnosis or Android boot success. Original Linux
boot_b contents are no longer assumed installed. Read-only USB check fastboot
18d1:d00d; explicit serial181QGFYJ226PW current-slot=a. No flash, reboot or slot
change authorized/executed during this continuation; preserve restored firmware.
The HTTP server mentioned below was cancelled on harness restart. Historical
"currently Linux" sections below apply to their recorded experiments only.

### Host continuation: staged PHY probe and guarded PLL registration

Built kernel-display-phy-guard-01 Image+modules successfully (11.736s). New
Image is byte-identical to diagnostic f6615f48..., not a newly booted phone.
New reviewed12-module package display-phy-guard-modules-01 has matching export
closure, verification.json and actual modinfo confirming m2181_phy_probe_stage.
Meizu-only stage defaults0: defer before mapping/supplies; stage1 acquires
supplies then defers (devres cleanup), stage2 permits full clock/PLL registration.
Domain attachment can precede this gate. Parameter changes do not themselves
reprobe a device; next hardware procedure must explicitly account for reprobe.

Meizu-only dsi_phy_register_clocks now retains a runtime PM reference AND checked
iface enable across pll_init, save/recalc inside it, and clock-provider publication.
CCF registrations individually take/release runtime PM, insufficient as a blanket
guard for later explicit save_state/recalc calls. pm_clk_add can return0 despite
clock acquisition/prepare errors, so iface is also acquired/enabled explicitly.
This is a local robustness fix, NOT proof of the actual reset cause. Supplies
are still not explicitly enabled by this helper; do not claim complete topology
or power validation. Other boards preserve prior registration path.

Actual extracted C helper tested under ASan/UBSan in15 scenarios, failures in
clock get/PM resume/iface enable/PLL/provider/PM release plus non-Meizu behavior
and absent PLL callback. Refs balanced. Evidence display-phy-guard-host-02/report.json.
22focused Python tests pass. Corrected erroneous MODULE_PARM_DESC(no_gpu) to
skip_gpu so metadata matches the actual accepted parameter.
No new flash, slot switch, reboot or hardware activation. User's official
restoration remains untouched; current read-only reported fastboot slot a.

User present and authorized testing. fastboot serial181QGFYJ226PW, slot b.
Only boot_b flashed: build/display-debug-boot-02/boot_b-display-debug-01.img,
SHA256 94f2bd5936de972ed00426fd758f0ccaa1a5508b3928d0db8ac0b8c995129874.
Flash/reboot OKAY. Matching module kernel booted, real root shell and ACM+ECM
verified; ping successful. All display targets initially disabled. Phone now
is NOT stock startup trio: this new Linux boot_b is installed.

power_supply sysfs empty: battery percentage unavailable in this build.
HTTP download timed out despite bidirectional ping; phone nc listener + host
TCP sender worked. review-05 archive transferred to RAM and hash verified.
12 modules loaded successfully. Correct real GPU parameter is skip_gpu=1,
NOT no_gpu=1 (MODULE_PARM_DESC incorrectly documents no_gpu). First load warned
unknown no_gpu, then msm unloaded while nodes still disabled and reloaded
skip_gpu=1 fbdev=0. Sysfs confirmed Y/N; panel allow_power=N.

Activation module revisions:
- review-04 default authorization refused EPERM. Authorized preflight EBUSY,
  due to synthesized live OF name properties absent from flat DT count.
- review-05 compares synthesized names too. Preflight passed but libfdt rejected
  unaligned embedded FDT (-EINVAL, ID0), no overlay application.
- review-06 explicit __aligned(8), module SHA256
  d66920eb0641d8e8d337de41194a47adc96e6ca4f14fec054222f4d51b365e1a.
  Transferred into RAM. Authorized insmod attempt did not return within8s.
  Raw transcript build/display-debug-boot-02/activation06-attempt.txt.raw.
  Subsequent one-shot ping no response; ttyACM0 path still exists. Do not infer
  reboot, panic, exact guilty driver, or overlay completion from this alone.
  No allow_power=1 or DRM modeset was issued. Supplier activation itself can
  touch GPIO/rails/clocks. Need user screen observation and physical recovery;
  do not repeat activation or unload partially applied overlay blindly.

New sources tools/prepare_display_activation.py, modules/m2181-display-activate,
tests/test_display_activation.py (5 tests passed before final alignment change).
Base inert DT hash75b14350864bc837459ef9d479bd8003bfbfcf43a9b8b790065071049e7ac6f5.
Overlay changes exactly11 status properties, full property tree and reservation
map comparison passed. No runtime strict power ordering guaranteed by overlay.

Host HTTP server shell sh_202f3e1e4001ASvKMcUDF5zN8o remains listening only on
192.168.77.1:8877 serving review-05. It was not used successfully for transfer.

## Recovery and narrowed TLMM experiment

User returned phone to fastboot; confirmed and rebooted same inert boot_b
(no additional flash). USB debug recovered. Full previous console saved in
post-activation-pstore.txt, ending at eleven overlay property warnings, no panic.

Added --target-count prefix selector and high-priority OF reconfig logging.
Built display-activation-tlmm-01 enabling ONLY TLMM, no display modules loaded.
Module hash e24deccd82cfd684ab4e9e2059442b8204dab2f72cb3af88478383d92b19494e.
Authorized insertion lost response; USB re-enumerated, ACL disappeared, uptime
reset to31s, modules empty. Phone automatically booted back into inert Linux.
Single ping after recovery succeeds. This establishes a reboot in this experiment,
not merely frozen console. Last persistent log:
106.880900 m2181 display: OF notify action5 node /soc@0/pinctrl@f100000.
Full failed console preserved tlmm-full-ramoops.txt; no panic/backtrace.
No DSI/MSM/panel module, panel GPIO regulator or clock nodes were enabled here.
Do not blame specific GPIO or MMIO yet: platform notifier/probe path unresolved.

Source review: gpiochip_add_data queries get_direction on every valid GPIO;
MSM implementation reads ctl_reg. Potential protected-pin access is a hypothesis,
not proven cause. Added M2181-only probe milestones and per-GPIO read-before
logging in pinctrl-msm.c. Independent kernel-tlmm-diagnostic-01 Image build
running shell sh_20303f895001DOMReZ2vc8EV02; wait notification, do not poll.
Device currently running recovered inert Linux, no modules loaded, USB root usable.

Diagnostic Image build completed0/40.722s. Packaged inert diagnostic boot at
build/tlmm-diagnostic-boot-01/boot_b-display-debug-01.img, SHA256
fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac.
Inner Image f6615f48be3cb645ffc4a9d89e40b34f333df82efc45d87c878f7bc42873e4e2.
Not flashed yet. BusyBox reboot bootloader did not reboot (uptime379s and ACM
still live, fastboot absent); request user physical fastboot. Do not claim device
already moved to bootloader or overwrite installed-kernel state before flashing.

## Diagnostic kernel flashed; GPIO restriction passes; next failure in display population

User entered fastboot; confirmed slot b; flashed ONLY diagnostic boot_b
fc594a4841bc20fade30f91fa5e3bad8636b24c45e05e9068e7009adacd6bbac,
reboot OKAY. TLMM activation built against diagnostic build and transferred RAM.
Reboot reproduced. Full persistent log tlmm-diagnostic-boot-01/full-failure-ramoops.txt:
probe/map/pinctrl register completed, directions gpio0..7 read; last line read-before
gpio8 ctl offset0x8000. No read-after log or panic, so exact cause not proven.

Diagnostic standard gpio-reserved-ranges=<0 24 28 54 83 121> leaves ONLY
24/25/26/27/82 usable (not a claim all other pins broken). Runtime TLMM overlay
build/tlmm-display-only-01 applied successfully ID1, TLMM registered, all5 direction
reads completed, USB alive. No kernel reflash needed for this masked experiment.

build/display-suppliers-01 applied ID2: mmss_noc, RPMh display L5/L6 provider and
three panel fixed regulators probed without reset; logs activation.txt. This can
set GPIO defaults; not a panel prepare/on-sequence test. Diagnostic matching module
closure built/tlmm-diagnostic-modules-01 verified, transferred hash
2adaee1ef75a03d3a5d244557cb985868af5afcfe091d99d50d6d12d954915b2.
All12 loaded, skip_gpu=1 fbdev=0 allow_power=0.

build/display-pipeline-01 overlay enabled DISPCC/PHY0/panel/DSI0/MDSS, ID3,
no immediate reset. MDSS probe failed -110, DISPCC deferred waiting on PHY0.
PHY0 not created because MDSS parent hadn't bound: runtime creation dependency.
Added explicit one-shot modules/m2181-display-populate helper using
of_platform_populate on enabled MDSS children. Insertion then rebooted phone;
uptime30s, USB automatically returned, RAM modules lost. Full26886-byte persistent
console build/display-populate-01/full-failure-ramoops.txt; last lines dependency
cycle fixups DISPCC<->PHY0. No exact guilty register/driver proved yet.
Do NOT repeat this path without narrower probe diagnostics. Panel gate never opened,
no DRM modeset. Current installed boot diagnostic fc594..., current USB Linux alive,
base display disabled again after reboot. User need not enter fastboot currently.

Added M2181-only probe milestones in DISPCC/DSI PHY source, independent build
kernel-display-probe-diagnostic-01 Image+modules running shell
sh_20328ab00001nfv2CPuekqBtlO. Wait notification, no polling. Intended to change
only the diagnostic modules if Image stays identical; verify actual hashes and
symbol closure first. Current running diagnostic kernel remains f6615f48...,
no new boot flash needed if matching base stays identical. Do not load freshly
changed modules from an unverified build solely on same release string.

## Probe diagnostic modules deployed, next pstore read blocked by host ACL

Build completed0/15.865s, Image and config exactly identical to running diagnostic
Image f6615f48... . Symbol-closed module bundle display-probe-modules-01 verified.
RAM bundle SHA2560cee211a0f8225e81c63aa8e13c6acb970a315ea0027b6a582f7c5dec893c2bd
contains matching new modules and previous activation helpers. TLMM restricted
and supplier stages succeeded again, all12 modules loaded skip_gpu=1 fbdev=0.
Pipeline command capture incomplete, but ping alive and Ctrl-C restored shell;
uptime372s confirmed NO reboot in that pipeline stage; overlay ID3 and MDSS-110
same creation dependency. Logs after-interrupt.txt.
Explicit populate with added DISPCC/PHY logs again lost response; ttyACM0
re-enumerated (ACL absent). New pstore not yet read. Two GUI sudo attempts to
restore ACL timed out with no password; don't repeatedly pop dialogs. Need user
authorize local sudo when available, then read pstore immediately (no reboot).
Latest raw populate.txt.raw. No panel gate opened or modeset. Device persistent
boot remains diagnostic fc594..., no new flash. Don't assert latest exact reset
cause before retrieving diagnostics.

User authorized askpass; recovered full new persistent console in
build/display-probe-modules-01/failure-ramoops.txt. Last stage PHY probe entered,
mapped/acquiring supplies at383.662884. No DISPCC probe log. Added finer milestones
after supply acquisition, iface clock acquisition, PLL init in dsi_phy.c, NOT built
or deployed yet. PLL7nm init registers clocks then saves/recalculates registers;
review needed, do not yet attribute reset to supply get specifically.

USER REQUESTED PAUSE UNTIL TOMORROW. No further hardware operations/builds.
Current phone recovered Linux USB alive, base display disabled after reset.
No assistant poweroff issued. Preserve logs and current diagnostic boot_b.
## OPP 单变量：仅 PM 的实机 A/B

`build/ctl-pm-bind-live-01/{idle,active,restored}.txt` 对照
`build/m2181-resume-opp-live-01/{idle-active,restored}.txt`：两组唤醒时均为
MDSS/DPU `active`、`mdss_gdsc=on`，只有 OPP-on 组的 DPU/MMCX 投票恢复至
256/NOM（挂起前后均为 0）。其他试验开关关闭，两个 CRTC 均 off，面板许可 N。
该结果验证 PM 生命周期，不代表首个 CTL 访问成功，亦非实测电压。

## OPP 恢复：首次 SETCRTC 通过（2026-11-24）

完整快照与运行脚本：`build/m2181-resume-opp-kms-live-01/`。沿用 RAM 版
trace guard；其它实验参数关闭，未用 `power/control=on`。只测试一次：
connector 34 / encoder 33 / CRTC 89，1080×2400@60、181200 kHz，保持 5 秒。

| 启动后秒数 | `post-test.txt` 证据 |
|---|---|
| 156.334141 | `resume init OPP 460000000 Hz set` |
| 156.334997 → 156.335019 | `CTL_PREPARE write before` → 首次 `write after`，CTL_0 |
| 156.595849 → 156.595870 | `prepare on-commands ret=0` → `prepare done` |
| 156.596615 → 156.596743 | 启用 commit tail 完成，SETCRTC 成功 |
| 161.781988 → 161.793811 | CRTC 关闭，释放 FB / dumb buffer，程序 `SUCCESS` |

`attempt.txt` 为 `KMS_EXIT=0`；`post-test.txt` 读回 panel=N、日志策略 ratelimit、
两 CRTC off、MDSS/DPU 降回 auto/suspended、DPU/MMCX 票均 0。与既有负结果相比，
恢复已有 OPP 能让本次首帧越过原复位边界；单次成功不能分离时钟速率、性能票或
其时序，也未独立观察屏幕是否正确显示彩条。本轮未刷写、切槽或操作数据文件系统。

正常 `atomic_flush` 在 `CTL_PREPARE` 之后请求 `170100000`（返回 0）。事后读取
CCF `clk_summary` 显示 MDP branch/source 均为 200 MHz，MMCX 软件票为 0
（`build/m2181-resume-opp-live-01/post-kms-idle-clock.txt`）。这是清理后的快照，
不能用作首个 CTL 访问时的时钟读数。下次优先验证可见输出；无目视条件时，可另外
验证活动 CRTC 的 vblank 序列，作为同步活动的辅助证据，不把它等同于面板显示。

### 同一启动周期第二次实机启停

`build/m2181-opp-repeat-live-01/`：相同 OPP 模块和已核验的原 KMS 工具，
单次 5 秒。两次保持期快照均见 CRTC 89 `enable=1 active=1`、FB 91、
DPU/MMCX 票 128，SMMU faults 为 0；两快照间 DPU/DSI IRQ 总数未增长，
不能据此确认 TE/vblank 或屏幕图案。前后 boot ID 相同，第二次同样经过
`CTL_PREPARE write after` 和面板 prepare，`KMS_EXIT=0`，面板 N、ratelimit、
两 CRTC off、MDSS/DPU `auto/suspended`。第一次串口投递因长命令未完整送达，
检查无运行标记、无脚本快照且未重启后，改为经 ECM 传 RAM 脚本并校验执行。
另从 pinctrl debugfs 验证 GPIO82 已由 `ae94000.dsi` 选择 `mdp_vsync`；
这不是对 TE 引脚电平或边沿的测量（`te-pinmux.txt`）。

### 第三次启停：DRM vblank 序列有变化

`build/m2181-opp-sequence-live-01/` 使用新增的可选 `--scanout-evidence`，
在 5 秒保持的首尾调用 `DRM_IOCTL_CRTC_GET_SEQUENCE`，不等待 vblank 事件、
不改变 OPP/DT/其他模块参数。CRTC 89 两次返回 `active=1`，序列 5→8、
时间戳差 5,001,793,331 ns。该接口可能临时启用 vblank，序列是 DRM 处理过的
计数，不能用 3 / 5 秒换算面板刷新率，也不能证明可见输出。启停与清理成功，
boot ID 不变，面板许可 N、日志策略 ratelimit、两 CRTC off、MDSS/DPU
恢复 `auto/suspended`。主机原有 32 个 mock 用例通过；另由实现者用临时 mock
验证了新选项；AArch64 动态 musl 交叉构建及实机 SHA256 校验通过。

### 独立启动周期：SETCRTC 成功，用户目视黑屏

`build/m2181-visual-live-3gIWmk/`：用户在测试前看到 Meizu logo，5 秒测试后报告
黑屏，未确认任何彩条。新 boot ID `89d39235-cf04-43e7-97f1-fe10bbb02e79` 下
OPP、CTL 写后标记、35 个初始化包的主机传输返回、面板 prepare 与 SETCRTC 清理
均成功；包返回不代表面板实际出光。用户另报告 fastboot 偶发黑屏，应作为既有现象
记录，不据此判定面板已坏，也不据 logo 排除间歇性硬件问题。软件调查优先核实
初始化 `51 00 00` 后，面板 enable 是否通过 backlight 回调发送非零亮度。

### 1365/4095 初始化亮度对照：仍黑屏

`build/m2181-brightness-live-01/post-test.txt`：第 33 包 `51 05 55`，主机传输
返回 8，随后 35 条初始化命令完成；1080×2400@60 SETCRTC 保持 5 秒并正常清理。
用户报告直接黑屏。对照仅说明显式发送更高亮度没有使图案可见，不能用主机传输
返回证明面板接受该包，也不能据此判定面板损坏或排除整个亮度路径。

### 面板状态回读：读请求 DMA 超时，不能解释此前的黑屏

`build/m2181-dcs-live-01/post-test.txt`：35 个原初始化包的主机传输成功；新增
的单次标准 DCS `GET_POWER_MODE` (`0x0a`) 在命令 DMA 完成等待处约 200 ms 后
返回 `-110`，还没读到状态字节。随后亮度 `0x51` 也超时，DPU 报首帧完成超时，
关闭时 TX idle 仍超时；用户态 SETCRTC 返回 0。不能把后续错误与新增读事务
分开，也不能据此判断面板坏了。此前不带回读的 1365 测试未记录这些超时，
却同样目视黑屏；原日志只有 CTL_START 写路径，无 PP TX-done 正证据。
下次关闭回读，仅记录现有 PP TX-done / CTL-start 回调；PP TX-done 也仅属
控制器侧，不能证明面板已解码或出光。

### 不回读对照：确认控制器侧首帧完成中断

`build/m2181-frame-irq-live-01/`：干净启动，沿用已核验的 1365/4095 模块，
不含 DCS 回读，仍是相同模式和 5 秒单次 SETCRTC。DPU `debug/core_irq` 是已有
软件计数接口，不读硬件寄存器。测试前无计数；清理后 `[1,9]`（CTL_0 start）
和 `[0,8]`（PP_0 TX done）各 1 次、`[12,2]`（INTF1 tear read pointer）3 次。
对比带回读试验的事后计数只有 `[1,9]=1` 和 `[12,2]=164`，无 PP done；
不回读的本轮没有命令 DMA 或首帧超时。目录内保存了两组日志。
这证实不回读时至少有控制器侧首帧完成事件，不证明 DSI 线上像素、面板解码或出光；
本轮没有请求目视观察，不能将先前用户报告的黑屏写成本轮观测。下一步静态对照
压缩数据路径（DSC 分片和 DSI 命令流/窗口）与原厂，不重跑回读。
