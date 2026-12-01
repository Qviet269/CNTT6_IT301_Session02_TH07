# Phân tích và thiết kế: VNPAY Reconciliation CLI

## Phần 1 — Input/Output và luồng chương trình

Mỗi phần tử sổ là `[mã_giao_dịch, số_tiền]`. Trong từng sổ, mã không trùng nhau; hai sổ có thể được ghi theo thứ tự khác nhau. Mọi xử lý nghiệp vụ trong `doi_soat.py` nhận dữ liệu qua tham số và trả kết quả, không đọc/in dữ liệu.

| Chức năng | Input | Output trường hợp chuẩn | Bẫy và xử lý |
|---|---|---|---|
| 1. Tóm tắt | Hai list giao dịch; không nhập thêm | In số giao dịch và tổng tiền của từng sổ, tiền có dấu chấm phân cách hàng nghìn và hậu tố `đ` | Sổ rỗng có số lượng 0 và tổng 0đ; chỉ đọc dữ liệu, không đổi sổ |
| 2. Thêm giao dịch | Chọn sổ 1/2, mã và số tiền dạng chuỗi | Thêm `[mã_chuẩn_hóa, số_tiền]` vào cuối sổ; in giao dịch và số giao dịch mới | Menu phụ sai: `Lựa chọn không hợp lệ.` Mã sai: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên`. Mã trùng trong chính sổ: `Lỗi: Mã <MÃ> đã có trong sổ`. Tiền không phải số nguyên dương: `Lỗi: Số tiền phải là số nguyên dương`. Dữ liệu sai không làm thay đổi sổ. Mã được bỏ khoảng trắng hai đầu và chuẩn hóa thành chữ hoa |
| 3. Đối soát | Hai sổ; chọn giải pháp 1 hoặc 2 | In lần lượt giao dịch chỉ có ở hệ thống, chỉ có ở ngân hàng, và giao dịch lệch tiền; mã trong nhóm tăng dần | Menu phụ sai in thông báo như trên. Sổ rỗng: mọi mã của sổ còn lại thuộc nhóm chỉ có ở; nhóm không có phần tử in `(không có)`. Sổ gốc giữ nguyên thứ tự và nội dung |
| 4. Đo hiệu năng | Kích thước 1.000, 2.000, 4.000 | Bảng thời gian trung bình mỗi lần chạy (ms) và hệ số tăng so với kích thước trước | Đo bằng `timeit` trên dữ liệu giả lập, không sửa sổ gốc |
| 5. Thoát | Lựa chọn `5` | `Đã lưu biên bản đối soát. Tạm biệt!` | Lựa chọn chính rỗng/không phải 1–5 in `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.`; EOF cũng kết thúc an toàn |

### Mã giả luồng CLI

```text
system, bank <- bản sao sổ mẫu
LẶP:
    hiển thị menu chính
    đọc lựa chọn
    NẾU lựa chọn = 1: tính và in tóm tắt hai sổ
    NẾU lựa chọn = 2:
        đọc lựa chọn sổ
        nếu hợp lệ: đọc mã và tiền, gọi add_tx, báo lỗi ValueError nếu có
    NẾU lựa chọn = 3:
        đọc lựa chọn thuật toán
        gọi hàm đối soát tương ứng và in ba nhóm
    NẾU lựa chọn = 4: chạy benchmark và in bảng
    NẾU lựa chọn = 5: in lời chào, dừng
    NẾU lựa chọn không hợp lệ: in thông báo và lặp lại
```

`add_tx` kiểm tra mã trước, sau đó kiểm tra trùng mã, cuối cùng kiểm tra tiền. Chỉ khi mọi kiểm tra thành công mới thêm giao dịch, vì vậy lỗi không để lại cập nhật một phần.

## Phần 2 — Hai giải pháp đối soát

Đầu ra của cả hai hàm là `(system_only, bank_only, amount_mismatches)`. Ba danh sách được xếp tăng dần theo mã. Giao dịch cùng mã và cùng tiền không xuất hiện trong kết quả.

Dữ liệu mẫu:

```text
Hệ thống: VP1001=150000, VP1002=2300000, VP1003=89000, VP1005=560000, VP1006=1200000
Ngân hàng: VP1006=1200000, VP1001=150000, VP1003=98000, VP1004=45000, VP1002=2300000
```

Kết quả:

```text
Chỉ có ở hệ thống: VP1005
Chỉ có ở ngân hàng: VP1004
Lệch số tiền: (VP1003, 89000, 98000)
```

### Giải pháp 1 — Duyệt lồng nhau

Với từng giao dịch hệ thống, quét toàn bộ sổ ngân hàng để tìm mã tương ứng. Không tìm thấy thì thêm vào `system_only`; tìm thấy nhưng tiền khác thì thêm bộ ba vào `amount_mismatches`. Sau đó, với từng giao dịch ngân hàng, quét sổ hệ thống để tìm mã; không tìm thấy thì thêm vào `bank_only`. Cuối cùng sắp xếp các nhóm kết quả.

Minh họa: VP1001 được tìm thấy với tiền bằng nhau; VP1002 tương tự; VP1003 được tìm thấy nhưng 89.000 khác 98.000; VP1005 không tìm thấy phía ngân hàng; lượt quét ngược phát hiện VP1004 không có ở hệ thống. Các mã được lưu vào nhóm phù hợp và sắp xếp tăng dần.

```text
system_only, bank_only, mismatches <- danh sách rỗng
CHO MỌI giao dịch s trong system:
    tìm bằng quét bank giao dịch b có cùng mã
    nếu không có: thêm s.mã vào system_only
    nếu có và s.tiền khác b.tiền: thêm (mã, tiền_s, tiền_b) vào mismatches
