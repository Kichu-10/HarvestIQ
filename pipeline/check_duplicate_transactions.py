
import duckdb

con = duckdb.connect()

FILE = "data/clean/all_purchases.parquet"

print("=" * 70)
print(" HARVESTIQ - DUPLICATE TRANSACTION INVESTIGATION")
print("=" * 70)

# 1. Find every repeated transaction number
print("\n===== ALL REPEATED TRANSACTION NUMBERS =====")

repeated = con.execute(f"""
    SELECT
        TXN_NO,
        COUNT(*) AS occurrences,
        COUNT(DISTINCT TXN_DATE) AS different_dates,
        COUNT(DISTINCT TYPE) AS different_types,
        COUNT(DISTINCT AMOUNT) AS different_amounts,
        COUNT(DISTINCT QTY) AS different_quantities,
        COUNT(DISTINCT source_file) AS source_files
    FROM read_parquet('{FILE}')
    GROUP BY TXN_NO
    HAVING COUNT(*) > 1
    ORDER BY occurrences DESC, TXN_NO
""").fetchdf()

if repeated.empty:
    print("No repeated transaction numbers found.")
else:
    print(repeated.to_string(index=False))

# 2. Inspect the full details of repeated IDs
print("\n===== DETAILS OF REPEATED TRANSACTIONS =====")

details = con.execute(f"""
    WITH repeated_ids AS (
        SELECT TXN_NO
        FROM read_parquet('{FILE}')
        GROUP BY TXN_NO
        HAVING COUNT(*) > 1
    )
    SELECT
        TXN_NO,
        TXN_DATE,
        TYPE,
        GRADE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,
        MOISTURE,
        DEDUCTION_KG,
        REMARKS,
        MARKET,
        source_file
    FROM read_parquet('{FILE}')
    WHERE TXN_NO IN (SELECT TXN_NO FROM repeated_ids)
    ORDER BY TXN_NO, TXN_DATE, AMOUNT
""").fetchdf()

if details.empty:
    print("No repeated transaction details.")
else:
    print(details.to_string(index=False))

# 3. Identify completely identical records
print("\n===== EXACT DUPLICATE BUSINESS RECORDS =====")

exact_duplicates = con.execute(f"""
    SELECT
        * EXCLUDE (PARTY_NAME, MOBILE),
        COUNT(*) AS duplicate_count
    FROM read_parquet('{FILE}')
    GROUP BY ALL
    HAVING COUNT(*) > 1
    ORDER BY duplicate_count DESC, TXN_NO
""").fetchdf()

if exact_duplicates.empty:
    print("No completely identical business records found.")
else:
    print(exact_duplicates.to_string(index=False))

# 4. Summary
print("\n===== DUPLICATE SUMMARY =====")

summary = con.execute(f"""
    SELECT
        COUNT(*) AS total_rows,
        COUNT(DISTINCT TXN_NO) AS unique_transaction_numbers,
        COUNT(*) - COUNT(DISTINCT TXN_NO)
            AS extra_rows_from_repeated_numbers
    FROM read_parquet('{FILE}')
""").fetchdf()

print(summary.to_string(index=False))

print("\n" + "=" * 70)
print("DUPLICATE INVESTIGATION COMPLETED")
print("=" * 70)

con.close()
