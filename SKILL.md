---
name: product-research
description: "US product research: keywords, Meta Ad Library, Sheets."
version: 1.0.0
author: tuongnvds-bit (ported from product-research-workspace)
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [product-research, meta-ad-library, google-trends, google-sheets, dropshipping, us-market, spain]
    related_skills: [google-workspace, competitor-news-monitor]
---

# Product Research & Meta Ad Library

Pipeline nghiên cứu sản phẩm/ngành hàng mới tại **thị trường Hoa Kỳ** (keyword **tiếng Anh**, dữ liệu **1–6 tháng gần nhất**), đóng gói vào Google Sheet 4 tab, quét **Top 100 sản phẩm** trên **Meta Ad Library**, rồi **kiểm tra chéo Tây Ban Nha (ES) để tìm khoảng trống thị trường**.

Bản port từ `tuongnvds-bit/product-research-workspace` sang Hermes: subagent Antigravity → `browser_exec`, CLI `gsheets` → Google Sheets API (qua skill `google-workspace`), có fallback CSV khi chưa auth.

## When to Use

Người dùng đưa một **từ khóa sản phẩm/ngành hàng** và muốn: thẩm định thị trường US, tìm bộ keyword mua hàng, tìm sản phẩm đối thủ đang scale ads, hoặc tìm cơ hội mở rộng sang Tây Ban Nha.

Trigger thường gặp: "Research sản phẩm: neck massager", "quét Meta Ad Library cho <ngách>", "tìm đối thủ chạy ads ở US".

## Tham số cố định

| Tham số | Giá trị |
|---|---|
| `gl` / `hl` Google | `us` / `en` — **chỉ keyword tiếng Anh** |
| Khung thời gian | 6 tháng & 1 tháng gần nhất (đối chiếu 5 năm để loại trend ảo) |
| `slug` | keyword viết thường, gạch nối: `neck-massager` |
| Thư mục làm việc | `outputs/<slug>/` (tạo mới, gitignored) |

## Đường dẫn tài nguyên

```
SKILL_DIR = ${HERMES_HOME:-$HOME/.hermes}/skills/research/product-research
$SKILL_DIR/scripts/google_autocomplete.py   # Phase 1 — quét autocomplete
$SKILL_DIR/scripts/mal_extract.js           # Phase 3 — JS trích header + card Meta Ad Library
$SKILL_DIR/scripts/mal_plan.py              # Phase 3 — sinh ma trận query facet + cap 3000 ad
$SKILL_DIR/scripts/mal_store.py             # Phase 3 — gom ad → sản phẩm, tính bucket
$SKILL_DIR/scripts/score.py                 # Phase 3 — chấm /100, lọc, xuất CSV
$SKILL_DIR/scripts/build_sheet.py           # Phase 5 — Google Sheet 4 tab (+CSV fallback)
```

Reference bắt buộc đọc trước khi chạy Phase 2–4:

- `references/meta-ad-library.md` — playbook đã verify: URL, selector, giới hạn, cách lách.
- `references/scoring.md` — công thức /25 (Go/No-Go) và /100 (sản phẩm).
- `references/sop-goc.md` — SOP gốc 7 bước của nhân sự.

---

## Phase 1 — Mở rộng từ khóa (SOP Bước 1)

```bash
SKILL_DIR="${HERMES_HOME:-$HOME/.hermes}/skills/research/product-research"
cd "$PWD"  # thư mục workspace của người dùng
python3 "$SKILL_DIR/scripts/google_autocomplete.py" \
  --keyword "<english_keyword>" --gl us --hl en --output-dir "outputs/<slug>"
```

Script đã test: "neck massager" → ~330 keyword unique trong ~10 giây, không cần auth.

Sau đó dùng `browser_exec` bổ sung tín hiệu mà script không lấy được:

1. Google Search `https://www.google.com/search?q=<kw>&gl=us&hl=en` → chép mục **Related Searches** cuối trang 1.
2. Tab **Shopping** (`&tbm=shop`) → đọc bộ lọc trái: phân khúc giá, tính năng, chất liệu, thương hiệu.
3. Nếu gặp CAPTCHA → **dừng, báo người dùng giải tay**, không bypass.

## Phase 2 — Thẩm định thị trường US (SOP Bước 2–6)

Dùng `browser_exec` (mỗi bước là một call riêng để tránh timeout):

- **Google Trends**: `https://trends.google.com/trends/explore?date=today%206-m&geo=US&q=<kw>` — đọc hình dạng đường (qua `capture_screenshot()` + vision) cho khung **6 tháng** và **1 tháng**; đối chiếu khung **5 năm** để loại trend 1 đỉnh. Ghi cụm **Rising/Breakout** ở bảng Related queries.
- **Keyword Planner** (nếu có CSV trong `inputs/`): đọc volume, YoY, Top-of-page bid.
- **SERP**: `inurl:/products/ "<kw>"`, `"powered by shopify" "<kw>"`, `allintitle:"<kw>"` (dưới 50–100 kết quả = ngách thoáng).
- **Giá**: 3 mốc trên Shopping — thấp nhất / phổ biến nhất / cao nhất.
- **Ads Transparency**: `adstransparency.google.com`, chọn United States, 30 ngày.
- **Insight khách**: mở 8–10 câu hỏi People Also Ask; `site:reddit.com "<kw>" ("worth it" OR "problem" OR "hate" OR "alternative" OR "recommend")`; review YouTube lọc "Tháng này", đọc 30–50 comment đầu.

Chốt **15–25 từ khóa `P1`** theo phân loại intent trong `references/scoring.md`, chấm **/25** và kiểm 5 red flags.

## Phase 3 — Quét Meta Ad Library (US)

Đọc `references/meta-ad-library.md` trước. Tóm tắt vận hành:

```python
# 1) mở tab + nạp card
new_tab("https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=US&q=<kw>&search_type=keyword_unordered&media_type=all&sort_data[mode]=total_impressions&sort_data[direction]=desc")
wait_for_load(); time.sleep(6)

# 2) trích header + card — mal_extract.js trả {results_total, results_total_raw, lower_bound, cards}
res = json.loads(js(open(f"{SKILL_DIR}/scripts/mal_extract.js").read()))

# 3) ghi ngay xuống đĩa, append từng query (crash-safe), kèm query_key để resume
```

**Ba nguyên tắc bắt buộc:**

1. **Chạy `active_status=active` và `active_status=inactive` thành 2 lượt riêng** cho mỗi keyword — mỗi lượt trả về một tập khác nhau.
2. **Ghi append xuống `outputs/<slug>/raw_ads.jsonl` sau MỖI query**, không gom trong RAM. Chết giữa chừng vẫn giữ được dữ liệu và resume được.
3. **Luôn set `sort_data[mode]=total_impressions&sort_data[direction]=desc`** — đây là bộ lọc "Sắp xếp theo: Lượt hiển thị: cao đến thấp" của SOP.

### Quy tắc chọn chế độ quét (bắt buộc)

Đọc `results_total` từ header (`~4,600 results`, `>50,000 results`):

| `results_total` | Chế độ | Hành vi |
|---|---|---|
| **> 1000 ads** | **Deep mode, cap 3000** | Chỉ lấy **3000 ad đầu tiên** theo lượt hiển thị giảm dần, cho **cả active + inactive**. Không crawl toàn bộ. |
| ≤ 1000 ads | Full sweep | Quét hết các facet trong `--months` tháng. |

Cap 3000 là **tổng số ad duy nhất (dedupe theo `library_id`) của một keyword, cộng cả active và inactive**. `mal_plan.py` tự tính `ads_remaining_to_cap` và cắt danh sách query để không vượt cap.

### Cách lấy đủ ad: facet sweep (vì trần 30 card/query)

