import os
import time


def find_match(data: bytes, pos: int, window: int):
    best_offset = 0
    best_length = 0

    start = max(0, pos - window)

    for i in range(start, pos):
        length = 0

        while (
            pos + length < len(data)
            and data[i + length] == data[pos + length]
            and length < 255
        ):
            length += 1

        if length > best_length:
            best_length = length
            best_offset = pos - i

    return best_offset, best_length


def lz77_encode(data: bytes, window: int):
    window = min(window, 65535)

    result = bytearray()
    result.extend(len(data).to_bytes(8, "big"))
    result.extend(window.to_bytes(4, "big"))

    i = 0

    while i < len(data):
        offset, length = find_match(data, i, window)
        next_byte = data[i + length] if i + length < len(data) else 0

        result.extend(offset.to_bytes(2, "big"))
        result.append(length)
        result.append(next_byte)

        i += length + 1

    return bytes(result)


def lz77_decode(encoded: bytes):
    original_size = int.from_bytes(encoded[:8], "big")
    encoded = encoded[12:]

    result = bytearray()

    for i in range(0, len(encoded), 4):
        offset = int.from_bytes(encoded[i:i + 2], "big")
        length = encoded[i + 2]
        next_byte = encoded[i + 3]

        if offset == 0 and length == 0:
            result.append(next_byte)
        else:
            start = len(result) - offset

            for j in range(length):
                result.append(result[start + j])

            result.append(next_byte)

    return bytes(result[:original_size])


def lzss_encode(data: bytes, window: int, min_match: int = 3):
    window = min(window, 65535)

    result = bytearray()
    result.extend(len(data).to_bytes(8, "big"))
    result.extend(window.to_bytes(4, "big"))
    result.append(min_match)

    i = 0

    while i < len(data):
        offset, length = find_match(data, i, window)

        if length < min_match:
            result.append(0)
            result.append(data[i])
            i += 1
        else:
            result.append(1)
            result.extend(offset.to_bytes(2, "big"))
            result.append(length)
            i += length

    return bytes(result)


def lzss_decode(encoded: bytes):
    original_size = int.from_bytes(encoded[:8], "big")
    encoded = encoded[13:]

    result = bytearray()
    i = 0

    while i < len(encoded):
        block_type = encoded[i]
        i += 1

        if block_type == 0:
            result.append(encoded[i])
            i += 1
        else:
            offset = int.from_bytes(encoded[i:i + 2], "big")
            length = encoded[i + 2]
            i += 3

            start = len(result) - offset

            for j in range(length):
                result.append(result[start + j])

    return bytes(result[:original_size])


def lz78_encode(data: bytes, max_dict: int = 65536):
    max_dict = min(max_dict, 65536)

    dictionary = {b"": 0}
    next_code = 1
    buffer = b""

    result = bytearray()
    result.extend(len(data).to_bytes(8, "big"))
    result.extend(max_dict.to_bytes(4, "big"))

    for byte in data:
        new_word = buffer + bytes([byte])

        if new_word in dictionary:
            buffer = new_word
        else:
            index = dictionary[buffer]

            result.extend(index.to_bytes(2, "big"))
            result.append(1)
            result.append(byte)

            if next_code < max_dict:
                dictionary[new_word] = next_code
                next_code += 1

            buffer = b""

    if buffer:
        index = dictionary[buffer]

        result.extend(index.to_bytes(2, "big"))
        result.append(0)
        result.append(0)

    return bytes(result)


def lz78_decode(encoded: bytes):
    original_size = int.from_bytes(encoded[:8], "big")
    max_dict = int.from_bytes(encoded[8:12], "big")
    encoded = encoded[12:]

    dictionary = {0: b""}
    next_code = 1
    result = bytearray()

    i = 0

    while i < len(encoded):
        index = int.from_bytes(encoded[i:i + 2], "big")
        has_byte = encoded[i + 2]
        next_byte = encoded[i + 3]
        i += 4

        word = dictionary[index]

        if has_byte:
            new_word = word + bytes([next_byte])
        else:
            new_word = word

        result.extend(new_word)

        if has_byte and next_code < max_dict:
            dictionary[next_code] = new_word
            next_code += 1

    return bytes(result[:original_size])


