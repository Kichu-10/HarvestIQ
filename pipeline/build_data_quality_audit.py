
from pathlib import Path
import pandas as pd

INPUT_FILE = Path("data/clean/all_purchases.parquet")
OUTPUT_FILE = Path("data/clean/data_quality_audit.csv")

df = pd.read_parquet(INPUT_FILE)

issues = []

def add_issue(mask, issue_type, column, severity, description):
    selected = df.loc[mask].copy()

    for _, row in selected.iterrows():
        issues.append({
            "TXN_NO": row.get("TXN_NO"),
            "source_file": row.get("source_file"),
            "issue_type": issue_type,
            "column": column,
            "severity": severity,
            "description": description
        })

# 1. Missing transaction ID
add_issue(
    df["TXN_NO"].isna() | (df["TXN_NO"].astype(str).str.strip() == ""),
    "MISSING_TRANSACTION_ID",
    "TXN_NO",
    "HIGH",
    "Transaction ID is missing."
)

# 2. Invalid quantity
qty = pd.to_numeric(df["QTY"], errors="coerce")

add_issue(
    qty.isna() | (qty <= 0),
    "INVALID_QUANTITY",
    "QTY",
    "HIGH",
    "Quantity is missing, non-numeric, or not positive."
)

# 3. Invalid rate
rate = pd.to_numeric(df["RATE"], errors="coerce")

add_issue(
    rate.isna() | (rate <= 0),
    "INVALID_RATE",
    "RATE",
    "HIGH",
    "Rate is missing, non-numeric, or not positive."
)

# 4. Invalid amount
amount = pd.to_numeric(df["AMOUNT"], errors="coerce")

add_issue(
    amount.isna() | (amount < 0),
    "INVALID_AMOUNT",
    "AMOUNT",
    "HIGH",
    "Amount is missing, non-numeric, or negative."
)

# 5. Invalid unit
valid_units = ["MAN", "QTL", "KG"]

add_issue(
    ~df["UNIT"].astype(str).str.strip().str.upper().isin(valid_units),
    "UNRECOGNIZED_UNIT",
    "UNIT",
    "HIGH",
    "Unit is missing or not recognized."
)

# 6. Missing grade
add_issue(
    df["GRADE"].isna() |
    (df["GRADE"].astype(str).str.strip() == ""),
    "MISSING_GRADE",
    "GRADE",
    "MEDIUM",
    "Grade is missing."
)

# 7. Missing transaction date
date_values = pd.to_datetime(
    df["TXN_DATE"],
    errors="coerce",
    dayfirst=True,
    format="mixed"
)

add_issue(
    date_values.isna(),
    "INVALID_TRANSACTION_DATE",
    "TXN_DATE",
    "HIGH",
    "Transaction date could not be parsed."
)

# 8. Missing moisture on purchase transactions
purchase_types = [
    "PURCHASE",
    "PUR",
    "KAPAS KHARIDI"
]

is_purchase = (
    df["TYPE"].astype(str).str.strip().str.upper()
    .isin(purchase_types)
)

moisture_missing = (
    df["MOISTURE"].isna() |
    df["MOISTURE"].astype(str).str.strip().str.upper().isin(
        ["", "NAN", "NONE"]
    )
)

add_issue(
    is_purchase & moisture_missing,
    "MISSING_PURCHASE_MOISTURE",
    "MOISTURE",
    "MEDIUM",
    "Purchase transaction has no moisture value."
)

# 9. Unknown transaction type
valid_types = [
    "PURCHASE",
    "PUR",
    "KAPAS KHARIDI",
    "SEED SALE",
    "SALE",
    "LINT SALE"
]

add_issue(
    ~df["TYPE"].astype(str).str.strip().str.upper().isin(valid_types),
    "UNKNOWN_TRANSACTION_TYPE",
    "TYPE",
    "MEDIUM",
    "Transaction type is not recognized."
)

# Save results
audit = pd.DataFrame(issues)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
audit.to_csv(OUTPUT_FILE, index=False)

print("=" * 65)
print("HARVESTIQ - DATA QUALITY AUDIT")
print("=" * 65)

print("Total source rows:", len(df))
print("Total identified issues:", len(audit))

if not audit.empty:
    print("\n===== ISSUES BY TYPE =====")
    print(audit["issue_type"].value_counts().to_string())

    print("\n===== ISSUES BY SEVERITY =====")
    print(audit["severity"].value_counts().to_string())

print("\nAudit saved to:", OUTPUT_FILE)
print("=" * 65)

