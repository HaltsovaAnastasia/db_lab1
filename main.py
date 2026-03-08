from bplustree import BPlusTree


UKR_ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'"


def normalize_name_input(name: str) -> str:
    # уніфікуємо різні варіанти апострофа
    name = name.replace("’", "'").replace("ʼ", "'")
    return " ".join(name.strip().split()).casefold()


def is_valid_name(name: str) -> bool:
    if not name:
        return False

    if not all(ch in UKR_ALPHABET or ch == " " for ch in name):
        return False

    first_char = name[0]
    if first_char == "'" or first_char == "ь":
        return False

    return True


def is_valid_phone(phone: str) -> bool:
    return (
        bool(phone)
        and phone.isdigit()
        and len(phone) == 10
        and phone[0] == "0"
    )


def input_name(prompt: str = "Введіть ім'я: ") -> str:
    while True:
        name = normalize_name_input(input(prompt))

        if not is_valid_name(name):
            print("Помилка: ім'я має містити тільки українські літери, апостроф та пробіли, і не може починатися з апострофа або м'якого знака.")
            continue

        return name


def input_phone(prompt: str = "Введіть номер телефону: ") -> str:
    while True:
        phone = input(prompt).strip()

        if not is_valid_phone(phone):
            print("Помилка: номер телефону має містити рівно 10 цифр і починатися з 0.")
            continue

        return phone


def print_records(records, title: str):
    print(f"\n{title}")

    if not records:
        print("Нічого не знайдено.")
        return

    for item in records:
        if isinstance(item, tuple):
            name, record_id, value = item
            phone = value.get("phone", "—") if isinstance(value, dict) else value
            print(f"{name} [id={record_id}] -> {phone}")

        else:
            if isinstance(item, dict):
                print(f"{item.get('name', '—')} [id={item.get('id', '—')}] -> {item.get('phone', '—')}")
            else:
                print(item)


def print_menu():
    print("\n=== ТЕЛЕФОННИЙ ДОВІДНИК ===")
    print("1 - Додати запис")
    print("2 - Пошук за ім'ям")
    print("3 - Пошук усіх, чиє ім'я менше заданого")
    print("4 - Пошук усіх, чиє ім'я більше заданого")
    print("5 - Видалити запис")
    print("6 - Вивести всі записи")
    print("7 - Перевірити коректність дерева")
    print("0 - Вийти")


if __name__ == "__main__":
    t = BPlusTree(L=50)
    next_id = 1

    print("Телефонний довідник на основі B+ дерева")
    print("Ім'я має містити тільки українські літери, апостроф та пробіли.")
    print("Ім'я не може починатися з апострофа або м'якого знака.")
    print("Номер телефону має містити рівно 10 цифр і починатися з 0.")

    while True:
        print_menu()
        choice = input("Оберіть дію: ").strip()

        if choice == "1":
            name = input_name()
            phone = input_phone()

            record = {
                "id": next_id,
                "name": name,
                "phone": phone
            }

            try:
                t.insert(name, next_id, record)
                print(f"Запис додано: {name} [id={next_id}] -> {phone}")
                next_id += 1
            except ValueError as e:
                print(f"Помилка вставки: {e}")

        elif choice == "2":
            name = input_name("Введіть ім'я для пошуку: ")
            records = t.search(name)
            print_records(records, f"Результати пошуку для імені '{name}':")

        elif choice == "3":
            name = input_name("Введіть ім'я-межу: ")
            records = t.all_before(name)
            print_records(records, f"Усі записи з іменем, меншим за '{name}':")

        elif choice == "4":
            name = input_name("Введіть ім'я-межу: ")
            records = t.all_after(name)
            print_records(records, f"Усі записи з іменем, більшим за '{name}':")

        elif choice == "5":
            name = input_name("Введіть ім'я запису для видалення: ")
            found = t.search(name)

            if not found:
                print("Записів із таким ім'ям не знайдено.")
                continue

            print_records(found, f"Знайдені записи для імені '{name}':")
            record_id_str = input("Введіть id запису для видалення: ").strip()

            if not record_id_str.isdigit():
                print("Помилка: id має бути числом.")
                continue

            record_id = int(record_id_str)
            deleted = t.delete(name, record_id)

            if deleted:
                print(f"Запис з id={record_id} видалено.")
            else:
                print("Не вдалося видалити запис.")

        elif choice == "6":
            print("\nУсі записи у зростаючому алфавітному порядку:")
            t.print_all_asc()

        elif choice == "7":
            try:
                ok = t.validate()
                if ok:
                    print("Дерево коректне. Усі інваріанти виконуються.")
            except ValueError as e:
                print(f"Помилка структури дерева: {e}")

        elif choice == "0":
            print("\nФінальна структура записів:")
            t.print_all_asc()
            break

        else:
            print("Помилка: введіть число від 0 до 7.")
