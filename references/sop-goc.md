# SOP gốc — Nghiên cứu sản phẩm & ngành hàng mới

Bản rút gọn từ `sop/sop_goc.txt` của repo gốc (100% công cụ miễn phí của Google, không dùng tìm kiếm hình ảnh).

## Phần 0 — Chuẩn bị

7 công cụ: Google Search (ẩn danh), tab Shopping, Google Trends, Keyword Planner (tạo tài khoản "Chuyển sang chế độ chuyên gia" → "Tạo tài khoản không cần chiến dịch" để khỏi nhập thẻ), Ads Transparency Center, YouTube, Google Sheets.

Quy tắc môi trường: luôn duyệt ẩn danh; thêm `&gl=<nước>&hl=<ngôn ngữ>` vào URL (Mỹ `gl=us&hl=en`, Tây Ban Nha `gl=es&hl=es`, Việt Nam `gl=vn&hl=vi`).

## Bước 1 — Mở rộng ý tưởng & gom keyword hạt giống (15–20 phút)

Mục tiêu: tìm đúng tên gọi khách bản địa dùng, tránh tên tự nghĩ hoặc dịch sát nghĩa.

1. Liệt kê 5–10 keyword theo 3 góc: tên sản phẩm trực tiếp / vấn đề-nỗi đau / công dụng-đặc tính.
2. Quét Autocomplete: gõ `[keyword] + dấu cách` rồi thêm `a…z`; gõ `_ [keyword]` để xem tiền tố (best, portable, mini, wireless); chép **Related Searches** cuối trang 1.
3. Đọc bộ lọc tab Shopping: phân khúc giá, tính năng, chất liệu, thương hiệu — đây là tiêu chí ra quyết định của người mua.

**Đầu ra:** 15–25 keyword hạt giống đúng ngôn ngữ người dùng.

## Bước 2 — Kiểm chứng xu hướng & mùa vụ (15 phút)

1. Google Trends, chọn đúng quốc gia.
2. Khung **5 năm** để phân loại nhu cầu:
   - Đi ngang cao / dốc lên đều → TỐT
   - Lặp đỉnh cùng tháng mỗi năm → mùa vụ, ĐẠT (lên lịch bán trước 4–6 tuần)
   - Một cột dựng đứng rồi rơi sát đáy → trend ảo, **LOẠI NGAY**
3. Khung **12 tháng** (trọng tâm 6 tháng & 1 tháng gần nhất): nhu cầu đang chững hay tăng tốc.
4. Kiểm tra chéo 3 kênh: Web Search → Google Shopping → YouTube Search. Cả 3 cùng lên = tín hiệu mua rất chắc.
5. Dùng "So sánh" đặt tối đa 5 cách gọi lên cùng biểu đồ, giữ tên có đường cao nhất.
6. Related queries → đổi "Top" sang **"Rising"**, ghi các cụm **Breakout** (>5.000%) — đó là biến thể mới khách đang đổ xô tìm.

## Bước 3 — Đo lường tìm kiếm & giá thầu (20–30 phút)

1. Keyword Planner → "Khám phá từ khóa mới", set đúng Vị trí + Ngôn ngữ.
2. Chạy 2 chế độ:
   - *Bắt đầu bằng từ khóa*: nhập tối đa 10 keyword tốt nhất → xuất CSV.
   - *Bắt đầu bằng trang web*: dán URL trang sản phẩm của 3 đối thủ, chọn "Chỉ sử dụng trang này".
3. Đọc bản miễn phí: khoảng tìm kiếm (100–1K, 1K–10K, …); **Thay đổi 3 tháng** & **YoY** — ưu tiên tăng dương; **Top of page bid** — có bid = đối thủ đang chi tiền thật; bid trống `--` = chưa ai chạy ads.
4. Phân loại 4 nhóm intent (xem `scoring.md` mục C).

## Bước 4 — Soi đối thủ, giá bán & quảng cáo đang chạy (25–30 phút)

**4.1. Trang 1 Google & độ cạnh tranh**
- Có dải Shopping + nhiều "Được tài trợ"? → thị trường có dòng tiền.
- Top 10 toàn sàn lớn (Amazon/Walmart) → rất khó; có ≥3–4 website độc lập → có cửa cho thương hiệu mới.
- Bộ lệnh lọc: `inurl:/products/ "<kw>"` (trang chi tiết sản phẩm), `"powered by shopify" "<kw>"` (shop DTC), `allintitle:"<kw>"` (<50–100 kết quả = ngách thoáng).

**4.2. Mặt bằng giá** — 3 mốc: thấp nhất / phổ biến nhất / cao nhất.

**4.3. Ads Transparency Center** (`adstransparency.google.com`, chọn quốc gia, "30 ngày qua"): nhập domain 3–5 đối thủ mạnh nhất, ghi 4 thứ — số mẫu đang chạy, định dạng chủ lực (Search/Shopping/Video), thông điệp chính (angle), ưu đãi (freeship, 1 tặng 1, combo, hoàn tiền).

## Bước 5 — Đào sâu nỗi đau khách hàng (20–30 phút)

1. **People Also Ask**: mở liên tục 8–10 câu hỏi để Google bung câu sâu hơn; chép thắc mắc phổ biến (độ bền, vệ sinh, đối tượng phù hợp).
2. **Forums/Reddit**: `site:reddit.com "<kw>" ("worth it" OR "problem" OR "hate" OR "alternative" OR "recommend")`. Đọc 5–10 thread nhiều comment, ghi 3 nhóm: lý do mua / điểm phàn nàn nhất / cụm từ họ tự dùng.
3. **YouTube**: `<kw> review`, `<kw> honest review`, `<kw> vs`; lọc "Tháng này" hoặc sort theo view; đọc 30–50 comment đầu.

## Bước 6 — Chấm Go/No-Go

Xem `scoring.md` mục A (thang /25 + 5 red flags).

## Bước 7 — Đóng gói Google Sheets

Repo gốc quy định 3 tab; bản Hermes mở rộng thành **4 tab** (thêm `Meta Ad Library Creatives`). Chi tiết cột: xem `SKILL.md` Phase 5 và `scripts/build_sheet.py`.

## Lộ trình thực hành cho nhân sự mới

- **Ngày 1–2**: chạy trọn 7 bước với 1 sản phẩm đang bán chạy của công ty (không xem báo cáo cũ) để đối chiếu độ chuẩn. Mục tiêu 2,5–3 giờ/sản phẩm.
- **Ngày 3–5**: nghiên cứu độc lập 3 sản phẩm mới, nộp Sheet để quản lý phản biện từng tab. Khi quen, rút xuống 45–60 phút/sản phẩm.
