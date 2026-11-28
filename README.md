# Product Research & Meta Ad Library Automation Workspace

Workspace tự động hóa quy trình nghiên cứu sản phẩm/ngành hàng mới tại **thị trường Hoa Kỳ** (chỉ dùng từ khóa **tiếng Anh**, dữ liệu **1–6 tháng gần nhất**), lưu Google Sheets và quét **Top 100 sản phẩm** trên **Meta Ad Library (US + kiểm tra chéo Tây Ban Nha)**.

## Cấu trúc thư mục

```text
product-research-workspace/
├── .agents/
│   ├── rules/sop-research.md               # Quy tắc SOP, thang điểm 25, thang 100 & Meta Ad rules
│   └── skills/product-research/SKILL.md    # Skill điều phối toàn bộ pipeline tự động
├── scripts/
│   ├── google_autocomplete.py              # Script quét Google Autocomplete tiếng Anh (US)
│   └── init_research_sheet.py              # Script tạo Google Sheet 4 tab chuẩn
├── sop/
│   └── sop_goc.txt                         # File SOP gốc
├── inputs/                                 # (Tùy chọn) Thả file CSV từ Keyword Planner vào đây
├── outputs/                                # Lưu bản backup JSON/CSV theo từng sản phẩm
└── README.md
```

## Quy trình tự động 4 giai đoạn

1. **Research Keyword (US - Tiếng Anh - 1 đến 6 tháng gần nhất):** Mở rộng Google Autocomplete (`a-z`, `_`), kiểm tra Google Trends (6 tháng & 1 tháng gần nhất), SERP, Google Shopping, Ads Transparency, Reddit/YouTube để chốt **15–25 từ khóa `P1`**.
2. **Lưu Google Sheets (3 tab đầu):** Tạo Google Sheet với `Summary & Scorecard`, `Keyword Pool`, `Competitors & Insights`.
3. **Quét Meta Ad Library (US - Active & Inactive):** Dùng 15–25 từ khóa `P1` quét **Top 100 sản phẩm** (lọc trùng), thống kê số creative theo mốc `1-7days`, `8-30days`, `30-60days`, `60-90days`, `>90days`, tính tuổi sản phẩm (`Sản phẩm mới` ≤30d / `Sản phẩm mới lớn` 30–90d / `Sản phẩm cũ` >90d), chấm điểm **/100** (ưu tiên cao nhất cho `>90days` nhiều) và rút ra **Insight sản phẩm**.
4. **Kiểm tra chéo Tây Ban Nha (ES):** Dùng bộ từ khóa đó quét tại thị trường **Tây Ban Nha** (cả active + đã tắt); nếu domain nào có ad ở TBN thì note **`Đang triển khai tại TBN`** vào Tab 4 (`Meta Ad Library Creatives`).

## Cách chạy

1. Clone repo về máy:
   ```bash
   git clone https://github.com/tuongnvds-bit/product-research-workspace.git
   ```
2. Mở thư mục `product-research-workspace` làm **Active Workspace** trong Antigravity.
3. Đảm bảo đã bật plugin Google Sheets (`gsheets`) nếu muốn tự động tạo Google Sheet từ `scripts/init_research_sheet.py`.
4. Nhắn cho Agent: `Research sản phẩm: [từ khóa tiếng Anh]` (VD: `Research sản phẩm: neck massager`).
