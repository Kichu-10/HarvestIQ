
from pathlib import Path
import pandas as pd
import math

INPUT_FILE = Path("data/clean/all_purchases.parquet")
OUTPUT_FILE = Path("data/clean/moisture_review.csv")

df = pd.read_parquet(INPUT_FILE)

purchase_types = [
    "PURCHASE",
    "PUR",
    "KAPAS KHARIDI"
]

is_purchase = (
    df["TYPE"].astype(str).str.strip().str.upper()
    .isin(purchase_types)
)

purchases = df.loc[is_purchase].copy()

# Preserve original moisture value.
purchases["moisture_raw"] = purchases["MOISTURE"]

# Convert numeric values such as 12% into 12.0.
purchases["moisture_numeric"] = pd.to_numeric(
    purchases["MOISTURE"]
    .astype("string")
    .str.strip()
    .str.replace("%", "", regex=False),
    errors="coerce"
)

def calculate_adjustment(value):
    if pd.isna(value):
        return None

    return max(0, math.floor(value - 8 + 1e-9))

purchases["proposed_moisture_deduction_pct"] = (
    purchases["moisture_numeric"].apply(calculate_adjustment)
)

def classify_moisture(row):
    raw = row["moisture_raw"]

    if pd.isna(raw) or str(raw).strip() == "":
        return "MISSING_MOISTURE"

    if pd.isna(row["moisture_numeric"]):
        return "NON_NUMERIC_REQUIRES_REVIEW"

    return "NUMERIC_MOISTURE_REVIEWABLE"

purchases["moisture_status"] = purchases.apply(
    classify_moisture,
    axis=1
)

# Select fields for review. Exclude personal information.
columns = [
    "TXN_NO",
    "source_file",
    "source_month",
    "TXN_DATE",
    "TYPE",
    "GRADE",
    "QTY",
    "UNIT",
    "RATE",
    "AMOUNT",
    "moisture_raw",
    "moisture_numeric",
    "proposed_moisture_deduction_pct",
    "DEDUCTION_KG",
    "moisture_status"
]

review = purchases[
    [col for col in columns if col in purchases.columns]
].copy()

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
review.to_csv(OUTPUT_FILE, index=False)

print("=" * 65)
print("HARVESTIQ - MOISTURE REVIEW")
print("=" * 65)

print("Purchase records:", len(review))

print("\n===== MOISTURE STATUS =====")
print(review["moisture_status"].value_counts().to_string())

print("\n===== PROPOSED DEDUCTION DISTRIBUTION =====")
print(
    review["proposed_moisture_deduction_pct"]
    .value_counts(dropna=False)
    .sort_index()
    .to_string()
)

print("\n===== SAMPLE REVIEW RECORDS =====")
print(review.head(15).to_string(index=False))

print("\nSaved to:", OUTPUT_FILE)
print("=" * 65)