Một query **chỉ render ~29–30 card** bất kể scroll, viewport hay tổng kết quả (đã đo — xem `references/meta-ad-library.md`). Muốn tích lũy tới 3000 ad thì phải quét chéo nhiều facet và union kết quả:

```
media_type ∈ {all, image, video, meme}
  × search_type ∈ {keyword_unordered, keyword_exact_phrase}
  × khung tháng (--months, mặc định 6)
```

= 8 facet × số tháng query cho mỗi status. Mỗi facet trả về **top-30 theo impressions khác nhau**, nên union xấp xỉ "3000 ad đầu tiên theo lượt hiển thị".

Vòng lặp chuẩn:

```bash
# B1: plan (tự skip query đã chạy, tự cắt theo cap)
python3 "$SKILL_DIR/scripts/mal_plan.py" plan \
  --keyword "<kw>" --status active --total-results <N> \
  --store "outputs/<slug>/raw_ads.jsonl" --months 6 \
  --out "outputs/<slug>/plan_active.json"
```

```python
# B2: chạy từng query trong plan (mỗi browser_exec xử lý ~6 query, ~7s/query)
plan = json.load(open(plan_path))
for q in plan["queries"][:6]:
    goto_url(q["url"]); wait_for_load(); time.sleep(6)
    res = json.loads(js(EXTRACT))
    for c in res["cards"]:
        c.update(keyword=plan["keyword"], country=plan["country"],
                 query_key=q["query_key"], facet=q["facet"], window=q["window"])
    json.dump(res["cards"], open(f"{out}/cards_{q['i']:03d}.json", "w"), ensure_ascii=False)
```

```bash
# B3: nạp vào store (query_key lấy từ chính card — không cần truyền tay)
for f in outputs/<slug>/cards_*.json; do
  python3 "$SKILL_DIR/scripts/mal_store.py" add \
    --store "outputs/<slug>/raw_ads.jsonl" --cards "$f" --keyword "<kw>" --country US
done
python3 "$SKILL_DIR/scripts/mal_plan.py" status --store "outputs/<slug>/raw_ads.jsonl"
```

Lặp B1→B3 cho tới khi `stop_reason` báo `cap reached` hoặc `no queries left`. Lặp lại toàn bộ với `--status inactive` (dùng chung store, cap tính chung).

Gom nhóm + lọc (script lo hết):

```bash
python3 "$SKILL_DIR/scripts/mal_store.py" build \
  --store "outputs/<slug>/raw_ads.jsonl" --out "outputs/<slug>/products.json"
python3 "$SKILL_DIR/scripts/score.py" \
  --in "outputs/<slug>/products.json" --out "outputs/<slug>/top100.json" \
  --top 100 --csv "outputs/<slug>/meta_ad_library_top100.csv"
```

`mal_store.py build` tự **loại domain marketplace/B2B** (alibaba, amazon, temu, aliexpress, shein, walmart, ebay, etsy, shop.com, tiktok, wish, dhgate…) — chúng làm ngập kết quả keyword bằng listing nguồn hàng chứ không phải đối thủ. Thêm domain riêng bằng `--exclude-domains a.com,b.com`; muốn giữ lại thì `--keep-marketplaces`.

Điều kiện sản phẩm phải thỏa **đồng thời** (script tự lọc):

- `active_ads > 3` (đổi bằng `score.py --min-active N`)
- có ít nhất 1 ad đang chạy trong `1-7days` **hoặc** `8-30days`
- có ít nhất 1 ad đang chạy quá 30 ngày (`30-60` / `60-90` / `>90`)

Nếu ngách trưởng thành mà ra quá ít sản phẩm (điều kiện 2 loại oan những domain đã chạy 4–5 ad >90 ngày nhưng không ra creative mới), chạy lại với `--relaxed` để bỏ điều kiện 2 — **và ghi rõ trong báo cáo là đã nới điều kiện**.

