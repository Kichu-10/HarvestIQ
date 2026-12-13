
import duckdb

# Connect to DuckDB
con = duckdb.connect()

DATA_FILE = "data/clean/all_purchases.parquet"

print("=" * 60)
print("             HARVESTIQ DATA VALIDATION")
print("=" * 60)

# 1. COLUMN INFORMATION
print("\n===== COLUMN INFORMATION =====")

columns = con.execute(f"""
    DESCRIBE
    SELECT * FROM read_parquet('{DATA_FILE}')
""").fetchdf()

print(columns.to_string(index=False))


# 2. TOTAL ROWS AND COLUMNS
print("\n===== DATASET SIZE =====")

summary = con.execute(f"""
    SELECT
        COUNT(*) AS total_rows,
        COUNT(*) FILTER (WHERE TYPE IS NOT NULL) AS rows_with_type
    FROM read_parquet('{DATA_FILE}')
""").fetchdf()

print(summary.to_string(index=False))


# 3. TRANSACTION TYPES
print("\n===== TRANSACTION TYPES =====")

types = con.execute(f"""
    SELECT
        TYPE,
        COUNT(*) AS total_records
    FROM read_parquet('{DATA_FILE}')
    GROUP BY TYPE
    ORDER BY total_records DESC
""").fetchdf()

print(types.to_string(index=False))


# 4. QUANTITY UNITS
print("\n===== QUANTITY UNITS =====")

units = con.execute(f"""
    SELECT
        UNIT,
        COUNT(*) AS total_records
    FROM read_parquet('{DATA_FILE}')
    GROUP BY UNIT
    ORDER BY total_records DESC
""").fetchdf()

print(units.to_string(index=False))


# 5. COTTON GRADES
print("\n===== COTTON GRADES =====")

grades = con.execute(f"""
    SELECT
        GRADE,
        COUNT(*) AS total_records
    FROM read_parquet('{DATA_FILE}')
    GROUP BY GRADE
    ORDER BY total_records DESC
""").fetchdf()

print(grades.to_string(index=False))


# 6. MOISTURE VALUES
print("\n===== MOISTURE VALUES =====")

moisture = con.execute(f"""
    SELECT
        MOISTURE,
        COUNT(*) AS total_records
    FROM read_parquet('{DATA_FILE}')
    GROUP BY MOISTURE
    ORDER BY total_records DESC
""").fetchdf()

print(moisture.to_string(index=False))


# 7. MISSING VALUES IN IMPORTANT COLUMNS
print("\n===== MISSING VALUES =====")

missing = con.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE TXN_NO IS NULL) AS missing_txn_no,
        COUNT(*) FILTER (WHERE TXN_DATE IS NULL) AS missing_txn_date,
        COUNT(*) FILTER (WHERE TYPE IS NULL) AS missing_type,
        COUNT(*) FILTER (WHERE GRADE IS NULL) AS missing_grade,
        COUNT(*) FILTER (WHERE QTY IS NULL) AS missing_qty,
        COUNT(*) FILTER (WHERE UNIT IS NULL) AS missing_unit,
        COUNT(*) FILTER (WHERE RATE IS NULL) AS missing_rate,
        COUNT(*) FILTER (WHERE MOISTURE IS NULL) AS missing_moisture
    FROM read_parquet('{DATA_FILE}')
""").fetchdf()

print(missing.to_string(index=False))


# 8. DEDUCTION VALUES
print("\n===== DEDUCTION VALUES =====")

deductions = con.execute(f"""
    SELECT
        DEDUCTION_KG,
        COUNT(*) AS total_records
    FROM read_parquet('{DATA_FILE}')
    GROUP BY DEDUCTION_KG
    ORDER BY total_records DESC
""").fetchdf()

print(deductions.to_string(index=False))


# 9. DATE SAMPLE
print("\n===== TRANSACTION DATE SAMPLES =====")

dates = con.execute(f"""
    SELECT DISTINCT TXN_DATE
    FROM read_parquet('{DATA_FILE}')
    WHERE TXN_DATE IS NOT NULL
    LIMIT 15
""").fetchdf()

print(dates.to_string(index=False))


print("\n" + "=" * 60)
print("DATA VALIDATION PROFILING COMPLETED")
print("=" * 60)

con.close()
