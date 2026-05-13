import os
import csv
import time
import matplotlib.pyplot as plt

from entropy import calculate_entropy, mtf_encode
from bwt import bwt_fast

try:
    from LZ import lzss_encode, lzss_decode, lzw_encode, lzw_decode
except ImportError:
    from LZ import LZSSencode, LZSSdecode, LZWencode, LZWdecode

    def lzss_encode(data, window):
        return LZSSencode(data, window)

    def lzss_decode(data):
        return LZSSdecode(data)

    def lzw_encode(data, max_dict):
        return LZWencode(data, max_dict)

    def lzw_decode(data):
        return LZWdecode(data)


FILES = [
    "enwik7.txt",
    "rus_text.txt",
    "random.exe",
    "bw.raw",
    "gray.raw",
    "color.raw",
]

BWT_BLOCKS = [512, 1024, 2048, 4096, 8192, 16384]
LZSS_BUFFERS = [256, 512, 1024, 2048, 4096]
LZW_DICTS = [1024, 2048, 4096, 8192, 16384, 32768, 65536]

LZSS_LIMIT = 200_000

RESULT_DIR = "research_results"
GRAPH_DIR = os.path.join(RESULT_DIR, "graphs")


def read_file(filename):
    with open(filename, "rb") as file:
        return file.read()


def safe_name(filename):
    return filename.replace(".", "_")


def make_dirs():
    os.makedirs(RESULT_DIR, exist_ok=True)
    os.makedirs(os.path.join(GRAPH_DIR, "bwt_mtf"), exist_ok=True)
    os.makedirs(os.path.join(GRAPH_DIR, "lzss"), exist_ok=True)
    os.makedirs(os.path.join(GRAPH_DIR, "lzw"), exist_ok=True)


def bwt_mtf_transform(data, block_size):
    result = bytearray()

    for i in range(0, len(data), block_size):
        block = data[i:i + block_size]
        last, index = bwt_fast(block)
        result.extend(mtf_encode(last))

    return bytes(result)


def research_bwt_mtf():
    csv_file = os.path.join(RESULT_DIR, "bwt_mtf_entropy.csv")

    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "file",
            "block_size",
            "original_entropy",
            "bwt_mtf_entropy",
            "time_sec",
        ])

        for filename in FILES:
            if not os.path.exists(filename):
                print(f"Файл не найден: {filename}")
                continue

            data = read_file(filename)
            original_entropy = calculate_entropy(data, 1)

            x_values = []
            y_values = []

            print(f"BWT + MTF: {filename}")

            for block_size in BWT_BLOCKS:
                start = time.time()
                transformed = bwt_mtf_transform(data, block_size)
                end = time.time()

                entropy = calculate_entropy(transformed, 1)

                x_values.append(block_size)
                y_values.append(entropy)

                writer.writerow([
                    filename,
                    block_size,
                    f"{original_entropy:.6f}",
                    f"{entropy:.6f}",
                    f"{end - start:.3f}",
                ])

                print(f"  блок={block_size}, H={entropy:.6f}")

            plt.figure(figsize=(8, 6))
            plt.plot(x_values, y_values, marker="o", label="После BWT и MTF")
            plt.axhline(original_entropy, label="Исходная энтропия")
            plt.text(x_values[-1], original_entropy, f"H = {original_entropy:.3f}", va="bottom")

            plt.xlabel("Размер блока (байт)")
            plt.ylabel("Энтропия (бит/символ)")
            plt.legend()
            plt.grid(True)

            output = os.path.join(GRAPH_DIR, "bwt_mtf", safe_name(filename) + ".png")
            plt.savefig(output, dpi=150)
            plt.close()

            best_index = y_values.index(min(y_values))
            print(f"  Лучший блок: {x_values[best_index]}")
            print()


def research_lzss():
    csv_file = os.path.join(RESULT_DIR, "lzss_buffer.csv")

    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "file",
            "buffer_size",
            "data_size",
            "compressed_size",
            "ratio",
            "time_sec",
            "correct",
        ])

        for filename in FILES:
            if not os.path.exists(filename):
                print(f"Файл не найден: {filename}")
                continue

            data = read_file(filename)
            data = data[:LZSS_LIMIT]

            x_values = []
            y_values = []

            print(f"LZSS: {filename}")

            for buffer_size in LZSS_BUFFERS:
                start = time.time()
                encoded = lzss_encode(data, buffer_size)
                end = time.time()

                decoded = lzss_decode(encoded)
                correct = decoded == data

                compressed_size = len(encoded)
                ratio = len(data) / compressed_size if compressed_size else 0

                x_values.append(buffer_size)
                y_values.append(ratio)

                writer.writerow([
                    filename,
                    buffer_size,
                    len(data),
                    compressed_size,
                    f"{ratio:.6f}",
                    f"{end - start:.3f}",
                    correct,
                ])

                print(f"  буфер={buffer_size}, коэффициент={ratio:.6f}, совпадает={correct}")

            plt.figure(figsize=(8, 6))
            plt.plot(x_values, y_values, marker="o", label="Коэффициент сжатия")
            plt.xlabel("Размер буфера (байт)")
            plt.ylabel("Коэффициент сжатия")
            plt.legend()
            plt.grid(True)

            output = os.path.join(GRAPH_DIR, "lzss", safe_name(filename) + ".png")
            plt.savefig(output, dpi=150)
            plt.close()

            best_index = y_values.index(max(y_values))
            print(f"  Лучший буфер: {x_values[best_index]}")
            print()


def research_lzw():
    csv_file = os.path.join(RESULT_DIR, "lzw_dictionary.csv")

    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "file",
            "dict_size",
            "original_size",
            "compressed_size",
            "ratio",
            "time_sec",
            "correct",
        ])

        for filename in FILES:
            if not os.path.exists(filename):
                print(f"Файл не найден: {filename}")
                continue

            data = read_file(filename)

            x_values = []
            y_values = []

            print(f"LZW: {filename}")

            for dict_size in LZW_DICTS:
                start = time.time()
                encoded = lzw_encode(data, dict_size)
                end = time.time()

                decoded = lzw_decode(encoded)
                correct = decoded == data

                compressed_size = len(encoded)
                ratio = len(data) / compressed_size if compressed_size else 0

                x_values.append(dict_size)
                y_values.append(ratio)

                writer.writerow([
                    filename,
                    dict_size,
                    len(data),
                    compressed_size,
                    f"{ratio:.6f}",
                    f"{end - start:.3f}",
                    correct,
                ])

                print(f"  словарь={dict_size}, коэффициент={ratio:.6f}, совпадает={correct}")

            plt.figure(figsize=(8, 6))
            plt.plot(x_values, y_values, marker="o", label="Коэффициент сжатия")
            plt.xlabel("Размер словаря")
            plt.ylabel("Коэффициент сжатия")
            plt.legend()
            plt.grid(True)

            output = os.path.join(GRAPH_DIR, "lzw", safe_name(filename) + ".png")
            plt.savefig(output, dpi=150)
            plt.close()

            best_index = y_values.index(max(y_values))
            print(f"  Лучший словарь: {x_values[best_index]}")
            print()


def main():
    make_dirs()

    research_bwt_mtf()
    research_lzss()
    research_lzw()


if __name__ == "__main__":
    main()