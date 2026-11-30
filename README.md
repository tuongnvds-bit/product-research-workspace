# Product Research & Meta Ad Library — Hermes Skill

Skill nghiên cứu sản phẩm/ngành hàng mới tại **thị trường Hoa Kỳ** (keyword **tiếng Anh**, dữ liệu **1–6 tháng gần nhất**), đóng gói vào **Google Sheet 4 tab** trong folder Drive chỉ định, quét **Top 100 sản phẩm** trên **Meta Ad Library**, rồi **kiểm tra chéo Tây Ban Nha (ES) để tìm khoảng trống thị trường**.

Bản Hermes: subagent Antigravity → `browser_exec`, CLI `gsheets` → Google Sheets/Drive API, có fallback CSV khi chưa auth. Cấu hình Antigravity cũ giữ nguyên trong `legacy/antigravity/`.

## Cấu trúc

```text
product-research-workspace/
├── SKILL.md                        # Pipeline 5 phase (file điều phối chính)
├── references/
│   ├── meta-ad-library.md          # Playbook DOM + giới hạn đã đo thực tế
│   ├── scoring.md                  # Công thức /25 (Go-NoGo) và /100 (sản phẩm)
│   └── sop-goc.md                  # SOP 7 bước gốc của nhân sự
├── scripts/
│   ├── google_autocomplete.py      # Phase 1 — quét autocomplete (a-z, prefix, modifier)
│   ├── mal_extract.js              # Phase 3 — trích header + card Meta Ad Library
│   ├── mal_plan.py                 # Phase 3 — sinh ma trận query + cap 3000 ad
│   ├── mal_store.py                # Phase 3 — store append-only + gom theo sản phẩm
│   ├── score.py                    # Phase 3 — chấm /100, lọc, xuất CSV
│   └── build_sheet.py              # Phase 5 — Sheet 4 tab + move vào Drive folder
├── sop/sop_goc.txt                 # SOP gốc dạng text
└── legacy/antigravity/.agents/     # Cấu hình Antigravity cũ (không dùng nữa)
```

## Cài vào Hermes

```bash
cp -R . ~/.hermes/skills/research/product-research
```

Hoặc trỏ Hermes vào thư mục này nếu dùng `skills.create_dir`.

Yêu cầu:
- Python 3.10+ (không cần thư viện ngoài cho Phase 1–3).
- Phase 5 cần `google-api-python-client` + `google-auth` và bộ OAuth của skill `google-workspace`.
- Biến môi trường tuỳ chọn `PR_DRIVE_FOLDER` để đổi folder Drive đích.

## Pipeline 5 giai đoạn

1. **Research keyword (US, tiếng Anh, 1–6 tháng):** Autocomplete + Related Searches + Google Shopping + Google Trends (6 tháng / 1 tháng / đối chiếu 5 năm) + Keyword Planner + SERP + Ads Transparency + Reddit/YouTube/PAA → chốt **15–25 keyword `P1`**, chấm Go/No-Go **/25**.
2. **Lưu Sheet (3 tab đầu):** `Summary & Scorecard`, `Keyword Pool`, `Competitors & Insights`.
3. **Quét Meta Ad Library (US):** cả **Active** và **Inactive** → gom theo `domain + slug` → lọc sản phẩm đạt chuẩn → **Top 100** → chấm **/100**.
4. **Kiểm tra chéo Tây Ban Nha (ES):** domain nào **chưa** có ad ở ES → cơ hội triển khai.
5. **Xuất Google Sheet 4 tab** + move file vào folder Drive đích, tô màu theo phân loại sản phẩm.

## Quy tắc quét Meta Ad Library

### Chọn chế độ theo tổng số ad

Đọc `results_total` từ header kết quả (`~4,600 results`, `>50,000 results`):

| `results_total` | Chế độ | Hành vi |
|---|---|---|
| **> 1000 ads** | **Deep mode, cap 3000** | Chỉ lấy **3000 ad đầu tiên** theo **lượt hiển thị giảm dần**, cho **cả active và inactive**. Không crawl toàn bộ. |
| ≤ 1000 ads | Full sweep | Quét hết facet trong `--months` tháng. |

