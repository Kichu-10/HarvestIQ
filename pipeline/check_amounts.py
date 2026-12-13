
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 65)
print("       HARVESTIQ - AMOUNT INVESTIGATION")
print("=" * 65)


# 1. Purchase transaction samples
print("\n===== PURCHASE TRANSACTION SAMPLES =====")

samples = con.execute(f"""
    SELECT
        TXN_NO,
        TXN_DATE,
        TYPE,
        GRADE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,
        MARKET
    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE',
        'PUR',
        'KAPAS KHARIDI'
    )
    LIMIT 25
""").fetchdf()

print(samples.to_string(index=False))


# 2. Compare amount and quantity by unit
print("\n===== AMOUNT AND QUANTITY SUMMARY =====")

summary = con.execute(f"""
    SELECT
        UNIT,
        COUNT(*) AS records,
        ROUND(AVG(QTY), 2) AS avg_quantity,
        ROUND(AVG(RATE), 2) AS avg_rate,
        ROUND(AVG(AMOUNT), 2) AS avg_amount,
        ROUND(
            AVG(AMOUNT::DOUBLE / NULLIF(QTY, 0)),
            2
        ) AS avg_amount_per_quantity
    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE',
        'PUR',
        'KAPAS KHARIDI'
    )
    GROUP BY UNIT
    ORDER BY UNIT
""").fetchdf()

print(summary.to_string(index=False))


# 3. Check rate ranges by unit
print("\n===== RATE DISTRIBUTION BY UNIT =====")

rates = con.execute(f"""
    SELECT
        UNIT,
        MIN(RATE) AS minimum_rate,
        MEDIAN(RATE) AS median_rate,
        MAX(RATE) AS maximum_rate
    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN (
        'PURCHASE',
        'PUR',
        'KAPAS KHARIDI'
    )
    GROUP BY UNIT
    ORDER BY UNIT
""").fetchdf()

print(rates.to_string(index=False))


print("\n" + "=" * 65)
print("AMOUNT INVESTIGATION COMPLETED")
print("=" * 65)

con.close()
