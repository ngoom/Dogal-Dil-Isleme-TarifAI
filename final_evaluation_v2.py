
from pathlib import Path
from fractions import Fraction
from collections import Counter
import json
import re
import time
import joblib
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data_v2"
OUTPUT_DIR = BASE_DIR / "final_results_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

# Reuse the existing rule-based parser.
# Importing this script also repeats its DEV evaluation.
import baseline_v2 as baseline

print("\n" + "=" * 70)
print("RECIPE PARSER V2 - FINAL COMPARATIVE EVALUATION")
print("=" * 70)

# 1. Load final test dataset and trained model
test = pd.read_csv(
    DATA_DIR / "test.csv",
    keep_default_na=False
)

model = joblib.load(
    BASE_DIR
    / "models_optimized_v2"
    / "crf_v2.joblib"
)

print(f"Final test records: {len(test):,}")

assert len(test) == 7935

# 2. Same tokenizer used in BIO training
TOKEN_PATTERN = re.compile(
    r"\d+/\d+|\d+(?:\.\d+)?|"
    r"[¼½¾⅓⅔⅛⅜⅝⅞]|"
    r"[^\W\d_]+(?:['’-][^\W\d_]+)*|"
    r"[^\w\s]",
    re.UNICODE
)


def tokenize(text):

    return TOKEN_PATTERN.findall(
        str(text).casefold()
    )


# 3. Same features used during CRF training
def word_shape(word):

    return re.sub(
        r"[A-Za-z]", "x",
        re.sub(r"\d", "d", word)
    )


def is_number(word):

    return bool(
        re.fullmatch(
            r"\d+(?:[.,]\d+)?|\d+/\d+|"
            r"[¼½¾⅓⅔⅛⅜⅝⅞]",
            word
        )
    )


def token_features(word):

    return {
        "word": word.casefold(),
        "shape": word_shape(word),
        "prefix1": word[:1],
        "prefix2": word[:2],
        "suffix2": word[-2:],
        "suffix3": word[-3:],
        "length": len(word),
        "isdigit": word.isdigit(),
        "isalpha": word.isalpha(),
        "is_number": is_number(word),
        "has_digit": any(
            c.isdigit() for c in word
        ),
        "has_slash": "/" in word,
        "has_hyphen": "-" in word,
        "is_punctuation": not any(
            c.isalnum() for c in word
        )
    }


def word2features(tokens, i):

    word = tokens[i]

    features = {
        "bias": 1.0,
        "position": min(i, 5),
        "relative_position": (
            i / max(len(tokens) - 1, 1)
        )
    }

    features.update(
        token_features(word)
    )

    if i > 0:

        previous = tokens[i - 1]

        features.update({
            "-1:word": previous.casefold(),
            "-1:is_number": is_number(previous),
            "-1:suffix3": previous[-3:],
            "-1:isalpha": previous.isalpha()
        })

    else:
        features["BOS"] = True

    if i > 1:
        features["-2:word"] = (
            tokens[i - 2].casefold()
        )

    if i < len(tokens) - 1:

        following = tokens[i + 1]

        features.update({
            "+1:word": following.casefold(),
            "+1:is_number": is_number(following),
            "+1:suffix3": following[-3:],
            "+1:isalpha": following.isalpha()
        })

    else:
        features["EOS"] = True

    if i < len(tokens) - 2:
        features["+2:word"] = (
            tokens[i + 2].casefold()
        )

    return features


def sent2features(tokens):

    return [
        word2features(tokens, i)
        for i in range(len(tokens))
    ]


# 4. Decode CRF predictions
def decode_spans(tokens, tags):

    spans = {
        "QTY": [],
        "UNIT": [],
        "ING": []
    }

    current_type = None
    current_tokens = []

    def flush():

        if current_type in spans:
            spans[current_type].append(
                " ".join(current_tokens)
            )

    for token, tag in zip(tokens, tags):

        if (
            tag.startswith("I-")
            and current_type == tag[2:]
        ):

            current_tokens.append(token)
            continue

        flush()

        current_type = None
        current_tokens = []

        if tag.startswith(("B-", "I-")):

            current_type = tag[2:]
            current_tokens = [token]

    flush()

    return spans


def normalize_text(text):

    text = baseline.normalize_text(text)

    # Restore common punctuation spacing
    text = re.sub(
        r"\s+([,.;:!?%)])",
        r"\1",
        text
    )

    text = re.sub(
        r"([(])\s+",
        r"\1",
        text
    )

    return text


