#!/usr/bin/env python3
"""Build the 4-tab product research Google Sheet (with CSV fallback).

Tabs
----
1. Summary & Scorecard
2. Keyword Pool
3. Competitors & Insights
4. Meta Ad Library Creatives   (colour-coded by product classification)

If the `google-workspace` skill is authenticated this creates a real Google
Spreadsheet. Otherwise it writes the same 4 tabs as CSV under <outdir>/sheet/
so nothing is lost.

Example
-------
    python3 build_sheet.py --title "Research US - Neck Massager" \
        --summary outputs/neck-massager/summary.json \
        --keywords outputs/neck-massager/keywords.csv \
        --competitors outputs/neck-massager/competitors.csv \
        --products outputs/neck-massager/top100.json \
        --outdir outputs/neck-massager
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

TABS = [
    {
        "title": "Summary & Scorecard",
        "headers": ["Hạng mục / Tiêu chí", "Giá trị / Điểm (1-5)", "Ghi chú chi tiết"],
        "widths": [260, 180, 620],
    },
    {
        "title": "Keyword Pool",
        "headers": [
            "Từ khóa", "Nhóm Intent", "Khoảng tìm kiếm/tháng", "Tăng trưởng YoY",
            "Giá thầu Bid Thấp-Cao", "Số kết quả allintitle", "Mức ưu tiên (P1/P2/Loại trừ)",
            "Nguồn phát hiện",
        ],
        "widths": [240, 150, 170, 140, 180, 170, 200, 220],
    },
    {
        "title": "Competitors & Insights",
        "headers": [
            "Loại", "Tên thương hiệu / Nguồn", "Link trang sản phẩm / Chủ đề", "Giá bán",
            "Link Ads Transparency Center", "Thông điệp / Nỗi đau chính",
            "Điểm mạnh / Điểm yếu / Angle đề xuất",
        ],
        "widths": [130, 220, 320, 110, 300, 380, 420],
    },
    {
        "title": "Meta Ad Library Creatives",
        "headers": [
            "Nhà quảng cáo (Domain)", "Tên sản phẩm", "Website sản phẩm",
            "1-7days", "8-30days", "30-60days", "60-90days", ">90days",
            "Active ads", "Tuổi sản phẩm (Ngày chạy đầu tiên)", "Phân loại sản phẩm",
            "Điểm sản phẩm (/100)", "Insight của sản phẩm",
            "Triển khai tại TBN", "Cơ hội triển khai ES", "Từ khóa P1",
        ],
        "widths": [210, 220, 330, 80, 80, 90, 90, 80, 90, 200, 150, 130, 460, 170, 180, 300],
    },
]

CLASS_COLORS = [
    ("Sản phẩm mới", {"red": 0.863, "green": 0.988, "blue": 0.902}),        # #DCFCE7
    ("Sản phẩm mới lớn", {"red": 0.996, "green": 0.953, "blue": 0.780}),    # #FEF3C7
    ("Sản phẩm cũ", {"red": 0.996, "green": 0.886, "blue": 0.886}),         # #FEE2E2
]

HEADER_BG = {"red": 30 / 255, "green": 41 / 255, "blue": 59 / 255}  # #1E293B

# Where research spreadsheets get filed. Override with PR_DRIVE_FOLDER or --drive-folder.
# Default: the owner's "Hermes" Drive folder.
# https://drive.google.com/drive/folders/1bo0pnMXGUB5E5V6mSFjfxvkKoK8KcqhC
DEFAULT_DRIVE_FOLDER = os.environ.get(
    "PR_DRIVE_FOLDER", "1bo0pnMXGUB5E5V6mSFjfxvkKoK8KcqhC"
)


def spreadsheet_id_from_url(url: str) -> str:
    """Extract the spreadsheet id from a docs.google.com URL."""
    m = re.search(r"/spreadsheets/d/([A-Za-z0-9_-]+)", url or "")
    if not m:
        raise ValueError(f"Cannot extract spreadsheet id from {url!r}")
    return m.group(1)


# ---------------------------------------------------------------------------
# data loading
# ---------------------------------------------------------------------------

def read_csv_rows(path: str | None) -> list[list]:
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        print(f"[warn] missing {path}, tab will be empty", file=sys.stderr)
        return []
    with p.open(encoding="utf-8-sig") as f:
        return [row for row in csv.reader(f)]


def summary_rows(path: str | None) -> list[list]:
    """Build the Summary & Scorecard tab from summary.json (or a minimal fallback)."""
    if not path or not Path(path).exists():
        print(f"[warn] missing {path}, summary tab will be minimal", file=sys.stderr)
        return [["(thiếu summary.json)", "", ""]]

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows: list[list] = [
        ["Sản phẩm / Ngách", data.get("keyword", ""), data.get("note", "")],
        ["Thị trường mục tiêu", data.get("market", "Hoa Kỳ (US)"), ""],
        ["Kết luận", data.get("verdict", ""), data.get("reason", "")],
        ["Tổng điểm Go/No-Go", f"{data.get('score_total', '')}/25", ""],
        ["", "", ""],
        ["— CHẤM ĐIỂM 5 TIÊU CHÍ —", "", ""],
    ]
    for crit in data.get("criteria", []):
        rows.append([crit.get("name", ""), crit.get("score", ""), crit.get("note", "")])

    rows.append(["", "", ""])
    rows.append(["— TÓM TẮT —", "", ""])
    rows.append(["Xu hướng (Trends)", "", data.get("trend_summary", "")])
    rows.append(["Khoảng giá phổ biến", "", data.get("price_range", "")])
    rows.append(["Red flags gặp phải", "", data.get("red_flags", "Không")])
    rows.append(["Bộ keyword P1", f"{data.get('p1_count', '')} từ khóa", data.get("p1_list", "")])
    return rows


def product_rows(path: str | None) -> list[list]:
    if not path or not Path(path).exists():
        print(f"[warn] missing {path}, product tab will be empty", file=sys.stderr)
        return []

    products = json.loads(Path(path).read_text(encoding="utf-8"))
    rows: list[list] = []
    for p in products:
        rows.append([
            p.get("domain", ""),
            p.get("product", ""),
            p.get("url", ""),
            p.get("n1_7", 0),
            p.get("n8_30", 0),
            p.get("n30_60", 0),
            p.get("n60_90", 0),
            p.get("n90", 0),
            p.get("active_ads", 0),
            f"{p.get('first_start', '')} ({p.get('age_days', 0)} ngày)",
            p.get("classification", ""),
            p.get("score", "") if p.get("score") is not None else "",
            p.get("insight", ""),
            p.get("es_status", ""),
            p.get("es_opportunity", ""),
            ", ".join(p.get("keywords", [])[:5]),
        ])
    return rows


# ---------------------------------------------------------------------------
# CSV fallback
# ---------------------------------------------------------------------------

def write_csv_bundle(outdir: Path, payload: list[tuple[dict, list[list]]]) -> list[str]:
    sheet_dir = outdir / "sheet"
    sheet_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for tab, rows in payload:
        safe = tab["title"].replace(" & ", "_").replace(" ", "_").replace("/", "_")
        path = sheet_dir / f"{safe}.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(tab["headers"])
            writer.writerows(rows)
        written.append(str(path))
    return written


# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------

def _sheets_service():
    """Import the google-workspace skill's service factory, or return None."""
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    gw = home / "skills" / "productivity" / "google-workspace" / "scripts"
    if not gw.exists():
        return None, "google-workspace skill not installed"
    if not (home / "google_token.json").exists():
        return None, "not authenticated (run google-workspace setup)"
    sys.path.insert(0, str(gw))
    try:
        from google_api import build_service  # noqa: PLC0415
        return build_service("sheets", "v4"), None
    except Exception as exc:  # noqa: BLE001
        return None, f"{type(exc).__name__}: {exc}"


