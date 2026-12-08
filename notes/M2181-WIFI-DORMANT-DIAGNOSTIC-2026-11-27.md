# M2181 dormant diagnostic draft — 2026-11-27

## What was completed

Created `tools/m2181_prepare_wifi_dormant.py` and 13 regression tests. The tool
builds a **local DT-only draft**, not an Android boot image, installer or
runtime activation command. Nothing from this draft was sent to the phone.

Artifacts:
`build/wifi-dma-audit-20261127-01/dormant-draft-15567617555601/`.
Its `manifest.json` contains input/output hashes, verified local recovery-image
identity, limits and explicit activation blockers. Full Wi-Fi regression suite:
**47 passed** (21 builder + 13 sequence audit + 13 dormant-draft checks).
Receipt: `build/wifi-dma-audit-20261127-01/dormant-draft-15567617555601-tests.txt`.

## Why a userspace service or blacklist is insufficient

The exact baseline `.config` has:

- `CONFIG_PCIE_QCOM=y`: PCIe host probing is built in; blacklisting a module or
  placing a late userspace guard cannot prevent the early host/MSI path.
- `CONFIG_CMDLINE_FORCE=y`: appending diagnostics to DT `bootargs` cannot be
  assumed to override the compiled command line.
- `CONFIG_DYNAMIC_DEBUG=n`, `CONFIG_FTRACE=n`, `CONFIG_KPROBES=n`: do not plan
  phase capture around facilities this kernel does not provide.
- `CONFIG_OF_OVERLAY=y` and `CONFIG_OF_DYNAMIC=y`: kernel overlay support is
  compiled in, **not** proof of an installed configfs/runtime loader.

The inspected OF reconfiguration notifier creates devices on a status change
only for eligible populated parents. RPMh's parent calls platform population,
but that source path is not a demonstration that activation works on this
phone. A fixed-target activation mechanism still needs implementation/review.
Removing overlays can deregister devices; do not improvise live rollback of
an active PCIe/power overlay. Recovery must not depend on safe overlay removal.

## Default state in the DT draft

All seven experiment entry nodes are explicitly disabled:

1. WLAN PM8350 regulator provider (`wifi-regulators-b`)
2. WLAN PM8350C regulator provider (`wifi-regulators-c`)
3. WLAN PMR735A regulator provider (`wifi-regulators-e`)
4. WLAN PMU/power-sequencer node
5. PCIe PHY
6. PCIe controller
7. WLAN endpoint description

The WLAN_EN pin state no longer forces a direction, level or bias. This is a
draft handoff property, not a demonstrated electrical fix. Three PCIe pin
descriptions retain their original experiment settings but have no enabled
controller consumer in this draft.

Original RAM banks and every existing reserved-memory node are preserved;
the failed r5 30 MiB quarantine is **not** included. Original phandles and
unrelated DT nodes remain unchanged. Four TLMM lines (64, 94, 95, 96) are still
freed from reservations; early TLMM direction reads are therefore **not**
blocked by disabled consumer nodes. This is not a bit-identical bat1 DT or an
unconditional guarantee against early boot faults.

## Future phases and prerequisites

| Phase | Intended boundary | Current status |
| --- | --- | --- |
| Dormant structure | No ordinary PCIe, PHY, PMU or WLAN-regulator probe from these nodes | Offline DT checks passed; not packaged or booted |
| Stable baseline/capture | Authenticate SSH, pin boot ID/image, preserve pstore, fsync host capture before trigger | Runtime capture/handshake not implemented |
| Single-use permission | Consume a durable explicit-test lease tied to boot ID and candidate hash before changing hardware | Not implemented; no permission issued |
| Power evidence | Review L7, S11 selection, ownership and WLAN_EN/PERST timing before enabling providers/PMU | Review still required |
| PCIe evidence | Enable only with a separately reviewed DMA strategy, then capture DLLLA, global IRQ/rescan and actual endpoint IDs | Blocked; no runtime activation emitted |
| Firmware/RF | Review subsystem/hardware revision and board data before loading ath11k | Blocked on endpoint identification |

The no-quarantine dormant draft must **not** be activated as-is: the earlier
MSI/DMA abort remains unresolved. Reintroducing a reservation would create a
different early-boot experiment and requires its own exact-delta audit.

A future runtime-only trigger should not run from an enabled boot service or
autoload alias. A reset should return to disabled static DT state without
automatically arming another attempt. This would contain **repeated runtime
Wi-Fi activation**, not all possible boot failures. Do not claim anti-loop
protection has already been implemented or hardware-tested.

## Recovery and authorization

The original 100663296-byte host recovery image was rehashed by the draft
builder and still matches:
`build/touch-06/boot_a-bat1.img`,
`2f6060a35c35b1d53be8361290528767db351470470cacfa3a994278e75fa1cf`.
This is a local-file check, not a new phone readback or recovery test.

No boot packaging, kernel rebuild, runtime overlay application, partition/GPT
write, reboot, clock change, retry reset or boot-success policy change occurred.
The earlier one-test authorization remains consumed. Before any new hardware
test, prepare exact image/delta receipts, verify independent recovery transport
and current device state, and obtain fresh approval. Do not automatically
restore/flash on a timeout or rely on a new image being marked successful by
the unchanged bat1-pinned boot-success policy.
