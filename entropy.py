import math
from collections import Counter


def calculate_entropy(data: bytes, symbol_size: int) -> float:
    if symbol_size <= 0:
        raise ValueError("Размер символа должен быть положительным")

    symbols_count = len(data) // symbol_size

    if symbols_count == 0:
        return 0

    data = data[:symbols_count * symbol_size]

    symbols = []

    for i in range(0, len(data), symbol_size):
        symbols.append(data[i:i + symbol_size])

    frequencies = Counter(symbols)
    entropy = 0

    for count in frequencies.values():
        probability = count / symbols_count
        entropy -= probability * math.log2(probability)

    return entropy

def mtf_encode(data: bytes) -> bytes:
    alphabet = list(range(256))
    encoded = bytearray()

    for byte in data:
        index = alphabet.index(byte)
        encoded.append(index)

        alphabet.pop(index)
        alphabet.insert(0, byte)

    return bytes(encoded)


def mtf_decode(data: bytes) -> bytes:
    alphabet = list(range(256))
    decoded = bytearray()

    for index in data:
        byte = alphabet[index]
        decoded.append(byte)

        alphabet.pop(index)
        alphabet.insert(0, byte)

    return bytes(decoded)

def mtf_encode_utf8(text):
    alphabet = []

    for char in text:
        if char not in alphabet:
            alphabet.append(char)

    table = alphabet.copy()
    result = []

    for char in text:
        index = table.index(char)
        result.append(index)
        table.pop(index)
        table.insert(0, char)

    return result, alphabet


def mtf_decode_utf8(data, alphabet):
    table = alphabet.copy()
    result = []

    for index in data:
        char = table[index]
        result.append(char)
        table.pop(index)
        table.insert(0, char)

    return "".join(result)

import struct
import heapq
from collections import Counter


class HufNode:
    def __init__(self, symbol=None, weight=0, left=None, right=None):
        self.symbol = symbol
        self.weight = weight
        self.left = left
        self.right = right


def build_huf_model(data: bytes):
    return dict(Counter(data))


def huf_tree(model):
    heap = []
    order = 0

    for symbol, weight in model.items():
        node = HufNode(symbol=symbol, weight=weight)
        heapq.heappush(heap, (weight, order, node))
        order += 1

    if not heap:
        return None

    while len(heap) > 1:
        weight1, _, node1 = heapq.heappop(heap)
        weight2, _, node2 = heapq.heappop(heap)

        merged = HufNode(
            weight=weight1 + weight2,
            left=node1,
            right=node2
        )

        heapq.heappush(heap, (merged.weight, order, merged))
        order += 1

    return heap[0][2]


def huf_codes(node, prefix="", codes=None):
    if codes is None:
        codes = {}

    if node is None:
        return codes

    if node.symbol is not None:
        codes[node.symbol] = prefix if prefix else "0"
        return codes

    huf_codes(node.left, prefix + "0", codes)
    huf_codes(node.right, prefix + "1", codes)

    return codes


def huf_encode(data: bytes, model) -> bytes:
    if not data:
        return (0).to_bytes(8, "little")

    tree = huf_tree(model)
    codes = huf_codes(tree)

    result = bytearray()
    current_byte = 0
    filled_bits = 0
    bits_count = 0

    for byte in data:
        code = codes[byte]

        for bit in code:
            current_byte <<= 1

            if bit == "1":
                current_byte |= 1

            filled_bits += 1
            bits_count += 1

            if filled_bits == 8:
                result.append(current_byte)
                current_byte = 0
                filled_bits = 0

    if filled_bits > 0:
        current_byte <<= 8 - filled_bits
        result.append(current_byte)

    return bits_count.to_bytes(8, "little") + bytes(result)