Cap 3000 là tổng số ad **duy nhất** (dedupe `library_id`) của một keyword, tính chung active + inactive.

Mọi query đều set `sort_data[mode]=total_impressions&sort_data[direction]=desc`.

### Vì sao phải dùng facet sweep

Một query chỉ render **~29–30 card** bất kể scroll, viewport, hay tổng kết quả — đã đo và ghi lại đầy đủ trong `references/meta-ad-library.md`. Đã thử và thất bại: scroll window, scroll container, wheel event qua CDP, viewport 1400×4000, endpoint `async/search_ads` (404), hook GraphQL (không có query phân trang). Cookie cũng không tồn tại qua các lần gọi browser.

Vì vậy phải quét chéo facet và union kết quả:

```
media_type ∈ {all, image, video, meme}
  × search_type ∈ {keyword_unordered, keyword_exact_phrase}
  × khung tháng (--months)
```

Đo thực tế trên `neck massager`: 6 query → **107 ad duy nhất** (~18 ad mới/query).

## Chạy nhanh

```bash
SKILL_DIR="$PWD"

# Phase 1 — mở rộng từ khóa
python3 "$SKILL_DIR/scripts/google_autocomplete.py" \
  --keyword "neck massager" --gl us --hl en --output-dir outputs/neck-massager

# Phase 3 — lập kế hoạch quét (sau khi đọc results_total từ trình duyệt)
python3 "$SKILL_DIR/scripts/mal_plan.py" plan \
  --keyword "neck massager" --status active --total-results 4600 \
  --store outputs/neck-massager/raw_ads.jsonl --months 6 \
  --out outputs/neck-massager/plan_active.json

# ... chạy từng query trong plan qua browser, lưu cards_NNN.json ...

python3 "$SKILL_DIR/scripts/mal_store.py" add \
  --store outputs/neck-massager/raw_ads.jsonl \
  --cards outputs/neck-massager/cards_001.json --keyword "neck massager" --country US

python3 "$SKILL_DIR/scripts/mal_plan.py" status --store outputs/neck-massager/raw_ads.jsonl

# Phase 3 — gom sản phẩm + chấm điểm
python3 "$SKILL_DIR/scripts/mal_store.py" build \
  --store outputs/neck-massager/raw_ads.jsonl --out outputs/neck-massager/products.json
python3 "$SKILL_DIR/scripts/score.py" \
  --in outputs/neck-massager/products.json --out outputs/neck-massager/top100.json \
  --top 100 --csv outputs/neck-massager/meta_ad_library_top100.csv

# Phase 5 — Google Sheet 4 tab + move vào folder Drive
python3 "$SKILL_DIR/scripts/build_sheet.py" \
  --title "Research US - Neck Massager" \
  --summary outputs/neck-massager/summary.json \
  --keywords outputs/neck-massager/keywords.csv \
  --competitors outputs/neck-massager/competitors.csv \
  --products outputs/neck-massager/top100.json \
  --outdir outputs/neck-massager/
```

Nếu chưa auth Google, `build_sheet.py` vẫn ghi 4 file CSV vào `outputs/<slug>/sheet/`.

## Chấm điểm

- **/25 — Go/No-Go thị trường:** 5 tiêu chí × 1–5 điểm. `20–25` GO · `15–19` CÂN NHẮC · `<15` NO-GO. Kèm 5 red flags.
- **/100 — Điểm sản phẩm đối thủ:** percentile rank trong cohort × trọng số:

```
Điểm = 0.40×P(n90) + 0.30×P(avg_days) + 0.20×P(active_ads) + 0.10×P(max_days)
```

Chi tiết công thức, điều kiện lọc Top 100 và phân loại sản phẩm: `references/scoring.md`.

## Ghi chú độ tin cậy

- Trần 30 card/query khi chưa đăng nhập là **giới hạn server-side**, không phải bug của script. Cap 3000 là **mục tiêu trần**, không phải cam kết: luôn báo cáo số ad thực thu được (`ads_collected`) kèm `results_total` và lý do dừng.
- `Chưa thấy` ở bước kiểm tra ES là **tín hiệu dẫn đường**, không phải bằng chứng tuyệt đối — brand có thể chạy dưới tên/domain khác.