**Ngách mỏng — luôn thêm `--min-ads 5`.** Điểm /100 dùng percentile nên **không có khái niệm quy mô**: một domain chỉ có 1 ad chạy 400 ngày sẽ vượt mặt operator thật có 40 ad active. Đo thật ở ngách tuning fork: 93 domain nhưng chỉ **13 domain là đối thủ thật** (≥5 ad, ≥1 active); 80 domain còn lại là long-tail 1–4 ad. Chạy:

```bash
python3 "$SKILL_DIR/scripts/score.py" --in ... --min-ads 5 --min-active 1 --relaxed
```

Với ngách rất mỏng, **gom theo domain thay vì domain+slug**: cùng một shop tách slug sẽ làm số liệu vụn ra (vemise.com hiện thành 3 nhóm 9/13/17 ad thay vì 39 ad thật).

## Phase 4 — Kiểm tra chéo Tây Ban Nha (ES)

**Đây KHÔNG phải bước dedupe.** Mục đích là tìm **khoảng trống thị trường**: domain nào đã chạy ở US nhưng **chưa** xuất hiện ở ES → đó là cơ hội triển khai sản phẩm sang ES.

Với từng domain trong Top 100, chạy query ES (giữ nguyên logic trích card). Search theo **cả hai dạng** — domain và tên brand (bỏ TLD) — vì FB chỉ search text quảng cáo:

```
https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ES&q=<brand_hoặc_domain>&search_type=keyword_unordered&media_type=all
```

```python
def es_check(domain, brand):
    for q in (domain, brand):
        goto_url(f"...&country=ES&q={quote(q)}...")
        wait_for_load(); time.sleep(6)
        cards = json.loads(js(EXTRACT))
        if any(q.split('.')[0] in (c.get('domain') or '') for c in cards):
            return "Đang triển khai tại TBN", "Không"
    return "Chưa thấy", "CÓ — ưu tiên cao"
```

**Kiểm chứng phương pháp:** `q=temu` ở ES trả 30 card có domain `temu.com` (positive control); `q=sighrelief` và `q=sighrelief.com` trả 0 card → domain đó thật sự không chạy ES.

Kết quả ghi 2 cột:

| Tình huống | `Triển khai tại TBN` | `Cơ hội triển khai ES` |
|---|---|---|
| Domain/brand có ad ở ES | `Đang triển khai tại TBN` | `Không` |
| Không thấy ad nào ở ES | `Chưa thấy` | `CÓ — ưu tiên cao` |

Ưu tiên quét domain có `Điểm sản phẩm` cao + `Sản phẩm cũ` (>90 ngày) trước — đó là sản phẩm đã được chứng minh ở US.

**Cảnh báo độ tin cậy:** `Chưa thấy` là **tín hiệu dẫn đường, không phải bằng chứng tuyệt đối**. Brand có thể chạy ES dưới tên khác hoặc domain khác. Trước khi kết luận cơ hội, kiểm tra thêm: (a) search tên brand không dấu, (b) thử các domain biến thể (`brand.es`, `brand-shop.com`), (c) xem landing page US có switcher ngôn ngữ/`hreflang=es` không.

## Phase 5 — Xuất Google Sheet

**Mọi kết quả research đều ghi vào Drive folder `Hermes`:**
`https://drive.google.com/drive/folders/1bo0pnMXGUB5E5V6mSFjfxvkKoK8KcqhC`
(folder ID `1bo0pnMXGUB5E5V6mSFjfxvkKoK8KcqhC` — là default của `--drive-folder` trong `build_sheet.py`; đổi bằng biến môi trường `PR_DRIVE_FOLDER` hoặc cờ `--drive-folder`).

