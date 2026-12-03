#!/usr/bin/env python3
"""Host checks for the M2181 Docker runtime drop-in and IPv6 example config."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root
    dropin = (root / 'mobian/systemd/docker.service.d/50-m2181-cgo-resolver.conf').read_text()
    lines = [line.strip() for line in dropin.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    assert lines == ['[Service]', 'Environment=GODEBUG=netdns=cgo'], lines
    config = json.loads((root / 'mobian/docker-daemon-ipv6.example.json').read_text())
    assert config['storage-driver'] == 'overlay2' and config['iptables'] is True
    assert config['experimental'] is True and config['ipv6'] is True and config['ip6tables'] is True
    assert config['fixed-cidr-v6'] == 'fd42:18:2026:1204::/64'
    assert 'registry-mirrors' not in config
    print('Docker cgo resolver drop-in and local IPv6 example config passed')


if __name__ == '__main__':
    main()
