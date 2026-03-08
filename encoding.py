alphabet = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'"

LETTER_TO_NUM = {ch: i + 1 for i, ch in enumerate(alphabet)}
NUM_TO_LETTER = {i + 1: ch for i, ch in enumerate(alphabet)}

TERMINATOR = 0


def letter_to_number(ch):
    return LETTER_TO_NUM.get(ch, -1)


def encode(name, L=50):
    key = [0] * (L + 1)
    n = min(len(name), L)

    for i in range(n):
        d = letter_to_number(name[i])
        if d < 0:
            raise ValueError(f"Unsupported character {name[i]!r} in {name!r}")
        key[i] = d

    key[n] = TERMINATOR
    return key


def decode(key):
    s = ""
    for x in key:
        if x == 0:
            break
        s += NUM_TO_LETTER.get(x, "?")
    return s
