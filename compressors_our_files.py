import os
import csv
import time
from collections import defaultdict, deque

from entropy import build_huf_model, huf_encode, huf_decode, mtf_encode, mtf_decode
from rle3 import rle_encode, rle_decode
from bwt import bwt, bwt_back_count
from LZ import lzw_encode, lzw_decode

FILES = [
    "enwik7.txt",
    "rus_text.txt",
    "random.exe",
    "bw.raw",
    "gray.raw",
    "color.raw",
]

BWT_BLOCK_SIZE = 1000
LZSS_WINDOW = 8192
LZW_DICT_SIZE = 65536

RESULT_DIR = "compressor_results"
ENCODED_DIR = os.path.join(RESULT_DIR, "encoded")
DECODED_DIR = os.path.join(RESULT_DIR, "decoded")


def ensure_dirs():
    os.makedirs(ENCODED_DIR, exist_ok=True)
    os.makedirs(DECODED_DIR, exist_ok=True)


def read_file(path):
    with open(path, "rb") as file:
        return file.read()


def write_file(path, data):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as file:
        file.write(data)


# Хаффман с метаданными: размер, модель частот и битовая строка.
def ha_compress(data):
    model = build_huf_model(data)
    encoded = huf_encode(data, model)

    result = bytearray()
    result.extend(b"HA01")
    result.extend(len(data).to_bytes(8, "little"))
    result.extend(len(model).to_bytes(2, "little"))

    for symbol, frequency in model.items():
        result.append(symbol)
        result.extend(frequency.to_bytes(8, "little"))

    result.extend(encoded)
    return bytes(result)


def ha_decompress(data):
    if data[:4] != b"HA01":
        raise ValueError("Некорректный формат HA")

    original_size = int.from_bytes(data[4:12], "little")
    symbols_count = int.from_bytes(data[12:14], "little")
    pos = 14
    model = {}

    for _ in range(symbols_count):
        symbol = data[pos]
        pos += 1
        frequency = int.from_bytes(data[pos:pos + 8], "little")
        pos += 8
        model[symbol] = frequency

    decoded = huf_decode(data[pos:], model)
    return decoded[:original_size]


def rle_compress(data, filename):
    ms = 3 if filename == "color.raw" else 1
    mc = 1
    original_size = len(data)

    remainder = len(data) % ms
    if remainder != 0:
        data += bytes(ms - remainder)

    encoded = rle_encode(data, ms, mc)

    result = bytearray()
    result.extend(b"RLE1")
    result.append(ms)
    result.append(mc)
    result.extend(original_size.to_bytes(8, "little"))
    result.extend(encoded)
    return bytes(result)


def rle_decompress(data):
    if data[:4] != b"RLE1":
        raise ValueError("Некорректный формат RLE")

    ms = data[4]
    mc = data[5]
    original_size = int.from_bytes(data[6:14], "little")
    decoded = rle_decode(data[14:], ms, mc)
    return decoded[:original_size]


def bwt_blocks(data):
    blocks = []

    for i in range(0, len(data), BWT_BLOCK_SIZE):
        block = data[i:i + BWT_BLOCK_SIZE]
        last, index = bwt(block)
        blocks.append((index, last))

    return blocks


def pack_bwt_payload(magic, original_size, blocks, payload):
    result = bytearray()
    result.extend(magic)
    result.extend(original_size.to_bytes(8, "little"))
    result.extend(BWT_BLOCK_SIZE.to_bytes(4, "little"))
    result.extend(len(blocks).to_bytes(4, "little"))

    for index, last in blocks:
        result.extend(index.to_bytes(4, "little"))
        result.extend(len(last).to_bytes(4, "little"))

    result.extend(payload)
    return bytes(result)


