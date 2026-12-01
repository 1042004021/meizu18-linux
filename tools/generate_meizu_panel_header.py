#!/usr/bin/env python3
"""Generate exact, validated 1080x2400/60Hz stock command data for staging."""
import argparse
import hashlib
from pathlib import Path
from analyze_stock import fdt_nodes

SOURCE_SHA = '2fdf09ca69cf256198b7ba601955b7c6fe0f94b233a31a609d48b9ad6e358446'
TIMING = '/soc/qcom,mdss_mdp@ae00000/qcom,mdss_dsi_meizu_amoled_3k_cmd/qcom,mdss-dsi-display-timings/timing@0'


def validate(blob):
    if not blob:
        raise ValueError('Empty command sequence')
    pos = 0
    while pos < len(blob):
        if len(blob) - pos < 7:
            raise ValueError('Truncated descriptor')
        dtype, last, channel, flags, wait, hi, lo = blob[pos:pos+7]
        size = hi * 256 + lo
        if last != 1 or channel or flags or not size or pos+7+size > len(blob):
            raise ValueError('Unsupported descriptor')
        data = blob[pos+7:pos+7+size]
        if dtype == 5:
            if size != 2 or data[1] != 0:
                raise ValueError('Invalid short-write padding')
        elif dtype == 0x15:
            if size != 2:
                raise ValueError('Invalid parameter write')
        elif dtype == 7:
            if data != b'\x01':
                raise ValueError('Unsupported compression mode')
        elif dtype != 0x39:
            raise ValueError('Unsupported packet type')
        pos += 7 + size


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dtb', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    data = args.dtb.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError('Captured stock DT identity differs')
    timing = fdt_nodes(data)[TIMING]
    lines = ['/* SPDX-License-Identifier: GPL-2.0-only */',
             '/* Generated stock timing@0 (1080x2400, 60Hz); not hardware-tested. */']
    for name in ('on', 'off'):
        blob = timing[f'qcom,mdss-dsi-{name}-command']
        validate(blob)
        if name == 'on':
            if blob[:16] != bytes.fromhex('07010000000001013901000000005a9e'):
                raise ValueError('Stock compression/PPS record prefix changed')
            lines += ['#define MEIZU_STOCK_PPS_OFFSET 16',
                      '#define MEIZU_STOCK_PPS_SIZE 89', '']
        lines += [f'/* SHA256 {hashlib.sha256(blob).hexdigest()} */',
                  f'static const u8 meizu_{name}_commands[] = {{']
        for pos in range(0, len(blob), 12):
            lines.append('\t' + ', '.join(f'0x{x:02x}' for x in blob[pos:pos+12]) + ',')
        lines += ['};', '']
    args.out.write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
