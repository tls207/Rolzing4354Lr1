import os
import struct
from PIL import Image


def get_file_size(filename):
    return os.path.getsize(filename)


def save_raw_image(input_file, output_file, image_type):
    image = Image.open(input_file)

    if image_type == "bw":
        raw_type = 0
        image = image.convert("L")
        pixels = bytearray()

        for value in image.tobytes():
            pixels.append(0 if value < 128 else 255)

    elif image_type == "gray":
        raw_type = 1
        image = image.convert("L")
        pixels = image.tobytes()

    elif image_type == "color":
        raw_type = 2
        image = image.convert("RGB")
        pixels = image.tobytes()

    else:
        raise ValueError("Неизвестный тип изображения")

    width, height = image.size

    with open(output_file, "wb") as file:
        file.write(b"RAW1")
        file.write(struct.pack("B", raw_type))
        file.write(struct.pack("<I", width))
        file.write(struct.pack("<I", height))
        file.write(pixels)


def print_result(name, input_file, output_file):
    input_size = get_file_size(input_file)
    raw_size = get_file_size(output_file)

    compression_ratio = raw_size / input_size

    print(f"для {name}:")
    print(f"Оригинал: {input_size} байт")
    print(f"RAW: {raw_size} байт")
    print(f"Коэффициент сжатия: {compression_ratio:.2f}")
    print()


def main():
    images = [
        ("bw.jpg", "bw.raw", "bw"),
        ("gray.jpg", "gray.raw", "gray"),
        ("color.jpg", "color.raw", "color"),
    ]

    for input_file, output_file, image_type in images:
        save_raw_image(input_file, output_file, image_type)
        print_result(image_type, input_file, output_file)


if __name__ == "__main__":
    main()