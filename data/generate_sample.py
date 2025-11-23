"""Generate synthetic transactions CSV for demo purposes.
Usage: python data/generate_sample.py --rows 1000
"""
import argparse
import random
import csv
from datetime import datetime, timedelta

MERCHANTS = [
    ("WholeFoods Market", "Groceries", 50, 150),
    ("Starbucks", "Dining", 3, 12),
    ("Uber", "Transport", 5, 40),
    ("Netflix", "Entertainment", 8, 16),
    ("Electric Co", "Utilities", 30, 200),
    ("Landlord", "Rent", 800, 1500),
    ("City Pharmacy", "Healthcare", 5, 120),
    ("ACME Corp", "Income", -2000, -500),
    ("Local Market", "Groceries", 10, 80),
    ("Cinema XXI", "Entertainment", 6, 40),
]


def random_date(start, end):
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def generate(rows=1000, out_path="data/sample_transactions.csv"):
    start = datetime.now() - timedelta(days=365)
    end = datetime.now()
    with open(out_path, "w", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(
            ["date", "merchant", "description", "amount", "currency"])
        for _ in range(rows):
            m, cat, low, high = random.choice(MERCHANTS)
            amount = round(random.uniform(low, high), 2)
            if cat == "Income":
                amount = round(-abs(amount), 2)
            date = random_date(start, end).strftime("%Y-%m-%d")
            desc = f"{m} purchase"
            # add occasional noise
            if random.random() < 0.05:
                desc += " - promo"
            writer.writerow([date, m, desc, amount, "USD"])
    print(f"Wrote {rows} rows to {out_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', type=int, default=1000)
    parser.add_argument('--out', type=str,
                        default='data/sample_transactions.csv')
    args = parser.parse_args()
    generate(rows=args.rows, out_path=args.out)
