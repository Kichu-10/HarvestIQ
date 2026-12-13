
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 65)
print("     HARVESTIQ - DISCREPANCY PATTERN ANALYSIS")
print("=" * 65)

base = f"""
WITH purchases AS (
    SELECT
        TXN_NO,
        TXN_DATE,
        TYPE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,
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
            AS amount_ratio,

        ABS(AMOUNT - expected_amount)
            / NULLIF(expected_amount, 0) * 100
            AS difference_percentage

    FROM calculated
)

"""

# 1. Discrepancies by month
print("\n===== DISCREPANCIES BY MONTH =====")

result = con.execute(base + """
SELECT
    source_month,
    COUNT(*) AS total_records,

    COUNT(*) FILTER (
        WHERE difference_percentage > 1
    ) AS records_above_1_percent,

    ROUND(
        AVG(difference_percentage), 2
    ) AS average_difference_percentage

FROM comparison
GROUP BY source_month
ORDER BY source_month
""").fetchdf()

print(result.to_string(index=False))


# 2. Discrepancies by transaction type
print("\n===== DISCREPANCIES BY TRANSACTION TYPE =====")

result = con.execute(base + """
SELECT
    TYPE,
    COUNT(*) AS total_records,

    COUNT(*) FILTER (
        WHERE difference_percentage > 1
    ) AS records_above_1_percent,

    ROUND(
        AVG(difference_percentage), 2
    ) AS average_difference_percentage

FROM comparison
GROUP BY TYPE
ORDER BY TYPE
""").fetchdf()

print(result.to_string(index=False))


# 3. Discrepancies by unit
print("\n===== DISCREPANCIES BY UNIT =====")

result = con.execute(base + """
SELECT
    UNIT,
    COUNT(*) AS total_records,

    COUNT(*) FILTER (
        WHERE difference_percentage > 1
    ) AS records_above_1_percent,

    ROUND(
        AVG(difference_percentage), 2
    ) AS average_difference_percentage

FROM comparison
GROUP BY UNIT
ORDER BY UNIT
""").fetchdf()

print(result.to_string(index=False))


# 4. Examine repeated ratios
print("\n===== REPEATED AMOUNT RATIOS =====")

result = con.execute(base + """
SELECT
    ROUND(amount_ratio, 2) AS amount_ratio,
    COUNT(*) AS records,
    STRING_AGG(DISTINCT UNIT, ', ') AS units,
    STRING_AGG(DISTINCT TYPE, ', ') AS transaction_types

FROM comparison
WHERE difference_percentage > 1

GROUP BY ROUND(amount_ratio, 2)
ORDER BY records DESC
LIMIT 20
""").fetchdf()

print(result.to_string(index=False))


# 5. Compare original and expected amounts
print("\n===== SAMPLE OF 0.90, 1.10 AND 10.00 RATIOS =====")

result = con.execute(base + """
SELECT
    TXN_NO,
    source_month,
    TYPE,
    QTY,
    UNIT,
    RATE,
    AMOUNT,
    ROUND(expected_amount, 2) AS expected_amount,
    ROUND(amount_ratio, 2) AS amount_ratio

FROM comparison

WHERE ROUND(amount_ratio, 2) IN (0.10, 0.90, 1.10, 10.00)

ORDER BY amount_ratio, source_month

LIMIT 40
""").fetchdf()

print(result.to_string(index=False))


print("\n" + "=" * 65)
print("PATTERN ANALYSIS COMPLETED")
print("=" * 65)

con.close()
