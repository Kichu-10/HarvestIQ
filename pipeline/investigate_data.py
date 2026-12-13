
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 65)
print("       HARVESTIQ - DATA INVESTIGATION")
print("=" * 65)


# 1. TRANSACTION TYPE AND UNIT COMBINATION
print("\n===== TRANSACTION TYPES BY UNIT =====")

result = con.execute(f"""
    SELECT
        TYPE,
        UNIT,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    GROUP BY TYPE, UNIT
    ORDER BY TYPE, UNIT
""").fetchdf()

print(result.to_string(index=False))


# 2. GRADES IN PURCHASE TRANSACTIONS
print("\n===== PURCHASE GRADES =====")

result = con.execute(f"""
    SELECT
        UPPER(TRIM(TYPE)) AS transaction_type,
        TRIM(GRADE) AS grade,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    WHERE UPPER(TRIM(TYPE)) IN
        ('KAPAS KHARIDI', 'PURCHASE', 'PUR')
    GROUP BY 1, 2
    ORDER BY 2, 1
""").fetchdf()

print(result.to_string(index=False))


# 3. MARKET DISTRIBUTION
print("\n===== MARKET DISTRIBUTION =====")

result = con.execute(f"""
    SELECT
        MARKET,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    GROUP BY MARKET
    ORDER BY records DESC
""").fetchdf()

print(result.to_string(index=False))


# 4. MOISTURE BY TRANSACTION TYPE
print("\n===== MOISTURE BY TRANSACTION TYPE =====")

result = con.execute(f"""
    SELECT
        TYPE,
        MOISTURE,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    GROUP BY TYPE, MOISTURE
    ORDER BY TYPE, records DESC
""").fetchdf()

print(result.to_string(index=False))


# 5. DEDUCTION BY TRANSACTION TYPE
print("\n===== DEDUCTION BY TRANSACTION TYPE =====")

result = con.execute(f"""
    SELECT
        TYPE,
        DEDUCTION_KG,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    GROUP BY TYPE, DEDUCTION_KG
    ORDER BY TYPE, records DESC
""").fetchdf()

print(result.to_string(index=False))


# 6. RATE AND AMOUNT SUMMARY BY UNIT
print("\n===== RATE AND AMOUNT SUMMARY =====")

result = con.execute(f"""
    SELECT
        UNIT,
        COUNT(*) AS records,
        MIN(QTY) AS min_quantity,
        MAX(QTY) AS max_quantity,
        MIN(RATE) AS min_rate,
        MAX(RATE) AS max_rate,
        MIN(AMOUNT) AS min_amount,
        MAX(AMOUNT) AS max_amount
    FROM read_parquet('{FILE}')
    GROUP BY UNIT
    ORDER BY UNIT
""").fetchdf()

print(result.to_string(index=False))


# 7. DATE FORMAT EXAMPLES
print("\n===== DATE FORMAT EXAMPLES =====")

result = con.execute(f"""
    SELECT
        TXN_DATE,
        COUNT(*) AS records
    FROM read_parquet('{FILE}')
    GROUP BY TXN_DATE
    ORDER BY records DESC
    LIMIT 20
""").fetchdf()

print(result.to_string(index=False))


print("\n" + "=" * 65)
print("DATA INVESTIGATION COMPLETED")
print("=" * 65)

con.close()
