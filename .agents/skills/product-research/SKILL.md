---
name: product-research
description: Tự động hóa quy trình nghiên cứu sản phẩm/ngành hàng mới tại thị trường Hoa Kỳ (tiếng Anh, 1-6 tháng gần nhất), lưu Google Sheets, quét Top 100 sản phẩm trên Meta Ad Library (US) và kiểm tra chéo thị trường Tây Ban Nha (ES).
---

# Skill: Tự động hóa Nghiên cứu Sản phẩm & Meta Ad Library

Sử dụng skill này khi người dùng cung cấp **từ khóa sản phẩm hoặc ngành hàng**.

## Bước 0: Tham số cố định & thư mục đầu ra
- **Thị trường & Ngôn ngữ Google:** Cố định `gl=us`, `hl=en` (**chỉ dùng từ khóa tiếng Anh**).
- **Phạm vi thời gian:** Tập trung **6 tháng đến 1 tháng gần nhất**.
- `slug`: tên viết thường không dấu nối bằng `-` (VD: `neck-massager`).
- `output_dir`: `outputs/<slug>`.
- Kiểm tra `inputs/` xem có file CSV Google Keyword Planner nào được thả vào sẵn không.

---

## Giai đoạn 1: Mở rộng từ khóa hạt giống tiếng Anh (SOP Bước 1)

1. Chạy script mở rộng Google Autocomplete cho thị trường Hoa Kỳ (`us`/`en`):
   ```bash
   python3 scripts/google_autocomplete.py --keyword "<english_keyword>" --gl "us" --hl "en" --output-dir "outputs/<slug>"
   ```
2. Dùng `browser` subagent (`Model: "flash"`) mở Google Search ẩn danh tại `https://www.google.com/search?q=<english_keyword>&gl=us&hl=en`:
   - Ghi lại mục **Related Searches** cuối trang 1.
   - Chuyển sang tab **Google Shopping** (`&tbm=shop`), đọc bộ lọc giá, tính năng, chất liệu, thương hiệu.

---

## Giai đoạn 2: Thẩm định thị trường Hoa Kỳ 1–6 tháng gần nhất (SOP Bước 2–6)

Sử dụng `browser` subagent (`Model: "flash"`):

1. **Google Trends (`trends.google.com`, chọn `United States`):**
   - Kiểm tra **khung 6 tháng gần nhất** và **1 tháng gần nhất** (đối chiếu thêm khung 5 năm để đảm bảo không phải trend ảo 1 đỉnh).
   - Kiểm tra chéo 3 kênh: Web Search, Google Shopping, YouTube Search.
   - Ghi nhận các cụm **Rising / Breakout**.
2. **Google Keyword Planner (nếu có CSV trong `inputs/` hoặc phiên đã đăng nhập):**
   - Lấy dữ liệu tìm kiếm 1–6 tháng gần nhất, YoY, Top of page bid.
3. **SERP, Giá bán & Google Ads Transparency (`gl=us`, `hl=en`):**
   - Kiểm tra `inurl:/products/ "<keyword>"`, `"powered by shopify" "<keyword>"`, `allintitle:"<keyword>"`.
   - Khảo sát 3 mốc giá trên Google Shopping (Thấp nhất / Phổ biến nhất / Cao nhất).
   - Kiểm tra `adstransparency.google.com` (chọn United States, 30 ngày qua).
4. **Insight khách hàng:**
   - Mở 8–10 câu hỏi **People Also Ask**, tìm `site:reddit.com "<keyword>" ("worth it" OR "problem" OR "hate" OR "alternative" OR "recommend")` và review YouTube gần đây.
5. **Chốt bộ 15–25 từ khóa `P1` tiếng Anh** & chấm điểm Go/No-Go (/25 điểm) + kiểm tra 5 Red Flags.

---

## Giai đoạn 3: Lưu bộ từ khóa & Scorecard lên Google Sheets

1. Khởi tạo Google Sheet 4 tab:
   ```bash
   python3 scripts/init_research_sheet.py --title "Research US - <Keyword>"
   ```
2. Ghi dữ liệu vào 3 tab đầu (`Summary & Scorecard`, `Keyword Pool`, `Competitors & Insights`) bằng `gsheets mutate write`.

---

## Giai đoạn 4: Quét Meta Ad Library (US Top 100 sản phẩm + Kiểm tra chéo TBN)

### 4.1. Quét thị trường Hoa Kỳ (`US`)
Dùng `browser` subagent (`Model: "flash"`) truy cập `https://www.facebook.com/ads/library/`:
- **Bộ lọc bắt buộc:**
  - Quốc gia: **United States**
  - Hạng mục: **All ads**
  - Trạng thái: **All** (bao gồm cả **Active** và **Inactive / đã ngừng hoạt động**)
