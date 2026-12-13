
from pathlib import Path
from fractions import Fraction
from collections import Counter
import json
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data_v2"
OUTPUT_DIR = BASE_DIR / "bio_data_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

TOKEN_PATTERN = re.compile(
    r"\d+/\d+|\d+(?:\.\d+)?|"
    r"[¼½¾⅓⅔⅛⅜⅝⅞]|"
    r"[^\W\d_]+(?:['’-][^\W\d_]+)*|"
    r"[^\w\s]",
    re.UNICODE
)

UNICODE_FRACTIONS = {
    "¼": 0.25,
    "½": 0.5,
    "¾": 0.75,
    "⅓": 1 / 3,
    "⅔": 2 / 3,
    "⅛": 0.125,
    "⅜": 0.375,
    "⅝": 0.625,
    "⅞": 0.875
}

UNIT_ALIASES = {
    "cups": "cup",
    "tablespoons": "tablespoon",
    "tbsp": "tablespoon",
    "teaspoons": "teaspoon",
    "tsp": "teaspoon",
    "ounces": "ounce",
    "oz": "ounce",
    "pounds": "pound",
    "lb": "pound",
    "lbs": "pound",
    "grams": "gram",
    "g": "gram",
    "kilograms": "kilogram",
    "kg": "kilogram",
    "cloves": "clove",
    "slices": "slice",
    "pinches": "pinch",
    "cans": "can",
    "packages": "package",
    "pieces": "piece",
    "sprigs": "sprig",
    "bunches": "bunch",
    "inches": "inch",
    "liters": "liter",
    "milliliters": "milliliter",
    "ml": "milliliter",
    "quarts": "quart",
    "pints": "pint",
    "sticks": "stick",
    "heads": "head",
    "stalks": "stalk",
    "drops": "drop"
}


def tokenize(text):
    return TOKEN_PATTERN.findall(
        str(text).casefold()
    )


def normalize_unit(word):
    return UNIT_ALIASES.get(word, word)


def numeric_value(token):

    if token in UNICODE_FRACTIONS:
        return UNICODE_FRACTIONS[token]

    try:
        return float(Fraction(token))
    except (ValueError, ZeroDivisionError):
        return None


def assign_span(tags, start, end, label):

    for i in range(start, end):
        if tags[i] != "O":
            return False

    tags[start] = "B-" + label

    for i in range(start + 1, end):
        tags[i] = "I-" + label

    return True


def find_spans(tokens, target, normalizer=None):

    if not target:
        return []

    if normalizer is None:
        normalizer = lambda x: x

    source = [normalizer(t) for t in tokens]
    target = [normalizer(t) for t in target]

    size = len(target)

    return [
        (i, i + size)
        for i in range(len(source) - size + 1)
        if source[i:i + size] == target
    ]


