# Meta Ad Library — Playbook đã verify

Mọi thông số dưới đây đã đo thực tế trên `facebook.com/ads/library` ngày 30/11/2026 (chưa login), viewport 1280×413.

## 1. URL query

```
https://www.facebook.com/ads/library/?active_status=<STATUS>&ad_type=all&country=<CC>&q=<QUERY>&search_type=keyword_unordered&media_type=all
```

| Param | Giá trị | Ghi chú |
|---|---|---|
| `active_status` | `active` \| `inactive` \| `all` | **Chạy `active` và `inactive` thành 2 lượt riêng** — mỗi lượt trả tập kết quả khác nhau |
| `ad_type` | `all` | Bắt buộc |
| `country` | `US` \| `ES` | `US` cho Phase 3, `ES` cho Phase 4 |
| `q` | keyword hoặc domain | URL-encode (`neck%20massager`) |
| `search_type` | `keyword_unordered` | Đừng đổi sang `page` trừ khi quét theo advertiser |
| `media_type` | `all` | Bắt buộc, nếu thiếu FB tự thêm và có thể lọc mất ad |

FB tự thêm `sort_data[mode]=total_impressions&sort_data[direction]=desc` — không cần set.

## 2. Giới hạn thật (quan trọng nhất)

| Tình huống | Số card nạp được |
|---|---|
| **Chưa login** | **~29–30 card/query, không thể tăng** |
| Đã login | Không kiểm chứng được trong môi trường Hermes (xem bên dưới) |

Đo được: `neck massager` US báo `>50,000 results` nhưng chỉ render 29 card. Đã thử đủ 6 cách đển vựt qua trần này, **tất cả đều thất bại**:

| Cách thử | Kết quả |
|---|---|
| `window.scrollBy` lặp 20 lần | vẫn 29 card |
| Scroll đúng container `overflow:auto` (đặt `scrollTop = scrollHeight`) | vẫn 29 card |
| Wheel event qua CDP (`Input.dispatchMouseEvent`) | vẫn 29 card |
| Viewport cao 1400×4000 (`Emulation.setDeviceMetricsOverride`) | vẫn 29 card |
| Endpoint cũ `/ads/library/async/search_ads/` | **404 Not Found** |
| Hook `fetch`/XHR bắt GraphQL khi scroll | chỉ bắt được `AdLibraryFilterContextProviderQuery`; **không có query phân trang nào được gọi** |

Cookie **không tồn tại qua các lần gọi browser_exec** (test: set cookie → gọi lại → mất), và profile Chrome thật đang bị lock nên không import được login. Vì vậy **không thể đăng nhập một lần rồi dùng lại** — mọi kế hoạch dựa vào session đăng nhập đều không khả thi trong môi trường này.

**Hệ quả chiến lược — facet sweep.** Bù bằng bề rộng facet thay vì bề sâu phân trang. Đo thực tế trên `neck massager` (window 2026-11):

| Query | card | ad mới |
|---|---|---|
| `media_type=all, keyword_unordered` | 29 | 29 |
| `media_type=image` | 30 | **30** |
| `media_type=video` | 28 | 6 |
| `media_type=meme` | 29 | **29** |
| `media_type=none` | 0 | 0 |
| `search_type=keyword_exact_phrase` | 26 | **13** |

→ 6 query được **107 ad duy nhất** (~18 ad mới/query). Đây là cơ sở của `mal_plan.py`: 8 facet × N tháng, union lại.

Khung tháng chồng lấn mạnh vì ad top-impression xuất hiện ở mọi khung: đo 5 khung tháng liên tiếp chỉ thêm 46 ad duy nhất (9 ad mới/khung). Vì vậy `--months` mặc định 6; tăng lên chỉ có giá trị khi ngách có nhiều ad mới liên tục.

**Đừng hứa 3000 ad nếu chưa đạt:** báo cáo trung thực `results_total` (từ header), `ads_collected` (dedupe), và lý do dừng. Cap 3000 là **mục tiêu trần**, không phải cam kết.

## 3. Cấu trúc card (không có `<a href>`)

**Điểm quan trọng:** card **không chứa anchor tới landing page**. Toàn bộ FB Ad Library dùng `<div role="button">` + JS handler. Không thể lấy destination URL bằng `querySelector('a').href`. Phải parse **text**.

`innerText` của một card trông như sau (active):

```
Active
Library ID: 2036871433846026
Started running on 28 Feb 2026
Platforms
This ad has multiple versions
EU transparency
Open Drop-down
See ad details
Alibaba.com
Sponsored
Source Health Care on Alibaba.com...
M.ALIBABA.COM
Meridian Detect Muscle Stimulate Laser...
Learn More
```

Và (inactive):

```
Inactive
Library ID: 1941706813044335
10 Dec 2025 - 28 Feb 2026
Platforms
...
```

