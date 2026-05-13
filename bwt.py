import os
from rle3 import rle_encode, rle_decode


def bwt(data: bytes):
    n = len(data)

    if n == 0:
        return b"", 0

    rotations = []

    for i in range(n):
        rot = data[i:] + data[:i]
        rotations.append((rot, i))

    rotations.sort(key=lambda x: x[0])

    last = bytearray()
    index = 0

    for i in range(n):
        row, start = rotations[i]
        last.append(row[-1])

        if start == 0:
            index = i

    return bytes(last), index


def bwt_back(last: bytes, index: int):
    n = len(last)

    if n == 0:
        return b""

    matrix = [b""] * n

    for _ in range(n):
        matrix = [bytes([last[i]]) + matrix[i] for i in range(n)]
        matrix.sort()

    return matrix[index]


def bwt_back_count(last: bytes, index: int):
    n = len(last)

    if n == 0:
        return b""

    count = [0] * 256

    for byte in last:
        count[byte] += 1

    first = [0] * 256
    total = 0

    for i in range(256):
        first[i] = total
        total += count[i]

    used = [0] * 256
    lf = [0] * n

    for i in range(n):
        byte = last[i]
        lf[i] = first[byte] + used[byte]
        used[byte] += 1

    result = bytearray(n)
    pos = index

    for i in range(n - 1, -1, -1):
        result[i] = last[pos]
        pos = lf[pos]

    return bytes(result)


def compress_blocks(data: bytes, block_size: int):
    result = bytearray()

    result.extend(b"BWR1")
    result.extend(len(data).to_bytes(8, "little"))
    result.extend(block_size.to_bytes(4, "little"))

    for i in range(0, len(data), block_size):
        block = data[i:i + block_size]

        last, index = bwt(block)
        rle = rle_encode(last, ms=1, mc=1)

        result.extend(index.to_bytes(4, "little"))
        result.extend(len(rle).to_bytes(4, "little"))
        result.extend(rle)

    return bytes(result)


def decompress_blocks(data: bytes):
    if data[:4] != b"BWR1":
        raise ValueError("Некорректный формат файла")

    original_size = int.from_bytes(data[4:12], "little")
    block_size = int.from_bytes(data[12:16], "little")

    pos = 16
    result = bytearray()

    while pos < len(data):
        index = int.from_bytes(data[pos:pos + 4], "little")
        pos += 4

        rle_size = int.from_bytes(data[pos:pos + 4], "little")
        pos += 4

        rle = data[pos:pos + rle_size]
        pos += rle_size

        last = rle_decode(rle, ms=1, mc=1)
        block = bwt_back_count(last, index)

        result.extend(block)

    return bytes(result[:original_size])


def compress_file(input_file, output_file, block_size=1000):
    with open(input_file, "rb") as file:
        data = file.read()

    compressed = compress_blocks(data, block_size)

    directory = os.path.dirname(output_file)

    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(output_file, "wb") as file:
        file.write(compressed)


def decompress_file(input_file, output_file):
    with open(input_file, "rb") as file:
        data = file.read()

    decompressed = decompress_blocks(data)

    directory = os.path.dirname(output_file)

    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(output_file, "wb") as file:
        file.write(decompressed)


def files_equal(file1, file2):
    with open(file1, "rb") as f1:
        data1 = f1.read()

    with open(file2, "rb") as f2:
        data2 = f2.read()

    return data1 == data2


def test_banana():
    data = bytes([0x62, 0x61, 0x6E, 0x61, 0x6E, 0x61])

    last, index = bwt(data)

    decoded_matrix = bwt_back(last, index)
    decoded_count = bwt_back_count(last, index)

    print("Проверка на banana")
    print("Исходные данные:", data)
    print("Последний столбец:", last)
    print("Индекс:", index)
    print("Обратное BWT через матрицу:", decoded_matrix)
    print("Обратное BWT через подсчет:", decoded_count)
    print("Совпадает:", data == decoded_matrix == decoded_count)
    print()


def test_file(path, block_size=1000):
    base_name = os.path.basename(path)

    encoded_file = os.path.join("encoded", base_name + ".bwr")
    decoded_file = os.path.join("decoded", base_name)

    compress_file(path, encoded_file, block_size)
    decompress_file(encoded_file, decoded_file)

    original_size = os.path.getsize(path)
    compressed_size = os.path.getsize(encoded_file)
    decoded_size = os.path.getsize(decoded_file)

    ratio = original_size / compressed_size if compressed_size else 0

    print(f"Файл: {path}")
    print(f"Размер блока: {block_size}")
    print(f"Изначальный размер: {original_size} байт")
    print(f"Размер после BWT + RLE: {compressed_size} байт")
    print(f"Размер после декодирования: {decoded_size} байт")
    print(f"Коэффициент сжатия: {ratio:.3f}")
    print(f"Файлы равны до сжатия и после декомпрессии: {files_equal(path, decoded_file)}")
    print()

def bwt_from_suffix_array(sa, data: bytes) -> bytes:
    result = bytearray()

    for pos in sa:
        if pos == 0:
            result.append(data[-1])
        else:
            result.append(data[pos - 1])

    return bytes(result)


def test_bwt_from_suffix_array():
    data = bytes([0x62, 0x61, 0x6E, 0x61, 0x6E, 0x61])
    sa = [5, 3, 1, 0, 4, 2]

    last_column = bwt_from_suffix_array(sa, data)

    print("Проверка BWT через суффиксный массив")
    print("Исходные данные:", data)
    print("Суффиксный массив:", sa)
    print("Последний столбец:", last_column)
    print("Последний столбец hex:", last_column.hex(" "))
    print()

def build_suffix_array(data: bytes):
    n = len(data)

    if n == 0:
        return []

    sa = list(range(n))
    rank = list(data)
    temp = [0] * n

    k = 1

    while k < n:
        sa.sort(key=lambda i: (rank[i], rank[i + k] if i + k < n else -1))

        temp[sa[0]] = 0

        for i in range(1, n):
            prev = sa[i - 1]
            curr = sa[i]

            prev_rank = (rank[prev], rank[prev + k] if prev + k < n else -1)
            curr_rank = (rank[curr], rank[curr + k] if curr + k < n else -1)

            if prev_rank == curr_rank:
                temp[curr] = temp[prev]
            else:
                temp[curr] = temp[prev] + 1

        rank, temp = temp, rank

        if rank[sa[-1]] == n - 1:
            break

        k *= 2

    return sa


def bwt_fast(data: bytes):
    if not data:
        return b"", 0

    sa = build_suffix_array(data)
    last_column = bwt_from_suffix_array(sa, data)

    index = 0

    for i in range(len(sa)):
        if sa[i] == 0:
            index = i
            break

    return last_column, index


def test_bwt_fast():
    data = bytes([0x62, 0x61, 0x6E, 0x61, 0x6E, 0x61])

    last, index = bwt_fast(data)
    decoded = bwt_back_count(last, index)

    print("Проверка эффективного BWT")
    print("Исходные данные:", data)
    print("Последний столбец:", last)
    print("Индекс:", index)
    print("После обратного BWT:", decoded)
    print("Совпадает:", data == decoded)
    print()

def main():
    test_banana()
    test_bwt_from_suffix_array()
    test_bwt_fast()
    files = [
        "enwik7.txt",
        "rus_text.txt",
        "random.exe",
        "bw.raw",
        "gray.raw",
        "color.raw",
    ]

    for file in files:
        if os.path.exists(file):
            test_file(file, block_size=1000)
        else:
            print(f"Файл не найден: {file}")
            print()



if __name__ == "__main__":
    main()