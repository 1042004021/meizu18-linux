#!/usr/bin/env python3
"""Test the Wi-Fi adapter with mock paths; never load a real module."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def executable(path, text):
    path.write_text(text)
    path.chmod(0o755)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-dir', type=Path)
    args = parser.parse_args()
    wrapper = (Path(__file__).resolve().parents[1] / 'mobian/m2181-net03-wifi-start').read_text()
    with tempfile.TemporaryDirectory(prefix='m2181-wifi-start-test-', dir=args.temp_dir) as temp:
        root = Path(temp)
        binary = root / 'bin'
        binary.mkdir()
        modules = root / 'modules'
        modules.mkdir()
        names = ('pwrseq_qcom_wcn', 'pci_pwrctrl_pwrseq', 'ath11k', 'ath11k_pci')
        for name in names:
            (modules / name).mkdir()
        calls = root / 'insmod-calls'
        legacy = root / 'private-setup-mock'
        setup = '''#!/bin/sh
set -eu
insmod /private/pwrseq-qcom-wcn-r16.ko r16_pause_ms=100
insmod /private/pci-pwrctrl-pwrseq.ko r8_pause_ms=500
insmod /private/ath11k.ko debug_mask=0
insmod /private/ath11k_pci.ko force_hw_rev=3
'''
        executable(legacy, setup)
        executable(binary / 'insmod', '#!/bin/sh\nprintf "%s\\n" "$*" >> "$MOCK_CALLS"\n')
        executable(binary / 'uname', '#!/bin/sh\nprintf "%s\\n" "$MOCK_RELEASE"\n')
        rewritten = wrapper.replace('/usr/local/sbin/m2181-wifi-up', str(legacy))
        rewritten = rewritten.replace('/sys/module/', str(modules) + '/')
        rewritten = rewritten.replace('/usr/sbin/insmod', str(binary / 'insmod'))
        target = root / 'wrapper'
        executable(target, rewritten)
        env = {**os.environ, 'PATH': str(binary) + ':' + os.environ['PATH'],
               'MOCK_CALLS': str(calls), 'MOCK_RELEASE': '6.18.0-m2181-net03'}

        # Known modules must not even attempt to open legacy files.
        subprocess.run(['/bin/sh', str(target)], check=True, env=env, capture_output=True)
        assert not calls.exists()

        # Missing matching preloads must fail closed, without loading old files.
        (modules / 'ath11k_pci').rmdir()
        result = subprocess.run(['/bin/sh', str(target)], env=env, capture_output=True)
        assert result.returncode != 0 and b'expected preloaded' in result.stderr
        assert not calls.exists()
        (modules / 'ath11k_pci').mkdir()

        # Unknown calls retain ordinary insmod behavior and arguments.
        executable(legacy, setup + 'insmod /private/other.ko example=1\n')
        subprocess.run(['/bin/sh', str(target)], check=True, env=env, capture_output=True)
        assert calls.read_text().splitlines() == ['/private/other.ko example=1']
        calls.unlink()

        # The old kernel executes the original setup without any interception.
        executable(legacy, setup)
        env['MOCK_RELEASE'] = '6.18.0-m2181-bringup'
        subprocess.run(['/bin/sh', str(target)], check=True, env=env, capture_output=True)
        assert len(calls.read_text().splitlines()) == 4
    print('4 Wi-Fi adapter mock cases passed; no hardware accessed')


if __name__ == '__main__':
    main()