- Lần lượt tìm kiếm **15–25 từ khóa `P1`** tiếng Anh.
- Với mỗi quảng cáo có link sản phẩm rõ ràng, gom nhóm và **lọc trùng theo sản phẩm** (`Domain` + `Slug sản phẩm`).
- **Điều kiện lọc chọn sản phẩm cuối cùng (bắt buộc):** Chỉ giữ lại các sản phẩm thỏa mãn **đồng thời** tất cả tiêu chí sau:
  1. Có **nhiều hơn 3 ad đang hoạt động** (`Active ads > 3`, tức từ 4 ad đang chạy trở lên).
  2. Có ít nhất **1 ad đang hoạt động** trong khoảng **`1-7days` hoặc `8-30days`** gần nhất.
  3. Có ít nhất **1 ad đang hoạt động** **trên 30 ngày** (thuộc một trong 3 khoảng **`30-60days`**, **`60-90days`**, hoặc **`>90days`**).
- Dừng khi thu thập đủ **Top 100 sản phẩm** đầu tiên đạt chuẩn trên.
- Với mỗi sản phẩm, tổng hợp các cột sau:
  1. `Nhà quảng cáo (Domain)`: phần domain (VD: `masify.eu`).
  2. `Tên sản phẩm`: phần đuôi/slug sau domain (VD: `masify.eu/abc` → `abc`).
  3. `Website sản phẩm`: URL đầy đủ của trang sản phẩm.
  4. `1-7days`: số lượng creative có thời gian chạy từ 1–7 ngày.
  5. `8-30days`: số lượng creative có thời gian chạy từ 8–30 ngày.
  6. `30-60days`: số lượng creative có thời gian chạy từ 30–60 ngày.
  7. `60-90days`: số lượng creative có thời gian chạy từ 60–90 ngày.
  8. `>90days`: số lượng creative có thời gian chạy trên 90 ngày.
  9. `Tuổi sản phẩm (Ngày chạy đầu tiên)`: ngày bắt đầu chạy ad sớm nhất (xét cả ad active + đã tắt) và số ngày tính đến hiện tại.
  10. `Phân loại sản phẩm`:
      - `Sản phẩm mới`: ngày chạy đầu tiên cách hiện tại `≤ 30 ngày`
      - `Sản phẩm mới lớn`: `30–90 ngày`
      - `Sản phẩm cũ`: `> 90 ngày`
  11. `Điểm sản phẩm (/100)`: chấm thang **100 điểm** dựa trên số ngày chạy trung bình của các creative; ưu tiên cao nhất cho sản phẩm có **số ad chạy `>90days` cao**.
  12. `Insight của sản phẩm`: insight cốt lõi (nỗi đau, hook, angle bán hàng chính).

### 4.2. Kiểm tra chéo thị trường Tây Ban Nha (`ES`)
- Sau khi chốt xong danh sách **100 sản phẩm tại Hoa Kỳ**, sử dụng lại bộ từ khóa `P1` (hoặc tên domain/sản phẩm) để quét trên **Meta Ad Library tại Tây Ban Nha (`Spain`)** với trạng thái **Active + Inactive**.
- Đối chiếu domain: nếu domain nào có quảng cáo **đang hoặc đã triển khai tại Tây Ban Nha**, điền vào cột `Triển khai tại TBN`: **`Đang triển khai tại TBN`** (nếu không thấy thì để trống hoặc `Chưa thấy`).

### 4.3. Xuất kết quả lên Google Sheets
- Ghi toàn bộ bảng 100 sản phẩm vào Tab 4: `Meta Ad Library Creatives` của cùng `SPREADSHEET_ID` (và lưu bản backup CSV/JSON vào `outputs/<slug>/meta_ad_library_top100.csv`).
- **Phân loại bằng màu sắc theo cột `Phân loại sản phẩm` (`J`):** Dùng `gsheets mutate format` tô màu cột `Phân loại sản phẩm` (hoặc cả hàng) theo 3 nhóm:
  - `Sản phẩm mới` (`≤ 30 ngày`): nền xanh lá nhạt (`#DCFCE7`)
  - `Sản phẩm mới lớn` (`30–90 ngày`): nền vàng nhạt (`#FEF3C7`)
  - `Sản phẩm cũ` (`> 90 ngày`): nền đỏ nhạt (`#FEE2E2`)

## Quy tắc vận hành & tối ưu tài nguyên
- **Đóng trình duyệt ngay sau khi xong task:** Mỗi khi một `browser` subagent hoàn thành nhiệm vụ của giai đoạn đó (và không cần resume thêm), phải gọi ngay `manage_subagents(Action="kill", ConversationIds=[...])` (hoặc `kill_all` khi kết thúc) để giải phóng RAM, tránh treo tiến trình trình duyệt.
- **Thông báo giải CAPTCHA:** Nếu `google.com/search` gặp CAPTCHA (`429 sorry/index`), dừng subagent đó và thông báo ngay để người dùng giải trực tiếp trên cửa sổ trình duyệt, sau đó `send_message` resume lại đúng subagent đó (không tự ý bypass CAPTCHA).

## Đầu ra trả cho người dùng
- Link Google Sheets hoàn chỉnh (đủ 4 tab, đã chấm điểm thang 100 & note TBN).
- Tóm tắt: Điểm Go/No-Go thị trường (/25), Top 15–25 từ khóa `P1`, Top sản phẩm điểm cao nhất (`>90days` nhiều nhất), và danh sách các domain `Đang triển khai tại TBN`.
