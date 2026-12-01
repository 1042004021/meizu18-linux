#!/usr/bin/env python3
"""Reproduce the daily boot image or package a development kernel."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PAGE = 4096
KERNEL_OFFSET = 0x180000


def align(value):
    return (value + PAGE - 1) // PAGE * PAGE


def verify(data, expected, label):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise SystemExit(f"{label}: SHA-256 mismatch ({digest})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-boot', required=True, type=Path)
    parser.add_argument('--dtb', required=True, type=Path)
    parser.add_argument('--development-image', type=Path,
                        help='package a source-built ARM64 Image without daily binary edits')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    lock = json.loads((ROOT / 'boot/daily-lock.json').read_text())
    base = args.base_boot.read_bytes()
    dtb = args.dtb.read_bytes()
    verify(base, lock['base_boot_sha256'], 'Stage A1 boot')
    kernel_start = PAGE + KERNEL_OFFSET
    if args.development_image:
        kernel = args.development_image.read_bytes()
        if len(kernel) < 64 or kernel[56:60] != b'ARM\x64':
            raise SystemExit('Expected an uncompressed ARM64 Image')
        if len(dtb) < 40 or dtb[:4] != b'\xd0\x0d\xfe\xed':
            raise SystemExit('Expected a flattened device tree')
    else:
        verify(dtb, lock['dtb_sha256'], 'Daily DTB')
        kernel = bytearray(base[kernel_start:kernel_start + 42973696])
        verify(kernel, lock['base_kernel_sha256'], 'Stage A1 kernel')
        edits = (ROOT / 'boot/daily-kernel-edits.tsv').read_text().splitlines()
        for line in edits[1:]:
            offset_text, before, after = line.split('\t')
            offset = int(offset_text, 16)
            if kernel[offset:offset + 4] != bytes.fromhex(before):
                raise SystemExit(f'Unexpected kernel word at {offset:#x}')
            kernel[offset:offset + 4] = bytes.fromhex(after)
        verify(kernel, lock['daily_kernel_sha256'], 'Daily kernel')
    runtime = struct.unpack_from('<Q', kernel, 16)[0]
    if not len(kernel) <= runtime <= len(base):
        raise SystemExit('ARM64 Image runtime size does not fit the boot template')

    with tempfile.TemporaryDirectory(prefix='m2181-boot-') as directory:
        work = Path(directory)
        inner = work / 'Image'
        inner.write_bytes(kernel)
        subprocess.run(['clang', '--target=aarch64-linux-gnu', '-c',
                        '-x', 'assembler-with-cpp',
                        f'-DINNER_IMAGE="{inner}"',
                        f'-DINNER_DTB="{args.dtb.resolve()}"',
                        f'-DINNER_RUNTIME_BYTES={runtime}',
                        f'-DINNER_IMAGE_OFFSET={KERNEL_OFFSET}',
                        ROOT / 'boot/firstboot-shim.S', '-o', work / 'shim.o'], check=True)
        subprocess.run(['ld.lld', '--image-base=0', '-Ttext=0', '-e', '_start',
                        work / 'shim.o', '-o', work / 'shim.elf'], check=True)
        subprocess.run(['llvm-objcopy', '-O', 'binary', work / 'shim.elf',
                        work / 'shim.bin'], check=True)
        payload = (work / 'shim.bin').read_bytes()

    dtb_offset = align(KERNEL_OFFSET + runtime)
    if (payload[KERNEL_OFFSET:KERNEL_OFFSET + len(kernel)] != kernel or
            payload[dtb_offset:dtb_offset + len(dtb)] != dtb):
        raise SystemExit('Shim payload verification failed')

    old_kernel_size, ramdisk_size = struct.unpack_from('<II', base, 8)
    ramdisk_start = PAGE + align(old_kernel_size)
    ramdisk = base[ramdisk_start:ramdisk_start + ramdisk_size]
    header = bytearray(base[:PAGE])
    struct.pack_into('<II', header, 8, len(payload), len(ramdisk))
    body = bytes(header) + payload.ljust(align(len(payload)), b'\0') + ramdisk
    if len(body) > len(base):
        raise SystemExit('Packed payload does not fit the boot template')
    image = body.ljust(len(base), b'\0')
    if not args.development_image:
        verify(image, lock['daily_boot_sha256'], 'Daily boot')
    with args.out.open('xb') as output:
        output.write(image)
    print(f'{hashlib.sha256(image).hexdigest()}  {args.out}')


if __name__ == '__main__':
    main()
