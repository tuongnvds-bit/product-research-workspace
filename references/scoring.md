# Công thức chấm điểm

Hai thang điểm độc lập: **/25** cho thị trường (Go/No-Go) và **/100** cho từng sản phẩm đối thủ.

---

## A. Thang /25 — Go / No-Go thị trường

5 tiêu chí × 1–5 điểm = tối đa 25.

| # | Tiêu chí | 1–2 điểm | 3 điểm | 4–5 điểm |
|---|---|---|---|---|
| 1 | **Xu hướng** (Google Trends) | Giảm mạnh hoặc trend ảo 1 đỉnh rồi tắt | Đi ngang ổn định hoặc mùa vụ ngắn (<2 tháng) | Tăng đều nhiều năm, hoặc có cụm Breakout |
| 2 | **Nhu cầu & ý định mua** (Keyword Planner) | <100 tìm/tháng, không có bid | 100–1K/tháng, có bid nhưng thấp | >1K/tháng, YoY dương, bid rõ ràng |
| 3 | **Mức độ cạnh tranh** (SERP + Ads Transparency) | 100% sàn lớn giữ Top 10, hoặc đối thủ phá giá sát sàn | Có shop độc lập nhưng thị trường đã đông | 3–5 shop độc lập chạy ads đều nhưng landing page/thông điệp còn sơ sài |
| 4 | **Không gian giá** (Google Shopping) | Giá quá thấp, không gánh được ads + ship | Tầm trung, phải bundle để tăng AOV | Mặt bằng dày, chênh rõ giữa hàng rẻ và hàng thương hiệu |
| 5 | **Nỗi đau & góc bán** (PAA/Reddit/YouTube) | Vấn đề mờ nhạt, không cấp thiết | Nhu cầu thật nhưng sản phẩm hiện tại đã tốt | Khách phàn nàn rõ về lỗi sản phẩm cũ, sẵn sàng trả tiền ngay |

**Kết luận:** `20–25` → **GO** · `15–19` → **CÂN NHẮC** · `<15` → **NO-GO**.

### 5 Red Flags — gặp 1 là dừng

1. Trends 5 năm chỉ 1 đỉnh duy nhất rồi giảm liên tục.
2. Không có thẻ Google Shopping **và** không đối thủ nào chạy ads trên Ads Transparency.
3. Sản phẩm dễ vi phạm chính sách ads hoặc cần giấy phép y tế/pháp lý phức tạp.
4. Cộng đồng đánh giá "vô dụng/lừa đảo" ở **công năng cốt lõi** (không phải lỗi lẻ của 1 shop).
5. Giá phổ biến quá thấp so với chi phí vận hành bán online.

---

## B. Thang /100 — Điểm sản phẩm đối thủ

Mục tiêu: xếp hạng 100 sản phẩm theo **độ bền vững của hoạt động quảng cáo**, không phải theo doanh thu (không có dữ liệu đó).

### B.1. Bốn chỉ số thô (đo từ Meta Ad Library)

| Ký hiệu | Ý nghĩa | Cách tính |
|---|---|---|
| `active_ads` | Số ad **đang Active** | đếm `status == Active` |
| `avg_days` | **Trung bình số ngày chạy** của toàn bộ ad | Active: `today − start`; Inactive: `end − start` |
| `max_days` | Tuổi ad già nhất | `today − min(start)` trên cả active + inactive |
| `n90` | Số creative chạy **>90 ngày** | đếm ad có running_days > 90 |

`running_days` của một ad = số ngày nó thực sự chạy:

```
Active   : today - start_date
Inactive : end_date - start_date
```

### B.2. Chuẩn hoá bằng percentile (phần "so sánh")

Mỗi chỉ số được chuyển thành **percentile rank trong đúng cohort 100 sản phẩm** (0–100), dùng midrank:

```
P(x) = 100 × (count_below + 0.5 × count_equal) / N
```

Đây là lý do điểm là **tương đối**: cùng một sản phẩm có thể 92/100 ở ngách yếu và 55/100 ở ngách mạnh. Điều đó đúng với mục đích — ta cần biết **sản phẩm nào mạnh nhất trong ngách đang xét**, không cần so sánh chéo ngách.

### B.3. Trọng số (phần "tính trung bình")

```
Điểm = 0.40 × P(n90)
     + 0.30 × P(avg_days)
     + 0.20 × P(active_ads)
     + 0.10 × P(max_days)
```

| Trọng số | Vì sao |
|---|---|
| `n90` — 40% | Ad sống >90 ngày là bằng chứng mạnh nhất: đốt tiền 3 tháng mà vẫn giữ = có lãi. SOP yêu cầu ưu tiên cao nhất cho chỉ số này. |
| `avg_days` — 30% | Độ bền trung bình — phản ánh cả sản phẩm mới đang scale lẫn sản phẩm cũ ổn định. |
| `active_ads` — 20% | Quy mô đang chạy hiện tại — phản ánh mức độ đầu tư ngay lúc quét. |
| `max_days` — 10% | Tuổi sản phẩm — sản phẩm sống 2 năm khác sản phẩm sống 4 tháng. |

Đổi trọng số được: `score.py --weights n90=0.4,avg_days=0.3,active_ads=0.2,max_days=0.1`.

### B.4. Phân loại sản phẩm (cột K — index 10 trong tab 4)

Dựa trên **ngày chạy ad sớm nhất** (`min(start)` trên cả active + inactive):

| Tuổi | Phân loại | Màu |
|---|---|---|
| ≤ 30 ngày | `Sản phẩm mới` | `#DCFCE7` xanh lá nhạt |
| 30–90 ngày | `Sản phẩm mới lớn` | `#FEF3C7` vàng nhạt |
| > 90 ngày | `Sản phẩm cũ` | `#FEE2E2` đỏ nhạt |

### B.5. Điều kiện lọc vào Top 100 (bắt buộc, thỏa ĐỒNG THỜI)

1. `active_ads > 3` (từ 4 ad đang chạy trở lên)
2. `n1_7 + n8_30 > 0` — có ít nhất 1 ad đang chạy trong 30 ngày gần nhất
3. `n30_60 + n60_90 + n90 > 0` — có ít nhất 1 ad đã chạy quá 30 ngày

Sản phẩm không đạt bị loại khỏi Top 100 nhưng vẫn ghi vào `products.json` để truy vết.

---

## C. Phân loại Search Intent (Phase 1)

| Nhóm | Dấu hiệu | Mức ưu tiên |
|---|---|---|
| Transactional | buy, price, discount, best, thông số cụ thể | **P1** |
| Commercial | review, vs, comparison, worth it | **P1 / P2** |
| Problem-aware | triệu chứng, nỗi đau, chưa nhắc tên sản phẩm | **P2** |
| Informational / Negative | DIY, free, used, repair, manual | **Loại trừ** |

Đầu ra Phase 1: **15–25 keyword P1 tiếng Anh**.
