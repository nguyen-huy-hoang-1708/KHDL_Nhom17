# BÁO CÁO PROJECT – NHẬP MÔN KHOA HỌC DỮ LIỆU
## Phân tích và dự báo nồng độ bụi mịn PM2.5 tại Hà Nội

**Sinh viên / Nhóm:** ……………… **MSSV:** ……………… **GVHD:** ………………

---

## 1. Giới thiệu
Ô nhiễm không khí, đặc biệt là bụi mịn PM2.5 (đường kính ≤ 2,5 µm), là vấn đề môi trường nghiêm trọng tại Hà Nội. PM2.5 có thể đi sâu vào phổi và máu, liên quan tới bệnh hô hấp và tim mạch. Việc hiểu được quy luật biến động và dự báo trước mức ô nhiễm giúp người dân chủ động phòng tránh.

**Mục tiêu:**
- Thu thập và làm sạch dữ liệu chất lượng không khí + khí tượng Hà Nội trong hơn 4 năm.
- Phân tích khám phá để tìm quy luật theo thời gian và mối quan hệ với thời tiết.
- Kiểm định giả thuyết thống kê để xác nhận các khác biệt quan sát được; phân cụm các kiểu thời tiết bằng K-Means.
- Xây dựng mô hình dự báo PM2.5 ngày hôm sau (hồi quy) và cảnh báo ngày vượt quy chuẩn (phân loại).

## 2. Dữ liệu
### 2.1. Nguồn và phương pháp thu thập
- Open-Meteo Air Quality API (mô hình CAMS của Copernicus) – 6 chất ô nhiễm theo giờ.
- Open-Meteo Historical Weather API (tái phân tích ERA5) – 9 biến khí tượng theo giờ.
- Thu thập bằng `requests` (script `src/collect_data.py`), chia theo từng năm, có cơ chế thử lại.
- Phạm vi: 01/08/2022 – 31/10/2026, 37.272 bản ghi/giờ mỗi bảng.

### 2.2. Mô tả biến
| Biến | Ý nghĩa | Đơn vị |
|---|---|---|
| pm2_5, pm10 | Bụi mịn, bụi thô | µg/m³ |
| co, no2, so2, o3 | Khí ô nhiễm | µg/m³ |
| temp, dew_point | Nhiệt độ, điểm sương | °C |
| humidity | Độ ẩm tương đối | % |
| precipitation | Lượng mưa | mm |
| pressure | Áp suất bề mặt | hPa |
| cloud_cover | Độ che phủ mây | % |
| wind_speed, wind_dir | Tốc độ, hướng gió ở 10 m | km/h, độ |
| blh | Độ cao lớp biên khí quyển | m |

## 3. Tiền xử lý dữ liệu
(chi tiết: `report/preprocess_log.txt`)
1. **Ghép bảng** theo cột thời gian (inner join) → 37.272 dòng, không có dòng trùng lặp.
2. **Giá trị thiếu:** các chất ô nhiễm thiếu 0,21%; `blh` thiếu 11,72%. Xử lý: nội suy tuyến tính theo thời gian cho khoảng trống ≤ 6 giờ; khoảng trống dài hơn điền bằng trung bình cùng (tháng, giờ).
3. **Ngoại lai:** dùng ngưỡng Q3 + 3·IQR (nới rộng so với 1,5·IQR để giữ lại các đợt ô nhiễm thật). Ví dụ PM2.5: 289 giá trị > 147,7 µg/m³ bị kẹp lại.
4. **Tổng hợp theo ngày:** lấy trung bình (mưa lấy tổng); gió được đổi sang hai thành phần vector u, v trước khi lấy trung bình (vì không thể lấy trung bình trực tiếp hướng gió 350° và 10°).
5. **Xây dựng đặc trưng:**
   - Thời gian: tháng (mã hoá sin/cos), thứ trong tuần, cuối tuần, mùa.
   - Biến trễ PM2.5: lag 1, 2, 3, 7 ngày; trung bình trượt 3 và 7 ngày; chênh lệch so với hôm qua.
   - Biến khác: PM2.5 cực đại trong ngày, biên độ nhiệt, BLH nhỏ nhất, tổng mưa 3 ngày.
   - Thời tiết ngày mai (9 biến, hậu tố `_next`): dùng cho kịch bản B ở mục 5.
6. **Biến mục tiêu:** `target_pm25_next` = PM2.5 trung bình ngày hôm sau; `target_polluted_next` = 1 nếu giá trị đó > 50 µg/m³ (QCVN 05:2023/BTNMT).

