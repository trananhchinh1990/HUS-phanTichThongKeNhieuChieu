# Bảng sự kiện cú sốc cung / cú sốc nhân quả của Bitcoin

`su_kien.csv` liệt kê các sự kiện lớn có thể gây cú sốc cung, dùng cho phân tích nghiên cứu sự kiện (event study).

| Cột | Ý nghĩa |
|---|---|
| `ma` | Mã ngắn của sự kiện |
| `ngay_bat_dau`, `ngay_ket_thuc` | Khoảng thời gian diễn ra (UTC, theo nguồn) |
| `loai` | Nhóm sự kiện: `chinh_phu_ban` (chính phủ bán coin tịch thu), `tra_no` (trả nợ cho chủ nợ), `bat_buoc_ban` (bán để cứu dự án), `sap_san` (sàn sụp/bị hack), `quan_ly` (quyết định quản lý), `vi_mo` (cú sốc vĩ mô), `thanh_ly` (thanh lý đòn bẩy), `cung_theo_lich` (halving) |
| `luong_btc` | Lượng BTC liên quan nếu có; dấu `~` là ước tính |
| `muc_ngoai_sinh` | Mức độ sự kiện độc lập với diễn biến giá ngay trước đó: `cao` (lịch toà án, luật, giao thức, vĩ mô), `trung_binh`, `thap` (bán do chính khủng hoảng crypto gây ra) |
| `da_doi_chieu` | `co` = đã đối chiếu với nguồn ở cột `nguon`; `giao_thuc` = suy ra từ quy tắc giao thức; `can_doi_chieu` = chưa đối chiếu, chưa dùng làm kết luận |
| `nguon` | Đường dẫn nguồn, phân cách bằng ` ; ` |
| `ghi_chu` | Giải thích thêm |

Ý tưởng sử dụng: các sự kiện có `muc_ngoai_sinh = cao` (ví dụ chính phủ Đức bán vì luật tố tụng, Mt.Gox trả nợ theo lịch toà án) giống một "thí nghiệm tự nhiên", vì thời điểm bán không do người bán chọn theo giá. Nhờ vậy, so sánh trước/sau sự kiện ít bị nhiễu ngược chiều (giá → hành vi) hơn.
