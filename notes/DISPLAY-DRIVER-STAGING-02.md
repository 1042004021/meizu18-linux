# Meizu AMOLED DRM driver staging 02

Host-only continuation. No phone operation, display power, DSI write, kernel
compile, candidate packaging or flash in this stage.

## Confirmed source data

`tools/audit_meizu_dsi_commands.py` extracted the actual live-stock panel node
and saved `build/display-staging-01/meizu-dsi-command-audit.json`.

- panel: `meizu amoled cmd mode dsi 3k panel with DSC`
- type: DSI command mode, OLED, RGB888, lane map 0123
- active timing: 1080x2400, 60 Hz, clock bytes `3178cb80`; other timing entries
  exist for 120/60/48 Hz and 1440x3200/DSC variants, so the default selection
  needs to be matched to the bootloader's chosen mode before display enable.
- command blobs retained byte-for-byte: on 446 bytes, off 143 bytes, timing
  switch 217 bytes. SHA256 and bounded record observations are in the JSON.
- original panel power GPIOs: AVDD GPIO27, VDDIO GPIO25, VCI GPIO26, all
  output-high in stock pinctrl; reset/TE resources and panel supply entries are
  preserved in the extraction.

## Important limitation

The bounded parser reports Qualcomm command-blob records but deliberately does
not claim that the header grammar is a Linux `mipi_dsi_multi_context` ABI. The
blob includes vendor DCS packets, delays, DSC/gamma/DFPS/AOD commands and must
be translated explicitly. No command is executed or copied into a boot image.

The pinned kernel already has MSM DPU/DSI support, but no direct Meizu panel
match. Existing `panel-lg-sw43408.c` demonstrates a useful generic pattern for
DSC panel drivers, not a compatible Meizu implementation. A proper next change
needs a new source-verified panel driver, exact DPU/DSI endpoint closure,
single-panel selection, and safe power/reset dependencies. Current USB success
image remains the only hardware baseline.

## Blob data extraction complete

`tools/generate_meizu_panel_blob_c.py` generated
`build/display-staging-01/meizu-panel-command-data.c` as byte arrays only.
The arrays preserve the live-stock SHA256 values: on 446 bytes
`c10d3a76d4ba9020f1ff39973084c16d1fe758006cd96c52267b26e34971069b`, off 143
bytes `26359b547119a72d13a7772689dd972f3af76a4216c6f3541a5cd635b5159783`,
timing-switch 217 bytes
`236af22fe706f672f97da9c2c6407ed23a9a11c2e1f802aa87209cc0d96c5da4`.
The generated C explicitly says data-only and is not included in the kernel
build; no DSI command has been sent.

Next host step is a reviewed parser/translation layer or a dedicated panel
driver using these exact bytes, with compile-only tests for packet types,
delays, DSC parameters and GPIO/power sequencing. Hardware remains untouched.
