
from pathlib import Path
import pandas as pd

INPUT_FILE = Path(
    "data/clean/conflict_resolution_analysis.csv"
)

OUTPUT_FILE = Path(
    "data/clean/conflict_resolution_register.csv"
)

df = pd.read_csv(INPUT_FILE)

register = []

for txn_id, group in df.groupby("TXN_NO"):

    supported = group[
        group["amount_assessment"] == "AMOUNT_SUPPORTED"
    ]

    unsupported = group[
        group["amount_assessment"] == "AMOUNT_NOT_SUPPORTED"
    ]

    if len(supported) > 0:
        candidate_qty = supported.iloc[0]["QTY"]
        candidate_unit = supported.iloc[0]["UNIT"]
        candidate_rows = len(supported)
    else:
        candidate_qty = None
        candidate_unit = None
        candidate_rows = 0

    if len(supported) > 1:
        status = "POSSIBLE_DUPLICATE_AND_QUANTITY_CONFLICT"
        reason = (
            "Multiple amount-supported rows. "
            "Check whether identical rows are duplicate entries."
        )

    elif len(supported) == 1 and len(unsupported) > 0:
        status = "LIKELY_QUANTITY_ERROR_REQUIRES_CONFIRMATION"
        reason = (
            "One quantity version is supported by the amount; "
            "other quantity versions are not."
        )

    else:
        status = "MANUAL_REVIEW_REQUIRED"
        reason = "Amount evidence is insufficient."

    register.append({
        "TXN_NO": txn_id,
        "total_rows": len(group),
        "supported_rows": len(supported),
        "unsupported_rows": len(unsupported),
        "candidate_quantity": candidate_qty,
        "candidate_unit": candidate_unit,
        "resolution_status": status,
        "resolution_reason": reason,
        "final_decision": "PENDING_CLIENT_OR_SOURCE_CONFIRMATION"
    })

result = pd.DataFrame(register)

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

result.to_csv(OUTPUT_FILE, index=False)

print("=" * 65)
print("HARVESTIQ - CONFLICT RESOLUTION REGISTER")
print("=" * 65)

print("Transaction IDs reviewed:", len(result))

print("\n===== RESOLUTION STATUS =====")
print(result["resolution_status"].value_counts().to_string())

print("\n===== REGISTER =====")
print(result.to_string(index=False))

print("\nSaved to:", OUTPUT_FILE)
print("=" * 65)
