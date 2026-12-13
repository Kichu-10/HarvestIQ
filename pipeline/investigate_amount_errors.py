
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 65)
print("   HARVESTIQ - FINANCIAL DISCREPANCY INVESTIGATION")
print("=" * 65)

query = f"""
WITH purchases AS (
    SELECT
        TXN_NO,
        TXN_DATE,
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
            ELSE quantity_qtl * RATE
        END AS expected_amount
    FROM purchases
),

comparison AS (
    SELECT
        *,
        AMOUNT / NULLIF(expected_amount, 0)
            AS amount_ratio,

        ABS(AMOUNT - expected_amount)
            / NULLIF(expected_amount, 0) * 100
            AS difference_percentage

    FROM calculated
)

SELECT * FROM comparison
"""

# 1. Discrepancy categories
print("\n===== DISCREPANCY CATEGORIES =====")

result = con.execute(f"""
WITH comparison AS ({query})
SELECT
    CASE
        WHEN difference_percentage <= 0.01
            THEN 'Within 0.01%'
        WHEN difference_percentage <= 1
            THEN '0.01% to 1%'
        WHEN difference_percentage <= 10
            THEN '1% to 10%'
        WHEN difference_percentage <= 100
            THEN '10% to 100%'
        ELSE 'Above 100%'
    END AS discrepancy_group,
    COUNT(*) AS records
FROM comparison
GROUP BY 1
ORDER BY 1
""").fetchdf()

print(result.to_string(index=False))


# 2. Check suspicious amount ratios
print("\n===== COMMON AMOUNT RATIOS =====")

result = con.execute(f"""
WITH comparison AS ({query})
SELECT
    ROUND(amount_ratio, 2) AS amount_ratio,
    COUNT(*) AS records
FROM comparison
WHERE difference_percentage > 1
GROUP BY 1
ORDER BY records DESC
LIMIT 20
""").fetchdf()

print(result.to_string(index=False))


# 3. Inspect unusual transactions
print("\n===== 30 LARGEST DISCREPANCIES =====")

result = con.execute(f"""
WITH comparison AS ({query})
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
    ROUND(difference_percentage, 2)
        AS difference_percentage
FROM comparison
WHERE difference_percentage > 1
ORDER BY difference_percentage DESC
LIMIT 30
""").fetchdf()

print(result.to_string(index=False))


print("\n" + "=" * 65)
print("INVESTIGATION COMPLETED")
print("=" * 65)

con.close()