def parse_crf_quantity(spans):

    if not spans:
        return None, None

    text = " ".join(spans)

    text = baseline.normalize_fractions(text)

    # Restore number separators
    text = re.sub(
        r"(\d)\s*,\s*(\d)",
        r"\1,\2",
        text
    )

    match = baseline.QTY_PATTERN.fullmatch(
        text.strip()
    )

    if not match:
        return None, None

    quantity = baseline.numeric_value(
        match.group(1)
    )

    range_end = None

    if match.group(2):

        range_end = baseline.numeric_value(
            match.group(2)
        )

    return quantity, range_end


def parse_crf(text):

    tokens = tokenize(text)

    if not tokens:

        return {
            "quantity": None,
            "range_end": None,
            "unit": "",
            "ingredient": ""
        }

    tags = model.predict_single(
        sent2features(tokens)
    )

    spans = decode_spans(
        tokens, tags
    )

    quantity, range_end = parse_crf_quantity(
        spans["QTY"]
    )

    return {
        "quantity": quantity,
        "range_end": range_end,
        "unit": baseline.normalize_unit(
            " ".join(spans["UNIT"])
        ),
        "ingredient": normalize_text(
            " ".join(spans["ING"])
        )
    }


# 5. Reference values
def reference_fields(row):

    return {
        "quantity": baseline.reference_number(
            row["quantity"]
        ),
        "range_end": baseline.reference_number(
            row["range_end"]
        ),
        "unit": baseline.normalize_unit(
            row["unit"]
        ),
        "ingredient": normalize_text(
            row["ingredient"]
        )
    }


def field_values(record):

    return {
        "quantity": (
            record["quantity"],
            record["range_end"]
        ),
        "unit": baseline.normalize_unit(
            record["unit"]
        ),
        "ingredient": normalize_text(
            record["ingredient"]
        )
    }


def field_present(field, value):

    if field == "quantity":

        return any(
            v is not None for v in value
        )

    return bool(value)


def field_equal(field, gold, pred):

    if field == "quantity":

        return (
            baseline.equal_numbers(
                gold[0], pred[0]
            )
            and baseline.equal_numbers(
                gold[1], pred[1]
            )
        )

    return gold == pred


# 6. Shared field-level evaluation
FIELDS = [
    "quantity",
    "unit",
    "ingredient"
]


def calculate_metrics(counts, total):

    tp = counts["tp"]
    fp = counts["fp"]
    fn = counts["fn"]

    precision = (
        tp / (tp + fp)
        if tp + fp else 0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn else 0
    )

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall else 0
    )

    accuracy = (
        counts["correct"] / total
        if total else 0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "correct": counts["correct"]
    }


def evaluate_model(name, parser):

    start = time.perf_counter()

    counts = {
        field: Counter()
        for field in FIELDS
    }

    records = []

    exact_matches = 0

    for row in test.to_dict("records"):

        raw_text = row["raw_text"]

        gold = reference_fields(row)
        prediction = parser(raw_text)

        gold_fields = field_values(gold)
        pred_fields = field_values(prediction)

        correct_fields = {}

        for field in FIELDS:

            true_value = gold_fields[field]
            pred_value = pred_fields[field]

            equal = field_equal(
                field,
                true_value,
                pred_value
            )

            true_exists = field_present(
                field,
                true_value
            )

            pred_exists = field_present(
                field,
                pred_value
            )

            correct_fields[field] = equal

            counts[field]["correct"] += int(
                equal
            )

            if equal and true_exists:

                counts[field]["tp"] += 1

            elif not equal:

                if pred_exists:
                    counts[field]["fp"] += 1

                if true_exists:
                    counts[field]["fn"] += 1

        exact = all(
            correct_fields.values()
        )

        exact_matches += int(exact)

        record = {
            "raw_text": raw_text
        }

        for key, value in gold.items():
            record["true_" + key] = value

        for key, value in prediction.items():
            record["pred_" + key] = value

        for key, value in correct_fields.items():
            record[key + "_correct"] = value

        record["exact_match"] = exact

        records.append(record)

    results = pd.DataFrame(records)

    field_metrics = {
        field: calculate_metrics(
            counts[field],
            len(test)
        )
        for field in FIELDS
    }

    micro_counts = Counter()

    for field in FIELDS:
        micro_counts.update(
            counts[field]
        )

    micro_metrics = calculate_metrics(
        micro_counts,
        len(test) * len(FIELDS)
    )

    macro_f1 = sum(
        field_metrics[field]["f1"]
        for field in FIELDS
    ) / len(FIELDS)

    summary = {
        "model": name,
        "evaluation_split": "test",
        "evaluated_records": len(test),
        "field_metrics": field_metrics,
        "micro_metrics": micro_metrics,
        "macro_f1": macro_f1,
        "exact_match": (
            exact_matches / len(test)
        ),
        "correct_records": exact_matches,
        "incorrect_records": (
            len(test) - exact_matches
        ),
        "evaluation_seconds": (
            time.perf_counter() - start
        )
    }

    return summary, results


