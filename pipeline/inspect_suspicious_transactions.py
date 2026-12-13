
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 70)
print(" HARVESTIQ - SUSPICIOUS TRANSACTION INSPECTION")
print("=" * 70)

# Recalculate expected amount using the documented rate rule.
base = f"""
WITH purchases AS (
    SELECT
        TXN_NO,
        TXN_DATE,
        TYPE,
        VARIETY,
        GRADE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,
        MOISTURE,
        DEDUCTION_KG,
        REMARKS,
        MARKET,
        source_file,
        source_month,

        CASE
            WHEN UPPER(TRIM(UNIT)) = 'MAN'
                THEN QTY::DOUBLE
            WHEN UPPER(TRIM(UNIT)) = 'QTL'
                THEN QTY::DOUBLE * 5
            WHEN UPPER(TRIM(UNIT)) = 'KG'
                THEN QTY::DOUBLE / 20
        END AS quantity_man,

        CASE
            WHEN UPPER(TRIM(UNIT)) = 'MAN'
                THEN QTY::DOUBLE / 5
            WHEN UPPER(TRIM(UNIT)) = 'QTL'
                THEN QTY::DOUBLE
            WHEN UPPER(TRIM(UNIT)) = 'KG'
                THEN QTY::DOUBLE / 100
        END AS quantity_qtl

    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE', 'PUR', 'KAPAS KHARIDI'
    )
),

calculated AS (
    SELECT
        *,
        CASE
            WHEN RATE < 3000
                THEN quantity_man * RATE
            WHEN RATE >= 3000
                THEN quantity_qtl * RATE
        END AS expected_amount
    FROM purchases
),

comparison AS (
    SELECT
        *,
        AMOUNT / NULLIF(expected_amount, 0)
            AS amount_ratio
    FROM calculated
)

"""

# 1. Inspect suspicious transactions
print("\n===== SUSPICIOUS TRANSACTION DETAILS =====")

result = con.execute(base + """
, ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY ROUND(amount_ratio, 2)
            ORDER BY source_month, TXN_NO
        ) AS sample_number
    FROM comparison
    WHERE ROUND(amount_ratio, 2) IN (
        0.10, 0.90, 1.10, 10.00
    )
)

SELECT
    TXN_NO,
    TXN_DATE,
    TYPE,
    QTY,
    UNIT,
    RATE,
    AMOUNT,
    ROUND(expected_amount, 2) AS expected_amount,
    ROUND(amount_ratio, 2) AS amount_ratio,
    MOISTURE,
    DEDUCTION_KG,
    REMARKS,
    MARKET,
    source_file

FROM ranked
WHERE sample_number <= 8
ORDER BY amount_ratio, source_month
""").fetchdf()

print(result.to_string(index=False))


# 2. Check repeated transaction numbers
print("\n===== REPEATED TRANSACTION NUMBERS =====")

result = con.execute(f"""
    SELECT
        TXN_NO,
        COUNT(*) AS occurrences,
        COUNT(DISTINCT source_file) AS source_files
    FROM read_parquet('{FILE}')
    GROUP BY TXN_NO
    HAVING COUNT(*) > 1
    ORDER BY occurrences DESC
    LIMIT 30
""").fetchdf()

if result.empty:
    print("No repeated transaction numbers found.")
else:
    print(result.to_string(index=False))


# 3. Check deduction patterns for suspicious ratios
print("\n===== DEDUCTION BY AMOUNT RATIO =====")

result = con.execute(base + """
SELECT
    ROUND(amount_ratio, 2) AS amount_ratio,
    DEDUCTION_KG,
    COUNT(*) AS records

FROM comparison

WHERE ROUND(amount_ratio, 2) IN (
    0.10, 0.90, 1.10, 10.00
)

GROUP BY 1, 2
ORDER BY 1, records DESC
""").fetchdf()

print(result.to_string(index=False))


print("\n" + "=" * 70)
print("SUSPICIOUS TRANSACTION INSPECTION COMPLETED")
print("=" * 70)

con.close()