CHO MỌI giao dịch b trong bank:
    nếu quét system không có mã b: thêm b.mã vào bank_only
sắp xếp ba danh sách kết quả theo mã
trả về ba danh sách
```

Với `n` giao dịch hệ thống, `m` giao dịch ngân hàng: thời gian tìm kiếm `O(n*m)`; bước sắp xếp đầu ra tối đa `O(n log n + m log m)`. Bộ nhớ phụ `O(n + m)` trong trường hợp mọi giao dịch là sai lệch. Không tạo bản sao các sổ đầu vào.

### Giải pháp 2 — Sắp xếp và hai con trỏ

Tạo bản sao từng giao dịch, sắp xếp hai bản sao theo mã, rồi duyệt đồng thời bằng hai chỉ số. Nếu mã hệ thống nhỏ hơn, mã đó chỉ có ở hệ thống; nếu mã ngân hàng nhỏ hơn, mã đó chỉ có ở ngân hàng; nếu bằng nhau thì kiểm tra tiền và tăng cả hai chỉ số. Khi một phía hết, phần còn lại của phía kia là giao dịch chỉ có ở phía đó. Vì duyệt theo thứ tự mã, các nhóm kết quả đã tăng dần.

Minh họa trên dữ liệu mẫu sau khi sắp xếp:

```text
Hệ thống: VP1001, VP1002, VP1003, VP1005, VP1006
Ngân hàng: VP1001, VP1002, VP1003, VP1004, VP1006
```

1. VP1001 = VP1001, tiền bằng nhau: bỏ qua; tiến hai con trỏ.
2. VP1002 = VP1002, tiền bằng nhau: bỏ qua; tiến hai con trỏ.
3. VP1003 = VP1003, tiền khác: ghi nhận lệch tiền; tiến hai con trỏ.
4. VP1004 < VP1005: ghi VP1004 chỉ có ở ngân hàng; tiến con trỏ ngân hàng.
5. VP1005 < VP1006: ghi VP1005 chỉ có ở hệ thống; tiến con trỏ hệ thống.
6. VP1006 = VP1006, tiền bằng nhau: bỏ qua.

```text
S <- bản sao system, B <- bản sao bank
sắp xếp S và B theo mã
i <- 0; j <- 0
TRONG KHI i < độ_dài(S) VÀ j < độ_dài(B):
    nếu S[i].mã < B[j].mã: thêm mã S[i] vào system_only; i++
    nếu S[i].mã > B[j].mã: thêm mã B[j] vào bank_only; j++
    nếu mã bằng nhau:
        nếu tiền khác: thêm (mã, tiền_S, tiền_B) vào mismatches
        i++; j++
thêm phần còn lại của S vào system_only, phần còn lại của B vào bank_only
trả về ba danh sách
```

Thời gian `O(n log n + m log m)` để sắp xếp và `O(n + m)` để duyệt. Bộ nhớ phụ `O(n + m)` cho bản sao cùng kết quả. Dùng `.sort()` trên bản sao nên không thay đổi thứ tự hay nội dung sổ gốc.

## Phần 3 — So sánh và đo thực nghiệm

| Tiêu chí | Giải pháp 1: duyệt lồng nhau | Giải pháp 2: sort + hai con trỏ |
|---|---|---|
| Tốc độ | `O(n*m)` tìm kiếm (cộng sắp xếp kết quả tối đa `O(n log n + m log m)`); tốt khi sổ nhỏ, tăng nhanh khi sổ lớn | `O(n log n + m log m)` sắp xếp + `O(n+m)` duyệt; phù hợp sổ lớn |
| Bộ nhớ phụ | `O(n+m)` tối đa cho danh sách kết quả, không cần bản sao sổ | `O(n+m)` cho bản sao sổ và kết quả |
| Độ dễ đọc | Rất trực quan nhưng có hai lượt quét lồng nhau | Cần hiểu sắp xếp và hai con trỏ; các trường hợp so sánh được phân chia rõ |
| Dễ bảo trì | Ít bước, dễ sửa với dữ liệu nhỏ; dễ vô tình giữ nguyên nút thắt hiệu năng | Một lượt merge có cấu trúc; thêm loại so sánh mã/số tiền đơn giản |
| Phù hợp bối cảnh | Dùng minh họa thuật toán cơ bản hoặc đối soát số lượng rất nhỏ; Big-O không phù hợp ngày sale | Lựa chọn cho đối soát quy mô lớn, kết quả vẫn xác định và có thứ tự |

### Bảng số đo

Các ô bên dưới để trống để điền số đo thực tế trên máy chạy bài; chức năng CLI sẽ in ra thời gian và hệ số tăng khi chọn mục 4. Đơn vị thời gian là ms cho một lần gọi.

Python / phiên bản: ____________________  
CPU / máy đo: ____________________

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---:|---:|---:|
| 1.000 | ______ | ______ |
| 2.000 | ______ (x____) | ______ (x____) |
| 4.000 | ______ (x____) | ______ (x____) |

### Kết luận

Chọn giải pháp 2 cho ngày sale có trên 100.000 giao dịch. Giải pháp 1 có thể cần xấp xỉ `n*m` lần so sánh (cỡ hàng chục tỷ khi hai sổ đều khoảng 100.000 giao dịch). Giải pháp 2 sắp xếp bản sao rồi chỉ quét mỗi sổ một lần, nên số thao tác tăng theo `n log n + m log m`; kết quả cũng được sắp thứ tự sẵn và sổ gốc không bị thay đổi. Chi phí bộ nhớ phụ tuyến tính là hợp lý để đạt mức thời gian phù hợp.