Kết quả: bảng 1.545 ngày × 44 cột; 33,9% số ngày bị xếp là "ô nhiễm".

## 4. Phân tích khám phá (EDA)
(chi tiết: `report/eda_summary.txt`, hình trong `figures/`)

- **Hình 1 – Chuỗi thời gian:** PM2.5 trung bình ngày 45,2 µg/m³ – gần ngưỡng 50 của QCVN và gấp 3 lần khuyến nghị 15 µg/m³ của WHO.
- **Hình 2 – Phân phối:** lệch phải (skewness = 0,98): đa số ngày ở mức 30–56 µg/m³ nhưng có đuôi dài các đợt ô nhiễm nặng (tối đa 128 µg/m³). Tỉ lệ ngày vượt chuẩn cao nhất vào mùa Xuân (43,9%) và Đông (39,6%), thấp nhất mùa Hè (26,7%).
- **Hình 3 – Theo tháng / giờ:** cao nhất tháng 4 (57,6) và tháng 1 (53,2). Trong ngày, PM2.5 thấp nhất lúc 11–15h (lớp biên phát triển, không khí xáo trộn mạnh) và cao nhất 19–22h (giờ tan tầm + lớp biên thấp về đêm). Mùa khô có thêm đỉnh nhỏ lúc 7h (giờ cao điểm sáng).
- **Hình 4 – Heatmap năm × tháng:** cho phép so sánh xu hướng giữa các năm.
- **Hình 5 – Tương quan Spearman:**
  - Tương quan âm mạnh nhất: **tốc độ gió (−0,61)**, mây (−0,32), **độ cao lớp biên (−0,31)**, mưa (−0,27) → gió và mưa giúp phát tán, rửa trôi bụi.
  - Tương quan dương mạnh với PM10 (0,91), CO (0,68), NO₂ (0,68), SO₂ (0,67) → cùng nguồn phát thải (giao thông, đốt nhiên liệu).
- **Hình 6 – PM2.5 vs thời tiết:** xác nhận trực quan các mối quan hệ trên.
- **Hình 7 – Tự tương quan:** lag-1 = 0,67, lag-2 = 0,37, giảm nhanh sau 3 ngày → PM2.5 có "quán tính" ngắn hạn, lý giải việc dùng biến trễ 1–3 ngày.

### 4.1. Kiểm định giả thuyết thống kê
(chi tiết: `src/stats_tests.py`, `report/stats_tests.txt`, Hình 13)

**Kiểm tra giả định:** Shapiro–Wilk cho thấy PM2.5 không tuân theo phân phối chuẩn (W = 0,927, p ≈ 7·10⁻¹⁵, skewness 0,98). Levene cho thấy phương sai giữa các mùa không đồng nhất (p ≈ 6·10⁻¹⁴). Vì vậy nhóm ưu tiên **kiểm định phi tham số**, đồng thời báo cáo kiểm định tham số để đối chiếu. Mức ý nghĩa α = 0,05.

| | Câu hỏi | Kiểm định | Kết quả | Độ lớn hiệu ứng | Kết luận |
|---|---|---|---|---|---|
| H1 | PM2.5 khác nhau giữa 4 mùa? | Kruskal–Wallis (ANOVA đối chiếu) | H = 32,6; p = 4·10⁻⁷ | ε² = 0,019 (nhỏ) | Bác bỏ H0 |
| H2 | Cuối tuần ít bụi hơn ngày thường? | Mann–Whitney U một phía | 44,3 vs 45,6; p = 0,125 | Cliff's δ = −0,04 | **Chưa đủ cơ sở bác bỏ H0** |
| H3 | Ngày mưa (≥ 1 mm) ít bụi hơn? | Mann–Whitney U một phía | 40,2 vs 49,5; p = 2·10⁻¹⁷ | δ = −0,25 (nhỏ) | Bác bỏ H0 |
| H4 | Gió mạnh hôm nay → PM2.5 ngày mai thấp? | Tương quan Spearman | ρ = −0,50; p ≈ 8·10⁻¹⁰¹ | ρ = −0,50 (vừa–mạnh) | Bác bỏ H0 |
| H5 | Tỉ lệ ngày vượt QCVN phụ thuộc mùa? | Chi-bình phương độc lập | χ² = 28,5; p = 3·10⁻⁶ | Cramér V = 0,14 | Bác bỏ H0 |

**Hậu kiểm H1** (Mann–Whitney từng cặp, hiệu chỉnh Bonferroni): mùa Xuân (trung vị 47,2) cao hơn có ý nghĩa so với Hè (39,5) và Thu (39,1). Các cặp còn lại không khác biệt.

