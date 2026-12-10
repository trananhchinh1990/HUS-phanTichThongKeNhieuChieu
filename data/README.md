# Dữ liệu Bitcoin on-chain cho bài tập Phân tích thống kê nhiều chiều

Dữ liệu theo ngày về giá và hoạt động trên chuỗi khối Bitcoin. Dùng để phân tích chu kỳ thị trường bằng các phương pháp nhiều chiều như ma trận hiệp phương sai, PCA và phân tích nhân tố.

## 1. Nguồn

| Mục | Thông tin |
|---|---|
| Nhà cung cấp | Coin Metrics, gói **Community** (miễn phí) |
| Giấy phép | Creative Commons, xem điều khoản Community tại <https://coinmetrics.io> |
| Tải từ | <https://github.com/coinmetrics/data> (file `csv/btc.csv`) |
| Ngày tải | 10/12/2026 |
| Dữ liệu mới nhất trong file | **23/05/2026** (repo GitHub của Coin Metrics chưa cập nhật sau ngày này) |
| SHA-256 file gốc | `06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3` |

## 2. Các file

| File | Nội dung |
|---|---|
| `raw/btc_coinmetrics.csv` | Bản gốc tải về, giữ nguyên, 32 cột, 6.351 dòng (03/01/2009 – 24/05/2026) |
| `prepare_btc.py` | Script làm sạch, chạy bằng lệnh `python data/prepare_btc.py` |
| `btc_daily.csv` | Dữ liệu theo **ngày**, 5.509 dòng, **24/04/2011 – 23/05/2026** |
| `btc_weekly.csv` | Dữ liệu gộp theo **tuần** (tuần kết thúc Chủ nhật), 786 tuần, 01/05/2011 – 17/05/2026 |
| `bai-tap-1/` | Bài tập 1: PCA, phân tích nhân tố và phân lớp pha chu kỳ trên dữ liệu tuần (xem `bai-tap-1/README.md`) |

## 3. Các biến

| Cột | Ý nghĩa | Đơn vị |
|---|---|---|
| `PriceUSD` | Giá đóng cửa của Bitcoin | USD |
| `CapMrktCurUSD` | Vốn hoá thị trường = giá × lượng cung lưu hành | USD |
| `CapMVRVCur` | **MVRV** = vốn hoá thị trường / vốn hoá thực hiện. Lớn hơn 1: người nắm giữ đang lãi trung bình. Thường cao ở đỉnh chu kỳ, thấp hơn 1 ở đáy | lần |
| `AdrActCnt` | Số địa chỉ hoạt động (gửi hoặc nhận) trong ngày | địa chỉ |
| `AdrBalCnt` | Số địa chỉ có số dư lớn hơn 0 | địa chỉ |
| `TxCnt` | Số giao dịch | giao dịch |
| `TxTfrCnt` | Số lần chuyển giá trị | lần |
| `HashRate` | Tốc độ băm trung bình của mạng | TH/s |
| `BlkCnt` | Số block đào được trong ngày | block |
| `IssTotNtv` | Lượng BTC mới phát hành, tức phần thưởng khối | BTC |
| `FeeTotNtv` | Tổng phí giao dịch | BTC |
| `SplyCur` | Tổng cung đang lưu hành | BTC |
| `FlowInExNtv` | Lượng BTC chuyển **vào** các sàn giao dịch | BTC |
| `FlowOutExNtv` | Lượng BTC rút **ra** khỏi các sàn | BTC |
| `SplyExNtv` | Lượng BTC đang nằm trên các sàn | BTC |
| `NetFlowExNtv` | *(tự tính)* `FlowInExNtv − FlowOutExNtv`. Dương: BTC đổ vào sàn, thường là áp lực bán | BTC |
| `log_return` | *(tự tính)* lợi suất log: $r_t = \ln P_t - \ln P_{t-1}$ | – |
| `chu_ky` | *(tự tính)* 0 là trước halving thứ nhất; $j$ là sau halving thứ $j$ | – |
| `ngay_sau_halving` | *(tự tính)* số ngày kể từ lần halving gần nhất. Để trống ở chu kỳ 0 | ngày |

Mốc halving được dùng: 28/11/2012, 09/07/2016, 11/05/2020, 20/04/2024.

Số ngày trong mỗi chu kỳ của `btc_daily.csv`:

| `chu_ky` | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Số ngày | 584 | 1.319 | 1.402 | 1.440 | 764 |

## 4. Cách xử lý

1. Lấy 15 cột ở trên từ file gốc.
2. Chỉ giữ những ngày mà **mọi** cột đều có số liệu. Vì vậy dữ liệu bắt đầu từ 24/04/2011, là ngày đầu tiên có số liệu dòng tiền sàn.
3. Tính `NetFlowExNtv`, `log_return`, `chu_ky`, `ngay_sau_halving`.
4. Gộp theo tuần:
   - **cộng dồn** các biến dạng lượng (giao dịch, block, phát hành, phí, dòng tiền sàn);
   - lấy giá trị **cuối tuần** cho các biến dạng mức (giá, vốn hoá, MVRV, cung, số dư sàn, `AdrBalCnt`);
   - lấy **trung bình** cho `AdrActCnt` và `HashRate`;
   - bỏ các tuần không đủ 7 ngày.

## 5. Hạn chế cần biết

- **Chưa có số liệu từ 24/05/2026 đến nay.** Muốn bổ sung, có thể tải thêm bằng Coin Metrics Community API (<https://community-api.coinmetrics.io/v4>, không cần key), hoặc dùng công cụ Data Downloader trên trang Coin Metrics.
- **Không có dữ liệu từng ví cá voi**, và cũng không có SOPR, NUPL hay HODL Waves, vì gói miễn phí không cung cấp. Các biến dòng tiền sàn và `SplyExNtv` là phần thay thế gần nhất để quan sát hành vi của nhà đầu tư lớn.
- **Dòng tiền sàn những năm đầu (2011–2014) rất nhỏ** (ví dụ `SplyExNtv` thấp nhất chỉ khoảng 0,07 BTC), vì khi đó Coin Metrics theo dõi được ít sàn. Nên cân nhắc khi so sánh giữa các chu kỳ.
- **"Địa chỉ" không đồng nghĩa với "người dùng".** Một người có thể có nhiều địa chỉ, và một địa chỉ của sàn có thể chứa tiền của rất nhiều người.
- Các biến có thang đo rất khác nhau, và nhiều biến tăng theo hàm mũ. Trước khi làm PCA, nên lấy log rồi chuẩn hoá, tức là làm việc trên ma trận tương quan $R$ thay vì $\Sigma$.

## 6. Đọc dữ liệu

```python
import pandas as pd
d = pd.read_csv("data/btc_daily.csv", parse_dates=["date"], index_col="date")
w = pd.read_csv("data/btc_weekly.csv", parse_dates=["week_end"], index_col="week_end")
```
