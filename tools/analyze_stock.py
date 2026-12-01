#!/usr/bin/env python3
"""Split and inspect stock FDTs/DTBO entries without touching devices."""
from pathlib import Path
import json
import struct
import subprocess
import zlib

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "firmware/Flyme-10.5.0.1A"
DTC = ROOT / "tools/src/dtc/dtc"


def fdt_nodes(data):
    header = struct.unpack_from(">10I", data)
    if header[0] != 0xD00DFEED or header[1] > len(data):
        raise ValueError("Invalid FDT header")
    pos, strings = header[2], header[3]
    stack = []
    nodes = {}
    while True:
        token, = struct.unpack_from(">I", data, pos)
        pos += 4
        if token == 1:
            end = data.index(b"\0", pos)
            name = data[pos:end].decode()
            pos = (end + 4) & ~3
            stack.append(name)
            nodes.setdefault("/".join(stack) or "/", {})
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, nameoff = struct.unpack_from(">2I", data, pos)
            pos += 8
            nameend = data.index(b"\0", strings + nameoff)
            name = data[strings + nameoff:nameend].decode()
            nodes["/".join(stack) or "/"][name] = data[pos:pos + length]
            pos = (pos + length + 3) & ~3
        elif token == 4:
            pass
        elif token == 9:
            break
        else:
            raise ValueError(f"Bad FDT token {token}")
    return nodes


def value(data):
    if not data:
        return True
    if (data[-1:] == b"\0" and data[:1] != b"\0"
            and all(c == 0 or 32 <= c < 127 for c in data)
            and all(part for part in data[:-1].split(b"\0"))):
        return data.rstrip(b"\0").decode().split("\0")
    if len(data) % 4 == 0:
        return [hex(n) for n in struct.unpack(">" + "I" * (len(data) // 4), data)]
    return data.hex()


def emit(data, directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    binary = directory / (name + ".dtb")
    binary.write_bytes(data)
    source = binary.with_suffix(".dts")
    result = subprocess.run([str(DTC), "-q", "-I", "dtb", "-O", "dts",
                             "-o", str(source), str(binary)], capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode())
    nodes = fdt_nodes(data)
    root = nodes["/"]
    identity = {k: value(v) for k, v in root.items()
                if k in ("model", "compatible", "qcom,board-id", "qcom,msm-id", "qcom,pmic-id")
                or k.startswith("meizu,")}
    interesting = {}
    for path, properties in nodes.items():
        if any(key in path.lower() for key in (
            "reserved-memory", "ramoops", "usb@", "usb-controller@", "dwc3@", "phy@88",
            "ufshc@", "ufs@", "memory@", "memory", "__fixups__", "fragment@")):
            interesting[path] = {k: value(v) for k, v in properties.items()}
    summary = {"name": name, "bytes": len(data), "identity": identity,
               "nodes": len(nodes), "interesting_nodes": interesting}
    binary.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n")
    return {k: summary[k] for k in ("name", "bytes", "identity", "nodes")}


def main():
    blob = (FW / "unpacked/vendor_boot/dtb").read_bytes()
    records = []
    pos = index = 0
    while pos < len(blob):
        if not any(blob[pos:]):
            break
        magic, size = struct.unpack_from(">2I", blob, pos)
        if magic != 0xD00DFEED:
            raise ValueError(f"Unexpected DTB boundary {pos:#x}")
        records.append(emit(blob[pos:pos + size], FW / "device-trees/base", f"base-{index:02}"))
        pos += size
        index += 1
    blob = (FW / "images/dtbo.img").read_bytes()
    magic, total, header_size, entry_size, count, entries_offset, page_size, version = struct.unpack_from(">8I", blob)
    if magic != 0xD7B7AB1E:
        raise ValueError("Invalid DTBO image magic")
    dtbo = {"total_size": total, "header_size": header_size, "entry_size": entry_size,
            "entries": count, "page_size": page_size, "version": version}
    for index in range(count):
        size, offset, ident, rev, *custom = struct.unpack_from(">8I", blob, entries_offset + index * entry_size)
        data = blob[offset:offset + size]
        compression = (custom[0] & 15) if version else 0
        if compression in (1, 2):
            data = zlib.decompress(data, 31 if compression == 1 else 15)
        elif compression != 0:
            raise ValueError(f"Unknown DTBO compression {compression}")
        record = emit(data, FW / "device-trees/overlays", f"overlay-{index:02}")
        record.update({"table_id": hex(ident), "table_rev": hex(rev), "custom": [hex(x) for x in custom]})
        records.append(record)
    result = {"base_count": len(records) - count, "dtbo": dtbo, "trees": records}
    (ROOT / "notes/stock-device-tree-index.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
