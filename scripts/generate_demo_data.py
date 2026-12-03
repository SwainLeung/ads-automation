"""Create clearly labelled fictional CSV reports for the Operation Dashboard demo."""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path


def write(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="demo")
    parser.add_argument("--today", default="2026-11-02", help="Monday makes the weekly R06-R08 demo visible.")
    args = parser.parse_args()
    root, today = Path(args.root), date.fromisoformat(args.today)
    cutoff, start = today - timedelta(days=7), today - timedelta(days=37)
    days = [start + timedelta(days=n) for n in range((cutoff - start).days + 1)]
    ap, st, placement = [], [], []
    for n, current in enumerate(days):
        d = current.isoformat()
        ap += [
            {"date": d, "campaign": "SP-Demo-Poor", "sku": "DEMO-POOR", "impression": 700, "click": 2, "spend": 1.2, "sales": 10 if n % 10 == 0 else 0, "order": 1 if n % 10 == 0 else 0},
            {"date": d, "campaign": "SP-Demo-Auto", "sku": "DEMO-GOOD", "impression": 1000, "click": 3, "spend": 1.0, "sales": 30, "order": 1},
            {"date": d, "campaign": "SP-Demo-OOS", "sku": "DEMO-OOS", "impression": 120, "click": 1, "spend": 0.4, "sales": 0, "order": 0},
        ]
        st += [
            {"date": d, "campaign": "SP-Demo-Poor", "ad_group_id": "AG-POOR", "sku": "DEMO-POOR", "search_term": "cheap roller", "targeting": "roller skates broad", "match_type": "BROAD", "impression": 400, "click": 1, "spend": 0.7, "sales": 0, "order": 0},
            {"date": d, "campaign": "SP-Demo-Poor", "ad_group_id": "AG-POOR", "sku": "DEMO-POOR", "search_term": "Acme roller", "targeting": "brand defense", "match_type": "BROAD", "impression": 350, "click": 1, "spend": 0.7, "sales": 0, "order": 0},
            {"date": d, "campaign": "SP-Demo-Poor", "ad_group_id": "AG-POOR", "sku": "DEMO-POOR", "search_term": "poor intent", "targeting": "roller skates broad", "match_type": "BROAD", "impression": 300, "click": 1, "spend": 1.2, "sales": 10 if n % 10 == 0 else 0, "order": 1 if n % 10 == 0 else 0},
            {"date": d, "campaign": "SP-Demo-Winner", "ad_group_id": "AG-WIN", "sku": "DEMO-GOOD", "search_term": "adult roller skate", "targeting": "adult roller skate", "match_type": "EXACT", "impression": 500, "click": 1, "spend": 0.3, "sales": 10, "order": 1 if n % 3 == 0 else 0},
            {"date": d, "campaign": "SP-Demo-Auto", "ad_group_id": "AG-AUTO", "sku": "DEMO-GOOD", "search_term": "beginner roller skates", "targeting": "close-match", "match_type": "AUTO", "impression": 600, "click": 1, "spend": 0.4, "sales": 15, "order": 1 if n % 4 == 0 else 0},
        ]
        placement.append({"date": d, "campaign": "SP-Demo-Placement", "placement": "Top of Search", "impression": 1500, "click": 2, "spend": 0.9, "sales": 10, "order": 1})
    write(root / "input" / "advertised_product.csv", ["date", "campaign", "sku", "impression", "click", "spend", "sales", "order"], ap)
    write(root / "input" / "search_term.csv", ["date", "campaign", "ad_group_id", "sku", "search_term", "targeting", "match_type", "impression", "click", "spend", "sales", "order"], st)
    write(root / "input" / "placement.csv", ["date", "campaign", "placement", "impression", "click", "spend", "sales", "order"], placement)
    inventory = [
        {"sku": "DEMO-OOS", "status": "0", "available": 0, "days_of_supply": 0, "units_shipped_t30": 12, "price": 20, "snapshot_date": (today - timedelta(days=1)).isoformat()},
        {"sku": "DEMO-LOW", "status": "1", "available": 18, "days_of_supply": 18, "units_shipped_t30": 30, "price": 20, "snapshot_date": (today - timedelta(days=1)).isoformat()},
        {"sku": "DEMO-POOR", "status": "2", "available": 300, "days_of_supply": 60, "units_shipped_t30": 150, "price": 20, "snapshot_date": (today - timedelta(days=1)).isoformat()},
        {"sku": "DEMO-GOOD", "status": "2", "available": 500, "days_of_supply": 90, "units_shipped_t30": 150, "price": 20, "snapshot_date": (today - timedelta(days=1)).isoformat()},
    ]
    write(root / "input" / "inventory.csv", ["sku", "status", "available", "days_of_supply", "units_shipped_t30", "price", "snapshot_date"], inventory)
    config = {"mode": "DRY_RUN", "target_order": 78, "target_cvr": 0.10, "target_ctr": 0.015, "target_acos": 0.25, "gross_margin": 0.35, "brand_terms": ["Acme"], "protected_terms": [], "default_price": 20, "max_new_per_week": 3, "max_daily_actions": 500}
    (root / "settings.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "README.md").write_text("---\nversion: \"1.0.0\"\nlast_modified: \"2026-11-04\"\ncycle: \"per-run\"\nowner: \"ads-automation\"\n---\n\n# 虚拟演示数据\n\n本目录仅含虚拟 Amazon SP 报表，用于演示 P0/P1/P2、审批与护栏阻止的 Operation Dashboard。不得与真实 input/ 混用。\n", encoding="utf-8")
    print(json.dumps({"root": str(root), "today": str(today), "days": len(days), "fictional": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