def unpack_bwt_payload(data, magic):
    if data[:4] != magic:
        raise ValueError("Некорректный формат BWT-цепочки")

    original_size = int.from_bytes(data[4:12], "little")
    blocks_count = int.from_bytes(data[16:20], "little")
    pos = 20
    meta = []

    for _ in range(blocks_count):
        index = int.from_bytes(data[pos:pos + 4], "little")
        pos += 4
        length = int.from_bytes(data[pos:pos + 4], "little")
        pos += 4
        meta.append((index, length))

    return original_size, meta, data[pos:]


def restore_bwt(original_size, meta, columns):
    pos = 0
    result = bytearray()

    for index, length in meta:
        last = columns[pos:pos + length]
        pos += length
        result.extend(bwt_back_count(last, index))

    return bytes(result[:original_size])


def bwt_rle_compress(data):
    blocks = bwt_blocks(data)
    payload = bytearray()

    for index, last in blocks:
        encoded = rle_encode(last, 1, 1)
        payload.extend(len(encoded).to_bytes(4, "little"))
        payload.extend(encoded)

    return pack_bwt_payload(b"BWR1", len(data), blocks, bytes(payload))


def bwt_rle_decompress(data):
    original_size, meta, payload = unpack_bwt_payload(data, b"BWR1")
    pos = 0
    columns = bytearray()

    for _ in meta:
        size = int.from_bytes(payload[pos:pos + 4], "little")
        pos += 4
        rle_data = payload[pos:pos + size]
        pos += size
        columns.extend(rle_decode(rle_data, 1, 1))

    return restore_bwt(original_size, meta, bytes(columns))


def bwt_mtf_ha_compress(data):
    blocks = bwt_blocks(data)
    columns = b"".join(last for index, last in blocks)
    mtf = mtf_encode(columns)
    payload = ha_compress(mtf)
    return pack_bwt_payload(b"BMH1", len(data), blocks, payload)


def bwt_mtf_ha_decompress(data):
    original_size, meta, payload = unpack_bwt_payload(data, b"BMH1")
    mtf = ha_decompress(payload)
    columns = mtf_decode(mtf)
    return restore_bwt(original_size, meta, columns)


def bwt_mtf_rle_ha_compress(data):
    blocks = bwt_blocks(data)
    columns = b"".join(last for index, last in blocks)
    mtf = mtf_encode(columns)
    rle_data = rle_encode(mtf, 1, 1)
    payload = ha_compress(rle_data)
    return pack_bwt_payload(b"BMRH", len(data), blocks, payload)


def bwt_mtf_rle_ha_decompress(data):
    original_size, meta, payload = unpack_bwt_payload(data, b"BMRH")
    rle_data = ha_decompress(payload)
    mtf = rle_decode(rle_data, 1, 1)
    columns = mtf_decode(mtf)
    return restore_bwt(original_size, meta, columns)


# Ускоренный вариант LZSS для экспериментов на полных файлах.
def lzss_compress(data, window=LZSS_WINDOW, min_match=3, max_candidates=4):
    result = bytearray()
    result.extend(b"LZS1")
    result.extend(len(data).to_bytes(8, "big"))
    result.extend(window.to_bytes(4, "big"))
    result.append(min_match)

    positions = defaultdict(deque)

    def add_position(p):
        if p + min_match <= len(data):
            key = data[p:p + min_match]
            q = positions[key]
            q.append(p)
            while q and q[0] < p - window:
                q.popleft()
            while len(q) > max_candidates:
                q.popleft()

    i = 0
    while i < len(data):
        best_offset = 0
        best_length = 0

        if i + min_match <= len(data):
            key = data[i:i + min_match]
            candidates = list(positions.get(key, ()))

            for p in reversed(candidates):
                if i - p > window:
                    continue

                length = 0
                while i + length < len(data) and data[p + length] == data[i + length] and length < 255:
                    length += 1

                if length > best_length:
                    best_length = length
                    best_offset = i - p

        if best_length >= min_match:
            result.append(1)
            result.extend(best_offset.to_bytes(2, "big"))
            result.append(best_length)
            end = i + best_length
            while i < end:
                add_position(i)
                i += 1
        else:
            result.append(0)
            result.append(data[i])
            add_position(i)
            i += 1

    return bytes(result)


