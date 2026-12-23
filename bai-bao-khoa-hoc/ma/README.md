# Mã kèm bài báo (bản 4)

Chạy từ chính thư mục này, Python 3 với numpy, scipy, pandas, matplotlib và trình biên dịch gcc.

| Tệp | Dùng cho |
|---|---|
| `figs3.py`, `figs3vi.py` | Hình 1 |
| `new.py`, `lptab.py`, `lev_thm.py` | Bảng 1 (cận trên) và kiểm số Định lý 7, 9, 12 |
| `lower.py` | Bảng 2 (cận dưới) và Mệnh đề 5 |
| `sv.c` (kết quả `sv.txt`) | Bảng 3: `gcc -O3 -o sv sv.c -lm` |
| `clk.c`, `clk.py` | Kiểm số điều kiện (L): `gcc -O3 -o clk clk.c -lm`, rồi `python3 clk.py` |
| `oneq.py`, rồi `bang_btc.py` | Bảng 4 (Bitcoin) |
| `vix2.py` | Bảng 5 và 6 (S&P 500, VIX) |
| `mh4.py`, `emp.py`, `plc.py` | Bảng 7 và ví dụ VN-Index; `emp.csv` là kết quả đã tính sẵn |
| `chk1.py` | Kiểm số Bổ đề 13 và bước 7 của Phụ lục A |
| `lp7.py` | Định lý 7: tìm quy tắc tốt nhất thỏa (L) bằng quy hoạch tuyến tính |
| `hull.py` | Định lý 2, 4 và Phụ lục A (cần thêm gói mpmath) |
| `low_check.py` | Bất đẳng thức từng quỹ đạo trong Định lý 12 |

Dữ liệu trong `du_lieu/`: chỉ số và VIX từ Yahoo Finance, VN-Index từ DNSE, mẫu giá hợp đồng Bitcoin của G. De Stefano (giấy phép MIT, kèm theo).
