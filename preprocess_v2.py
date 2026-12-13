
from pathlib import Path
import json
import pandas as pd
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "nyt_ingredients.csv"
OUTPUT_DIR = BASE_DIR / "data_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

print("=" * 60)
print("RECIPE PARSER V2 - DATA PREPROCESSING")
print("=" * 60)

# 1. Load original dataset
df = pd.read_csv(DATA_PATH)
original_count = len(df)

print(f"\nOriginal records: {original_count:,}")

# 2. Select and rename columns
df = df.rename(columns={
    "input": "raw_text",
    "name": "ingredient",
    "qty": "quantity"
})

columns = [
    "raw_text",
    "ingredient",
    "quantity",
    "range_end",
    "unit",
    "comment"
]

df = df[columns].copy()

# 3. Normalize text columns
text_columns = [
    "raw_text", "ingredient", "unit", "comment"
]

for col in text_columns:
    df[col] = (
        df[col]
        .fillna("")
        .astype(str)
        .str.normalize("NFC")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

# 4. Remove invalid records
df = df[
    (df["raw_text"] != "") &
    (df["ingredient"] != "")
].copy()

valid_count = len(df)

# 5. Create normalized text key
df["text_key"] = df["raw_text"].str.casefold()
df["ingredient"] = df["ingredient"].str.casefold()
df["unit"] = df["unit"].str.casefold()

# 6. Normalize numerical fields
df["quantity"] = pd.to_numeric(
    df["quantity"], errors="coerce"
)

df["range_end"] = pd.to_numeric(
    df["range_end"], errors="coerce"
).fillna(0)

# 7. Detect conflicting annotations
target_columns = [
    "quantity", "range_end", "unit", "ingredient"
]

unique_annotations = df[
    ["text_key"] + target_columns
].drop_duplicates()

annotation_counts = (
    unique_annotations
    .groupby("text_key")
    .size()
)

conflict_keys = annotation_counts[
    annotation_counts > 1
].index

conflicts = df[
    df["text_key"].isin(conflict_keys)
].copy()

conflicts.to_csv(
    OUTPUT_DIR / "conflicting_records.csv",
    index=False,
    encoding="utf-8-sig"
)

# 8. Exclude ambiguous records
df = df[
    ~df["text_key"].isin(conflict_keys)
].copy()

before_dedup = len(df)

# 9. Remove repeated input texts
df = df.drop_duplicates(
    subset=["text_key"]
).reset_index(drop=True)

duplicate_count = before_dedup - len(df)

# 10. Split dataset: 80 / 10 / 10
train, remaining = train_test_split(
    df,
    test_size=0.20,
    random_state=42
)

dev, test = train_test_split(
    remaining,
    test_size=0.50,
    random_state=42
)

# 11. Check data leakage
train_keys = set(train["text_key"])
dev_keys = set(dev["text_key"])
test_keys = set(test["text_key"])

train_dev_overlap = len(train_keys & dev_keys)
train_test_overlap = len(train_keys & test_keys)
dev_test_overlap = len(dev_keys & test_keys)

assert train_dev_overlap == 0
assert train_test_overlap == 0
assert dev_test_overlap == 0

# 12. Save datasets
for name, dataset in [
    ("cleaned", df),
    ("train", train),
    ("dev", dev),
    ("test", test)
]:
    dataset.to_csv(
        OUTPUT_DIR / f"{name}.csv",
        index=False,
        encoding="utf-8-sig"
    )

# 13. Save preprocessing statistics
summary = {
    "original_records": original_count,
    "invalid_records_removed": original_count - valid_count,
    "valid_records": valid_count,
    "conflicting_text_groups": len(conflict_keys),
    "conflicting_records_removed": len(conflicts),
    "duplicate_records_removed": duplicate_count,
    "cleaned_records": len(df),
    "train_records": len(train),
    "dev_records": len(dev),
    "test_records": len(test),
    "train_dev_overlap": train_dev_overlap,
    "train_test_overlap": train_test_overlap,
    "dev_test_overlap": dev_test_overlap,
    "random_state": 42
}

assert (
    original_count
    == summary["invalid_records_removed"]
    + len(conflicts)
    + duplicate_count
    + len(df)
)

assert len(df) == len(train) + len(dev) + len(test)

with open(
    OUTPUT_DIR / "preprocessing_summary.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(summary, f, indent=4, ensure_ascii=False)

# 14. Print final report
print("\nPREPROCESSING RESULTS")
print("-" * 60)

for key, value in summary.items():
    print(f"{key:<35}: {value:,}")

print("-" * 60)
print("Data leakage check: PASSED")
print("Dataset integrity check: PASSED")
print(f"Output directory: {OUTPUT_DIR}")
print("PREPROCESSING V2 COMPLETED")
