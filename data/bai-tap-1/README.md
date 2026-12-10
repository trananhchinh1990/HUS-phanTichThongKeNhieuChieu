# Bài tập 1: chu kỳ Bitcoin dưới ba giả định

Trang kết quả có ba mục:

- **Giả định 1 · Pha đọc từ trạng thái thị trường**: áp dụng các nội dung (i)–(vi) của Buổi 1 lên dữ liệu tuần trong `data/btc_weekly.csv`. Các phần dưới đây mô tả mục này.
- **Giả định 2 · Cú sốc cung và ví lớn**: giá bị đẩy bởi cú sốc cung ngoại sinh và việc coin lâu năm / ví lớn dịch chuyển. Mục này kiểm tra giả định bằng (A) nghiên cứu sự kiện, (B) Hotelling T² kèm kiểm định hoán vị, (C) nhân quả Granger theo tuần. Dữ liệu lấy từ `data/nguon/` (GitHub Actions tải tự động) và `data/su_kien/su_kien.csv`; xem phần cuối README này.
- **Giả định 3 · Lãi suất, dòng tiền và tổ chức lớn**: chu kỳ do lãi suất Mỹ, thanh khoản USD và hành vi các tổ chức lớn chi phối. Kiểm tra bằng (A) nghiên cứu sự kiện quanh 32 lần Fed đổi lãi suất, (B) tương quan chính tắc giữa khối vĩ mô và khối crypto, (C) Granger, (D) dấu vết của tổ chức lớn (Tether in tiền, dòng ETF, funding rate), (E) kiểm định ở tần suất năm, bao trọn các chu kỳ giá.

Nguồn dữ liệu được mô tả trong `data/README.md`.

## Các file

| File | Nội dung |
|---|---|
| `phan_tich.py` | Tính toán Giả định 1, ghi `ket_qua.json`, rồi gọi `dung_trang.py` |
| `phan_tich_gd2.py` | Tính toán Giả định 2, ghi `ket_qua_gd2.json`, rồi gọi `dung_trang.py` |
| `phan_tich_gd3.py` | Tính toán Giả định 3, ghi `ket_qua_gd3.json`, rồi gọi `dung_trang.py` |
| `phan_tich_gd3_nam.py` | Giả định 3 mục (E), theo năm: ghi `ket_qua_gd3_nam.json`, rồi gọi `dung_trang.py` |
| `dung_trang.py` | Dựng `index.html` từ `giao_dien.html` và các file kết quả |
| `giao_dien.html` | Khuôn giao diện, chưa có số liệu |
| `index.html` | Trang kết quả đã nhúng sẵn số liệu. Mở trực tiếp bằng trình duyệt, không cần máy chủ |
| `ket_qua.json`, `ket_qua_gd2.json`, `ket_qua_gd3.json`, `ket_qua_gd3_nam.json` | Mọi con số của từng giả định, dạng JSON |

Chạy lại (cần `numpy`, `pandas`, `scipy`, `scikit-learn`):

