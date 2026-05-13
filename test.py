'''проверка для rle'''
# from rle import rle_encode, rle_decode

# data = bytes([0xCF, 0xCE, 0xCF, 0xCF, 0xCF])

# encoded = rle_encode(data)
# decoded = rle_decode(encoded)

# print(data.hex(" "))
# print(encoded.hex(" "))
# print(decoded.hex(" "))

'''проверка для rle2'''
# from rle2 import rle_encode, rle_decode


# def print_bytes(title, data):
#     print(title, " ".join(f"0x{byte:02X}" for byte in data))


# data = bytes([0xCF, 0xCF, 0xCF, 0xCF, 0xCF])

# encoded = rle_encode(data)
# decoded = rle_decode(encoded)

# print_bytes("Исходные данные:", data)
# print_bytes("Закодированные:", encoded)
# print_bytes("Декодированные:", decoded)
# print()


# data = bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF])

# encoded = rle_encode(data)
# decoded = rle_decode(encoded)

# print_bytes("Исходные данные:", data)
# print_bytes("Закодированные:", encoded)
# print_bytes("Декодированные:", decoded)
# print()


# data = bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF, 0xCF, 0xCF, 0xCF, 0xCF])

# encoded = rle_encode(data)
# decoded = rle_decode(encoded)

# print_bytes("Исходные данные:", data)
# print_bytes("Закодированные:", encoded)
# print_bytes("Декодированные:", decoded)

'''проверка для rle3'''
from rle3 import rle_encode, rle_decode


def print_bytes(title: str, data: bytes) -> None:
    print(title, " ".join(f"0x{byte:02X}" for byte in data))


def check_data(data: bytes, ms: int, mc: int, title: str) -> None:
    encoded = rle_encode(data, ms=ms, mc=mc)
    decoded = rle_decode(encoded, ms=ms, mc=mc)

    print(title)
    print_bytes("Исходные данные:", data)
    print_bytes("Закодированные:", encoded)
    print_bytes("Декодированные:", decoded)
    print("Совпадает:", data == decoded)
    print()


def main():
    check_data(
        bytes([0xCF, 0xCF, 0xCF, 0xCF, 0xCF]),
        ms=1,
        mc=1,
        title="Повторяющаяся последовательность"
    )

    check_data(
        bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF]),
        ms=1,
        mc=1,
        title="Неповторяющаяся последовательность"
    )

    check_data(
        bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF, 0xCF, 0xCF, 0xCF, 0xCF]),
        ms=1,
        mc=1,
        title="Смешанная последовательность"
    )

    check_data(
        bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF, 0xCE]),
        ms=2,
        mc=1,
        title="Ms = 2"
    )

    check_data(
        bytes([0xCF, 0xCE, 0xCF, 0xCF, 0xCE, 0xCF]),
        ms=3,
        mc=1,
        title="Ms = 3"
    )

    check_data(
        "ааааа".encode("utf-8"),
        ms=2,
        mc=1,
        title="UTF-8 с кириллицей"
    )


if __name__ == "__main__":
    main()

