"""Chương trình menu dòng lệnh đối soát VNPAY. Chạy: python main.py"""
from doi_soat import make_books, money, add_tx, summary, reconcile_v1, reconcile_v2, benchmark

SIZES = (1000, 2000, 4000)


def show_menu():
    """Có sẵn. In menu chính."""
    print()
    print("===== VNPAY - ĐỐI SOÁT CUỐI NGÀY =====")
    print("1. Xem tóm tắt hai sổ")
    print("2. Thêm giao dịch")
    print("3. Đối soát")
    print("4. Đo so sánh hai giải pháp")
    print("5. Thoát")


def print_result(result):
    """In ba nhóm kết quả đối soát; nhóm rỗng in "(không có)"."""
    system_only, bank_only, amount_mismatches = result
    print("Chỉ có ở hệ thống: " + (", ".join(system_only) if system_only else "(không có)"))
    print("Chỉ có ở ngân hàng: " + (", ".join(bank_only) if bank_only else "(không có)"))
    if amount_mismatches:
        mismatch_text = ", ".join(
            f"{code} hệ thống {money(system_amount)}, ngân hàng {money(bank_amount)}"
            for code, system_amount, bank_amount in amount_mismatches
        )
    else:
        mismatch_text = "(không có)"
    print("Lệch số tiền: " + mismatch_text)


def add_menu(system, bank):
    """Chức năng 2, menu phụ: 1 sổ hệ thống, 2 sao kê ngân hàng; hỏi mã và số tiền."""
    print("1. Sổ hệ thống  2. Sao kê ngân hàng")
    try:
        book_choice = input("Chọn sổ: ").strip()
    except EOFError:
        return
    if book_choice == "1":
        book = system
    elif book_choice == "2":
        book = bank
    else:
        print("Lựa chọn không hợp lệ.")
        return

    try:
        code_text = input("Mã giao dịch: ")
        amount_text = input("Số tiền: ")
    except EOFError:
        return
    try:
        transaction = add_tx(book, code_text, amount_text)
    except ValueError as error:
        print("Lỗi: " + str(error))
        return
    print(f"Đã thêm {transaction[0]} {money(transaction[1])}. Sổ có {len(book)} giao dịch.")


def reconcile_menu(system, bank):
    """Chức năng 3, menu phụ: chọn giải pháp 1 hoặc 2 rồi in kết quả."""
    print("1. Giải pháp 1  2. Giải pháp 2")
    try:
        choice = input("Chọn giải pháp: ").strip()
    except EOFError:
        return
    if choice == "1":
        print_result(reconcile_v1(system, bank))
    elif choice == "2":
        print_result(reconcile_v2(system, bank))
    else:
        print("Lựa chọn không hợp lệ.")


def benchmark_menu():
    """Chức năng 4: in bảng thời gian hai giải pháp với n = 1.000, 2.000, 4.000."""
    rows = benchmark(SIZES)
    print("n | giải pháp 1 (ms) | giải pháp 2 (ms)")
    previous_v1 = None
    previous_v2 = None
    for size, v1_ms, v2_ms in rows:
        v1_text = f"{v1_ms:.1f}"
        v2_text = f"{v2_ms:.1f}"
        if previous_v1 is not None and previous_v1 > 0:
            v1_text += f" (x{v1_ms / previous_v1:.1f})"
        if previous_v2 is not None and previous_v2 > 0:
            v2_text += f" (x{v2_ms / previous_v2:.1f})"
        print(f"{size} | {v1_text} | {v2_text}")
        previous_v1 = v1_ms
        previous_v2 = v2_ms


def main():
    """Vòng lặp menu: đọc lựa chọn 1-5; lựa chọn sai in thông báo và hỏi lại."""
    system, bank = make_books()
    while True:
        show_menu()
        try:
            choice = input("Chọn chức năng (1-5): ").strip()
        except EOFError:
            print("Đã lưu biên bản đối soát. Tạm biệt!")
            break

        if choice == "1":
            system_count, system_total = summary(system)
            bank_count, bank_total = summary(bank)
            print(f"Hệ thống: {system_count} giao dịch, tổng {money(system_total)}")
            print(f"Ngân hàng: {bank_count} giao dịch, tổng {money(bank_total)}")
        elif choice == "2":
            add_menu(system, bank)
        elif choice == "3":
            reconcile_menu(system, bank)
        elif choice == "4":
            benchmark_menu()
        elif choice == "5":
            print("Đã lưu biên bản đối soát. Tạm biệt!")
            break
        else:
            print("Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.")


if __name__ == "__main__":
    main()