def _drive_service():
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    gw = home / "skills" / "productivity" / "google-workspace" / "scripts"
    sys.path.insert(0, str(gw))
    from google_api import build_service  # noqa: PLC0415

    return build_service("drive", "v3")


def move_to_folder(spreadsheet_id: str, folder_id: str) -> str:
    """Move a Drive file into a target folder. Returns the folder id."""
    drive = _drive_service()
    meta = drive.files().get(fileId=spreadsheet_id, fields="parents").execute()
    previous = ",".join(meta.get("parents") or [])
    drive.files().update(
        fileId=spreadsheet_id,
        addParents=folder_id,
        removeParents=previous or None,
        fields="id,parents,webViewLink",
    ).execute()
    return folder_id


def push_to_sheets(service, title: str, payload: list[tuple[dict, list[list]]]) -> str:
    body = {
        "properties": {"title": title},
        "sheets": [{"properties": {"title": tab["title"]}} for tab, _ in payload],
    }
    created = service.spreadsheets().create(
        body=body, fields="spreadsheetId,spreadsheetUrl,sheets(properties(sheetId,title))"
    ).execute()

    sid = created["spreadsheetId"]
    sheet_ids = {s["properties"]["title"]: s["properties"]["sheetId"] for s in created["sheets"]}

    data = []
    for tab, rows in payload:
        data.append({
            "range": f"'{tab['title']}'!A1",
            "values": [tab["headers"]] + [[str(c) for c in row] for row in rows],
        })
    service.spreadsheets().values().batchUpdate(
        spreadsheetId=sid,
        body={"valueInputOption": "USER_ENTERED", "data": data},
    ).execute()

    requests: list[dict] = []
    for tab, _ in payload:
        sheet_id = sheet_ids[tab["title"]]
        requests.append({
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {"userEnteredFormat": {
                    "backgroundColor": HEADER_BG,
                    "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
                    "wrapStrategy": "WRAP",
                    "verticalAlignment": "MIDDLE",
                }},
                "fields": "userEnteredFormat(backgroundColor,textFormat,wrapStrategy,verticalAlignment)",
            }
        })
        requests.append({
            "updateSheetProperties": {
                "properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1}},
                "fields": "gridProperties.frozenRowCount",
            }
        })
        for idx, width in enumerate(tab["widths"]):
            requests.append({
                "updateDimensionProperties": {
                    "range": {"sheetId": sheet_id, "dimension": "COLUMNS",
                              "startIndex": idx, "endIndex": idx + 1},
                    "properties": {"pixelSize": width},
                    "fields": "pixelSize",
                }
            })

    # Colour-code column K (index 10) on the Meta Ad Library tab by classification.
    product_tab = next((t for t, _ in payload if t["title"] == "Meta Ad Library Creatives"), None)
    if product_tab:
        sheet_id = sheet_ids[product_tab["title"]]
        for label, colour in CLASS_COLORS:
            requests.append({
                "addConditionalFormatRule": {
                    "rule": {
                        "ranges": [{"sheetId": sheet_id, "startRowIndex": 1,
                                    "startColumnIndex": 10, "endColumnIndex": 11}],
                        "booleanRule": {
                            "condition": {"type": "TEXT_EQ",
                                          "values": [{"userEnteredValue": label}]},
                            "format": {"backgroundColor": colour},
                        },
                    },
                    "index": 0,
                }
            })

    service.spreadsheets().batchUpdate(spreadsheetId=sid, body={"requests": requests}).execute()
    return created["spreadsheetUrl"]


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Build the 4-tab product research sheet")
    parser.add_argument("--title", required=True, help="Spreadsheet title")
    parser.add_argument("--summary", default=None, help="summary.json")
    parser.add_argument("--keywords", default=None, help="keywords.csv (tab 2 rows)")
    parser.add_argument("--competitors", default=None, help="competitors.csv (tab 3 rows)")
    parser.add_argument("--products", default=None, help="top100.json (tab 4 rows)")
    parser.add_argument("--outdir", required=True, help="Where to write the CSV fallback")
    parser.add_argument("--csv-only", action="store_true", help="Skip Google Sheets entirely")
    parser.add_argument("--drive-folder", default=DEFAULT_DRIVE_FOLDER,
                        help="Drive folder ID to file the spreadsheet into (default: the user's 'Hermes' folder)")
    parser.add_argument("--no-drive-folder", action="store_true",
                        help="Leave the spreadsheet in My Drive root instead of moving it")
    args = parser.parse_args()

    rows_by_tab = [
        summary_rows(args.summary),
        read_csv_rows(args.keywords),
        read_csv_rows(args.competitors),
        product_rows(args.products),
    ]
    payload = list(zip(TABS, rows_by_tab))

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    csv_files = write_csv_bundle(outdir, payload)

    result = {
        "csv_bundle": csv_files,
        "rows_per_tab": {t["title"]: len(r) for t, r in payload},
    }

    if args.csv_only:
        result["sheets"] = "skipped (--csv-only)"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    service, err = _sheets_service()
    if service is None:
        result["sheets"] = f"unavailable: {err}"
        result["hint"] = (
            "Chạy setup google-workspace để tạo Sheet thật, hoặc import 4 file CSV "
            "trong thư mục sheet/ vào một Google Sheet mới."
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    url = push_to_sheets(service, args.title, payload)
    result["sheets"] = url

    if not args.no_drive_folder and args.drive_folder:
        try:
            move_to_folder(spreadsheet_id_from_url(url), args.drive_folder)
            result["drive_folder"] = (
                f"https://drive.google.com/drive/folders/{args.drive_folder}"
            )
        except Exception as exc:  # noqa: BLE001
            result["drive_folder"] = f"move failed: {type(exc).__name__}: {exc}"

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
