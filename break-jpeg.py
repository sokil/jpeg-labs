#!/usr/bin/env python3
import sys
import shutil
from pathlib import Path
import argparse


parser = argparse.ArgumentParser()

parser.add_argument(
    "filename",
    help="Input file name"
)

parser.add_argument(
    "--every",
    type=int,
    help="Break every N blocks",
    default=None
)

parser.add_argument(
    "--exact",
    type=int,
    help="Break exect block",
    default=None
)

parser.add_argument(
    "--dropFrom",
    type=int,
    default=None
)

parser.add_argument(
    "--dropTo",
    type=int,
    default=None
)

parser.add_argument(
    "--replaceFrom",
    type=int,
    default=None
)

parser.add_argument(
    "--replaceTo",
    type=int,
    default=None
)

# JPEG markers (known ones for clarity)
MARKERS = {
    0xD8: "SOI (Start of Image)",
    0xD9: "EOI (End of Image)",
    0xC0: "SOF0 (Baseline DCT)",
    0xC2: "SOF2 (Progressive DCT)",
    0xC4: "DHT (Define Huffman Table)",
    0xDB: "DQT (Define Quantization Table)",
    0xDA: "SOS (Start of Scan)",
    0xDD: "DRI (Define Restart Interval)",
    0xE0: "APP0 (JFIF)",
    0xE1: "APP1 (EXIF)",
    0xE2: "APP2",
    0xFE: "COM (Comment)",
    0xD0: "RST0",
    0xD1: "RST1",
    0xD2: "RST2",
    0xD3: "RST3",
    0xD4: "RST4",
    0xD5: "RST5",
    0xD6: "RST6",
    0xD7: "RST7",
}

def read_marker(f):
    # Skip non-FF bytes (padding or entropy data)
    b = f.read(1)
    while b and b != b'\xFF':
        b = f.read(1)
    if not b:
        return None

    # Read next non-FF byte (marker code)
    while True:
        c = f.read(1)
        if not c:
            return None
        if c != b'\xFF':
            break

    return c[0]


def break_jpeg(filename, breakMode, breakValue, dropRange, replaceRange):
    end_of_scans_pos = None
    restart_segments = []

    data = None
    with open(filename, "rb") as f:
        pos = 0
        data = f.read()
        f.seek(0)

        while True:
            marker = read_marker(f)
            if marker is None:
                break

            offset = f.tell() - 2
            name = MARKERS.get(marker, f"Unknown (FF{marker:02X})")

            if marker == 0xD9:
                end_of_scans_pos = f.tell() - 3
                continue

            # SOI/EOI/RST markers have no length
            if marker in range(0xD0, 0xD8) or marker in (0xD8, 0xD9):
                continue

            # Read 2-byte segment length
            length_bytes = f.read(2)
            if len(length_bytes) < 2:
                break

            length = (length_bytes[0] << 8) + length_bytes[1]

            # For Start of Scan, entropy data follows until next 0xFF marker
            if marker == 0xDA:
                start_scan = f.tell()
                last_rst_offset = start_scan
                while True:
                    b = f.read(1)
                    if not b:
                        break
                    if b == b'\xFF':
                        nxt = f.read(1)
                        if not nxt:
                            break
                        if nxt[0] == 0x00:
                            # literal 0xFF byte inside data
                            continue
                        elif 0xD0 <= nxt[0] <= 0xD7:
                            # restart marker
                            restart_segments.append(f.tell())
                            continue
                        else:
                            # next marker, scan ends
                            f.seek(-2, 1)  # rewind to let main loop read it
                            break
                end_scan = f.tell()
                total_entropy_length = end_scan - start_scan
            else:
                # Skip rest of block
                f.seek(length - 2, 1)

    realPath = Path(filename).resolve()
    patchedPath = realPath.parent / f"{realPath.stem}_patched{realPath.suffix}"

    if dropRange:
        with open(patchedPath, "w+b") as w:
            if dropRange[0] > 0:
                w.write(data[0:dropRange[0]])
            w.write(data[dropRange[1] + 1:])

    if replaceRange:
        with open(patchedPath, "w+b") as w:
            if replaceRange[0] > 0:
                w.write(data[0:replaceRange[0]])
            w.write(b'\x00' * (replaceRange[1] - replaceRange[0] + 1))
            w.write(data[replaceRange[1] + 1:])

    if not dropRange and  not replaceRange:
        shutil.copy(filename, patchedPath)

    if breakMode != None:
        with open(patchedPath, "r+b") as w:
            for i, pos in enumerate(restart_segments):
                if (breakMode == "every"):
                    if i % breakValue != 0:
                        continue
                elif (breakMode == "exact"):
                    if i != breakValue:
                        continue
                else:
                    raise Exception("Unknown break mode")

                w.seek(pos, 0)

                if i == len(restart_segments) - 1:
                    length = end_of_scans_pos - pos - 2
                else:
                    length = restart_segments[i+1] - pos - 2

                print ("Replace %s bytes of block %d from 0x%04x" % (length, i, pos))
                w.write(b'\x00' * (length))


if __name__ == "__main__":
    args = parser.parse_args()

    breakMode = None
    breakValue = None
    if args.exact != None:
        breakMode = 'exact'
        breakValue = args.exact
    elif args.every != None:
        breakMode = 'every'
        breakValue = args.every

    break_jpeg(
        args.filename,
        breakMode,
        breakValue,
        (args.dropFrom, args.dropTo) if (args.dropFrom and args.dropTo and args.dropFrom >= 0 and args.dropFrom <= args.dropTo) else None,
        (args.replaceFrom, args.replaceTo) if (args.replaceFrom and args.replaceTo and args.replaceFrom >= 0 and args.replaceFrom <= args.replaceTo) else None,
    )