Suy ra quy tắc parse:

| Trường | Cách lấy |
|---|---|
| `library_id` | `Library ID: (\d+)` |
| `status` | dòng **ngay trước** dòng `Library ID:` — `Active` / `Inactive` |
| `start` | Active: `Started running on (DD Mon YYYY)`; Inactive: vế trái của `DD Mon YYYY - DD Mon YYYY` |
| `end` | Inactive: vế phải range; Active: `null` |
| `advertiser` | dòng **ngay trước** dòng `Sponsored` |
| `domain` | dòng khớp `^[A-Z0-9][A-Z0-9.\-]*\.[A-Z]{2,}$` (link preview, viết HOA) |
| `url` | `https?:\/\/[^\s"'<>]+` trong body — **thường có sẵn** trong text ad, không phải lúc nào cũng có |
| `cta` | `Learn More`, `Shop Now`, `Sign Up`, … (kể cả tiếng Tây Ban Nha: `Más información`, `Comprar ahora`) |

## 4. Cách tìm card container

`Library ID` nằm trong một `div` rất nhỏ. Card thật là **tổ tiên cách 4 cấp** (innerText ~300–900 ký tự, chứa `Sponsored`). Đi lên tối đa 6 cấp, dừng ở node đầu tiên có `innerText.length > 150` và chứa `Sponsored` — bền hơn hard-code số cấp vì FB đổi class liên tục.

Đo được: 7946 div → 232 div chứa "Library ID" → **29 card unique** sau khi dedupe ancestor.

Logic này đã đóng gói trong `scripts/mal_extract.js`.

## 5. Recipe `browser_exec`

```python
import json, time
SKILL_DIR = "/Users/<user>/.hermes/skills/research/product-research"
EXTRACT = open(f"{SKILL_DIR}/scripts/mal_extract.js").read()

url = ("https://www.facebook.com/ads/library/?active_status=active&ad_type=all"
       f"&country=US&q={quote(kw)}&search_type=keyword_unordered&media_type=all")
new_tab(url)
wait_for_load()
time.sleep(6)                      # FB render chậm, 6s là mức an toàn
cards = json.loads(js(EXTRACT))    # trả JSON string, không phải object

# ghi append ngay, không giữ trong RAM
with open(raw_path, "a") as f:
    for c in cards:
        c["keyword"] = kw; c["country"] = "US"
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
print(len(cards), kw)
```

Chỉ cần **1 call cho mỗi (keyword × status)**. Một call chứa 2 keyword là 12s chờ + rủi ro timeout vô ích.

## 6. Modal "Ad details" (khi cần đếm version)

`See ad details` là `<div role="button">`, click bằng JS `.click()` **không mở** (React dùng synthetic event). Phải click bằng toạ độ thật:

```python
box = json.loads(js("""(() => {
  const els=[...document.querySelectorAll('div[role=\"button\"]')]
    .filter(e => (e.innerText||'').trim() === 'See ad details');
  els[0].scrollIntoView({block:'center'});
  const r = els[0].getBoundingClientRect();
  return JSON.stringify({x: Math.round(r.x+r.width/2), y: Math.round(r.y+r.height/2)});
})()"""))
cdp('Input.dispatchMouseEvent', type='mousePressed', x=box['x'], y=box['y'], button='left', clickCount=1)
cdp('Input.dispatchMouseEvent', type='mouseReleased', x=box['x'], y=box['y'], button='left', clickCount=1)
time.sleep(4)
print(js("[...document.querySelectorAll('div[role=\"dialog\"]')].pop().innerText"))
```

Modal trả về: `Ad details`, `Library ID`, `Started running on`, và **`1 of 6`** — số này là **số version của cùng một ad** (rất hữu ích để đếm creative thật của một sản phẩm). Modal KHÔNG làm lộ thêm destination URL.

## 7. Failure modes

| Triệu chứng | Nguyên nhân | Xử lý |
|---|---|---|
| `cards == []` sau 6s | FB chưa render / bị chặn | tăng `time.sleep` lên 10s, `wait_for_load()` lại, thử `ensure_real_tab()` |
| Luôn đúng 29–30 card, scroll không thêm | Giới hạn chưa login | đổi keyword, hoặc nhờ user login qua `browser_vault` |
| Card có text nhưng `domain: null` | Ad không có link preview (page-based ad) | loại card đó — pipeline cần domain để gom sản phẩm |
| `Status` sai | FB đổi thứ tự dòng | kiểm tra lại dòng trước `Library ID:`; nếu không khớp, fallback: có `Started running on` → Active, có range `-` → Inactive |
| Trang ES trả 0 card | Domain chỉ chạy US | **đây là kết quả hợp lệ** — ghi `Chưa thấy` + `Cơ hội triển khai ES = CÓ` |
