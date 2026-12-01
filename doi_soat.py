"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    code = code_text.strip().upper() if isinstance(code_text, str) else ""
    if len(code) < 6 or not code.startswith("VP") or not all("0" <= char <= "9" for char in code[2:]):
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")

    for tx in book:
        if tx[0].upper() == code:
            raise ValueError(f"Mã {code} đã có trong sổ")

    amount_string = amount_text.strip() if isinstance(amount_text, str) else ""
    if not amount_string or not all("0" <= char <= "9" for char in amount_string):
        raise ValueError("Số tiền phải là số nguyên dương")
    amount = int(amount_string)
    if amount <= 0:
        raise ValueError("Số tiền phải là số nguyên dương")

    transaction = [code, amount]
    book.append(transaction)
    return transaction


def summary(book):
    """(số giao dịch, tổng tiền)."""
    total = 0
    for tx in book:
        total += tx[1]
    return len(book), total


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    system_only = []
    bank_only = []
    amount_mismatches = []

    # Tìm giao dịch hệ thống thiếu ở ngân hàng hoặc có số tiền khác.
    for system_tx in system:
        matching_bank_tx = None
        for bank_tx in bank:
            if system_tx[0] == bank_tx[0]:
                matching_bank_tx = bank_tx
                break
        if matching_bank_tx is None:
            system_only.append(system_tx[0])
        elif system_tx[1] != matching_bank_tx[1]:
            amount_mismatches.append((system_tx[0], system_tx[1], matching_bank_tx[1]))

    # Tìm giao dịch chỉ xuất hiện trong sao kê ngân hàng.
    for bank_tx in bank:
        found_in_system = False
        for system_tx in system:
            if bank_tx[0] == system_tx[0]:
                found_in_system = True
                break
        if not found_in_system:
            bank_only.append(bank_tx[0])

    system_only.sort()
    bank_only.sort()
    amount_mismatches.sort(key=lambda mismatch: mismatch[0])
    return system_only, bank_only, amount_mismatches


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    # Sắp xếp bản sao để không thay đổi thứ tự sổ gốc.
    sorted_system = [tx[:] for tx in system]
    sorted_bank = [tx[:] for tx in bank]
    sorted_system.sort(key=lambda tx: tx[0])
    sorted_bank.sort(key=lambda tx: tx[0])

    system_only = []
    bank_only = []
    amount_mismatches = []
    system_index = 0
    bank_index = 0

    # Hai con trỏ tiến qua hai danh sách đã sắp xếp.
    while system_index < len(sorted_system) and bank_index < len(sorted_bank):
        system_tx = sorted_system[system_index]
        bank_tx = sorted_bank[bank_index]
        if system_tx[0] < bank_tx[0]:
            system_only.append(system_tx[0])
            system_index += 1
        elif system_tx[0] > bank_tx[0]:
            bank_only.append(bank_tx[0])
            bank_index += 1
        else:
            if system_tx[1] != bank_tx[1]:
                amount_mismatches.append((system_tx[0], system_tx[1], bank_tx[1]))
            system_index += 1
            bank_index += 1

    # Thu thập phần còn lại của sổ chưa duyệt hết.
    while system_index < len(sorted_system):
        system_only.append(sorted_system[system_index][0])
        system_index += 1
    while bank_index < len(sorted_bank):
        bank_only.append(sorted_bank[bank_index][0])
        bank_index += 1

    return system_only, bank_only, amount_mismatches


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    results = []
    for size in sizes:
        system, bank = make_big_books(size)
        v1_seconds = timeit.timeit(lambda: reconcile_v1(system, bank), number=number)
        v2_seconds = timeit.timeit(lambda: reconcile_v2(system, bank), number=number)
        results.append((size, v1_seconds * 1000 / number, v2_seconds * 1000 / number))
    return results
