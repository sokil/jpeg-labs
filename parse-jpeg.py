#!/usr/bin/env python3
import sys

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

def dump_jpeg(filename):
    restart_marker_count = 0

    with open(filename, "rb") as f:
        pos = 0
        data = f.read()
        f.seek(0)

        print(f"--- JPEG structure of '{filename}' ---")
        while True:
            marker = read_marker(f)
            if marker is None:
                break

            offset = f.tell() - 2
            name = MARKERS.get(marker, f"Unknown (FF{marker:02X})")

            # SOI/EOI/RST markers have no length
            if marker in range(0xD0, 0xD8) or marker in (0xD8, 0xD9):
                if marker in range(0xD0, 0xD8):
                    # For restart markers, show the next 5 bytes
                    restart_marker_count += 1
                    current_pos = f.tell()
                    next_bytes = f.read(5)
                    f.seek(current_pos)
                    payload_hex = " ".join(f"{b:02X}" for b in next_bytes)
                    print(f"{offset:08X}: FF {marker:02X}  -> {name} #{restart_marker_count}, next 5 bytes: {payload_hex}")
                else:
                    print(f"{offset:08X}: FF {marker:02X}  -> {name}")
                continue

            # Read 2-byte segment length
            length_bytes = f.read(2)
            if len(length_bytes) < 2:
                break

            length = (length_bytes[0] << 8) + length_bytes[1]

            # Print marker info
            print(f"{offset:08X}: FF {marker:02X}  -> {name}, length={length}")

            # Restart marker details
            if marker == 0xDD:
                # DRI payload is 2 bytes: number of MCUs between restart markers
                payload_len = length - 2
                interval_bytes = f.read(2)
                if len(interval_bytes) == 2:
                    restart_interval = int.from_bytes(interval_bytes, byteorder="big")
                    print(f"    Restart interval: {restart_interval}")
                else:
                    print("    Restart interval: <incomplete data>")

                # Consume any extra bytes if the length is non-standard
                remaining = payload_len - len(interval_bytes)
                if remaining > 0:
                    f.seek(remaining, 1)

            # Start Of Frame details (baseline/progressive share the same payload layout)
            elif marker in (0xC0, 0xC2):
                payload = f.read(length - 2)
                if len(payload) < 6:
                    print("    Start Of Frame: <incomplete data>")
                    continue

                height = int.from_bytes(payload[1:3], byteorder="big")
                width = int.from_bytes(payload[3:5], byteorder="big")
                components = payload[5]
                print(
                    f"    Start Of Frame 0x{marker:02x}: width={width}, height={height}, components={components}"
                )

                expected_len = 6 + components * 3
                if len(payload) < expected_len:
                    print("    Components: <incomplete data>")
                    continue

                max_h_sampling = 0
                max_v_sampling = 0
                for i in range(components):
                    base = 6 + i * 3
                    component_id = payload[base]
                    sampling = payload[base + 1]
                    quant_table = payload[base + 2]
                    h_sampling = (sampling >> 4) & 0x0F
                    v_sampling = sampling & 0x0F
                    max_h_sampling = max(max_h_sampling, h_sampling)
                    max_v_sampling = max(max_v_sampling, v_sampling)
                    print(
                        f"    Component {component_id}: {h_sampling}hx{v_sampling}v q={quant_table}"
                    )

                if max_h_sampling > 0 and max_v_sampling > 0:
                    mcu_width = 8 * max_h_sampling
                    mcu_height = 8 * max_v_sampling
                    mcu_cols = (width + mcu_width - 1) // mcu_width
                    mcu_rows = (height + mcu_height - 1) // mcu_height
                    print(f"    MCU block size: {mcu_width}x{mcu_height} px")
                    print(f"    MCU grid: {mcu_cols}x{mcu_rows}")

            # For Start of Scan, entropy data follows until next 0xFF marker
            elif marker == 0xDA:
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
                            offset = f.tell() - 2
                            length_since_last_rst = offset - last_rst_offset
                            restart_marker_count += 1
                            
                            # Show the next 5 bytes
                            current_pos = f.tell()
                            next_bytes = f.read(5)
                            f.seek(current_pos)
                            payload_hex = " ".join(f"{b:02X}" for b in next_bytes)
                            
                            print(f"    Restart marker RST{nxt[0]-0xD0} #{restart_marker_count} at offset {offset:08X}, "
                                  f"length since last RST: {length_since_last_rst} bytes, next 5 bytes: {payload_hex}")
                            last_rst_offset = offset + 2  # restart marker is 2 bytes
                            continue
                        else:
                            # next marker, scan ends
                            f.seek(-2, 1)  # rewind to let main loop read it
                            break
                end_scan = f.tell()
                total_entropy_length = end_scan - start_scan
                print(f"    Total entropy-coded segment: {total_entropy_length} bytes, count of restart markers: {restart_marker_count}")
            else:
                # Skip rest of block
                f.seek(length - 2, 1)

        print("--- End of file ---")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: jpeg_dump.py <file.jpg>")
        sys.exit(1)

    dump_jpeg(sys.argv[1])