def lzss_decompress(data):
    if data[:4] != b"LZS1":
        raise ValueError("Некорректный формат LZSS")

    original_size = int.from_bytes(data[4:12], "big")
    pos = 17
    result = bytearray()

    while pos < len(data):
        token_type = data[pos]
        pos += 1

        if token_type == 0:
            result.append(data[pos])
            pos += 1
        else:
            offset = int.from_bytes(data[pos:pos + 2], "big")
            length = data[pos + 2]
            pos += 3
            start = len(result) - offset

            for i in range(length):
                result.append(result[start + i])

    return bytes(result[:original_size])


def lzw_compress(data):
    return lzw_encode(data, LZW_DICT_SIZE)


def lzw_decompress(data):
    return lzw_decode(data)


def run_one(filename, compressor_name, compress_func, decompress_func):
    data = read_file(filename)

    start = time.time()
    encoded = compress_func(data)
    compress_time = time.time() - start

    start = time.time()
    decoded = decompress_func(encoded)
    decompress_time = time.time() - start

    encoded_path = os.path.join(ENCODED_DIR, filename + "." + compressor_name.replace(" + ", "_").replace(" ", "_"))
    decoded_path = os.path.join(DECODED_DIR, filename + "." + compressor_name.replace(" + ", "_").replace(" ", "_") + ".decoded")

    write_file(encoded_path, encoded)
    write_file(decoded_path, decoded)

    compressed_size = os.path.getsize(encoded_path)
    decoded_size = os.path.getsize(decoded_path)
    ratio = len(data) / compressed_size if compressed_size else 0

    return {
        "file": filename,
        "compressor": compressor_name,
        "original_size": len(data),
        "compressed_size": compressed_size,
        "decoded_size": decoded_size,
        "ratio": f"{ratio:.6f}",
        "correct": data == decoded,
        "compress_time_sec": f"{compress_time:.3f}",
        "decompress_time_sec": f"{decompress_time:.3f}",
    }


def main():
    ensure_dirs()

    compressors = [
        ("HA", ha_compress, ha_decompress),
        ("RLE", lambda data: rle_compress(data, ""), rle_decompress),
        ("BWT + RLE", bwt_rle_compress, bwt_rle_decompress),
        ("BWT + MTF + HA", bwt_mtf_ha_compress, bwt_mtf_ha_decompress),
        ("BWT + MTF + RLE + HA", bwt_mtf_rle_ha_compress, bwt_mtf_rle_ha_decompress),
        ("LZSS", lzss_compress, lzss_decompress),
        ("LZSS + HA", lambda data: ha_compress(lzss_compress(data)), lambda data: lzss_decompress(ha_decompress(data))),
        ("LZW", lzw_compress, lzw_decompress),
        ("LZW + HA", lambda data: ha_compress(lzw_compress(data)), lambda data: lzw_decompress(ha_decompress(data))),
    ]

    rows = []

    for filename in FILES:
        if not os.path.exists(filename):
            print("Файл не найден:", filename)
            continue

        for name, compress_func, decompress_func in compressors:
            row = run_one(filename, name, compress_func, decompress_func)
            rows.append(row)
            print(
                f"{row['file']} | {row['compressor']} | "
                f"сжатый размер={row['compressed_size']} | "
                f"коэф={float(row['ratio']):.3f} | "
                f"совпадает={row['correct']}"
            )

    csv_path = os.path.join(RESULT_DIR, "compression_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        fieldnames = [
            "file", "compressor", "original_size", "compressed_size", "decoded_size",
            "ratio", "correct", "compress_time_sec", "decompress_time_sec"
        ]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("\nТаблица сохранена:", csv_path)


if __name__ == "__main__":
    main()
