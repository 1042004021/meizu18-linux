# Meizu panel driver compile staging 03

Host-only; phone remains on the known-good USB network image. No display power,
DSI writes, image packaging, or hardware operation.

## Translation result

`build/display-staging-01/meizu-dsi-translation-audit.json` now recognizes all
captured packet dtypes: 0x05/0x15/0x39 DCS writes and 0x07 DSC compression mode.
No unknown packet type remains. Generated review call sequence:
`build/display-staging-01/meizu-panel-linux-sequence.c`.

The active on blob contains 35 records (1 DSC, 23 long DCS, 2 short DCS,
9 short-param), total waits 165 ms, max 135 ms. Off has 15 records and 135 ms
total waits. Timing switch has 13 records and 35 ms total waits. This is a
translation draft; it is not yet a driver or execution allowlist.

## Driver design before implementation

Use the existing `panel-lg-sw43408.c` / Visionox DSC panel patterns only for
Linux API structure, not as hardware identity. The Meizu driver must:

1. expose only `meizu,amoled-3k-cmd`;
2. use 4 lanes, RGB888, command mode, 1080x2400 default 60Hz timing;
3. set DSC 1.1, 8 bpc, 8 bpp, slice width 540, slice height 40, 2 slices;
4. bind only original GPIO25/26/27 panel power and reset/TE resources with
   explicit DT supplies; do not invent PMIC parents;
5. preserve packet waits and translate the reviewed blob using Linux helpers;
6. attach to the existing SM8350 DPU/DSI graph only after a single-panel DT
   closure is compiled and a no-display host test passes.

The current kernel config has MSM DSI/DPU support but most DRM panel drivers are
modules; an explicit config/Makefile entry for the new driver is still needed.
No code has been added to the kernel yet, intentionally: first prevent a panel
driver from silently sending vendor commands in the wrong DSI mode.
