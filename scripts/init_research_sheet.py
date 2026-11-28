#!/usr/bin/env python3
"""Initialize a standardized 4-tab Google Sheet for a product research run."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys


TABS = [
    {
        "title": "Summary & Scorecard",
        "headers": [
            "Hạng mục / Tiêu chí",
            "Giá trị / Điểm (1-5)",
            "Ghi chú chi tiết",
        ],
    },
    {
        "title": "Keyword Pool",
        "headers": [
            "Từ khóa",
            "Nhóm Intent",
            "Khoảng tìm kiếm/tháng",
            "Tăng trưởng YoY",
            "Giá thầu Bid Thấp-Cao",
            "Số kết quả allintitle",
            "Mức ưu tiên (P1/P2/Loại trừ)",
            "Nguồn phát hiện",
        ],
    },
    {
        "title": "Competitors & Insights",
        "headers": [
            "Loại",
            "Tên thương hiệu / Nguồn",
            "Link trang sản phẩm / Chủ đề",
            "Giá bán",
            "Link Ads Transparency Center",
            "Thông điệp / Nỗi đau chính",
            "Điểm mạnh / Điểm yếu / Angle đề xuất",
        ],
    },
    {
        "title": "Meta Ad Library Creatives",
        "headers": [
            "Nhà quảng cáo (Domain)",
            "Tên sản phẩm",
            "Website sản phẩm",
            "1-7days",
            "8-30days",
            "30-60days",
            "60-90days",
            ">90days",
            "Tuổi sản phẩm (Ngày chạy đầu tiên)",
            "Phân loại sản phẩm",
            "Điểm sản phẩm (/100)",
            "Insight của sản phẩm",
            "Triển khai tại TBN",
            "Từ khóa P1",
        ],
    },
]


def run_gsheets(args: list[str]) -> str:
    """Run a gsheets CLI command and return stdout."""
    proc = subprocess.run(["gsheets", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"gsheets {' '.join(args)} failed:\n{proc.stderr or proc.stdout}")
    return proc.stdout.strip()


def col_letter(idx: int) -> str:
    """Convert 1-based column index to Excel/Sheets column letter."""
    result = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        result = chr(65 + rem) + result
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a 4-tab Product Research Google Sheet")
    parser.add_argument("--title", required=True, help="Spreadsheet title")
    args = parser.parse_args()

    created_raw = run_gsheets(["mutate", "create", "--title", args.title, "--json"])
    spreadsheet_id = None
    try:
        created = json.loads(created_raw)
        spreadsheet_id = created.get("spreadsheetId") or created.get("id")
    except json.JSONDecodeError:
        match = re.search(r"\(ID:\s*([A-Za-z0-9_-]+)\)", created_raw)
        if match:
            spreadsheet_id = match.group(1)

    if not spreadsheet_id:
        print(f"Unexpected response: {created_raw}", file=sys.stderr)
        sys.exit(1)

    # Rename default Sheet1 (sheetId 0) to first tab
    run_gsheets(["mutate", "rename-sheet", spreadsheet_id, "--sheet-id", "0", "--title", TABS[0]["title"]])

    # Add remaining tabs
    for tab in TABS[1:]:
        run_gsheets(["mutate", "add-sheet", spreadsheet_id, "--title", tab["title"]])

    # Fetch sheet IDs so we can format and freeze headers on every tab
    sheets_raw = run_gsheets(["readonly", "list-sheets", spreadsheet_id, "--json"])
    sheets_info = json.loads(sheets_raw)
    sheet_id_by_title = {}
    items = sheets_info if isinstance(sheets_info, list) else sheets_info.get("sheets", [])
    for item in items:
        props = item.get("properties", item)
        title = props.get("title")
        sid = props.get("sheetId")
        if sid is None:
            sid = props.get("sheet_id")
        if sid is None:
            sid = props.get("id")
        if title is not None and sid is not None:
            sheet_id_by_title[title] = str(sid)

    for tab in TABS:
        title = tab["title"]
        headers = tab["headers"]
        end_col_ltr = col_letter(len(headers))
        header_row = ",".join(h.replace(",", "\\,") for h in headers)
        run_gsheets(["mutate", "write", spreadsheet_id, f"'{title}'!A1:{end_col_ltr}1", header_row])

        sid = sheet_id_by_title.get(title)
        if sid is not None:
            run_gsheets([
                "mutate", "format", spreadsheet_id,
                "--sheet-id", sid,
                "--start-row", "0", "--end-row", "1",
                "--start-col", "0", "--end-col", str(len(headers)),
                "--bold", "--bg-color", "#1E293B", "--fg-color", "#FFFFFF", "--wrap",
            ])
            run_gsheets(["mutate", "freeze", spreadsheet_id, "--sheet-id", sid, "--rows", "1"])

    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
    print(json.dumps({"spreadsheet_id": spreadsheet_id, "url": url}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