def huf_decode(encoded: bytes, model) -> bytes:
    if len(encoded) < 8:
        raise ValueError("Некорректные данные")

    bits_count = int.from_bytes(encoded[:8], "little")
    encoded_data = encoded[8:]

    if bits_count == 0:
        return b""

    tree = huf_tree(model)

    if tree is None:
        return b""

    if tree.symbol is not None:
        return bytes([tree.symbol]) * bits_count

    decoded = bytearray()
    node = tree
    read_bits = 0

    for byte in encoded_data:
        for shift in range(7, -1, -1):
            if read_bits >= bits_count:
                break

            bit = (byte >> shift) & 1

            if bit == 0:
                node = node.left
            else:
                node = node.right

            if node.symbol is not None:
                decoded.append(node.symbol)
                node = tree

            read_bits += 1

    return bytes(decoded)


def save_huf(filename, encoded, model, original_size):
    with open(filename, "wb") as file:
        file.write(b"HUF1")
        file.write(struct.pack("<Q", original_size))
        file.write(struct.pack("<H", len(model)))

        for symbol, frequency in model.items():
            file.write(struct.pack("B", symbol))
            file.write(struct.pack("<Q", frequency))

        file.write(encoded)


def load_huf(filename):
    with open(filename, "rb") as file:
        magic = file.read(4)

        if magic != b"HUF1":
            raise ValueError("Некорректный формат файла")

        original_size = struct.unpack("<Q", file.read(8))[0]
        symbols_count = struct.unpack("<H", file.read(2))[0]

        model = {}

        for _ in range(symbols_count):
            symbol = struct.unpack("B", file.read(1))[0]
            frequency = struct.unpack("<Q", file.read(8))[0]
            model[symbol] = frequency

        encoded = file.read()

    return encoded, model, original_size


def compress_huf_file(input_file, output_file):
    with open(input_file, "rb") as file:
        data = file.read()

    model = build_huf_model(data)
    encoded = huf_encode(data, model)

    save_huf(output_file, encoded, model, len(data))


def decompress_huf_file(input_file, output_file):
    encoded, model, original_size = load_huf(input_file)

    decoded = huf_decode(encoded, model)
    decoded = decoded[:original_size]

    with open(output_file, "wb") as file:
        file.write(decoded)


def files_equal(file1, file2):
    with open(file1, "rb") as f1:
        data1 = f1.read()

    with open(file2, "rb") as f2:
        data2 = f2.read()

    return data1 == data2

def build_probability_model(data: bytes):
    if not data:
        return {}

    counts = Counter(data)
    total = len(data)

    model = {}

    for symbol, count in counts.items():
        model[symbol] = count / total

    return model


def build_intervals(model):
    intervals = {}
    left = 0.0

    for symbol, probability in model.items():
        right = left + probability
        intervals[symbol] = (left, right)
        left = right

    return intervals


def arithmetic_encode(data: bytes, model):
    intervals = build_intervals(model)

    left = 0.0
    right = 1.0

    for symbol in data:
        start, end = intervals[symbol]
        current_range = right - left

        new_left = left + current_range * start
        new_right = left + current_range * end

        left = new_left
        right = new_right

    code_value = (left + right) / 2

    return code_value, left, right


def double_experiment(model, symbol, max_len=10000):
    for length in range(1, max_len + 1):
        data = bytes([symbol]) * length

        code_value, left, right = arithmetic_encode(data, model)

        if left == right:
            print("Границы совпали при длине:", length)
            return length

    print("Границы не совпали")
    return None

def get_code_lengths(node):
    lengths = {}

    def dfs(current, depth):
        if current is None:
            return

        if current.symbol is not None:
            lengths[current.symbol] = depth if depth > 0 else 1
            return

        dfs(current.left, depth + 1)
        dfs(current.right, depth + 1)

    dfs(node, 0)
    return lengths


def build_canonical_codes(lengths):
    items = []

    for symbol, length in lengths.items():
        if length > 0:
            items.append((symbol, length))

    items.sort(key=lambda x: (x[1], x[0]))

    codes = {}
    code = 0
    previous_length = 0

    for symbol, length in items:
        code <<= length - previous_length
        codes[symbol] = (code, length)
        code += 1
        previous_length = length

    return codes


