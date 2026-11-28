# Phân tích và dự báo nồng độ bụi mịn PM2.5 tại Hà Nội

Project môn **Nhập môn Khoa học dữ liệu** – áp dụng đầy đủ quy trình Data Science trên dữ liệu thật:
**thu thập → làm sạch → khám phá (EDA) → xây dựng đặc trưng → mô hình hoá → đánh giá → diễn giải**.

## Câu hỏi nghiên cứu
1. Nồng độ PM2.5 ở Hà Nội biến động thế nào theo mùa, theo tháng, theo giờ trong ngày?
2. Yếu tố khí tượng nào (gió, mưa, độ cao lớp biên, độ ẩm…) ảnh hưởng mạnh nhất đến PM2.5?
3. Có thể dự báo PM2.5 của **ngày mai** từ dữ liệu hôm nay không? (hồi quy)
4. Có thể cảnh báo trước một ngày "ô nhiễm" (PM2.5 > 50 µg/m³ – QCVN 05:2023/BTNMT) không? (phân loại)
5. Các khác biệt quan sát được (mùa, mưa, cuối tuần…) có ý nghĩa thống kê không? (kiểm định giả thuyết)
6. Có những "kiểu thời tiết" điển hình nào và kiểu nào gây ô nhiễm nặng nhất? (phân cụm K-Means)

## Dữ liệu
| Nguồn | Nội dung | Độ phân giải |
|---|---|---|
| [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) (mô hình CAMS) | PM2.5, PM10, CO, NO₂, SO₂, O₃ | theo giờ |
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) (ERA5) | nhiệt độ, độ ẩm, điểm sương, mưa, áp suất, mây, gió, độ cao lớp biên | theo giờ |

Vị trí: Hoàn Kiếm (21.03°N, 105.85°E). Thời gian: 01/08/2022 – 31/10/2026 (~37.000 bản ghi/giờ → 1.545 ngày). Miễn phí, không cần API key.

## Cấu trúc
```
├── src/
│   ├── collect_data.py   # B1: gọi API, lưu data/raw/
│   ├── preprocess.py     # B2: ghép bảng, xử lý thiếu/ngoại lai, tổng hợp ngày, tạo đặc trưng
│   ├── eda.py            # B3: thống kê mô tả + 7 biểu đồ
│   ├── stats_tests.py    # B3b: kiểm định giả thuyết (Kruskal–Wallis, Mann–Whitney, χ², Spearman)
│   ├── clustering.py     # B3c: K-Means + PCA – phân cụm kiểu thời tiết
│   ├── train.py          # B4: hồi quy + phân loại, tinh chỉnh, đánh giá, độ quan trọng đặc trưng
│   ├── live.py           # lấy dữ liệu mới nhất để dự báo ngày mai
│   └── export_dashboard.py # B5: xuất dữ liệu cho dashboard
├── dashboard/                   # ★ Web Dashboard (mở index.html là chạy)
│   ├── index.html               #   file HTML độc lập (React + Tailwind + Recharts đã nhúng sẵn)
│   └── data.js                  #   dữ liệu + dự báo, sinh bởi src/export_dashboard.py
├── dashboard-src/               # mã nguồn React của dashboard (Vite)
├── notebooks/PM25_HaNoi.ipynb   # notebook trình bày (đã chạy sẵn)
├── data/raw, data/processed     # dữ liệu
├── figures/                     # 16 biểu đồ
├── models/                      # mô hình tốt nhất (.joblib)
├── report/                      # BaoCao.md + log, bảng kết quả
├── requirements.txt
└── run_all.sh
```

## Cách chạy
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run_all.sh            # hoặc chạy từng file trong src/ theo thứ tự
```

## Web Dashboard
**Mở ngay:** nháy đúp `dashboard/index.html` (chạy offline, không cần cài gì).

**Cập nhật dự báo mới nhất** (cần mạng):
```bash
python src/export_dashboard.py
```

**Sửa giao diện** (cần Node.js):
```bash
cd dashboard-src && npm install && npm run build   # build ra dashboard/index.html
```

Công nghệ: React 18 · Tailwind CSS v4 · Recharts · Lucide Icons · Vite (đóng gói thành 1 file HTML).

| Khối | Nội dung |
|---|---|
| Thẻ KPI | PM2.5 trung bình, % ngày vượt QCVN, ngày ô nhiễm nhất, sai số mô hình (hiệu ứng hover) |
| Diễn biến PM2.5 | Biểu đồ vùng + trung bình 30 ngày, bộ lọc nhanh **1 năm / 2 năm / Toàn bộ** |
| Dự báo ngày mai | PM2.5 dự báo, mức VN_AQI, vòng xác suất vượt QCVN, 14 ngày gần nhất, thời tiết hôm nay |
| EDA | Theo tháng, chu kỳ trong ngày, theo mùa, tương quan Spearman |
| Mô hình | Bảng so sánh (Hồi quy / Phân loại), độ quan trọng đặc trưng, dự báo vs thực tế có thanh zoom |
| Ngưỡng cảnh báo | Thanh trượt ngưỡng → ma trận nhầm lẫn & Precision/Recall cập nhật tức thì |
| Quy trình | Timeline ngang 5 bước |
| Dark / Light | Nút chuyển ở góc phải, ghi nhớ lựa chọn |

## Kết quả chính
**Kiểm định giả thuyết** (α = 0,05): mùa (Kruskal–Wallis p = 4·10⁻⁷), mưa (p = 2·10⁻¹⁷), gió (Spearman ρ = −0,50) ảnh hưởng có ý nghĩa tới PM2.5; cuối tuần **không** (p = 0,13).

**Phân cụm K-Means (k = 4) trên 10 biến khí tượng:**
| Kiểu thời tiết | PM2.5 TB | % ngày vượt QCVN |
|---|---|---|
| Hanh khô, lặng gió | 62,6 | 71% |
| Nóng ẩm, mưa nhiều | 46,7 | 35% |
| Gió Nam, ấm | 38,4 | 18% |
| Gió mùa Đông Bắc | 31,9 | 12% |

**Dự báo** (tập test 01/07/2025 – 30/10/2026, 487 ngày). A = dữ liệu đến hôm nay, B = A + thời tiết ngày mai:
| Hồi quy | MAE | RMSE | R² |
|---|---|---|---|
| Baseline (ngày mai = hôm nay) | 13,06 | 17,23 | 0,31 |
| Gradient Boosting – A | 10,80 | 14,40 | 0,52 |
| **Gradient Boosting – B** | **8,06** | **10,90** | **0,73** |

| Phân loại (> 50 µg/m³) | Accuracy | Recall | F1 | ROC-AUC |
|---|---|---|---|---|
| Baseline | 0,754 | 0,704 | 0,704 | – |
| Logistic Regression – A | 0,776 | 0,837 | 0,757 | 0,852 |
| **Logistic Regression – B** | **0,832** | **0,882** | **0,814** | **0,919** |