```bash
python data/prepare_btc.py
python data/bai-tap-1/phan_tich.py
python data/bai-tap-1/phan_tich_gd2.py
python data/bai-tap-1/phan_tich_gd3.py
python data/bai-tap-1/phan_tich_gd3_nam.py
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

## Giả định 2: tóm tắt kết quả (dữ liệu đến 09/12/2026)

- **(A) Nghiên cứu sự kiện.** Ba đợt bán cung ngoại sinh là Mỹ bán BTC Silk Road (03/2023), Đức bán BTC (06/2024) và Mt.Gox trả nợ (07/2024).
  - CAR trung bình trong 20 ngày sau sự kiện là +3,9% (p = 0,59): không có phản ứng giá bất thường.
  - 10 ngày trước sự kiện, CAR là −9,6% (p = 0,058): thị trường phản ứng sớm với tin tức.
  - Chỉ đợt thanh lý đòn bẩy 10/10/2025 có CAR âm rõ: −33,4% sau 60 ngày (p = 0,009).
- **(B) Hotelling T².** Vectơ gồm AR, CDD, dòng ròng vào sàn và Δ BTC của ví ≥ 1.000 BTC.
  - Gộp ba đợt bán: p theo phân phối F = 0,057, nhưng p hoán vị = 0,32.
  - Dòng ròng vào sàn có tăng (t = 2,7), nghĩa là coin thực sự được chuyển lên sàn.
- **(C) Granger.** Không biến on-chain nào dẫn trước lợi suất một cách vững.
  - Kết quả duy nhất có p nhỏ (Δ tỷ trọng cung ≥ 1 năm tuổi) mất ý nghĩa sau khi winsorize.
  - Chiều ngược lại có ý nghĩa: giá → dòng vào sàn (toàn lịch sử, p = 0,001).
- **Hạn chế.** Dữ liệu ví lớn / CDD miễn phí chỉ có từ 12/2022, nên chưa nghiên cứu được ảnh hưởng lên độ dài chu kỳ. Ví lớn được tính theo địa chỉ, không theo chủ thể.

## Giả định 3: tóm tắt kết quả (dữ liệu đến 09/12/2026)

- **(A) Lãi suất Fed**: 32 lần đổi lãi suất (21 tăng, 11 giảm), 12/2015 – 09/2026. CAR trung bình của BTC từ ngày 0 đến +5 là −0,8% (p = 0,67); từ ngày 0 đến +20 là −3,6% (p = 0,27). Tăng và giảm không khác nhau. Không có phản ứng bất thường, nhiều khả năng vì thị trường đã định giá trước.
- **(B) CCA theo tuần, 2020–2026 (n = 362)**: cùng tuần ρ₁ = 0,49 (Bartlett p < 0,0001; p hoán vị 0,0005). Cặp này gồm lợi suất Nasdaq (+0,95) và USD (−0,54) ở phía vĩ mô, lợi suất BTC (+0,97) ở phía crypto. Cặp 2 (ρ₂ = 0,21, p = 0,008) nối thanh khoản Fed và lợi suất 10 năm với cung stablecoin. Khi cho vĩ mô đi trước một tuần, ρ₁ = 0,19 (p = 0,36), tức là không còn khả năng dự báo.
- **(C) Granger**: không biến vĩ mô nào dẫn trước lợi suất BTC một cách vững. Riêng Δ funding có p = 0,014, nhưng sau winsorize p = 0,051. Chiều ngược lại thì rõ hơn: giá → USDT (p < 0,001), giá → funding (p = 0,003).
- **(D) Tổ chức lớn**: USDT được in sau khi giá đã tăng (+1,3% trong 3 ngày trước), và 7 ngày sau giá không tăng hơn bình thường, nên không thấy dấu hiệu Griffin–Shams. Với ETF (dữ liệu ngày), chiều giá → dòng ETF (F = 54,4) mạnh hơn chiều dòng ETF → giá (F = 13,8). Funding cực đoan không báo trước lợi suất 7 ngày (p = 0,90).
- **Kết luận**: vĩ mô và dòng tiền chuyển động cùng BTC trong cùng tuần nhưng không dẫn trước; các “tổ chức lớn” chủ yếu đi theo giá. Thao túng không thể chứng minh hay bác bỏ bằng dữ liệu công khai, chỉ kiểm tra được các dấu vết đã biết.

### Giả định 3, mục (E): theo năm, bao trọn chu kỳ

Có 3 chu kỳ trọn từ đáy đến đáy: 18/11/2011 → 14/01/2015 → 15/12/2018 → 09/11/2022. Chu kỳ thứ tư (đỉnh 06/10/2025) chưa kết thúc. Thanh khoản toàn cầu = tổng tài sản Fed + ECB + BOJ, quy ra USD.

- **(E2) Hồi quy 12 tháng trên dữ liệu tuần chồng lấn**, p tính bằng dịch vòng ≥ 104 tuần:
  - Không biến vĩ mô nào báo trước lợi suất BTC 12 tháng tới, ở cả mẫu 2 chu kỳ, 3 chu kỳ và toàn bộ.
  - Lãi suất Fed và lợi suất 2 năm có p Newey–West dưới 0,05, nhưng p dịch từ 0,56 đến 0,70. Đây là trùng hợp giữa hai chuỗi có xu hướng chậm.
  - Cùng kỳ, chỉ USD đi cùng BTC một cách có ý nghĩa (ρ = −0,51 trên toàn bộ mẫu).
- **(E3) So sánh theo pha** (hoán vị chính xác 4 pha tăng và 4 pha giảm, 70 cách chia, p nhỏ nhất có thể là 0,029):
  - USD (p = 0,029) và Nasdaq (p = 0,029) khác biệt giữa hai loại pha. Thanh khoản toàn cầu chưa khác biệt (+8,4 so với −3,1 %/năm, p = 0,11).
  - Pha tăng 11/2022 → 10/2025 xảy ra khi thanh khoản toàn cầu giảm 6,5 %/năm.
  - Mỗi pha tăng đều chứa một lần halving, nên không tách được tác động của halving khỏi tác động của vĩ mô.
- **Tương quan có trễ:** không thấy độ trễ ổn định nào. Nhận định "BTC đi sau M2 toàn cầu 10–12 tuần" không được ủng hộ (p = 0,74 sau khi tính việc dò ±52 trễ).
- **(E4) Wavelet coherence** giữa BTC và thanh khoản toàn cầu:
  - Ở chu kỳ 2–4 năm, chỉ 10% số ô vượt ngưỡng 95%.
  - Các ô này dồn vào một vùng duy nhất, 07/2019 – 02/2023, ở chu kỳ khoảng 3 năm, tức giai đoạn bơm thanh khoản thời COVID rồi thắt chặt 2022.
- **(E5) Nasdaq 1971–2026** (khoảng 14 chu kỳ lãi suất): vĩ mô không dự báo được lợi suất 12 tháng. Quan hệ cùng kỳ với lãi suất và USD chỉ xuất hiện trong giai đoạn 2011–2026.
- **Kết luận:** dữ liệu năm không ủng hộ giả thuyết "chu kỳ BTC do vĩ mô dẫn dắt". Với chỉ 3 chu kỳ, kết luận đúng là "không đủ bằng chứng", không phải "đã bác bỏ".
