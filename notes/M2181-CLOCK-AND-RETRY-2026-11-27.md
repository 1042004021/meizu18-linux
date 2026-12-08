# M2181 offline clock and retry-only reset — 2026-11-27

These fulfill earlier user requests, separately from r7 WLAN power experiments.
The original bat1 baseline was restored and fully verified before either task.

## Offline boot-date fallback — installed and reboot-tested

- Observed root cause boundary: `rtc_pm8xxx` registers a clock still in 1970;
  kernel hctosys overwrites earlier systemd calendar fallback. RTC DT does not
  allow setting time. This change does **not** modify RTC registers, the DT,
  boot image, timezone, NTP configuration, APT sources or proxy settings.
- Added `tools/m2181_clock_fallback.py`, installed as
  `/usr/local/libexec/m2181-clock-fallback`. State is a root-owned, atomically
  replaced `/var/lib/m2181-clock/last-good-epoch`.
- `m2181-clock-restore.service` explicitly loads `rtc_pm8xxx` and requires its
  registered `rtc0` before advancing wall time to the saved lower bound. It
  runs after modules-load and before timesyncd/time-set/sysinit/Phosh. It never
  moves an already newer system clock backward. Shutdown and a five-minute
  timer save plausible advancing wall time, refusing to checkpoint the bad RTC
  epoch. Unit sources are under `config/systemd/`.
- Seeded and calibrated from the host only after verifying its
  `NTPSynchronized=yes`. Kept phone timezone `Etc/UTC` and NTP enabled. Native
  Python self-test and `systemd-analyze verify` passed. Eight new policy/file
  tests and all **93** `test_m2181*.py` regression tests passed.
- One normal bat1 reboot verified boot
  **67ad0e64-299a-406b-8be2-129bc9117285**. Journal at **4.508 s** records
  `before=18939.168937291`, checkpoint/advanced-to `1795769936` (2026-11-27).
  At **95.57 s**, system calendar remained 2026-11-27, RTC remained 1970, NTP
  was not synchronized, original baseline checks passed and zero units failed.
- This is an **offline lower-bound workaround**, not repaired RTC persistence.
  It cannot count elapsed time while powered off; NTP or a trusted host is
  still needed for precise time. Final trusted-host calibration/readback at
  uptime **322.87 s** showed **2026-11-27 09:04:25 UTC**, about **0.325 s**
  from the host at the ending sample. Saved a fresh checkpoint. The same read
  confirmed zero failed units, active clock services/Phosh/SSH/UPower/journald,
  A retry 7, unchanged baseline images/policy and exact expected GPT. See
  `build/clock-fallback-20261127-01/final-health.json`.
- Evidence: `build/clock-fallback-20261127-01/`, including deploy receipts,
  `postboot-verified.json`, test logs and the captured restore journal.
  Phone before/setup receipts:
  `/root/m2181-clock-backups/setup-d7d0a5fa-9acb-4ae4-940f-ad965868c32f/`.

## A retry count — reset 6 to 7 without reboot

- Verified original bat1, matching B/policy, A uniquely active, successful and
  bootable on boot **67ad0e64-299a-406b-8be2-129bc9117285**, after clock reboot
  health checks. No boot-success policy or tracking behavior was changed.
- Reused SHA-verified static ARM64 `m2181_reset_boot_retry.c` binary. It passed
  all 256 attribute-byte cases **on the phone**, then `--dry-run` reported
  flags `0x77→0x7f`, retry `6→7`, successful preserved. Raw GPT stayed unchanged
  during dry-run.
- Durably backed up all snapshot GPT/MBR bytes and policy under
  `/root/m2181-retry-reset-backups/67ad0e64-299a-406b-8be2-129bc9117285/`.
  Host independently parsed original headers/arrays and constructed the exact
  expected after state before permitting the one native write.
- Held the existing `/run/lock/m2181-boot-success.lock`, rechecked boot ID,
  baseline health, helper/image/policy hashes and exact fresh GPT, then invoked
  `--reset-active-successful-a` **once**. Native return code was zero.
- Phone and host verified every raw byte against the expected after snapshot;
  host independently CRC-checked both GPT copies. Only A retry bits and their
  dependent array/header CRC fields changed:
  `0x77000000000000`→`0x7f000000000000`. A active/successful/bootable and all
  other attributes, B, MBR, image hashes and policy were preserved.
- No reboot was requested for or after reset. Evidence:
  `build/retry-reset-20261127-02/{preflight,write-result,host-verified}.json`.

## Remaining Wi-Fi blocker

WLAN has not enumerated. The r7 power-consumer load caused an observed reset
boundary after stable host/PHY/provider and standalone PMU phases; no fatal
exception or individual failing supply/clock/GPIO/rescan substep was captured.
The phone is back on bat1, ath11k remains guarded, and USB remains connected.
See `notes/M2181-WIFI-STAGING-2026-11-27.md` for the evidence and limitations.
