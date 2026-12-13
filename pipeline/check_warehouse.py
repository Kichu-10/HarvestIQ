
import duckdb

connection = duckdb.connect()

result = connection.execute("""
    SELECT
        COUNT(*) AS total_rows
    FROM read_parquet('data/clean/all_purchases.parquet')
""").fetchdf()

print("DuckDB Warehouse Check")
print(result)

connection.close()
