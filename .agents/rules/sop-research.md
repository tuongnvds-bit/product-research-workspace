---
description: Quy trình chuẩn (SOP) nghiên cứu sản phẩm & ngành hàng mới tại thị trường Hoa Kỳ (1-6 tháng gần nhất, tiếng Anh) và khai thác 100 sản phẩm trên Meta Ad Library (US + kiểm tra chéo Tây Ban Nha).
---

# SOP Nghiên Cứu Sản Phẩm & Ngành Hàng Mới

Khi người dùng yêu cầu nghiên cứu một từ khóa sản phẩm hoặc ngành hàng trong workspace này, **BẮT BUỘC** tuân thủ skill `.agents/skills/product-research/SKILL.md` và các quy tắc dưới đây:

## 1. Phạm vi Research Keyword trên Google
- **Thị trường mục tiêu:** Hoa Kỳ (`gl=us`).
- **Ngôn ngữ:** **Chỉ sử dụng keyword bằng tiếng Anh (`hl=en`)**.
- **Khung thời gian:** Tập trung **từ 6 tháng đến 1 tháng gần nhất** (kiểm tra xu hướng 6 tháng và 1 tháng gần nhất trên Google Trends, dữ liệu tìm kiếm gần nhất trên Keyword Planner, kết hợp khung 5 năm trong SOP gốc để loại trend ảo).

## 2. Phân loại Search Intent & Chọn lọc bộ P1
- `Transactional` (mua, price, discount, best, thông số cụ thể) → **P1**
- `Commercial` (review, vs, comparison, worth it) → **P1 / P2**
- `Problem-aware` (nỗi đau / triệu chứng) → **P2**
- `Informational / Negative` (DIY, free, used, repair, manual) → **Loại trừ**
- **Đầu ra bắt buộc:** Chốt **15–25 từ khóa `P1` tiếng Anh** sắc nhất để đưa sang Meta Ad Library.

## 3. 5 Dấu hiệu loại nhanh (Red Flags - Gặp 1 trong 5 thì cảnh báo dừng ngay)
1. Biểu đồ Google Trends chỉ có 1 đỉnh duy nhất trong quá khứ rồi giảm liên tục (trend ảo / Fad).
2. Không có thẻ Google Shopping và không có đối thủ chạy quảng cáo trên Ads Transparency Center.
3. Sản phẩm dễ vi phạm chính sách quảng cáo hoặc đòi hỏi giấy phép y tế/pháp lý phức tạp.
4. Người dùng trên Forums/Reddit/YouTube đồng loạt đánh giá "vô dụng / lừa đảo" ở công năng cốt lõi.
5. Giá bán phổ biến quá thấp so với chi phí vận hành bán online.

## 4. Thang điểm Go / No-Go thị trường (/25 điểm)
- 5 tiêu chí (mỗi tiêu chí 1–5 điểm): Xu hướng (Trends), Nhu cầu & Ý định mua, Mức độ cạnh tranh, Không gian giá bán (Shopping), Nỗi đau & Góc bán hàng.
- `20–25 điểm`: **GO** | `15–19 điểm`: **CÂN NHẮC** | `< 15 điểm`: **NO-GO**.

## 5. Quy tắc Research trên Meta Ad Library
- **Giai đoạn US:** Quét **15–25 từ khóa `P1`** tại **thị trường Hoa Kỳ (`US`)**, lọc **tất cả quảng cáo đang chạy (`Active`) VÀ đã ngừng hoạt động (`Inactive`)**.
- **Lọc trùng & Giới hạn:** Lọc trùng theo sản phẩm (domain + slug sản phẩm), chỉ lấy **Top 100 sản phẩm** đầu tiên.
- **Các chỉ số bắt buộc cho mỗi sản phẩm:**
  - `Nhà quảng cáo`: Tên domain (VD: `masify.eu`).
  - `Tên sản phẩm`: Lấy từ phần đuôi (slug) sau domain (VD: `masify.eu/abc` → `abc`).
  - `Website sản phẩm`: Link đầy đủ tới trang sản phẩm.
  - **Phân bổ số lượng creative theo tuổi chạy ad:** `1-7days`, `8-30days`, `30-60days`, `60-90days`, `>90days`.
  - `Tuổi sản phẩm`: Dựa vào **ngày đầu tiên triển khai ad** (tính trên cả ad đang active + đã tắt, lấy ngày sớm nhất).
  - `Phân loại sản phẩm`:
    - **Sản phẩm mới:** Ngày chạy đầu tiên cách hiện tại `≤ 30 ngày`.
    - **Sản phẩm mới lớn:** Ngày chạy đầu tiên cách hiện tại `30–90 ngày`.
    - **Sản phẩm cũ:** Ngày chạy đầu tiên cách hiện tại `> 90 ngày`.
  - `Điểm sản phẩm (/100)`: Chấm trên thang **100 điểm** dựa vào **số ngày chạy trung bình**; sản phẩm nào có **số ad chạy `>90days` cao** thì đánh giá là **cao nhất**.
  - `Insight của sản phẩm`: Tóm tắt insight cốt lõi (nỗi đau, góc tiếp cận creative, lý do khách mua).
- **Kiểm tra chéo thị trường Tây Ban Nha (TBN / `ES`):**
  - Sau khi chốt xong **100 sản phẩm tại Hoa Kỳ**, dùng bộ từ khóa đó quét tại **thị trường Tây Ban Nha (`ES`)** (cả ad đang active và đã tắt).
  - Nếu domain nào có ad **đang hoặc đã triển khai tại Tây Ban Nha**, ghi chú vào cột `Triển khai tại TBN`: **`Đang triển khai tại TBN`**.

## 6. Đầu ra Google Sheets (4 tab cố định)
1. `Summary & Scorecard`
2. `Keyword Pool`
3. `Competitors & Insights`
4. `Meta Ad Library Creatives`
