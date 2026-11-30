#!/usr/bin/env python3
"""Plan a Meta Ad Library sweep: ordered query URLs with a hard ad cap.

Why a sweep: an unauthenticated Ad Library session renders at most ~29-30 cards
per query no matter how you scroll (measured 30 Nov 2026). Scrolling, a taller
viewport, and the legacy async endpoint all fail. The only way to accumulate
thousands of ads is to facet the same keyword many ways and union the results:

    media_type  x  search_type  x  month window  x  active_status

Each facet returns a different top-30 slice, ordered by impressions (desc), so
the union approximates "the first N ads by impressions".

Commands
--------
plan    Emit the ordered query list, skipping queries already in the store.
status  Report the ad cap state for a keyword.

Examples
--------
    # 1. find out how many ads exist (open the URL, read results_total)
    # 2. plan the sweep
    python3 mal_plan.py plan --keyword "neck massager" --status active \\
        --total-results 4600 --store outputs/neck-massager/raw_ads.jsonl \\
        --months 6 --out outputs/neck-massager/plan_active.json

    # 3. run the plan, appending after each query (see SKILL.md Phase 3)
    # 4. re-plan to see what is left
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import quote

BASE = "https://www.facebook.com/ads/library/"

# Facets verified to return substantially different slices of the same keyword.
FACETS = [
    {"media_type": "all", "search_type": "keyword_unordered"},
    {"media_type": "image", "search_type": "keyword_unordered"},
    {"media_type": "video", "search_type": "keyword_unordered"},
    {"media_type": "meme", "search_type": "keyword_unordered"},
    {"media_type": "all", "search_type": "keyword_exact_phrase"},
    {"media_type": "image", "search_type": "keyword_exact_phrase"},
    {"media_type": "video", "search_type": "keyword_exact_phrase"},
    {"media_type": "meme", "search_type": "keyword_exact_phrase"},
]

# Deep-scan rule: a keyword above this many ads gets capped instead of crawled.
DEEP_MODE_THRESHOLD = 1000
DEFAULT_CAP = 3000


def month_windows(months: int, today: date | None = None) -> list[dict]:
    """Most-recent-first list of calendar-month windows."""
    today = today or date.today()
    out: list[dict] = []
    year, month = today.year, today.month
    for _ in range(months):
        start = date(year, month, 1)
        end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
        end = end.fromordinal(end.toordinal() - 1)
        if end > today:
            end = today
        out.append({
            "label": f"{year:04d}-{month:02d}",
            "min": start.isoformat(),
            "max": end.isoformat(),
        })
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    return out


def query_key(country: str, status: str, facet: dict, window: dict | None) -> str:
    win = window["label"] if window else "all"
    return f"{country}|{status}|{facet['media_type']}|{facet['search_type']}|{win}"


def build_url(keyword: str, country: str, status: str, facet: dict,
              window: dict | None) -> str:
    parts = [
        f"active_status={status}",
        "ad_type=all",
        f"country={country}",
        f"q={quote(keyword)}",
        f"search_type={facet['search_type']}",
        f"media_type={facet['media_type']}",
        # Explicit: highest impressions first (the SOP's required ordering).
        "sort_data[mode]=total_impressions",
        "sort_data[direction]=desc",
    ]
    if window:
        parts.append(f"start_date[min]={window['min']}")
        parts.append(f"start_date[max]={window['max']}")
    return BASE + "?" + "&".join(parts)


def loaded_keys(store: Path) -> set[str]:
    keys: set[str] = set()
    if not store.exists():
        return keys
    with store.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("query_key"):
                keys.add(rec["query_key"])
    return keys


def store_counts(store: Path) -> dict[tuple[str, str], int]:
    """Unique ads collected per (keyword, country)."""
    counts: dict[tuple[str, str], int] = {}
    seen: set[str] = set()
    if not store.exists():
        return counts
    with store.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            lid = rec.get("library_id")
            if not lid or lid in seen:
                continue
            seen.add(lid)
            key = (rec.get("keyword", "?"), (rec.get("country") or "").upper())
            counts[key] = counts.get(key, 0) + 1
    return counts


def cmd_plan(args: argparse.Namespace) -> None:
    deep = args.total_results is None or args.total_results > args.total_skip_threshold
    windows = month_windows(args.months)
    if args.no_windows:
        windows = [None]

    store = Path(args.store) if args.store else None
    done = loaded_keys(store) if store else set()
    collected = store_counts(store).get((args.keyword, args.country.upper()), 0) if store else 0

    queries: list[dict] = []
    # Facets first (cheapest way to widen the sample), newest window before older ones.
    for window in windows:
        for facet in FACETS:
            key = query_key(args.country, args.status, facet, window)
            if key in done:
                continue
            queries.append({
                "i": len(queries) + 1,
                "query_key": key,
                "facet": f"{facet['media_type']}/{facet['search_type']}",
                "window": window["label"] if window else "all",
                "url": build_url(args.keyword, args.country, args.status, facet, window),
            })

    cap = args.cap
    remaining = max(0, cap - collected)
    # A query yields at most ~30 cards; never plan more than the cap needs.
    max_queries = max(0, -(-remaining // max(1, args.ads_per_query)))
    truncated = len(queries) > max_queries
    queries = queries[:max_queries]
    for i, q in enumerate(queries, start=1):
        q["i"] = i

    stop_reason = None
    if remaining == 0:
        stop_reason = f"cap reached ({collected}/{cap} ads already collected)"
    elif not queries:
        stop_reason = "no queries left (all facets and windows already swept)"

    plan = {
        "keyword": args.keyword,
        "country": args.country,
        "status": args.status,
        "total_results_reported": args.total_results,
        "deep_mode": deep,
        "rule": (
            f"total_results > {args.total_skip_threshold} -> cap at {cap} ads, sorted by impressions desc"
            if deep else f"total_results <= {args.total_skip_threshold} -> full sweep"
        ),
        "cap": cap,
        "ads_collected": collected,
        "ads_remaining_to_cap": remaining,
        "windows": [w["label"] if w else "all" for w in windows],
        "facets": len(FACETS),
        "queries_done": len(done & {query_key(args.country, args.status, f, w)
                                    for w in windows for f in FACETS}),
        "queries_total": len(queries),
        "truncated_to_cap": truncated,
        "stop_reason": stop_reason,
        "queries": queries,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in plan.items() if k != "queries"}, ensure_ascii=False, indent=2))


def cmd_status(args: argparse.Namespace) -> None:
    store = Path(args.store)
    counts: dict[tuple[str, str], int] = {}
    seen: set[str] = set()
    if store.exists():
        with store.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                lid = rec.get("library_id")
                if not lid or lid in seen:
                    continue
                seen.add(lid)
                key = (rec.get("keyword", "?"), (rec.get("country") or "").upper())
                counts[key] = counts.get(key, 0) + 1

    rows = []
    for (kw, country), n in sorted(counts.items()):
        capped = n >= args.cap
        rows.append({
            "keyword": kw,
            "country": country,
            "ads_collected": n,
            "cap": args.cap,
            "capped": capped,
            "remaining_to_cap": max(0, args.cap - n),
        })
    print(json.dumps({"store": str(store), "total_unique_ads": len(seen), "by_keyword": rows},
                     ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan a Meta Ad Library facet sweep")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Emit ordered query URLs")
    p_plan.add_argument("--keyword", required=True)
    p_plan.add_argument("--country", default="US")
    p_plan.add_argument("--status", default="active", choices=["active", "inactive", "all"])
    p_plan.add_argument("--total-results", type=int, default=None,
                        help="results_total read from the results header")
    p_plan.add_argument("--total-skip-threshold", type=int, default=DEEP_MODE_THRESHOLD,
                        help=f"above this, cap instead of full sweep (default {DEEP_MODE_THRESHOLD})")
    p_plan.add_argument("--cap", type=int, default=DEFAULT_CAP,
                        help=f"max ads to collect per keyword per status (default {DEFAULT_CAP})")
    p_plan.add_argument("--months", type=int, default=6,
                        help="how many calendar months back to sweep (default 6)")
    p_plan.add_argument("--ads-per-query", type=int, default=30,
                        help="expected cards per query; used to stop planning at the cap (default 30)")
    p_plan.add_argument("--no-windows", action="store_true",
                        help="skip date windows (facets only — only for small niches)")
    p_plan.add_argument("--store", default=None, help="raw_ads.jsonl to skip completed queries")
    p_plan.add_argument("--out", required=True)
    p_plan.set_defaults(func=cmd_plan)

    p_status = sub.add_parser("status", help="Report cap state per keyword")
    p_status.add_argument("--store", required=True)
    p_status.add_argument("--cap", type=int, default=DEFAULT_CAP)
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
