
from pathlib import Path
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "final_results_v2"
OUTPUT_DIR = BASE_DIR / "analysis_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

print("=" * 65)
print("RECIPE PARSER V2 - ERROR ANALYSIS")
print("=" * 65)

# 1. Load final predictions
baseline = pd.read_csv(
    RESULTS_DIR / "baseline_test_predictions.csv",
    keep_default_na=False
)

crf = pd.read_csv(
    RESULTS_DIR / "crf_test_predictions.csv",
    keep_default_na=False
)

assert len(baseline) == len(crf)
assert baseline["raw_text"].equals(crf["raw_text"])

FIELDS = ["quantity", "unit", "ingredient"]

# 2. Analyze errors for each model
summary = {}
error_rows = []

for name, df in [
    ("Rule-Based", baseline),
    ("CRF", crf)
]:

    print(f"\n{name.upper()} ERROR ANALYSIS")
    print("-" * 65)

    field_errors = {}

    for field in FIELDS:

        errors = int(
            (~df[f"{field}_correct"]).sum()
        )

        field_errors[field] = {
            "errors": errors,
            "error_rate": errors / len(df)
        }

        error_rows.append({
            "model": name,
            "field": field,
            "errors": errors,
            "error_rate": errors / len(df)
        })

        print(
            f"{field:<20}: {errors:,} "
            f"({errors / len(df) * 100:.2f}%)"
        )

    summary[name] = field_errors

pd.DataFrame(error_rows).to_csv(
    OUTPUT_DIR / "field_error_summary.csv",
    index=False,
    encoding="utf-8-sig"
)

# 3. Paired comparison
paired = pd.DataFrame({
    "raw_text": baseline["raw_text"],
    "true_quantity": baseline["true_quantity"],
    "true_range_end": baseline["true_range_end"],
    "true_unit": baseline["true_unit"],
    "true_ingredient": baseline["true_ingredient"],
    "baseline_quantity": baseline["pred_quantity"],
    "baseline_range_end": baseline["pred_range_end"],
    "baseline_unit": baseline["pred_unit"],
    "baseline_ingredient": baseline["pred_ingredient"],
    "crf_quantity": crf["pred_quantity"],
    "crf_range_end": crf["pred_range_end"],
    "crf_unit": crf["pred_unit"],
    "crf_ingredient": crf["pred_ingredient"],
    "baseline_correct": baseline["exact_match"],
    "crf_correct": crf["exact_match"]
})

for field in FIELDS:

    paired[f"baseline_{field}_correct"] = (
        baseline[f"{field}_correct"]
    )

    paired[f"crf_{field}_correct"] = (
        crf[f"{field}_correct"]
    )

groups = {
    "both_correct": paired[
        paired["baseline_correct"] &
        paired["crf_correct"]
    ],

    "crf_only_correct": paired[
        ~paired["baseline_correct"] &
        paired["crf_correct"]
    ],

    "baseline_only_correct": paired[
        paired["baseline_correct"] &
        ~paired["crf_correct"]
    ],

    "both_wrong": paired[
        ~paired["baseline_correct"] &
        ~paired["crf_correct"]
    ]
}

print("\nPAIRED ERROR GROUPS")
print("-" * 65)

examples = []

for group_name, group in groups.items():

    print(f"{group_name:<30}: {len(group):,}")

    group.to_csv(
        OUTPUT_DIR / f"{group_name}.csv",
        index=False,
        encoding="utf-8-sig"
    )

    if not group.empty:

        sample = group.sample(
            n=min(10, len(group)),
            random_state=42
        ).copy()

        sample.insert(0, "category", group_name)

        examples.append(sample)

# 4. Save reproducible examples
pd.concat(
    examples,
    ignore_index=True
).to_csv(
    OUTPUT_DIR / "report_examples.csv",
    index=False,
    encoding="utf-8-sig"
)

# 5. Quantity range analysis
range_mask = (
    pd.to_numeric(
        paired["true_range_end"],
        errors="coerce"
    ).fillna(0) > 0
)

range_data = paired[range_mask]

range_summary = {
    "records": len(range_data),
    "baseline_quantity_accuracy": (
        float(
            range_data[
                "baseline_quantity_correct"
            ].mean()
        ) if len(range_data) else None
    ),
    "crf_quantity_accuracy": (
        float(
            range_data[
                "crf_quantity_correct"
            ].mean()
        ) if len(range_data) else None
    )
}

range_data.to_csv(
    OUTPUT_DIR / "quantity_range_analysis.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nQUANTITY RANGE ANALYSIS")
print("-" * 65)

print(f"Range records: {len(range_data):,}")

if len(range_data):

    print(
        "Rule-Based quantity accuracy: "
        f"{range_summary['baseline_quantity_accuracy'] * 100:.2f}%"
    )

    print(
        "CRF quantity accuracy: "
        f"{range_summary['crf_quantity_accuracy'] * 100:.2f}%"
    )

# 6. Analyze records with and without BIO alignment
bio_path = (
    BASE_DIR / "bio_data_v2" / "test_bio.jsonl"
)

with open(bio_path, encoding="utf-8") as f:

    aligned_texts = {
        json.loads(line)["raw_text"]
        for line in f
        if line.strip()
    }

aligned_mask = paired["raw_text"].isin(
    aligned_texts
)

coverage_analysis = {}

print("\nBIO COVERAGE ANALYSIS")
print("-" * 65)

for name, subset in [
    ("aligned", paired[aligned_mask]),
    ("not_aligned", paired[~aligned_mask])
]:

    coverage_analysis[name] = {
        "records": len(subset),
        "baseline_exact_match": (
            float(subset["baseline_correct"].mean())
            if len(subset) else None
        ),
        "crf_exact_match": (
            float(subset["crf_correct"].mean())
            if len(subset) else None
        )
    }

    print(f"\n{name.upper()}: {len(subset):,}")

    if len(subset):

        print(
            "Rule-Based Exact Match: "
            f"{subset['baseline_correct'].mean() * 100:.2f}%"
        )

        print(
            "CRF Exact Match: "
            f"{subset['crf_correct'].mean() * 100:.2f}%"
        )

# 7. Save full analysis
summary["paired_comparison"] = {
    name: len(group)
    for name, group in groups.items()
}

summary["quantity_ranges"] = range_summary
summary["bio_coverage_analysis"] = coverage_analysis

assert sum(
    len(group) for group in groups.values()
) == len(paired)

with open(
    OUTPUT_DIR / "error_analysis_summary.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        summary,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\nIntegrity check: PASSED")
print(f"Output directory: {OUTPUT_DIR}")

print("=" * 65)
print("ERROR ANALYSIS V2 COMPLETED")
print("=" * 65)