```bash
# Google Sheets phải chạy bằng interpreter CÓ google-api-python-client.
# python3 hệ thống không có → script tự fallback CSV. Chọn interpreter của Hermes:
HP=$(ls -d "$HOME"/.hermes/installs/*/environments/*/venv/bin/python 2>/dev/null | head -1)
[ -x "$HP" ] || HP=python3

export PYTHONPATH="${HERMES_HOME:-$HOME/.hermes}/hermes-agent"
"$HP" "$SKILL_DIR/scripts/build_sheet.py" \
  --title "Research US - <Keyword>" \
  --summary "outputs/<slug>/summary.json" \
  --keywords "outputs/<slug>/keywords.csv" \
  --competitors "outputs/<slug>/competitors.csv" \
  --products "outputs/<slug>/top100.json" \
  --outdir "outputs/<slug>/"
```

Kiểm tra auth trước: `PYTHONPATH=... "$HP" "$SKILL_DIR/../productivity/google-workspace/scripts/setup.py" --check` → phải in `AUTHENTICATED`.

Script tự: kiểm tra auth `google-workspace` → tạo Sheet 4 tab (`Summary & Scorecard`, `Keyword Pool`, `Competitors & Insights`, `Meta Ad Library Creatives`) → ghi dữ liệu → format header, freeze, **tô màu cột `Phân loại sản phẩm`** (xanh `#DCFCE7` / vàng `#FEF3C7` / đỏ `#FEE2E2`) → **di chuyển file vào folder Hermes trên Drive** (cần scope Drive, không chỉ Sheets).

Cờ liên quan: `--drive-folder <ID>` đổi folder đích · `--no-drive-folder` để nguyên ở My Drive root · `--csv-only` bỏ qua Sheets.

Nếu chưa auth: script ghi **4 file CSV** vào `outputs/<slug>/sheet/` và in hướng dẫn setup. Vẫn có backup CSV đầy đủ.

Chạy `build_sheet.py` bằng **đúng interpreter có google libs** (interpreter bundled của Hermes — xem `google-workspace` → First-Time Setup). Nếu kết quả in `"sheets": "unavailable: ..."` thì đó là vấn đề credential/interpreter: **đừng quét lại Meta Ad Library** — 4 file CSV trong `sheet/` đã đầy đủ, chỉ cần sửa auth rồi chạy lại riêng Phase 5.

---

## Quy tắc vận hành

- **Một call `browser_exec` = một đơn vị việc có thể chết** (mở trang → chờ → trích → ghi đĩa → `print`). Không nhồi 5 keyword vào một call.
- **Luôn dùng `session="product-research"`** cho mọi call của cùng một phiên research để giữ cookie/trạng thái.
- **CAPTCHA Google** (`429 sorry/index`): dừng ngay, báo người dùng giải trên cửa sổ trình duyệt, không tự bypass.
- **Đừng cố đăng nhập Facebook để phá trần card.** Cookie không tồn tại giữa các lần gọi `browser_exec` (set cookie → gọi lại → mất), nên login xong cũng không dùng lại được. Cứ chạy ẩn danh với facet sweep; nếu số card/query tụt bất thường thì đổi facet, không phải đi login. Không bao giờ tự nhập mật khẩu.
- **Không bịa dữ liệu**: nếu một keyword trả 0 card hợp lệ, ghi 0 và ghi rõ keyword đó; không suy diễn số liệu ad.
- **Đóng tab** sau mỗi phase xong (`js("window.close()")` hoặc `goto_url("about:blank")`) để giải phóng RAM.

## Đầu ra trả cho người dùng

1. Link Google Sheet 4 tab **trong folder Drive `Hermes`** (hoặc đường dẫn 4 CSV nếu chưa auth).
2. Điểm Go/No-Go thị trường **/25** + kết luận GO / CÂN NHẮC / NO-GO.
3. Bộ **15–25 keyword P1**.
4. Bảng Top sản phẩm điểm cao nhất (ưu tiên `>90days` nhiều) + phân loại mới/mới lớn/cũ.
5. **Danh sách domain `Chưa thấy` ở TBN** — đây là danh sách cơ hội triển khai ES, sắp theo điểm giảm dần.
