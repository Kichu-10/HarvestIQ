
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 65)
print("       HARVESTIQ - AMOUNT FORMULA VERIFICATION")
print("=" * 65)

# Calculate expected amount using the documented rate-unit rule.
query = f"""
WITH purchases AS (
    SELECT
        TXN_NO,
        TYPE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,

        CASE
            WHEN UPPER(TRIM(UNIT)) = 'MAN'
                THEN QTY::DOUBLE
            WHEN UPPER(TRIM(UNIT)) = 'QTL'
                THEN QTY::DOUBLE * 5
            WHEN UPPER(TRIM(UNIT)) = 'KG'
                THEN QTY::DOUBLE / 20
            ELSE NULL
        END AS quantity_in_man,

        CASE
            WHEN UPPER(TRIM(UNIT)) = 'MAN'
                THEN QTY::DOUBLE / 5
            WHEN UPPER(TRIM(UNIT)) = 'QTL'
                THEN QTY::DOUBLE
            WHEN UPPER(TRIM(UNIT)) = 'KG'
                THEN QTY::DOUBLE / 100
            ELSE NULL
        END AS quantity_in_qtl

    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE',
        'PUR',
        'KAPAS KHARIDI'
    )
),

calculated AS (
    SELECT
        *,
        CASE
            WHEN RATE < 3000
                THEN quantity_in_man * RATE
            WHEN RATE >= 3000
                THEN quantity_in_qtl * RATE
            ELSE NULL
        END AS expected_amount
    FROM purchases
)

SELECT
    *,
    ROUND(AMOUNT - expected_amount, 2) AS amount_difference,
    ROUND(
        ABS(AMOUNT - expected_amount)
        / NULLIF(expected_amount, 0) * 100,
        3
    ) AS difference_percentage
FROM calculated
"""

df = con.execute(query).fetchdf()

# 1. Overall verification
print("\n===== AMOUNT FORMULA SUMMARY =====")

summary = con.execute(f"""
WITH calculated AS (
    {query}
)
SELECT
    COUNT(*) AS total_purchase_records,

    COUNT(*) FILTER (
        WHERE expected_amount IS NOT NULL
    ) AS calculable_records,

    COUNT(*) FILTER (
        WHERE ABS(AMOUNT - expected_amount) <= 1
    ) AS matching_within_1_rupee,

    COUNT(*) FILTER (
        WHERE ABS(AMOUNT - expected_amount)
              / NULLIF(expected_amount, 0) * 100 <= 1
    ) AS matching_within_1_percent,

    COUNT(*) FILTER (
        WHERE ABS(AMOUNT - expected_amount)
              / NULLIF(expected_amount, 0) * 100 > 1
    ) AS differences_above_1_percent

FROM calculated
""").fetchdf()

print(summary.to_string(index=False))


# 2. Verify by rate basis
print("\n===== RESULTS BY RATE BASIS =====")

basis = df.copy()

basis["rate_basis"] = basis["RATE"].apply(
    lambda rate: "Per Man" if rate < 3000 else "Per Qtl"
)

print(
    basis.groupby("rate_basis").agg(
        records=("TXN_NO", "count"),
        average_expected_amount=("expected_amount", "mean"),
        average_recorded_amount=("AMOUNT", "mean"),
        average_difference=("amount_difference", "mean")
    ).round(2).to_string()
)


# 3. Show largest differences
print("\n===== 20 LARGEST PERCENTAGE DIFFERENCES =====")

largest = df.nlargest(20, "difference_percentage")

print(
    largest[
        [
            "TXN_NO",
            "TYPE",
            "QTY",
            "UNIT",
            "RATE",
            "AMOUNT",
            "expected_amount",
            "amount_difference",
            "difference_percentage"
        ]
    ].to_string(index=False)
)


# 4. Check invalid units
print("\n===== INVALID OR UNEXPECTED UNITS =====")

invalid = con.execute(f"""
    SELECT
        UNIT,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE',
        'PUR',
        'KAPAS KHARIDI'
    )
    AND UPPER(TRIM(UNIT)) NOT IN ('MAN', 'QTL', 'KG')
    GROUP BY UNIT
""").fetchdf()

if invalid.empty:
    print("No unexpected purchase units found.")
else:
    print(invalid.to_string(index=False))


print("\n" + "=" * 65)
print("AMOUNT FORMULA VERIFICATION COMPLETED")
print("=" * 65)

con.close()

