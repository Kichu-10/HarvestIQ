
import pandas as pd
from pathlib import Path

INPUT_FILE = Path("data/clean/all_purchases.parquet")
OUTPUT_FILE = Path("data/clean/duplicate_audit.csv")

df = pd.read_parquet(INPUT_FILE)

# Exclude personal information from the audit report.
business_columns = [
    col for col in df.columns
    if col not in ["PARTY_NAME", "MOBILE"]
]

# Find transaction IDs that occur more than once.
repeated_ids = df["TXN_NO"].duplicated(keep=False)

duplicates = df.loc[repeated_ids].copy()

# Build a signature from all business fields.
# This helps distinguish identical records from conflicting records.
duplicates["_signature"] = (
    duplicates[business_columns]
    .astype("string")
    .fillna("<NULL>")
    .agg("|".join, axis=1)
)

# Count distinct business records for each transaction ID.
signature_counts = (
    duplicates.groupby("TXN_NO")["_signature"]
    .nunique()
)

duplicates["distinct_versions"] = (
    duplicates["TXN_NO"].map(signature_counts)
)

duplicates["audit_classification"] = (
    duplicates["distinct_versions"]
    .map(
        lambda count:
        "EXACT_DUPLICATE_GROUP"
        if count == 1
        else "CONFLICTING_TRANSACTION_ID"
    )
)

# Remove internal signature.
duplicates = duplicates.drop(columns=["_signature"])

# Save the audit report.
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
duplicates.to_csv(OUTPUT_FILE, index=False)

# Summary
print("=" * 65)
print(" HARVESTIQ - DUPLICATE AUDIT SUMMARY")
print("=" * 65)

print(f"Original rows: {len(df)}")
print(f"Rows with repeated transaction IDs: {len(duplicates)}")
print(f"Repeated transaction IDs: {duplicates['TXN_NO'].nunique()}")

print("\n===== CLASSIFICATION SUMMARY =====")

summary = (
    duplicates.groupby("audit_classification")
    .agg(
        transaction_ids=("TXN_NO", "nunique"),
        rows=("TXN_NO", "size")
    )
)

print(summary.to_string())

print("\n===== CONFLICTING TRANSACTION IDS =====")

conflicts = duplicates[
    duplicates["audit_classification"]
    == "CONFLICTING_TRANSACTION_ID"
]

print(
    conflicts[
        ["TXN_NO", "QTY", "UNIT", "RATE", "AMOUNT", "source_file"]
    ].to_string(index=False)
)

print("\nAudit report saved to:", OUTPUT_FILE)
print("=" * 65)
