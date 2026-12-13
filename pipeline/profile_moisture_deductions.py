
from pathlib import Path
import pandas as pd

INPUT_FILE = Path("data/clean/all_purchases.parquet")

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

purchases = df[is_purchase].copy()

print("=" * 65)
print("HARVESTIQ - MOISTURE AND DEDUCTION PROFILE")
print("=" * 65)

print("\nTotal purchase records:", len(purchases))

print("\n===== MOISTURE VALUES =====")

print(
    purchases["MOISTURE"]
    .fillna("<MISSING>")
    .astype(str)
    .value_counts(dropna=False)
    .sort_index()
    .to_string()
)

print("\n===== DEDUCTION VALUES =====")

print(
    purchases["DEDUCTION_KG"]
    .fillna("<MISSING>")
    .astype(str)
    .value_counts(dropna=False)
    .sort_index()
    .to_string()
)

print("\n===== MOISTURE AND DEDUCTION COMBINATIONS =====")

print(
    purchases.groupby(
        ["MOISTURE", "DEDUCTION_KG"],
        dropna=False
    )
    .size()
    .reset_index(name="records")
    .to_string(index=False)
)

print("\n===== MOISTURE BY TRANSACTION TYPE =====")

print(
    purchases.groupby(
        ["TYPE", "MOISTURE"],
        dropna=False
    )
    .size()
    .to_string()
)

print("\n===== REMARKS FREQUENCY =====")

print(
    purchases["REMARKS"]
    .fillna("<MISSING>")
    .astype(str)
    .value_counts()
    .head(20)
    .to_string()
)

print("\nProfiling completed.")
print("=" * 65)
