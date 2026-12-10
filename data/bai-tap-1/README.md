# Bài tập 1: nhận diện pha chu kỳ Bitcoin qua dữ liệu on-chain

Áp dụng các nội dung (i)–(vi) của Buổi 1 lên dữ liệu tuần trong `data/btc_weekly.csv`. Nguồn dữ liệu được mô tả trong `data/README.md`.

## Các file

| File | Nội dung |
|---|---|
| `phan_tich.py` | Toàn bộ phần tính toán. Kết quả ghi ra `ket_qua.json`, rồi dựng `index.html` |
| `giao_dien.html` | Khuôn giao diện, chưa có số liệu |
| `index.html` | Trang kết quả đã nhúng sẵn số liệu. Mở trực tiếp bằng trình duyệt, không cần máy chủ |
| `ket_qua.json` | Mọi con số của bài, dạng JSON |

Chạy lại (cần `numpy`, `pandas`, `scipy`, `scikit-learn`):

```bash
python data/prepare_btc.py
python data/bai-tap-1/phan_tich.py
```

Trang có các tab giống trang “Thực chiến”: chọn khung Tuần/Tháng, chọn khoảng thời gian, đổi giao diện sáng/tối. Trạng thái được ghi trên địa chỉ trang, ví dụ `index.html#pc&k=M&r=5`.

## Biến

k = 8 biến, n = 734 tuần (29/04/2012 – 17/05/2026): log MVRV, lợi suất 52 tuần, tăng trưởng 52 tuần của số địa chỉ hoạt động, số giao dịch, hashrate và phí (USD), thay đổi tỷ lệ BTC trên sàn, dòng tiền ròng vào sàn 13 tuần.

## Kết quả chính

1. **PCA:** 3 thành phần chính giữ 85,5% vết của R (λ = 3,38; 2,10; 1,36).
   - PC1 có mọi trọng số cùng dấu, đóng vai trò “nhiệt độ chung” của thị trường.
2. **Chuẩn N_k:** kiểm định Mardia bác bỏ giả thuyết X chuẩn. Vì vậy chỉ nói được các PC không tương quan; không chắc chúng độc lập.
3. **Ổn định qua chu kỳ:**
   - PC1 giữ hướng qua các chu kỳ: |cos θ| từ 0,58 đến 0,82.
   - PC2 và PC3 đổi hướng mạnh: |cos θ| có lúc gần 0.
4. **Phân tích nhân tố (ℓ = 3, varimax):** ba nhân tố có thể đặt tên là định giá và đà giá, mức sử dụng mạng, hạ tầng và dòng tiền sàn.
5. **Phân lớp:**
   - D_học gồm chu kỳ 0–3, D_thử là chu kỳ 4. Phân phối của cả 8 biến khác nhau giữa hai tập (kiểm định KS, p < 0,0001).
   - Logistic với K = 2 đúng 49,0% trên D_thử, logistic đa thức với K = 3 đúng 21,9%. Cả hai không hơn cách luôn đoán lớp đông nhất (50,0% và 21,9%).
   - Kết luận: giả thiết “phân phối trên tập học giống tập thử” không thoả.

## Hạn chế

- Các tuần liên tiếp phụ thuộc nhau, và nhãn 13 tuần của các tuần kề nhau chồng lấn. Các giá trị p chỉ để tham khảo.
- Dữ liệu dừng ở 17/05/2026.
- Chỉ có 4 chu kỳ halving.
- Dữ liệu dòng tiền sàn phụ thuộc vào số sàn mà Coin Metrics theo dõi được.

Không phải khuyến nghị đầu tư.
