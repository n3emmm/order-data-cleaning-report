import csv
import json
from collections import defaultdict
from datetime import datetime

import requests  # pip install requests

INPUT_FILE = "messy_orders.csv"
CLEAN_FILE = "clean_orders.csv"
SUMMARY_FILE = "summary.json"
WEBHOOK_URL = ""  # paste your n8n Production Webhook URL here, or leave empty

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"]  # 01/10/2026 is read as day/month


def clean_text(value):
    return " ".join(value.split()).title()


def clean_qty(value):
    value = value.strip()
    if not value:
        raise ValueError("quantity is empty")
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"quantity is not a number: {value}")


def clean_price(value):
    value = value.replace("$", "").replace(",", "").strip()
    if not value:
        raise ValueError("price is empty")
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"price is not a number: {value}")


def clean_date(value):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"unknown date format: {value}")


def main():
    seen_ids = set()
    clean_rows = []
    rejected = []

    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            order_id = row["order_id"].strip()

            if order_id in seen_ids:
                rejected.append({"order_id": order_id, "reason": "duplicate order"})
                continue

            try:
                clean_rows.append({
                    "order_id": order_id,
                    "customer": clean_text(row["customer"]),
                    "product": clean_text(row["product"]),
                    "qty": clean_qty(row["qty"]),
                    "price": clean_price(row["price"]),
                    "date": clean_date(row["date"]),
                })
                seen_ids.add(order_id)
            except ValueError as e:
                rejected.append({"order_id": order_id, "reason": str(e)})

    # Summary
    revenue = sum(r["qty"] * r["price"] for r in clean_rows)
    qty_by_product = defaultdict(int)
    for r in clean_rows:
        qty_by_product[r["product"]] += r["qty"]
    top_product = max(qty_by_product, key=qty_by_product.get) if qty_by_product else None

    summary = {
        "total_orders": len(clean_rows),
        "total_revenue": round(revenue, 2),
        "top_product": top_product,
        "rejected_count": len(rejected),
        "rejected": rejected,
    }

    # Save outputs
    with open(CLEAN_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=clean_rows[0].keys())
        writer.writeheader()
        writer.writerows(clean_rows)

    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # Send to n8n
    if WEBHOOK_URL:
        response = requests.post(WEBHOOK_URL, json=summary, timeout=10)
        print("Sent to n8n:", response.status_code)


if __name__ == "__main__":
    main()
