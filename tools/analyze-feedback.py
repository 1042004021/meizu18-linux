#!/usr/bin/env python3
"""Measure the 660 Hz component of a simultaneous VMON/IMON capture."""

import argparse
import cmath
import math
from pathlib import Path
import struct


SAMPLE_RATE = 48000
TONE_HZ = 660
FRAME = struct.Struct('<ii')


def decode_sample(sample):
    return ((sample & 0xffffff) ^ 0x800000) - 0x800000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path, help='stereo S24_LE raw file')
    args = parser.parse_args()
    reference = [cmath.rect(1, -math.tau * TONE_HZ * index / SAMPLE_RATE)
                 for index in range(SAMPLE_RATE)]
    window_size = FRAME.size * SAMPLE_RATE

    print('second  VMON_peak  IMON_peak  V_minus_I_deg  mean_VI_counts_squared')
    with args.capture.open('rb') as capture:
        for second in (1, 4, 9, 12, 15):
            capture.seek(second * window_size)
            data = capture.read(window_size)
            if len(data) != window_size:
                parser.error(f'capture ends before the window at {second} s')
            voltage, current = zip(*(tuple(map(decode_sample, frame))
                                     for frame in FRAME.iter_unpack(data)))
            voltage_mean = math.fsum(voltage) / SAMPLE_RATE
            current_mean = math.fsum(current) / SAMPLE_RATE
            voltage_tone = 2 * sum((x - voltage_mean) * ref
                                   for x, ref in zip(voltage, reference)) / SAMPLE_RATE
            current_tone = 2 * sum((x - current_mean) * ref
                                   for x, ref in zip(current, reference)) / SAMPLE_RATE
            cross = voltage_tone * current_tone.conjugate()
            phase = math.degrees(cmath.phase(cross))
            print(f'{second:6d} {abs(voltage_tone):10.0f} {abs(current_tone):10.0f}'
                  f' {phase:14.1f} {cross.real / 2:23.0f}')


if __name__ == '__main__':
    main()
