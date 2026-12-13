
from pathlib import Path
import pandas as pd

INPUT_FILE = Path("data/clean/conflicting_transaction_review.csv")
OUTPUT_FILE = Path("data/clean/conflict_resolution_analysis.csv")

df = pd.read_csv(INPUT_FILE)

def calculate_expected_amount(row):
    qty = float(row["QTY"])
    rate = float(row["RATE"])
    unit = str(row["UNIT"]).strip().lower()

    # BRD rule: rate >= 3000 is per Qtl.
    if rate >= 3000:
        if unit == "qtl":
            quantity_basis = qty
        elif unit == "man":
            quantity_basis = qty / 5
        elif unit == "kg":
            quantity_basis = qty / 100
        else:
            return None

    # BRD rule: rate below 3000 is per Man.
    else:
        if unit == "man":
            quantity_basis = qty
        elif unit == "qtl":
            quantity_basis = qty * 5
        elif unit == "kg":
            quantity_basis = qty / 20
        else:
            return None

    return quantity_basis * rate


df["expected_amount"] = df.apply(
    calculate_expected_amount,
    axis=1
)

df["amount_difference"] = (
    df["AMOUNT"] - df["expected_amount"]
)

df["difference_percent"] = (
    df["amount_difference"].abs()
    / df["expected_amount"].abs()
    * 100
)

df["amount_assessment"] = df["difference_percent"].apply(
    lambda value:
    "AMOUNT_SUPPORTED"
    if value <= 1
    else "AMOUNT_NOT_SUPPORTED"
)

# Identify repeated identical quantity versions.
df["same_quantity_count"] = (
    df.groupby(["TXN_NO", "QTY", "UNIT"])["TXN_NO"]
    .transform("size")
)

df["review_note"] = df.apply(
    lambda row:
    "Repeated quantity version - check duplicate rows"
    if row["same_quantity_count"] > 1
    else "Compare with other quantity versions and source evidence",
    axis=1
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT_FILE, index=False)

print("=" * 65)
print("HARVESTIQ - CONFLICT RESOLUTION ANALYSIS")
print("=" * 65)

print("Conflicting transaction IDs:", df["TXN_NO"].nunique())
print("Records analyzed:", len(df))

print("\n===== AMOUNT ASSESSMENT =====")
print(df["amount_assessment"].value_counts().to_string())

print("\n===== DETAILED RESULTS =====")

columns = [
    "TXN_NO",
    "QTY",
    "UNIT",
    "RATE",
    "AMOUNT",
    "expected_amount",
    "difference_percent",
    "amount_assessment",
    "same_quantity_count"
]

print(
    df[columns].sort_values(
        ["TXN_NO", "QTY"]
    ).to_string(index=False)
)

print("\nSaved to:", OUTPUT_FILE)
print("=" * 65)

