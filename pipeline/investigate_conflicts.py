
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
AUDIT_FILE = Path("data/clean/duplicate_audit.csv")
OUTPUT_FILE = Path("data/clean/conflicting_transaction_review.csv")

audit = pd.read_csv(AUDIT_FILE, dtype={"TXN_NO": "string"})

conflicts = audit[
    audit["audit_classification"] == "CONFLICTING_TRANSACTION_ID"
]

conflict_ids = set(conflicts["TXN_NO"].dropna())

review_rows = []

for file in sorted(RAW_DIR.glob("*.csv")):
    df = pd.read_csv(file, dtype={"TXN_NO": "string"})

    df["source_row_number"] = range(2, len(df) + 2)
    df["source_file"] = file.name

    matched = df[df["TXN_NO"].isin(conflict_ids)].copy()

    if not matched.empty:
        review_rows.append(matched)

if review_rows:
    review = pd.concat(review_rows, ignore_index=True)

    review = review.drop(
        columns=["PARTY_NAME", "MOBILE", "PARTY_CODE"],
        errors="ignore"
    )

    columns = [
        "TXN_NO",
        "source_file",
        "source_row_number",
        "TXN_DATE",
        "TYPE",
        "GRADE",
        "QTY",
        "UNIT",
        "RATE",
        "AMOUNT",
        "MOISTURE",
        "DEDUCTION_KG",
        "REMARKS",
        "MARKET"
    ]

    review = review[
        [col for col in columns if col in review.columns]
    ]

    review = review.sort_values(
        ["TXN_NO", "source_file", "source_row_number"]
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    review.to_csv(OUTPUT_FILE, index=False)

    print("=" * 60)
    print("HARVESTIQ - CONFLICT INVESTIGATION")
    print("=" * 60)
    print("Conflicting transaction IDs:", len(conflict_ids))
    print("Original rows found:", len(review))
    print("\n===== CONFLICTING RECORDS =====")
    print(review.to_string(index=False))
    print("\nSaved to:", OUTPUT_FILE)
else:
    print("No conflicting records found.")
