
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

print("HarvestIQ Data Inspection Started!")
print("-" * 45)

files = sorted(RAW_DIR.glob("*.csv"))

print(f"CSV files found: {len(files)}")

total_rows = 0

for file in files:
    print(f"\nReading: {file.name}")

    df = pd.read_csv(file)

    rows = len(df)
    columns = len(df.columns)

    total_rows += rows

    print(f"Rows: {rows}")
    print(f"Columns: {columns}")

print("\n" + "-" * 45)
print(f"TOTAL FILES: {len(files)}")
print(f"TOTAL ROWS: {total_rows}")
print("Inspection completed!")
