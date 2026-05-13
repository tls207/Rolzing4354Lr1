def rle_encode(data: bytes) -> bytes:
    encoded = bytearray()
    i = 0

    while i < len(data):
        count = 1

        while i + count < len(data) and data[i + count] == data[i] and count < 127:
            count += 1

        if count >= 2:
            encoded.append(count)
            encoded.append(data[i])
            i += count
        else:
            start = i
            i += 1

            while i < len(data) and i - start < 127:
                count = 1

                while i + count < len(data) and data[i + count] == data[i] and count < 127:
                    count += 1

                if count >= 2:
                    break

                i += 1

            length = i - start
            encoded.append(0x80 | length)
            encoded.extend(data[start:i])

    return bytes(encoded)


def rle_decode(data: bytes) -> bytes:
    decoded = bytearray()
    i = 0

    while i < len(data):
        control = data[i]
        i += 1

        if control & 0x80:
            count = control & 0x7F

            if count == 0 or i + count > len(data):
                raise ValueError("Некорректные данные для RLE-декодирования")

            decoded.extend(data[i:i + count])
            i += count
        else:
            count = control

            if count == 0 or i >= len(data):
                raise ValueError("Некорректные данные для RLE-декодирования")

            decoded.extend([data[i]] * count)
            i += 1

    return bytes(decoded)