**Nhận xét:**
- Mưa và gió là hai yếu tố làm giảm bụi rõ rệt nhất, khớp với kết quả tương quan ở EDA.
- Khác biệt giữa các mùa có ý nghĩa thống kê nhưng **độ lớn hiệu ứng nhỏ**. p-value nhỏ chủ yếu do cỡ mẫu lớn (1.545 ngày), nên cần đọc kèm độ lớn hiệu ứng.
- H2 không có ý nghĩa: dữ liệu CAMS là dữ liệu mô hình, dùng kiểm kê phát thải trung bình nên khó phản ánh nhịp giao thông theo ngày trong tuần. Đây là một hạn chế của nguồn dữ liệu.

### 4.2. Phân cụm kiểu thời tiết (K-Means + PCA)
(chi tiết: `src/clustering.py`, `report/clustering.txt`, Hình 14–16)

**Mục tiêu:** tìm các "kiểu thời tiết" điển hình bằng học không giám sát, rồi xem kiểu nào gây ô nhiễm. Chỉ dùng **10 biến khí tượng**: nhiệt độ, độ ẩm, mưa, áp suất, mây, tốc độ gió, gió u/v, lớp biên, biên độ nhiệt. PM2.5 **không** tham gia phân cụm mà chỉ dùng để đánh giá sau, tránh việc tự xác nhận kết quả.

**Quy trình:** chuẩn hoá z-score → K-Means với k = 2…8 (n_init = 20) → chọn k bằng Elbow + Silhouette. Trong khoảng k = 3–6 (dễ diễn giải), k = 4 có silhouette cao nhất (0,22). Sau đó chiếu PCA 2D để trực quan: PC1 (30%) chủ yếu là trục nóng ẩm ↔ áp suất cao; PC2 (21%) là trục biên độ nhiệt và gió Nam ↔ mây.

| Kiểu thời tiết | Số ngày | Tháng điển hình | PM2.5 TB | % ngày vượt QCVN | Đặc điểm |
|---|---|---|---|---|---|
| **Hanh khô, lặng gió** | 322 | T10, T11, T1 | **62,6** | **71%** | lạnh, khô, gần như không mưa, gió yếu, biên độ nhiệt lớn |
| Nóng ẩm, mưa nhiều | 516 | T7, T8, T9 | 46,7 | 35% | nóng, rất ẩm, mưa lớn nhưng lớp biên thấp |
| Gió Nam, ấm | 473 | T3, T4, T5 | 38,4 | 18% | ấm, gió Nam mạnh, lớp biên cao |
| Gió mùa Đông Bắc | 234 | T12, T1, T10 | 31,9 | 12% | lạnh, khô, gió Bắc mạnh, lớp biên cao nhất |

Kruskal–Wallis cho thấy PM2.5 khác biệt rất rõ giữa các cụm (H = 410, p ≈ 10⁻⁸⁸), mạnh hơn nhiều so với cách chia theo mùa (H = 32,6). Như vậy **kiểu thời tiết giải thích ô nhiễm tốt hơn mùa trong năm**. Cùng là mùa đông nhưng ngày *hanh khô, lặng gió* có tỉ lệ ô nhiễm gấp 6 lần ngày có *gió mùa Đông Bắc* tràn về.

## 5. Mô hình hoá
### 5.1. Thiết lập thực nghiệm
- **Chia dữ liệu theo thời gian** (không xáo trộn, tránh rò rỉ tương lai): train 08/2022 – 06/2025 (1.058 ngày), test 07/2025 – 10/2026 (487 ngày).
- **Tinh chỉnh siêu tham số:** GridSearchCV với `TimeSeriesSplit(5)` trên tập train.
- **Baseline:** "persistence" – dự báo ngày mai bằng giá trị hôm nay.
- **Mô hình:** Ridge / Logistic Regression (tuyến tính, có chuẩn hoá), Random Forest, Histogram Gradient Boosting. Bài toán phân loại dùng `class_weight="balanced"` do mất cân bằng nhãn (34% / 66%).
- **Độ đo:** hồi quy – MAE, RMSE, R²; phân loại – Accuracy, Precision, Recall, F1, ROC-AUC.
- **Hai kịch bản đặc trưng:**
  - **A** (32 đặc trưng): chỉ dùng dữ liệu đến hết hôm nay.
  - **B** (41 đặc trưng): A + **thời tiết ngày mai** (9 biến có hậu tố `_next`). Trong thực tế, bản tin dự báo thời tiết luôn có trước 1 ngày nên các đặc trưng này dùng được khi triển khai. Khi huấn luyện, nhóm dùng số liệu ERA5 thực đo của ngày hôm sau, tức là giả định dự báo thời tiết hoàn hảo. Vì vậy kết quả B là **cận trên** của độ chính xác thực tế.

