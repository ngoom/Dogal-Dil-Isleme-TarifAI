
from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data_v2"

df = pd.read_csv(
    DATA_DIR / "conflicting_records.csv",
    keep_default_na=False
)

fields = [
    "quantity",
    "range_end",
    "unit",
    "ingredient"
]

print("=" * 60)
print("RECIPE PARSER V2 - DATA QUALITY AUDIT")
print("=" * 60)

print(f"\nConflicting records: {len(df):,}")
print(f"Conflicting groups: {df['text_key'].nunique():,}")

# 1. Analyze conflicting fields
grouped = df.groupby("text_key")

summary = {}

print("\nCONFLICT TYPES")
print("-" * 60)

for field in fields:
    count = int(
        (grouped[field].nunique() > 1).sum()
    )
    summary[field] = count
    print(f"{field:<25}: {count:,}")

# 2. Identify the largest conflicting groups
largest_groups = grouped.size().nlargest(10)

print("\nTOP 10 CONFLICTING INPUTS")
print("-" * 60)

for text, count in largest_groups.items():
    print(f"{count:>6,} | {text}")

# 3. Show conflicting annotations
examples = []

print("\nDETAILED CONFLICT EXAMPLES")
print("-" * 60)

for text in largest_groups.index[:5]:

    sample = df[
        df["text_key"] == text
    ][fields].drop_duplicates()

    print(f"\nInput: {text}")
    print(sample.to_string(index=False))

    sample = sample.copy()
    sample.insert(0, "input", text)
    examples.append(sample)

# 4. Save audit results
pd.concat(
    examples,
    ignore_index=True
).to_csv(
    DATA_DIR / "conflict_examples.csv",
    index=False,
    encoding="utf-8-sig"
)

report = {
    "conflicting_records": len(df),
    "conflicting_groups": int(
        df["text_key"].nunique()
    ),
    "conflict_types": summary,
    "largest_groups": {
        str(k): int(v)
        for k, v in largest_groups.items()
    }
}

with open(
    DATA_DIR / "data_quality_report.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        report,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\n" + "=" * 60)
print("DATA QUALITY AUDIT COMPLETED")
print("=" * 60)