def create_bio(row):

    tokens = tokenize(row["raw_text"])
    tags = ["O"] * len(tokens)

    if not tokens:
        return None, "empty_tokens"

    quantity = pd.to_numeric(
        row["quantity"], errors="coerce"
    )

    range_end = pd.to_numeric(
        row["range_end"], errors="coerce"
    )

    # Range quantities are kept for later analysis.
    if pd.notna(range_end) and range_end > 0:
        return None, "quantity_range"

    if pd.isna(quantity) or quantity < 0:
        return None, "invalid_quantity"

    # 1. Quantity alignment
    if quantity > 0:

        found = False

        for size in range(min(3, len(tokens)), 0, -1):

            values = [
                numeric_value(t)
                for t in tokens[:size]
            ]

            if any(v is None for v in values):
                continue

            # Multiple tokens must represent
            # a mixed number, not arbitrary integers.
            if size > 1:

                if size != 2:
                    continue

                if not tokens[0].isdigit():
                    continue

                if not 0 < values[1] < 1:
                    continue

            if abs(sum(values) - quantity) <= 0.0051:

                assign_span(tags, 0, size, "QTY")
                found = True
                break

        if not found:
            return None, "quantity_not_aligned"

    # 2. Ingredient alignment
    ingredient_tokens = tokenize(row["ingredient"])

    ingredient_spans = find_spans(
        tokens, ingredient_tokens
    )

    ingredient_spans = [
        (start, end)
        for start, end in ingredient_spans
        if all(
            tags[i] == "O"
            for i in range(start, end)
        )
    ]

    if len(ingredient_spans) != 1:
        return None, "ingredient_not_unique_or_missing"

    start, end = ingredient_spans[0]

    if not assign_span(tags, start, end, "ING"):
        return None, "ingredient_overlap"

    # 3. Unit alignment
    unit_tokens = tokenize(row["unit"])

    if unit_tokens:

        unit_spans = find_spans(
            tokens,
            unit_tokens,
            normalize_unit
        )

        unit_spans = [
            (start, end)
            for start, end in unit_spans
            if all(
                tags[i] == "O"
                for i in range(start, end)
            )
        ]

        if len(unit_spans) != 1:
            return None, "unit_not_unique_or_missing"

        start, end = unit_spans[0]

        if not assign_span(tags, start, end, "UNIT"):
            return None, "unit_overlap"

    # 4. Validate BIO sequence
    assert len(tokens) == len(tags)

    for i, tag in enumerate(tags):

        if tag.startswith("I-"):

            entity = tag[2:]

            assert i > 0
            assert tags[i - 1] in [
                "B-" + entity,
                "I-" + entity
            ]

    return {
        "raw_text": row["raw_text"],
        "tokens": tokens,
        "tags": tags
    }, None


print("=" * 60)
print("RECIPE PARSER V2 - BIO TAGGING")
print("=" * 60)

summary = {}
total_labels = Counter()

for split in ["train", "dev", "test"]:

    df = pd.read_csv(
        DATA_DIR / f"{split}.csv",
        keep_default_na=False
    )

    accepted = []
    rejected = []
    reasons = Counter()
    labels = Counter()

    for row in df.to_dict("records"):

        result, error = create_bio(row)

        if result is not None:

            accepted.append(result)
            labels.update(result["tags"])

        else:

            reasons[error] += 1

            row["rejection_reason"] = error
            rejected.append(row)

    assert len(df) == len(accepted) + len(rejected)

    # Save successfully aligned sequences
    with open(
        OUTPUT_DIR / f"{split}_bio.jsonl",
        "w",
        encoding="utf-8"
    ) as f:

        for record in accepted:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

    # Keep rejected records for error analysis
    pd.DataFrame(
        rejected,
        columns=list(df.columns) + ["rejection_reason"]
    ).to_csv(
        OUTPUT_DIR / f"{split}_rejected.csv",
        index=False,
        encoding="utf-8-sig"
    )

    coverage = (
        len(accepted) / len(df) * 100
        if len(df) else 0
    )

    summary[split] = {
        "total": len(df),
        "accepted": len(accepted),
        "rejected": len(rejected),
        "coverage_percent": round(coverage, 2),
        "rejection_reasons": dict(reasons),
        "label_distribution": dict(labels)
    }

    total_labels.update(labels)

    print(f"\n{split.upper()} DATASET")
    print("-" * 60)
    print(f"Total records : {len(df):,}")
    print(f"Accepted      : {len(accepted):,}")
    print(f"Rejected      : {len(rejected):,}")
    print(f"Coverage      : {coverage:.2f}%")

    print("\nRejection reasons:")

    for reason, count in reasons.most_common():
        print(f"{reason:<38}: {count:,}")

    if split == "train":

        print("\nBIO examples:")

        for example in accepted[:5]:

            print(f"\nInput: {example['raw_text']}")

            for token, tag in zip(
                example["tokens"],
                example["tags"]
            ):
                print(f"  {token:<20} {tag}")

summary["total_label_distribution"] = dict(total_labels)

with open(
    OUTPUT_DIR / "bio_summary.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        summary,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\nTOTAL LABEL DISTRIBUTION")
print("-" * 60)

for tag, count in sorted(total_labels.items()):
    print(f"{tag:<12}: {count:,}")

print("\nSequence integrity check: PASSED")
print(f"Output directory: {OUTPUT_DIR}")
print("BIO TAGGING V2 COMPLETED")