### 5.2. So sánh hai kịch bản (Hình 12)
| Kịch bản | Mô hình | MAE | RMSE | R² | F1 (phân loại) | ROC-AUC |
|---|---|---|---|---|---|---|
| A | Tuyến tính | 11,37 | 14,62 | 0,505 | 0,757 | 0,852 |
| A | Random Forest | 10,86 | 14,39 | 0,520 | 0,746 | 0,847 |
| A | Gradient Boosting | 10,80 | 14,40 | 0,520 | 0,756 | 0,848 |
| B | Tuyến tính | 8,99 | 11,76 | 0,680 | **0,814** | **0,919** |
| B | Random Forest | 8,13 | 11,02 | 0,719 | 0,803 | 0,900 |
| B | **Gradient Boosting** | **8,06** | **10,90** | **0,725** | 0,788 | 0,906 |

Thêm thời tiết ngày mai giúp **R² tăng từ 0,52 lên 0,73** và **MAE giảm 25%** (10,80 → 8,06). Kết quả này khớp với kiểm định H4 và phần phân cụm: điều kiện khí tượng (đặc biệt là gió) của chính ngày cần dự báo quyết định phần lớn mức ô nhiễm. Kịch bản B được chọn làm mô hình triển khai.

### 5.3. Kết quả hồi quy – kịch bản B
| Mô hình | MAE | RMSE | R² |
|---|---|---|---|
| Baseline (ngày mai = hôm nay) | 13,06 | 17,23 | 0,313 |
| Ridge Regression | 8,99 | 11,76 | 0,680 |
| Random Forest | 8,13 | 11,02 | 0,719 |
| **Gradient Boosting** | **8,06** | **10,90** | **0,725** |

Mô hình tốt nhất giảm MAE **38%** so với baseline. Hình 8–9 cho thấy mô hình bắt đúng xu hướng nhưng vẫn thường dự báo thấp các đỉnh ô nhiễm đột biến.

### 5.4. Kết quả phân loại – kịch bản B
| Mô hình | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Baseline | 0,754 | 0,704 | 0,704 | 0,704 | – |
| **Logistic Regression** | **0,832** | 0,755 | **0,882** | **0,814** | **0,919** |
| Random Forest | 0,830 | 0,775 | 0,833 | 0,803 | 0,900 |
| Gradient Boosting | 0,815 | 0,756 | 0,823 | 0,788 | 0,906 |

Với bài toán cảnh báo, **Recall** quan trọng hơn vì bỏ sót ngày ô nhiễm nguy hiểm hơn báo nhầm. Logistic Regression phát hiện được **88%** số ngày ô nhiễm (ROC-AUC 0,92). Mô hình tuyến tính đơn giản tốt ngang, thậm chí hơn, các mô hình phức tạp ở bài toán này.

### 5.5. Diễn giải mô hình (Hình 10)
Theo permutation importance, đặc trưng quan trọng nhất **vượt xa các đặc trưng còn lại** là **tốc độ gió ngày mai**. Tiếp theo là PM2.5 cực đại và trung bình hôm nay (quán tính ngắn hạn), mùa (month_sin) và hướng gió Bắc–Nam của ngày mai và hôm nay. Kết quả này thống nhất với EDA, kiểm định H4 và phân cụm: **gió là yếu tố khí tượng chi phối nồng độ PM2.5 ở Hà Nội.**

## 6. Triển khai: Web Dashboard
Nhóm xây dựng dashboard web theo phong cách **Bento Grid** bằng **React + Tailwind CSS + Recharts + Lucide Icons**, đóng gói bằng Vite thành **một file HTML độc lập** (`dashboard/index.html`), mở trực tiếp bằng trình duyệt, không cần máy chủ hay kết nối mạng.

**Kiến trúc:** Python (`src/export_dashboard.py`) tính toán toàn bộ số liệu, chạy mô hình trên tập test và lấy dữ liệu thời gian thực từ Open-Meteo, **kèm bản tin dự báo thời tiết ngày mai**, để dự báo PM2.5 ngày mai (`src/live.py`, dùng đúng các hàm tạo đặc trưng lúc huấn luyện), rồi ghi ra `dashboard/data.js`. Giao diện chỉ đọc file này nên có thể cập nhật dự báo mà không cần build lại.

