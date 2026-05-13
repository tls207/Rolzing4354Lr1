import matplotlib.pyplot as plt

from entropy import calculate_entropy


def read_text_file(filename):
    with open(filename, "r", encoding="utf-8", errors="ignore") as file:
        return file.read()


def filter_ascii_text(text):
    result = []

    for char in text:
        if ord(char) <= 127:
            result.append(char)

    return "".join(result)


def main():
    input_file = "enwik7.txt"

    text = read_text_file(input_file)
    text = filter_ascii_text(text)
    data = text.encode("ascii")

    symbol_sizes = [1, 2, 3, 4]
    entropies = []

    for symbol_size in symbol_sizes:
        entropy = calculate_entropy(data, symbol_size)
        entropies.append(entropy)

        print(f"Размер символа: {symbol_size} байт")
        print(f"Энтропия: {entropy:.4f} бит/символ")
        print(f"Энтропия на байт: {entropy / symbol_size:.4f} бит/байт")
        print()

    plt.plot(symbol_sizes, entropies, marker="o")
    plt.xlabel("Размер символа, байт")
    plt.ylabel("Энтропия, бит/символ")
    plt.title("Зависимость энтропии от размера символа")
    plt.grid(True)
    plt.xticks(symbol_sizes)
    plt.savefig("entropy_graph.png")
    plt.show()


if __name__ == "__main__":
    main()