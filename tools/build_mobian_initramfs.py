#!/usr/bin/env python3
"""Build the M2181 Mobian newc initramfs from explicit local inputs."""
import argparse
import hashlib
from pathlib import Path

from build_initramfs import ROOT, build_archive, validate_arm64_static


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('busybox', 'phy', 'ufs', 'ufs-helper', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    busybox = args.busybox.read_bytes()
    validate_arm64_static(busybox)
    modules = 'lib/modules/6.18.0-m2181-bringup'
    initramfs = ROOT / 'initramfs'
    entries = [(p, 0o040755, b'', 0, 0) for p in
               ('bin', 'sbin', 'dev', 'dev/pts', 'proc', 'sys', 'run', 'tmp',
                'etc', 'root', 'newroot', 'lib', 'lib/modules', modules)]
    entries.extend([
        ('bin/busybox', 0o100755, busybox, 0, 0),
        ('bin/sh', 0o120777, b'busybox', 0, 0),
        ('bin/mobian-shell', 0o100755, (initramfs / 'mobian-shell').read_bytes(), 0, 0),
        ('init', 0o100755, (initramfs / 'init').read_bytes(), 0, 0),
        ('dev/console', 0o020600, b'', 5, 1),
        ('dev/null', 0o020666, b'', 1, 3),
    ])
    for name, path in [('phy-qcom-qmp-ufs.ko', args.phy), ('ufs-qcom.ko', args.ufs),
                       ('m2181_ufs2.ko', args.ufs_helper)]:
        entries.append((f'{modules}/{name}', 0o100644, path.read_bytes(), 0, 0))
    entries.append(('TRAILER!!!', 0, b'', 0, 0))
    archive = build_archive(entries)
    with args.out.open('xb') as output:
        output.write(archive)
    print(f'{hashlib.sha256(archive).hexdigest()}  {args.out}')


if __name__ == '__main__':
    main()
