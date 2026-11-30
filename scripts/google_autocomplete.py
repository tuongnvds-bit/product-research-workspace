#!/usr/bin/env python3
"""Expand a seed keyword using Google Autocomplete (base, a-z, prefix, modifiers).

Usage:
    python3 google_autocomplete.py --keyword "neck massager" --gl us --hl en \
        --output-dir outputs/neck-massager
"""

from __future__ import annotations

import argparse
import csv
import json
import string
import time
import urllib.parse
import urllib.request
from pathlib import Path

SUGGEST_URL = "https://suggestqueries.google.com/complete/search"

MODIFIERS_BY_LANG = {
    "en": ["best", "portable", "mini", "wireless", "for", "review", "price"],
    "es": ["mejor", "comprar", "precio", "opiniones", "barato", "para"],
    "vi": ["mua", "giá", "review", "tốt nhất", "mini", "chính hãng", "loại nào tốt"],
}


def fetch_suggestions(query: str, gl: str, hl: str, retries: int = 2) -> list[str]:
    """Fetch Google Autocomplete suggestions for a single query string."""
    params = urllib.parse.urlencode({"client": "firefox", "gl": gl, "hl": hl, "q": query})
    req = urllib.request.Request(
        f"{SUGGEST_URL}?{params}",
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
    )
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
                return [str(item).strip() for item in payload[1] if str(item).strip()]
            return []
        except Exception as exc:  # noqa: BLE001 - network best effort
            if attempt == retries:
                print(f"[warn] Failed query '{query}': {exc}")
            else:
                time.sleep(1.5 * (attempt + 1))
    return []


def expand_keyword(keyword: str, gl: str, hl: str, delay: float = 0.12) -> list[dict[str, str]]:
    """Run SOP Step 1.2 expansion: base, underscore prefix, a-z suffixes, intent modifiers."""
    queries: list[tuple[str, str]] = [(keyword, "base"), (f"_ {keyword}", "prefix_underscore")]
    for letter in string.ascii_lowercase:
        queries.append((f"{keyword} {letter}", f"suffix_{letter}"))
    for mod in MODIFIERS_BY_LANG.get(hl.lower(), MODIFIERS_BY_LANG["en"]):
        queries.append((f"{mod} {keyword}", f"modifier_{mod}"))

    seen: set[str] = set()
    results: list[dict[str, str]] = []
    for query_text, pattern in queries:
        for suggestion in fetch_suggestions(query_text, gl=gl, hl=hl):
            norm = suggestion.lower()
            if norm not in seen:
                seen.add(norm)
                results.append({"keyword": suggestion, "source_pattern": pattern, "query": query_text})
        time.sleep(delay)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Google Autocomplete Keyword Expander")
    parser.add_argument("--keyword", required=True, help="Seed product or niche keyword")
    parser.add_argument("--gl", default="us", help="Country code (us, es, vn)")
    parser.add_argument("--hl", default="en", help="Language code (en, es, vi)")
    parser.add_argument("--output-dir", required=True, help="Directory for JSON/CSV results")
    parser.add_argument("--delay", type=float, default=0.12, help="Delay between requests (s)")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = expand_keyword(args.keyword, gl=args.gl, hl=args.hl, delay=args.delay)

    json_path = out_dir / "seed_keywords.json"
    csv_path = out_dir / "seed_keywords.csv"
    json_path.write_text(
        json.dumps(
            {
                "seed_keyword": args.keyword,
                "gl": args.gl,
                "hl": args.hl,
                "total": len(rows),
                "keywords": rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["keyword", "source_pattern", "query"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Collected {len(rows)} unique keywords -> {json_path} & {csv_path}")


if __name__ == "__main__":
    main()
