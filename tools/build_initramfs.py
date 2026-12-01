#!/usr/bin/env python3
"""Build a reproducible ARM64 newc initramfs without sudo or mknod."""
import gzip
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent.parent


def validate_arm64_static(data):
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 18)[0] != 183:
        raise ValueError("BusyBox must be a little-endian ELF64 AArch64 executable")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    entsize, count = struct.unpack_from("<HH", data, 54)
    if not count or entsize < 56 or phoff < 64 or phoff + entsize * count > len(data):
        raise ValueError("Malformed ELF program header table")
    for i in range(count):
        if struct.unpack_from("<I", data, phoff + i * entsize)[0] == 3:
            raise ValueError("BusyBox requires a dynamic interpreter; use a static build")


def build_archive(entries):
    result = bytearray()
    for ino, (name, mode, data, major, minor) in enumerate(entries, 1):
        encoded = name.encode() + b"\0"
        values = [ino, mode, 0, 0, 2 if mode & 0o170000 == 0o040000 else 1,
                  0, len(data), 0, 0, major, minor, len(encoded), 0]
        result.extend(b"070701" + "".join(f"{v:08x}" for v in values).encode())
        result.extend(encoded)
        result.extend(b"\0" * (-len(result) % 4))
        result.extend(data)
        result.extend(b"\0" * (-len(result) % 4))
    result.extend(b"\0" * (-len(result) % 512))
    return bytes(result)


def main():
    busybox = (ROOT / "tools/busybox/busybox-aarch64").read_bytes()
    validate_arm64_static(busybox)
    entries = [(p, 0o040755, b"", 0, 0) for p in
               ("bin", "sbin", "dev", "dev/pts", "proc", "sys", "run", "tmp", "etc", "root")]
    entries += [("bin/busybox", 0o100755, busybox, 0, 0),
                ("bin/sh", 0o120777, b"busybox", 0, 0),
                ("init", 0o100755, (ROOT / "initramfs/init").read_bytes(), 0, 0),
                ("dev/console", 0o020600, b"", 5, 1),
                ("dev/null", 0o020666, b"", 1, 3),
                ("TRAILER!!!", 0, b"", 0, 0)]
    archive = gzip.compress(build_archive(entries), mtime=0)
    out = ROOT / "build/initramfs"
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "m2181-usb-debug.cpio.gz"
    dest.write_bytes(archive)
    report = {"file": str(dest.relative_to(ROOT)), "bytes": len(archive),
              "sha256": hashlib.sha256(archive).hexdigest(),
              "architecture": "aarch64", "device_tested": False,
              "warning": "Unauthenticated USB serial root shell; no network listener or storage mounting"}
    (out / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
