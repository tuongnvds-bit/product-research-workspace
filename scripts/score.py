#!/usr/bin/env python3
"""Score Meta Ad Library products /100 and select the Top N.

The score is comparative: each metric is converted to a percentile rank inside the
eligible cohort, then combined with fixed weights. See references/scoring.md.

Example
-------
    python3 score.py --in outputs/neck-massager/products.json \
        --out outputs/neck-massager/top100.json --top 100 \
        --csv outputs/neck-massager/meta_ad_library_top100.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

DEFAULT_WEIGHTS = {
    "n90": 0.40,        # creatives running >90 days — strongest proof of profitability
    "avg_days": 0.30,   # average running days across all ads
    "active_ads": 0.20, # ads currently live
    "max_days": 0.10,   # product age (oldest ad start)
}


# ---------------------------------------------------------------------------
# percentile (midrank) — this is the "comparison" half of the formula
# ---------------------------------------------------------------------------


def percentiles(values: list[float]) -> list[float]:
    """Midrank percentile rank in 0..100 for each value against the whole list."""
    n = len(values)
    if n == 0:
        return []
    if n == 1:
        return [100.0]
    ordered = sorted(values)
    out: list[float] = []
    for v in values:
        below = sum(1 for x in ordered if x < v)
        equal = sum(1 for x in ordered if x == v)
        out.append(100.0 * (below + 0.5 * equal) / n)
    return out


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------


def score_cohort(products: list[dict], weights: dict[str, float]) -> list[dict]:
    if not products:
        return []

    metric_keys = list(weights)
    columns: dict[str, list[float]] = {}
    for key in metric_keys:
        columns[key] = [float(p.get(key) or 0) for p in products]

    ranks: dict[str, list[float]] = {k: percentiles(v) for k, v in columns.items()}

    for idx, product in enumerate(products):
        score = sum(weights[k] * ranks[k][idx] for k in metric_keys)
        product["score"] = round(score, 1)
        product["rank_parts"] = {k: round(ranks[k][idx], 1) for k in metric_keys}

    products.sort(key=lambda p: -p["score"])
    for i, product in enumerate(products, start=1):
        product["rank"] = i
    return products


# ---------------------------------------------------------------------------
# io
# ---------------------------------------------------------------------------

CSV_FIELDS = [
    "Nhà quảng cáo (Domain)",
    "Tên sản phẩm",
    "Website sản phẩm",
    "1-7days",
    "8-30days",
    "30-60days",
    "60-90days",
    ">90days",
    "Active ads",
    "Tuổi sản phẩm (Ngày chạy đầu tiên)",
    "Phân loại sản phẩm",
    "Điểm sản phẩm (/100)",
    "Insight của sản phẩm",
    "Triển khai tại TBN",
    "Cơ hội triển khai ES",
    "Từ khóa P1",
]


def to_row(product: dict) -> list:
    return [
        product.get("domain", ""),
        product.get("product", ""),
        product.get("url", ""),
        product.get("n1_7", 0),
        product.get("n8_30", 0),
        product.get("n30_60", 0),
        product.get("n60_90", 0),
        product.get("n90", 0),
        product.get("active_ads", 0),
        f"{product.get('first_start', '')} ({product.get('age_days', 0)} ngày)",
        product.get("classification", ""),
        product.get("score", 0),
        product.get("insight", ""),
        product.get("es_status", ""),
        product.get("es_opportunity", ""),
        ", ".join(product.get("keywords", [])[:5]),
    ]


def parse_weights(raw: str | None) -> dict[str, float]:
    if not raw:
        return dict(DEFAULT_WEIGHTS)
    weights: dict[str, float] = {}
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        key, _, value = part.partition("=")
        key = key.strip()
        if key not in DEFAULT_WEIGHTS:
            raise SystemExit(f"Unknown weight key '{key}'. Valid: {', '.join(DEFAULT_WEIGHTS)}")
        weights[key] = float(value)
    missing = set(DEFAULT_WEIGHTS) - set(weights)
    if missing:
        raise SystemExit(f"Missing weight keys: {', '.join(sorted(missing))}")
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise SystemExit(f"Weights must sum to 1.0, got {total}")
    return weights


def main() -> None:
    parser = argparse.ArgumentParser(description="Score and rank Meta Ad Library products /100")
    parser.add_argument("--in", dest="inp", required=True, help="products.json from mal_store.py build")
    parser.add_argument("--out", required=True, help="top<N>.json output path")
    parser.add_argument("--top", type=int, default=100)
    parser.add_argument("--csv", default=None, help="Optional CSV export path")
    parser.add_argument("--weights", default=None, help="e.g. n90=0.4,avg_days=0.3,active_ads=0.2,max_days=0.1")
    parser.add_argument("--min-active", type=int, default=4,
                        help="Minimum live ads (default 4 = '>3 active ads' per SOP)")
    parser.add_argument("--relaxed", action="store_true",
                        help="Drop the 'has a fresh ad in 1-7/8-30d' requirement. "
                             "Use only when a mature niche yields too few products.")
    parser.add_argument("--min-ads", type=int, default=0,
                        help="Minimum ads ever seen for the product (default 0). "
                             "Set 5+ on thin niches: a domain with 1 ad running 400 days "
                             "otherwise outranks a real operator with 40 active ads, because "
                             "percentile ranking has no notion of scale.")
    args = parser.parse_args()

    weights = parse_weights(args.weights)
    products = json.loads(Path(args.inp).read_text(encoding="utf-8"))

    if args.min_ads:
        before = len(products)
        products = [p for p in products if int(p.get("ads_total") or 0) >= args.min_ads]
        if before != len(products):
            print(f"[info] --min-ads {args.min_ads}: kept {len(products)}/{before} products",
                  file=__import__("sys").stderr)

    def eligible_now(p: dict) -> bool:
        if int(p.get("active_ads") or 0) < args.min_active:
            return False
        has_long = (p.get("a30_60", 0) + p.get("a60_90", 0) + p.get("a90", 0)) > 0
        if not has_long:
            return False
        if args.relaxed:
            return True
        return (p.get("a1_7", 0) + p.get("a8_30", 0)) > 0

    eligible = [p for p in products if eligible_now(p)]
    rejected = len(products) - len(eligible)

    scored = score_cohort(eligible, weights)[: args.top]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scored, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.csv:
        csv_path = Path(args.csv)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_FIELDS)
            for product in scored:
                writer.writerow(to_row(product))

    summary = {
        "products_total": len(products),
        "rejected_by_filter": rejected,
        "eligible": len(eligible),
        "selected": len(scored),
        "weights": weights,
        "score_max": scored[0]["score"] if scored else 0,
        "score_min": scored[-1]["score"] if scored else 0,
        "out": str(out),
        "csv": args.csv,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if len(scored) < args.top:
        print(
            f"[warn] Chỉ có {len(scored)} sản phẩm đạt chuẩn (mục tiêu {args.top}). "
            "Bổ sung keyword hoặc đăng nhập Facebook để lấy thêm card.",
            file=__import__("sys").stderr,
        )


if __name__ == "__main__":
    main()
