# Meizu M2181 panel driver implementation and validation

## Outcome: real driver compiled; no display hardware test

Local driver `sources/linux-6.18/drivers/gpu/drm/panel/panel-meizu-m2181.c`,
generated data header, Kconfig and Makefile integration are implemented.
Compatible is **meizu,m2181-amoled**. This supersedes earlier notes saying no
driver exists. The scope is captured **timing@0: 1080x2400 60Hz**, not 1440x2400,
and not the stock default timing@1 (1080x2400 120Hz). Other modes remain absent.

Commands preserve descriptor dtype, channel0, LP mode, last1, flags0 and
post-transfer delays. The old generated draft incorrectly slept before the
command and passed the dummy 0x05 byte as a real parameter. These were corrected;
do not use old draft output for hardware. Vendor reference dsi_panel.c confirms
the seven-byte header and post_wait_ms semantics; it is not exact Meizu source.

`allow_power` defaults false. Probe acquires reset with GPIOD_ASIS (doesn't
assert it); prepare refuses power until explicit opt-in. Reset is active-low,
physical high/low/high at 10ms each. Supplies are enabled vddio/vddr/vci and
disabled in reverse, tracking each successful reference and failed releases.
Neither the probe gate nor inert panel makes the full DSI host attachment free
of clock/domain/regulator side effects; this is still an experimental driver.

## Completed evidence

- Actual driver object and full Image compiled/linked. Final complete MSM
  DPU/DSI + panel built-in Image SHA256:
  **07426f307e320f0eb59d70f91ccd36bab10950b8fb16678d5453cc5649de2e59**.
  `build/display-staging-02/full-msm-build-final.json` records 29.036s success,
  exact embedded IKCONFIG and actual meizu/DSC symbols.
- Kconfig selects DRM_KMS_HELPER, DRM_DISPLAY_HELPER and DSC helper. Original
  link failures are preserved, not hidden; object compilation alone was not
  sufficient. DRM_MSM built-in also required resolving OCMEM/LLCC module caps;
  both optional paths are disabled for this display-only build. SM8350 DISPCC
  is provided by CONFIG_SM_DISPCC_8250, not nonexistent SM_DISPCC_8350.
- Ten Python tests cover exact generated stock bytes, post-delays, short-write
  padding, C booleans, unsupported packet lengths/types/channel/flags/batching.
- Actual C sender extracted unchanged and tested with mocked bus under ASan/
  UBSan: 50 stock packets exact, waits after writes; failures/short writes at
  each of 35 on-sequence transfers stop immediately. Malformed headers rejected.
  `build/display-transport-host-02/report.json`.
- Actual C power functions tested with mocked supply/GPIO/DSC APIs under ASan/
  UBSan: gate/PPS refusal before power; enable, reset, command and disable failure
  paths; idempotent prepare/unprepare; failed-disable retry without reference
  underflow. `build/display-power-host-03/report.json`. Initial mock logging
  buffer was too short for repeated disable tests; failure log preserved and
  fixture fixed. This was not a real-driver memory error.
- Actual pinned DRM DSC struct/table/arithmetic/packing compiled natively with
  scalar stubs, using the MSM pre-SCR setup: generated PPS first **89 bytes match
  stock exactly**, zero differences. `build/display-dsc-host-02/report.json`.
  Driver compares host-computed PPS against captured vendor DCS0x9e prefix
  **before enabling panel supplies**; refuses power if geometry/PPS differs.
- Latest driver checkpatch: 0 errors/0 warnings.
- Inert single-panel DTS compiled: `dts/studies/sm8350-meizu-m2181-panel-staging-01.dts`.
  MDSS/DSI0/PHY0/panel, GPIO supply nodes and new RPMh display L5/L6 provider all
  remain disabled. DSI0 endpoint connects only this panel. Original carveouts
  and FDT reservation map are unchanged.
