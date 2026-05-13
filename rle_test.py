import os

from rle3 import (
    rle_compress_file,
    rle_decompress_file,
    rle_estimate_file_size,
    files_are_equal,
)


def get_file_size(filename):
    return os.path.getsize(filename)


def compression_ratio(original_size, compressed_size):
    if compressed_size == 0:
        return 0

    return original_size / compressed_size


def print_result(filename, ms, mc, estimated_size, compressed_size, decoded_size, is_correct):
    original_size = get_file_size(filename)

    estimated_ratio = compression_ratio(original_size, estimated_size)
    real_ratio = compression_ratio(original_size, compressed_size)

    print(f"Файл: {filename}")
    print(f"Ms: {ms}, Mc: {mc}")
    print(f"Исходный размер: {original_size} байт")
    print(f"Оценка размера после RLE: {estimated_size} байт")
    print(f"Реальный размер после RLE: {compressed_size} байт")
    print(f"Размер после декодирования: {decoded_size} байт")
    print(f"Оценочный коэффициент: {estimated_ratio:.3f}")
    print(f"Реальный коэффициент: {real_ratio:.3f}")
    print(f"Совпадает с исходным: {is_correct}")
    print()


def process_file(filename, ms, mc):
    base_name = os.path.basename(filename)

    encoded_file = os.path.join("encoded", base_name + ".rle")
    decoded_file = os.path.join("decoded", base_name)

    estimated_size = rle_estimate_file_size(filename, ms, mc)

    rle_compress_file(filename, encoded_file, ms, mc)
    rle_decompress_file(encoded_file, decoded_file)

    compressed_size = get_file_size(encoded_file)
    decoded_size = get_file_size(decoded_file)
    is_correct = files_are_equal(filename, decoded_file)

    print_result(
        filename,
        ms,
        mc,
        estimated_size,
        compressed_size,
        decoded_size,
        is_correct
    )


def main():
    files = [
        ("enwik7.txt", 1, 1),
        ("rus_text.txt", 1, 1),
        ("random.exe", 1, 1),
        ("bw.raw", 1, 1),
        ("gray.raw", 1, 1),
        ("color.raw", 3, 1),
    ]

    for filename, ms, mc in files:
        if os.path.exists(filename):
            process_file(filename, ms, mc)
        else:
            print(f"Файл не найден: {filename}")
            print()


if __name__ == "__main__":
    main()