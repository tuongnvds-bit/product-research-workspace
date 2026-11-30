#!/usr/bin/env python3
"""Meta Ad Library store: append scraped ads crash-safely, then aggregate into products.

Commands
--------
add     Append a JSON array of ad cards (from scripts/mal_extract.js) to a JSONL store.
build   Aggregate the store into one row per product with age buckets + metrics.

Examples
--------
    python3 mal_store.py add   --store outputs/neck-massager/raw_ads.jsonl \
                               --cards cards.json --keyword "neck massager" --country US
    python3 mal_store.py build --store outputs/neck-massager/raw_ads.jsonl \
                               --out outputs/neck-massager/products.json
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

DATE_FMT = "%d %b %Y"

# Marketplace/B2B domains are not competitors — they flood keyword searches with
# sourcing listings that would otherwise crowd the Top 100.
MARKETPLACE_BLOCKLIST = (
    "alibaba.com", "aliexpress.com", "amazon.com", "temu.com", "shein.com",
    "walmart.com", "ebay.com", "etsy.com", "shop.com", "tiktok.com",
    "wish.com", "dhgate.com", "made-in-china.com", "globalsources.com",
    "target.com", "bestbuy.com", "costco.com", "wayfair.com", "wish.com",
)


def is_marketplace(domain: str, extra: set[str] | None = None) -> bool:
    blocked = set(MARKETPLACE_BLOCKLIST) | (extra or set())
    return any(domain == b or domain.endswith("." + b) for b in blocked)

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), DATE_FMT).date()
    except ValueError:
        return None


def norm_domain(value: str | None) -> str:
    d = (value or "").strip().lower()
    d = re.sub(r"^https?://", "", d).split("/")[0]
    return d.removeprefix("www.").strip()


def slug_from_url(url: str | None) -> str:
    """Return the last meaningful path segment of a landing page URL."""
    if not url:
        return ""
    path = re.sub(r"^https?://[^/]+", "", url).split("?")[0].split("#")[0]
    segs = [s for s in path.split("/") if s]
    if not segs:
        return ""
    # drop trailing boilerplate segments
    while segs and segs[-1].lower() in {"index", "index.html", "products", "product", "p", "en", "es", "us"}:
        segs.pop()
    return segs[-1].lower()[:80] if segs else ""


def bucket(days: int) -> str:
    """Age bucket label for a single ad, based on how long it has been running."""
    if days <= 7:
        return "1-7"
    if days <= 30:
        return "8-30"
    if days <= 60:
        return "30-60"
    if days <= 90:
        return "60-90"
    return ">90"


def classify(age_days: int) -> str:
    if age_days <= 30:
        return "Sản phẩm mới"
    if age_days <= 90:
        return "Sản phẩm mới lớn"
    return "Sản phẩm cũ"


def running_days(ad: dict, today: date) -> int | None:
    """Days an ad actually ran: Active -> today-start, Inactive -> end-start."""
    start = parse_date(ad.get("start"))
    if not start:
        return None
    if str(ad.get("status", "")).lower() == "active":
        return max(0, (today - start).days)
    end = parse_date(ad.get("end")) or today
    return max(0, (end - start).days)


def load_store(path: Path) -> list[dict]:
    """Read the JSONL store, deduping by library_id (last write wins)."""
    if not path.exists():
        return []
    by_id: dict[str, dict] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("library_id"):
                by_id[rec["library_id"]] = rec
    return list(by_id.values())


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_add(args: argparse.Namespace) -> None:
    store = Path(args.store)
    store.parent.mkdir(parents=True, exist_ok=True)

    cards = json.loads(Path(args.cards).read_text(encoding="utf-8"))
    if isinstance(cards, str):
        cards = json.loads(cards)
    if isinstance(cards, dict):
        cards = cards.get("cards", [])

    # The browser stamps every card with its query identity; args override it.
    def stamp(key: str, arg: str | None) -> str | None:
        if arg:
            return arg
        for card in cards:
            if card.get(key):
                return card[key]
        return None

    query_key = stamp("query_key", args.query_key)
    facet = stamp("facet", args.facet)
    window = stamp("window", args.window)

    seen = {r["library_id"] for r in load_store(store) if r.get("library_id")}
    added = skipped = 0
    with store.open("a", encoding="utf-8") as f:
        for card in cards:
            lid = card.get("library_id")
            if not lid:
                continue
            if lid in seen:
                skipped += 1
                continue
            card["keyword"] = args.keyword
            card["country"] = args.country
            card["domain"] = norm_domain(card.get("domain"))
            if query_key:
                card["query_key"] = query_key
            if facet:
                card["facet"] = facet
            if window:
                card["window"] = window
            f.write(json.dumps(card, ensure_ascii=False) + "\n")
            seen.add(lid)
            added += 1
        # Marker line so a query that returned only duplicates still counts as done.
        if query_key:
            f.write(json.dumps({
                "type": "query",
                "query_key": query_key,
                "keyword": args.keyword,
                "country": args.country,
                "facet": facet,
                "window": window,
                "added": added,
            }, ensure_ascii=False) + "\n")
    print(json.dumps({"added": added, "skipped_dupe": skipped, "store_total": len(seen),
                      "query_key": query_key}, ensure_ascii=False))


def cmd_build(args: argparse.Namespace) -> None:
    today = parse_date(args.today) if args.today else date.today()
    ads = load_store(Path(args.store))

    extra_block = {d.strip().lower() for d in (args.exclude_domains or "").split(",") if d.strip()}

    groups: dict[tuple[str, str], list[dict]] = {}
    dropped_no_domain = 0
    dropped_marketplace = 0
    for ad in ads:
        domain = norm_domain(ad.get("domain"))
        if not domain:
            dropped_no_domain += 1
            continue
        if not args.keep_marketplaces and is_marketplace(domain, extra_block):
            dropped_marketplace += 1
            continue
        key = (domain, slug_from_url(ad.get("url")))
        groups.setdefault(key, []).append(ad)

    products: list[dict] = []
    for (domain, slug), group in groups.items():
        total = {"1-7": 0, "8-30": 0, "30-60": 0, "60-90": 0, ">90": 0}
        active = {"1-7": 0, "8-30": 0, "30-60": 0, "60-90": 0, ">90": 0}
        days_list: list[int] = []
        starts: list[date] = []
        active_ads = 0
        url = ""
        keywords: set[str] = set()

        for ad in group:
            d = running_days(ad, today)
            if d is None:
                continue
            b = bucket(d)
            total[b] += 1
            days_list.append(d)
            is_active = str(ad.get("status", "")).lower() == "active"
            if is_active:
                active[b] += 1
                active_ads += 1
            start = parse_date(ad.get("start"))
            if start:
                starts.append(start)
            if ad.get("url") and not url:
                url = ad["url"]
            if ad.get("keyword"):
                keywords.add(ad["keyword"])

        if not starts:
            continue

        first_start = min(starts)
        age_days = (today - first_start).days
        avg_days = round(sum(days_list) / len(days_list), 1) if days_list else 0.0
        max_days = age_days

        passes = (
            active_ads > 3
            and (active["1-7"] + active["8-30"]) > 0
            and (active["30-60"] + active["60-90"] + active[">90"]) > 0
        )

        products.append({
            "domain": domain,
            "product": slug or domain,
            "url": url or f"https://{domain}",
            "ads_total": len(group),
            "active_ads": active_ads,
            "n1_7": total["1-7"],
            "n8_30": total["8-30"],
            "n30_60": total["30-60"],
            "n60_90": total["60-90"],
            "n90": total[">90"],
            "a1_7": active["1-7"],
            "a8_30": active["8-30"],
            "a30_60": active["30-60"],
            "a60_90": active["60-90"],
            "a90": active[">90"],
            "avg_days": avg_days,
            "max_days": max_days,
            "first_start": first_start.isoformat(),
            "age_days": age_days,
            "classification": classify(age_days),
            "passes_filter": passes,
            "keywords": sorted(keywords),
        })

    products.sort(key=lambda p: (-p["active_ads"], -p["n90"], -p["avg_days"]))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "ads_in_store": len(ads),
        "ads_dropped_no_domain": dropped_no_domain,
        "ads_dropped_marketplace": dropped_marketplace,
        "products": len(products),
        "passing_filter": sum(1 for p in products if p["passes_filter"]),
        "today": today.isoformat(),
        "out": str(out),
    }, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Meta Ad Library ad store + product aggregation")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Append scraped ad cards to the JSONL store")
    p_add.add_argument("--store", required=True, help="Path to raw_ads.jsonl")
    p_add.add_argument("--cards", required=True, help="JSON file with the card array")
    p_add.add_argument("--keyword", required=True)
    p_add.add_argument("--country", default="US")
    p_add.add_argument("--query-key", default=None,
                       help="Query identity from mal_plan.py (marks the query as done)")
    p_add.add_argument("--facet", default=None, help="e.g. image/keyword_unordered")
    p_add.add_argument("--window", default=None, help="e.g. 2026-11 or 'all'")
    p_add.set_defaults(func=cmd_add)

    p_build = sub.add_parser("build", help="Aggregate ads into one row per product")
    p_build.add_argument("--store", required=True)
    p_build.add_argument("--out", required=True)
    p_build.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD)")
    p_build.add_argument("--exclude-domains", default=None,
                         help="Comma-separated extra domains to drop (e.g. 'myshop.com,foo.store')")
    p_build.add_argument("--keep-marketplaces", action="store_true",
                         help="Keep alibaba/amazon/temu/etc. (default: dropped)")
    p_build.set_defaults(func=cmd_build)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