# 7. Evaluate both models
print("\n[1/4] Evaluating Rule-Based V2...")

baseline_metrics, baseline_results = evaluate_model(
    "Rule-Based V2",
    baseline.parse_ingredient
)

print("[2/4] Evaluating CRF Optimized V2...")

crf_metrics, crf_results = evaluate_model(
    "CRF Optimized V2",
    parse_crf
)

# 8. Verify fair comparison
assert len(baseline_results) == len(test)
assert len(crf_results) == len(test)

assert baseline_results["raw_text"].equals(
    crf_results["raw_text"]
)

# 9. Save results and errors
print("[3/4] Saving predictions and metrics...")

for name, metrics, results in [
    ("baseline", baseline_metrics, baseline_results),
    ("crf", crf_metrics, crf_results)
]:

    results.to_csv(
        OUTPUT_DIR / f"{name}_test_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )

    results[
        ~results["exact_match"]
    ].to_csv(
        OUTPUT_DIR / f"{name}_test_errors.csv",
        index=False,
        encoding="utf-8-sig"
    )

    with open(
        OUTPUT_DIR / f"{name}_test_metrics.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            metrics,
            f,
            indent=4,
            ensure_ascii=False
        )


# 10. Comparison table
comparison = []

for field in FIELDS:

    for metric in [
        "precision",
        "recall",
        "f1",
        "accuracy"
    ]:

        b = baseline_metrics[
            "field_metrics"
        ][field][metric]

        c = crf_metrics[
            "field_metrics"
        ][field][metric]

        comparison.append({
            "field": field,
            "metric": metric,
            "rule_based": b,
            "crf": c,
            "difference_pp": (
                (c - b) * 100
            )
        })

for metric, b, c in [
    (
        "micro_f1",
        baseline_metrics["micro_metrics"]["f1"],
        crf_metrics["micro_metrics"]["f1"]
    ),
    (
        "macro_f1",
        baseline_metrics["macro_f1"],
        crf_metrics["macro_f1"]
    ),
    (
        "exact_match",
        baseline_metrics["exact_match"],
        crf_metrics["exact_match"]
    )
]:

    comparison.append({
        "field": "overall",
        "metric": metric,
        "rule_based": b,
        "crf": c,
        "difference_pp": (
            (c - b) * 100
        )
    })

comparison_df = pd.DataFrame(
    comparison
)

comparison_df.to_csv(
    OUTPUT_DIR / "model_comparison.csv",
    index=False,
    encoding="utf-8-sig"
)

# 11. Paired result analysis
both_correct = int(
    (
        baseline_results["exact_match"]
        & crf_results["exact_match"]
    ).sum()
)

crf_only_correct = int(
    (
        ~baseline_results["exact_match"]
        & crf_results["exact_match"]
    ).sum()
)

baseline_only_correct = int(
    (
        baseline_results["exact_match"]
        & ~crf_results["exact_match"]
    ).sum()
)

both_wrong = int(
    (
        ~baseline_results["exact_match"]
        & ~crf_results["exact_match"]
    ).sum()
)

paired = {
    "both_correct": both_correct,
    "crf_only_correct": crf_only_correct,
    "baseline_only_correct": baseline_only_correct,
    "both_wrong": both_wrong
}

assert sum(paired.values()) == len(test)

# 12. Save final summary
summary = {
    "test_records": len(test),
    "baseline": baseline_metrics,
    "crf": crf_metrics,
    "paired_comparison": paired
}

with open(
    OUTPUT_DIR / "final_evaluation_summary.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        summary,
        f,
        indent=4,
        ensure_ascii=False
    )

# 13. Print results
print("[4/4] Final comparison completed.")

print("\n" + "=" * 70)
print("FINAL TEST RESULTS")
print("=" * 70)

print(
    f"{'Metric':<28}"
    f"{'Rule-Based':>15}"
    f"{'CRF':>15}"
)

print("-" * 70)

for row in comparison:

    label = (
        row["field"] + " " + row["metric"]
    )

    print(
        f"{label:<28}"
        f"{row['rule_based'] * 100:>14.2f}%"
        f"{row['crf'] * 100:>14.2f}%"
    )

print("\nPAIRED COMPARISON")
print("-" * 70)

for key, value in paired.items():
    print(f"{key:<30}: {value:,}")

print("\nFINAL VALIDATION")
print("-" * 70)
print("Identical test records: PASSED")
print("Unified metrics: PASSED")
print(f"Test records: {len(test):,}")
print(f"Output directory: {OUTPUT_DIR}")

print("=" * 70)
print("FINAL EVALUATION V2 COMPLETED")
print("=" * 70)
