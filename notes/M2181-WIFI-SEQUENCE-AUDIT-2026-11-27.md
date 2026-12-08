# M2181 WLAN sequence audit — 2026-11-27

## Scope and current hardware boundary

This is an offline audit of saved OEM/r5 DTs, same-device Flyme logs and the
exact local Linux 6.18 source. It is **not** a successful hardware test or a
new flash/reboot authorization. No kernel, DT overlay, boot image or phone
configuration was changed in this continuation. Do not retry r5.

The fresh read-only SSH receipt is
`build/wifi-dma-audit-20261127-01/continuation-readonly-14524115775102.json`.
At uptime 2306 s it reconfirmed boot ID
`fd0d79b3-bb20-48a7-9fb0-a3232f26d84f`, the original full `boot_a` SHA256,
Phosh/SSH/UPower active, getty stopped, PCIe disabled and ath11k unloaded with
its modprobe guard intact. A remains active/successful/bootable, retry 6;
both GPT copies validate. The clock still reports January 1, 1970, and NTP
unsynchronized. This continuation did not reset retries or repair the clock.

## Findings and limits

### 1. Compare resolved resources, not similar supply names

Both DTs reference the same five main **RPMh resource IDs**:
`smpb10`, `smpb11`, `smpb12`, `smpc1`, `smpe2`. The audit resolves OEM
`qcom,resource-name` and upstream PMIC-letter/SMPS-number identities, rather
than just comparing human-readable regulator names. Equality of this set does
not verify every package input or prove electrically correct board wiring.

OEM `vdd-wlan-aon` resolves to PMR735A S2 (`smpe2`). r5's generic PMU
`vddaon` **input** resolves to PM8350 S11 (`smpb11`), while PMU
`vddpmumx` resolves to `smpe2`. The endpoint's `vddaon-supply` instead points
to a synthetic PMU **output** under `/wifi-pmu-test/regulators/ldo1`; this
parentage is used by pwrseq matching. These three interfaces are not equivalent
merely because they contain `aon`. Do not swap S2/S11 or choose the QCA6390
variant just to match those labels. Package-input mapping still needs review.

### 2. L7 is an observed additional OEM enable, not just a DT declaration

OEM CNSS declares `wlan-ant-switch` on PMR735A L7 (`ldoe7`), fixed at 2.8 V.
The saved log also records its enable in the captured cycle, immediately after
IO and before AON. r5 has neither the corresponding PMIC-e LDO7 provider nor
an explicit PMU consumer vote. Its state may be inherited or managed elsewhere;
absence of this vote does **not** establish that the physical rail was off.

Do not claim L7 omission caused the reset or prevented enumeration. Before
RF tests, determine ownership and balance its enable/disable lifetime without
stealing an existing consumer or making the regulator globally always-on.

### 3. Correct the context of the OEM delay evidence

The captured sequence follows `Calibration completed successfully`, a CNSS
PCI-link suspend and WLAN_EN deassertion. It is a **disable/re-enable cycle**,
not evidence of the complete initial cold-boot procedure.

Observed enable order:

1. `vdd-wlan-io`
2. `wlan-ant-switch`
3. `vdd-wlan-aon`
4. `vdd-wlan-dig`
5. `vdd-wlan-rfa1`
6. `vdd-wlan-rfa2`

The log interval from `BT_EN_GPIO State: Off. Delay WLAN_GPIO enable` at
13.497821 s to successful WLAN_EN assertion at 13.611098 s is exactly
**113.277 ms**. This does not establish that the programmed minimum is 100 ms
or that the same delay is necessary on initial boot. Do not turn this measured
interval into a universal fixed-delay repair.

The generic WCN6855 data separately selects a 5 ms inter-enable GPIO interval
and a 50 ms post-enable delay. These serve different purposes and do not
implement an unconditional OEM-style pre-assertion wait on the first enable.

### 4. Bulk regulator completion is guaranteed; OEM ordering is not

`pwrseq_qcom_wcn_vregs_enable()` calls `regulator_bulk_enable()`. This exact
kernel schedules individual enables asynchronously, then waits for all of them.
Thus array reordering alone does **not** guarantee a matching physical rail
order. Conversely, it would be wrong to claim WLAN_EN is necessarily asserted
before the bulk enable calls finish. Whether the board requires the observed
OEM rail order is still unproven.

### 5. WLAN_EN handoff remains a concrete difference

r5 selects `output-low` plus pull-down in default pinctrl. Its pwrseq driver
requests WLAN_EN with `GPIOD_ASIS` and sets output direction while preserving
the read level, explicitly avoiding accidental power loss/link-down during
handoff. The OEM *active* state instead has output-high/pull-up, but copying
that active state as an unconditional default could assert power too early.

Any replacement must avoid forcing **either** level before the intended
sequence and must not claim BT_EN ownership. Removing only one pinctrl
property is not a demonstrated fix for the reset.

### 6. A root port and a queued rescan do not demonstrate WLAN detection

The r5 DT includes a `global` IRQ binding. Local Qualcomm PCIe code has a
link-up IRQ rescan path; DesignWare skips its initial link wait when that
IRQ path is selected. The power-control ready function also schedules a
rescan and explicitly does not guarantee detection. Static code/binding
presence proves neither successful IRQ acquisition nor execution on r5.

The six captured r5 boot logs still contain only one root-port ID and no
recorded endpoint ID. Their incomplete tails do not identify the reset cause.
Do not equate `17cb:010c`, ready/rescan success or absent errors with a live
WLAN endpoint.

## Next diagnostic prerequisites — not an approved candidate

- Keep the verified bat1 recovery image and the ath11k guard.
- Audit a handoff-safe WLAN_EN pinctrl and the L7 ownership/lifetime design.
- Add bounded, durable evidence around regulator completion, WLAN_EN levels,
  PERST, PCIe DLLLA and the global IRQ/rescan path, without exposing unrestricted
  register access or loading firmware.
- Independently address the earlier DMA-abort/reservation/reset risk. A timing
  change does not validate the r5 no-map experiment or explain its boot loop.
- Audit exact candidate changes, automatic-loop containment and a recovery
  procedure before seeking separate approval for any new flash/reboot.
- Once an endpoint exists, collect PCI/subsystem IDs and hardware revision
  before firmware/board-data selection or RF/association testing.

## Reproducible evidence

Audit tool: `tools/m2181_audit_wifi_sequence.py` (offline only; exclusive-create
JSON output; SHA256 manifests for every input; no device/network operations).

Report: `build/wifi-dma-audit-20261127-01/sequence-audit-15034963140008.json`.
Report SHA256:
`64ddad97609b0bcd55a4e9ff625239a9ebcceba73d8faaf152dbec7f6228dc34`.

Tests: `python3 -m unittest discover -s tests -p 'test_m2181_wifi*.py' -v`.
All **34 tests passed** (21 existing boot-builder checks and 13 new audit
checks). This is software regression coverage, not electrical validation.
Receipt: `build/wifi-dma-audit-20261127-01/sequence-audit-15034963140008-tests.txt`.