**Các khối chính:**
1. Thẻ KPI: PM2.5 trung bình, tỉ lệ ngày vượt QCVN, ngày ô nhiễm nhất, sai số mô hình.
2. Diễn biến PM2.5 với bộ lọc nhanh 1 năm / 2 năm / toàn bộ.
3. Thẻ dự báo ngày mai: giá trị dự báo, mức VN_AQI, xác suất vượt QCVN, khuyến nghị sức khoẻ.
4. EDA: theo tháng, chu kỳ ngày, theo mùa, tương quan; bảng kiểm định giả thuyết; biểu đồ PCA các kiểu thời tiết và hồ sơ từng cụm.
5. Mô hình: so sánh, độ quan trọng đặc trưng, dự báo vs thực tế (có thanh zoom).
6. Ngưỡng cảnh báo tương tác: minh hoạ đánh đổi Precision–Recall.
7. Timeline quy trình 5 bước; hỗ trợ chế độ sáng/tối.

## 7. Thảo luận và hạn chế
- Dữ liệu PM2.5 là **dữ liệu mô hình (CAMS)** chứ không phải số đo trạm quan trắc; độ phân giải ~40 km nên không phản ánh khác biệt giữa các quận và có thể làm "phẳng" chu kỳ mùa so với số đo thực tế.
- Kịch bản B được huấn luyện với thời tiết ngày mai *thực đo*; khi triển khai, dự báo thời tiết có sai số nên độ chính xác thực tế sẽ thấp hơn một chút so với kết quả trên tập test.
- Phân cụm K-Means giả định cụm có dạng cầu; silhouette ≈ 0,22 cho thấy ranh giới giữa các kiểu thời tiết không thật sự tách bạch (thời tiết chuyển tiếp liên tục).
- R² ≈ 0,73: vẫn còn biến động do các yếu tố chưa có trong dữ liệu (đốt rơm rạ, sự kiện, phát thải công nghiệp, vận chuyển ô nhiễm xuyên biên giới).

## 8. Hướng phát triển
- Bổ sung số đo trạm thực tế (OpenAQ, IQAir, Sở TN&MT Hà Nội) và so sánh với CAMS.
- Thêm biến dự báo thời tiết, dữ liệu cháy (NASA FIRMS), mật độ giao thông.
- Thử mô hình chuỗi thời gian (SARIMAX, Prophet, LSTM) và dự báo nhiều ngày.
- Đánh giá lại kịch bản B bằng dự báo thời tiết lưu trữ (Open-Meteo Historical Forecast API) thay cho số liệu thực đo.
- Đưa dashboard lên GitHub Pages/Vercel và tự động cập nhật dự báo hằng ngày.

## 9. Kết luận
Project đã thực hiện trọn vẹn quy trình Khoa học dữ liệu trên hơn 4 năm dữ liệu thực tế của Hà Nội, kết hợp **thống kê mô tả, thống kê suy luận, học không giám sát và học có giám sát**:
- **EDA:** PM2.5 trung bình 45 µg/m³, gấp 3 lần khuyến nghị WHO. Bụi có chu kỳ ngày rõ: cao nhất 19–22h, thấp nhất buổi trưa.
- **Kiểm định giả thuyết:** mưa, gió và mùa ảnh hưởng có ý nghĩa thống kê tới PM2.5; ngày cuối tuần thì không.
- **Phân cụm:** tìm được 4 kiểu thời tiết. Kiểu *hanh khô, lặng gió* có 71% số ngày vượt QCVN, còn *gió mùa Đông Bắc* chỉ 12%. Kiểu thời tiết giải thích ô nhiễm tốt hơn mùa trong năm.
- **Dự báo:** khi thêm dự báo thời tiết ngày mai, mô hình Gradient Boosting đạt MAE 8,1 µg/m³ (R² = 0,73), giảm 38% sai số so với baseline. Mô hình phân loại phát hiện được 88% số ngày vượt quy chuẩn.
- **Triển khai:** web dashboard tương tác, tự cập nhật dự báo theo bản tin thời tiết mới nhất.

## Tài liệu tham khảo
1. Open-Meteo – Air Quality API & Historical Weather API. https://open-meteo.com
2. Copernicus Atmosphere Monitoring Service (CAMS). https://atmosphere.copernicus.eu
3. Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Q. J. R. Meteorol. Soc.*
4. Bộ TN&MT (2023). QCVN 05:2023/BTNMT – Quy chuẩn kỹ thuật quốc gia về chất lượng không khí.
5. WHO (2021). WHO global air quality guidelines.
6. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR* 12.
