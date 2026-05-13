import os


MAGIC = b"RLE1"


def rle_encode(data: bytes, ms: int = 1, mc: int = 1) -> bytes:
    if ms <= 0 or mc <= 0:
        raise ValueError("Ms и Mc должны быть положительными")

    if len(data) % ms != 0:
        raise ValueError("Длина данных должна быть кратна Ms")

    flag = 1 << (8 * mc - 1)
    max_count = flag - 1

    encoded = bytearray()
    symbols_count = len(data) // ms
    i = 0

    while i < symbols_count:
        symbol = data[i * ms:(i + 1) * ms]
        count = 1

        while (
            i + count < symbols_count
            and count < max_count
            and data[(i + count) * ms:(i + count + 1) * ms] == symbol
        ):
            count += 1

        if count >= 2:
            encoded.extend(count.to_bytes(mc, "little"))
            encoded.extend(symbol)
            i += count
        else:
            start = i
            i += 1

            while i < symbols_count and i - start < max_count:
                symbol = data[i * ms:(i + 1) * ms]
                count = 1

                while (
                    i + count < symbols_count
                    and count < max_count
                    and data[(i + count) * ms:(i + count + 1) * ms] == symbol
                ):
                    count += 1

                if count >= 2:
                    break

                i += 1

            length = i - start
            control = flag | length

            encoded.extend(control.to_bytes(mc, "little"))
            encoded.extend(data[start * ms:i * ms])

    return bytes(encoded)


def rle_decode(data: bytes, ms: int = 1, mc: int = 1) -> bytes:
    if ms <= 0 or mc <= 0:
        raise ValueError("Ms и Mc должны быть положительными")

    flag = 1 << (8 * mc - 1)
    length_mask = flag - 1

    decoded = bytearray()
    i = 0

    while i < len(data):
        if i + mc > len(data):
            raise ValueError("Некорректный управляющий код")

        control = int.from_bytes(data[i:i + mc], "little")
        i += mc

        is_raw_block = bool(control & flag)
        count = control & length_mask

        if count == 0:
            raise ValueError("Длина блока не может быть равна нулю")

        if is_raw_block:
            block_size = count * ms

            if i + block_size > len(data):
                raise ValueError("Некорректный неповторяющийся блок")

            decoded.extend(data[i:i + block_size])
            i += block_size
        else:
            if i + ms > len(data):
                raise ValueError("Некорректный повторяющийся блок")

            symbol = data[i:i + ms]
            i += ms

            decoded.extend(symbol * count)

    return bytes(decoded)


def read_file(filename: str) -> bytes:
    with open(filename, "rb") as file:
        return file.read()


def write_file(filename: str, data: bytes) -> None:
    directory = os.path.dirname(filename)

    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(filename, "wb") as file:
        file.write(data)


def rle_compress_file(input_file: str, output_file: str, ms: int = 1, mc: int = 1) -> None:
    data = read_file(input_file)
    original_size = len(data)

    remainder = len(data) % ms

    if remainder != 0:
        data += bytes(ms - remainder)

    encoded = rle_encode(data, ms, mc)

    result = bytearray()
    result.extend(MAGIC)
    result.append(ms)
    result.append(mc)
    result.extend(original_size.to_bytes(8, "little"))
    result.extend(encoded)

    write_file(output_file, bytes(result))


def rle_decompress_file(input_file: str, output_file: str) -> None:
    data = read_file(input_file)

    if len(data) < 14:
        raise ValueError("Файл слишком маленький")

    if data[:4] != MAGIC:
        raise ValueError("Некорректный формат файла")

    ms = data[4]
    mc = data[5]
    original_size = int.from_bytes(data[6:14], "little")
    encoded = data[14:]

    decoded = rle_decode(encoded, ms, mc)
    decoded = decoded[:original_size]

    write_file(output_file, decoded)


def files_are_equal(first_file: str, second_file: str) -> bool:
    return read_file(first_file) == read_file(second_file)

def rle_estimate_size(data: bytes, ms: int = 1, mc: int = 1) -> int:
    if ms <= 0 or mc <= 0:
        raise ValueError("Ms и Mc должны быть положительными")

    if len(data) % ms != 0:
        raise ValueError("Длина данных должна быть кратна Ms")

    flag = 1 << (8 * mc - 1)
    max_count = flag - 1

    encoded_size = 0
    symbols_count = len(data) // ms
    i = 0

    while i < symbols_count:
        symbol = data[i * ms:(i + 1) * ms]
        count = 1

        while (
            i + count < symbols_count
            and count < max_count
            and data[(i + count) * ms:(i + count + 1) * ms] == symbol
        ):
            count += 1

        if count >= 2:
            encoded_size += mc + ms
            i += count
        else:
            start = i
            i += 1

            while i < symbols_count and i - start < max_count:
                symbol = data[i * ms:(i + 1) * ms]
                count = 1

                while (
                    i + count < symbols_count
                    and count < max_count
                    and data[(i + count) * ms:(i + count + 1) * ms] == symbol
                ):
                    count += 1

                if count >= 2:
                    break

                i += 1

            length = i - start
            encoded_size += mc + length * ms

    return encoded_size


def rle_estimate_file_size(input_file: str, ms: int = 1, mc: int = 1) -> int:
    data = read_file(input_file)

    remainder = len(data) % ms

    if remainder != 0:
        data += bytes(ms - remainder)

    metadata_size = 14

    return metadata_size + rle_estimate_size(data, ms, mc)