def lzw_encode(data: bytes, max_dict: int = 65536):
    if max_dict < 256:
        raise ValueError("Размер словаря должен быть не меньше 256")

    max_dict = min(max_dict, 65536)

    dictionary = {bytes([i]): i for i in range(256)}
    next_code = 256
    buffer = b""

    result = bytearray()
    result.extend(len(data).to_bytes(8, "big"))
    result.extend(max_dict.to_bytes(4, "big"))

    for byte in data:
        new_word = buffer + bytes([byte])

        if new_word in dictionary:
            buffer = new_word
        else:
            result.extend(dictionary[buffer].to_bytes(2, "big"))

            if next_code < max_dict:
                dictionary[new_word] = next_code
                next_code += 1

            buffer = bytes([byte])

    if buffer:
        result.extend(dictionary[buffer].to_bytes(2, "big"))

    return bytes(result)


def lzw_decode(encoded: bytes):
    original_size = int.from_bytes(encoded[:8], "big")
    max_dict = int.from_bytes(encoded[8:12], "big")
    encoded = encoded[12:]

    if not encoded:
        return b""

    dictionary = {i: bytes([i]) for i in range(256)}
    next_code = 256

    i = 0
    prev_code = int.from_bytes(encoded[i:i + 2], "big")
    i += 2

    prev_word = dictionary[prev_code]
    result = bytearray(prev_word)

    while i < len(encoded):
        code = int.from_bytes(encoded[i:i + 2], "big")
        i += 2

        if code in dictionary:
            word = dictionary[code]
        else:
            word = prev_word + prev_word[:1]

        result.extend(word)

        if next_code < max_dict:
            dictionary[next_code] = prev_word + word[:1]
            next_code += 1

        prev_word = word

    return bytes(result[:original_size])


def read_file(filename):
    with open(filename, "rb") as file:
        return file.read()


def write_file(filename, data):
    directory = os.path.dirname(filename)

    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(filename, "wb") as file:
        file.write(data)


def test_simple():
    data = b"abracadabra abracadabra abracadabra"

    encoded = lz77_encode(data, 32)
    decoded = lz77_decode(encoded)
    print("LZ77:", data == decoded)

    encoded = lzss_encode(data, 32)
    decoded = lzss_decode(encoded)
    print("LZSS:", data == decoded)

    encoded = lz78_encode(data, 4096)
    decoded = lz78_decode(encoded)
    print("LZ78:", data == decoded)

    encoded = lzw_encode(data, 4096)
    decoded = lzw_decode(encoded)
    print("LZW:", data == decoded)
    print()


def test_file(filename):
    data = read_file(filename)

    tests = [
        ("LZ77", lz77_encode, lz77_decode, 4096),
        ("LZSS", lzss_encode, lzss_decode, 4096),
        ("LZ78", lz78_encode, lz78_decode, 4096),
        ("LZW", lzw_encode, lzw_decode, 4096),
    ]

    for name, encode_func, decode_func, param in tests:
        start = time.time()
        encoded = encode_func(data, param)
        end = time.time()

        decoded = decode_func(encoded)

        ratio = len(data) / len(encoded) if len(encoded) else 0

        print(f"{name}:")
        print(f"Исходный размер: {len(data)} байт")
        print(f"Размер после сжатия: {len(encoded)} байт")
        print(f"Коэффициент сжатия: {ratio:.3f}")
        print(f"Время сжатия: {end - start:.3f} сек")
        print(f"Совпадает: {data == decoded}")
        print()


def research_lzss(filename):
    data = read_file(filename)
    buffers = [256, 512, 1024, 2048, 4096, 8192]

    print("Исследование LZSS")
    print(f"Файл: {filename}")

    for buffer_size in buffers:
        start = time.time()
        encoded = lzss_encode(data, buffer_size)
        end = time.time()

        decoded = lzss_decode(encoded)
        ratio = len(data) / len(encoded) if len(encoded) else 0

        print(f"Буфер: {buffer_size}")
        print(f"Коэффициент: {ratio:.3f}")
        print(f"Время: {end - start:.3f} сек")
        print(f"Совпадает: {data == decoded}")
        print()


def research_lzw(filename):
    data = read_file(filename)
    dict_sizes = [512, 1024, 2048, 4096, 8192, 16384, 32768, 65536]

    print("Исследование LZW")
    print(f"Файл: {filename}")

    for dict_size in dict_sizes:
        start = time.time()
        encoded = lzw_encode(data, dict_size)
        end = time.time()

        decoded = lzw_decode(encoded)
        ratio = len(data) / len(encoded) if len(encoded) else 0

        print(f"Словарь: {dict_size}")
        print(f"Коэффициент: {ratio:.3f}")
        print(f"Время: {end - start:.3f} сек")
        print(f"Совпадает: {data == decoded}")
        print()


def main():
    test_simple()

    # test_file("rus_text.txt")
    # test_file("enwik7.txt")

    # research_lzss("rus_text.txt")
    # research_lzw("rus_text.txt")


if __name__ == "__main__":
    main()