- Stock display vddio=GPIO25/1.8V, vddr=GPIO27/1.8V, vci=GPIO26/3.0V,
  ramp233us, resetGPIO24 are copied into inert staging. GPIO27 label AVDD does
  not mean the alternate 4.6V–6V AVDD candidate is selected; actual primary
  vddr supply reference is 1.8V. DSI controller ldob6/1.2V and PHY ldob5/0.88V
  are described using real RPMh resources, not newly fabricated fixed rails.
- Installed local dtschema in `/tmp/opencode/m2181-display-schema-venv`.
  DT node validation passes. Document metaschema reports missing maintainers;
  no fake identity was added. This is not upstream-ready schema documentation.

## Remaining before hardware

Audit/complete the enabled MDSS/DISPCC/mmss-noc + DSI host/PHY supplier graph,
ensure no duplicate active RPMh resource providers, preserve USB dependencies
and original phandle semantics, validate power-mode sequencing and recovery.
Decide how to hold the **entire display pipeline**, not just panel prepare,
until a debug shell exists. Do not reuse the failed UFS held-probe assumption
that a host-local gate prevents supplier/domain attachment.

No boot image has been packaged from display build. No phone command, reboot,
flash, regulator write, GPIO toggle or DSI transaction occurred in this work.
User explicitly left the phone in fastboot to rest and cannot presently help
return to fastboot. Do not flash an incomplete candidate unattended.

Actual last phone write was stock B boot/vendor_boot/dtbo restoration, not
the Linux baseline. Stock Android did not boot; full-flash request could not
proceed without complete tools/material. Do not state a working Linux instance
is still running. Frozen network image remains available for later recovery.

## Supplier graph review continued

Added host-review-only `dts/studies/sm8350-meizu-m2181-display-graph-01.dts`,
compiled to display-graph-review.dtb. This enables the intended DSI0 route only
for static inspection; it is **not packaged or hardware-ready**. Correct tuple
decoding in tools/audit_display_dependencies.py reports only four remaining
disabled-provider references, all DISPCC's DSI1/DP clock parents. These appear
as clk_parent_data firmware names rather than mandatory bulk acquisition in
DISPCC probe; whether all inactive inputs may remain orphaned still needs review.
Do not enable second DSI/USB3/DP just to clear a static reference list.

Six new tuple regression tests pass, including argument cells numerically equal
to phandles, disabled ancestors, zero placeholders, truncation and supplies.
Together with ten panel tests: **16 focused Python tests pass**, saved final logs.
Latest manifest continuation-manifest-v2.json records all actual-C/DSC checks.
No full historical regression count is claimed. No further phone operations.

## Final pinctrl detail

Captured stock gpio82 is muxed mdp_vsync, 2mA, pull-down in both active/suspend.
Added this exact TE pinctrl state to inert DSI0 plus explicit lane map0123.
No guessed GPIO or alternate TE source. Both latest inert-final.dtb and
graph-final.dtb compile, preserve the reserve map and pass local panel-node
schema validation. Corrected helper draft is meizu-sequence-corrected.c; old
generated drafts retain their historical defects and are not linked/executed.
Binding document still lacks a real maintainer and is not upstream-ready.

## Manual-load display build in progress

Following the supplier/probe review, an independent build is configured in
build/kernel-display-modules-01/ with DRM_MSM=m, the Meizu panel=m and
SM_DISPCC_8250=m. The intent is to establish USB debug first, then load only
reviewed display modules explicitly, instead of probing all display hardware
during early boot. This is preparation, not proof of a side-effect-free attach.
No module archive has been put in an initramfs, no autoload hook was added and
no phone actions occurred. The inert DT is still the safe default.

Background build Image+modules shell sh_202d04bd6001lw0iSIAPvdtOPt; wait for
completion notification, do not poll/restart. Logs in build/display-modules-01/.
After completion verify actual .ko modinfo dependencies/vermagic and create
only a review inventory before considering a hardware window. User remains
unavailable to press keys; do not consume fastboot access with an incomplete
display candidate or assert stock firmware/Android has been restored.