def huf_encode_canonical(data: bytes, model) -> bytes:
    if not data:
        return (0).to_bytes(8, "little")

    tree = huf_tree(model)
    lengths = get_code_lengths(tree)
    codes = build_canonical_codes(lengths)

    result = bytearray()
    current_byte = 0
    filled_bits = 0
    bits_count = 0

    for byte in data:
        code, length = codes[byte]

        for shift in range(length - 1, -1, -1):
            bit = (code >> shift) & 1

            current_byte <<= 1

            if bit:
                current_byte |= 1

            filled_bits += 1
            bits_count += 1

            if filled_bits == 8:
                result.append(current_byte)
                current_byte = 0
                filled_bits = 0

    if filled_bits > 0:
        current_byte <<= 8 - filled_bits
        result.append(current_byte)

    return bits_count.to_bytes(8, "little") + bytes(result)


def huf_decode_canonical(encoded: bytes, lengths) -> bytes:
    if len(encoded) < 8:
        raise ValueError("Некорректные данные")

    bits_count = int.from_bytes(encoded[:8], "little")
    encoded_data = encoded[8:]

    if bits_count == 0:
        return b""

    codes = build_canonical_codes(lengths)
    decode_table = {}

    for symbol, item in codes.items():
        code, length = item
        decode_table[(code, length)] = symbol

    result = bytearray()
    current_code = 0
    current_length = 0
    read_bits = 0

    for byte in encoded_data:
        for shift in range(7, -1, -1):
            if read_bits >= bits_count:
                break

            bit = (byte >> shift) & 1

            current_code = (current_code << 1) | bit
            current_length += 1

            key = (current_code, current_length)

            if key in decode_table:
                result.append(decode_table[key])
                current_code = 0
                current_length = 0

            read_bits += 1

    return bytes(result)


def save_huf_canonical(filename, encoded, lengths, original_size):
    with open(filename, "wb") as file:
        file.write(b"HUC1")
        file.write(struct.pack("<Q", original_size))
        file.write(struct.pack("<H", len(lengths)))

        for symbol, length in lengths.items():
            file.write(struct.pack("B", symbol))
            file.write(struct.pack("B", length))

        file.write(encoded)


def load_huf_canonical(filename):
    with open(filename, "rb") as file:
        magic = file.read(4)

        if magic != b"HUC1":
            raise ValueError("Некорректный формат файла")

        original_size = struct.unpack("<Q", file.read(8))[0]
        symbols_count = struct.unpack("<H", file.read(2))[0]

        lengths = {}

        for _ in range(symbols_count):
            symbol = struct.unpack("B", file.read(1))[0]
            length = struct.unpack("B", file.read(1))[0]
            lengths[symbol] = length

        encoded = file.read()

    return encoded, lengths, original_size


def compress_huf_canonical_file(input_file, output_file):
    with open(input_file, "rb") as file:
        data = file.read()

    model = build_huf_model(data)
    tree = huf_tree(model)
    lengths = get_code_lengths(tree)

    encoded = huf_encode_canonical(data, model)

    save_huf_canonical(output_file, encoded, lengths, len(data))


def decompress_huf_canonical_file(input_file, output_file):
    encoded, lengths, original_size = load_huf_canonical(input_file)

    decoded = huf_decode_canonical(encoded, lengths)
    decoded = decoded[:original_size]

    with open(output_file, "wb") as file:
        file.write(decoded)

       

data = b"aaaabbbccd"

model = build_huf_model(data)
encoded = huf_encode_canonical(data, model)

tree = huf_tree(model)
lengths = get_code_lengths(tree)

decoded = huf_decode_canonical(encoded, lengths)

print("Исходные данные:", data)
print("Закодированные:", encoded)
print("Длины кодов:", lengths)
print("Декодированные:", decoded)
print("Совпадает:", data == decoded)