
from pathlib import Path
import polars as pl

# ==========================================
# HARVESTIQ - DATA INGESTION PIPELINE
# ==========================================

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")

OUTPUT_FILE = CLEAN_DIR / "all_purchases.parquet"


def ingest_data():

    print("=" * 65)
    print("HARVESTIQ - DATA INGESTION PIPELINE")
    print("=" * 65)

    # Create clean directory if it does not exist
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # Find all monthly CSV files
    files = sorted(RAW_DIR.glob("*.csv"))

    if len(files) != 12:
        raise ValueError(
            f"Expected 12 monthly CSV files, found {len(files)}"
        )

    print(f"\nFound {len(files)} monthly CSV files.")

    monthly_data = []
    total_rows = 0

    # Read each monthly CSV
    for file in files:

        print(f"\nReading: {file.name}")

        df = pl.read_csv(
            file,
            infer_schema_length=10000
        )

        # Preserve original CSV row number.
        # Row 1 is the header, so data starts at row 2.
        df = df.with_row_index(
            "source_row_number",
            offset=2
        )

        # Preserve source information
        df = df.with_columns([
            pl.lit(file.name).alias("source_file"),
            pl.lit(file.stem[-7:]).alias("source_month")
        ])

        monthly_data.append(df)

        total_rows += df.height

        print(f"Rows loaded: {df.height}")
        print(f"Columns: {df.width}")

    # Combine all monthly files
    combined = pl.concat(
        monthly_data,
        how="diagonal_relaxed"
    )

    # Save combined data as Parquet
    combined.write_parquet(OUTPUT_FILE)

    print("\n" + "=" * 65)
    print("INGESTION COMPLETED SUCCESSFULLY!")
    print("=" * 65)

    print(f"Monthly files processed: {len(files)}")
    print(f"Total rows loaded: {combined.height}")
    print(f"Total columns: {combined.width}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nSource row number verification:")

    print(
        combined.select([
            pl.col("source_row_number").min().alias("first_row"),
            pl.col("source_row_number").max().alias("last_row")
        ])
    )

    print("=" * 65)


if __name__ == "__main__":
    ingest_data()
