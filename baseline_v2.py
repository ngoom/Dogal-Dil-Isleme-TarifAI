
from pathlib import Path
from fractions import Fraction
import json
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data_v2"
OUTPUT_DIR = BASE_DIR / "results_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

print("=" * 60)
print("RECIPE PARSER V2 - RULE-BASED MODEL")
print("=" * 60)

# 1. Load training and development data
train = pd.read_csv(
    DATA_DIR / "train.csv",
    keep_default_na=False
)

dev = pd.read_csv(
    DATA_DIR / "dev.csv",
    keep_default_na=False
)

# 2. Unit normalization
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


def normalize_text(text):
    return re.sub(
        r"\s+", " ", str(text).casefold()
    ).strip()


def normalize_unit(unit):
    unit = normalize_text(unit)
    return UNIT_ALIASES.get(unit, unit)


# 3. Build dictionary from training data only
unit_counts = train["unit"].map(
    normalize_unit
).value_counts()

units = set(
    unit_counts[unit_counts >= 5].index
)

units.discard("")

units.update(UNIT_ALIASES.keys())
units.update(UNIT_ALIASES.values())

# Turkish rule-based extension
turkish_units = [
    "yemek kaşığı",
    "çay kaşığı",
    "tatlı kaşığı",
    "su bardağı",
    "çay bardağı",
    "gram",
    "kilogram",
    "kilo",
    "litre",
    "adet",
    "diş",
    "demet",
    "paket",
    "tutam",
    "dilim"
]

units.update(turkish_units)

units = sorted(
    units,
    key=lambda x: (-len(x), x)
)

UNIT_PATTERN = re.compile(
    r"^(" + "|".join(
        re.escape(u) for u in units
    ) + r")(?=$|\s|[.,()])"
)

# 4. Quantity parsing
FRACTIONS = {
    "¼": "1/4",
    "½": "1/2",
    "¾": "3/4",
    "⅓": "1/3",
    "⅔": "2/3",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8"
}

NUMBER = (
    r"(?:\d+\s+\d+/\d+|"
    r"\d+/\d+|\d+(?:[.,]\d+)?)"
)

QTY_PATTERN = re.compile(
    rf"^({NUMBER})"
    rf"(?:\s*(?:-|–|—|to)\s*({NUMBER}))?"
    r"(?![\d/])"
)


def numeric_value(text):
    text = text.replace(",", ".")

    try:
        return float(
            sum(
                Fraction(part)
                for part in text.split()
            )
        )

    except (ValueError, ZeroDivisionError):
        return None


def normalize_fractions(text):

    for symbol, value in FRACTIONS.items():

        text = re.sub(
            rf"(\d){symbol}",
            rf"\1 {value}",
            text
        )

        text = text.replace(symbol, value)

    return text


# 5. Main rule-based parser
def parse_ingredient(text):

    text = normalize_text(text)
    text = normalize_fractions(text)

    quantity = None
    range_end = None
    unit = ""

    match = QTY_PATTERN.match(text)

    if match:

        quantity = numeric_value(match.group(1))

        if match.group(2):
            range_end = numeric_value(match.group(2))

        if quantity is not None:
            text = text[match.end():].strip()

    # Extract measurement unit
    unit_match = UNIT_PATTERN.match(text)

    if unit_match:

        unit = normalize_unit(unit_match.group(1))
        text = text[unit_match.end():].strip()

    # Remove parenthetical comments
    text = re.sub(r"\([^)]*\)", "", text)

    # Remove preparation notes after comma
    text = text.split(",", 1)[0]

    # Remove common trailing comments
    text = re.sub(
        r"\s+(?:to taste|as needed|"
        r"for serving|for garnish|"
        r"isteğe göre|damak tadına göre)$",
        "",
        text
    )

    ingredient = normalize_text(text)
    ingredient = ingredient.strip(" .;:-")

    return {
        "quantity": quantity,
        "range_end": range_end,
        "unit": unit,
        "ingredient": ingredient
    }


# 6. Reference quantity normalization
def reference_number(value):

    try:
        number = float(value)

        if pd.isna(number) or number == 0:
            return None

        return number

    except (TypeError, ValueError):
        return None


def equal_numbers(a, b):

    if a is None or b is None:
        return a is None and b is None

    return abs(a - b) <= 0.0051


# 7. Evaluate on development data
print(f"\nTraining records: {len(train):,}")
print(f"Development records: {len(dev):,}")
print(f"Unit dictionary size: {len(units):,}")

print("\nEvaluating rule-based model...")

results = []

for row in dev.to_dict("records"):

    pred = parse_ingredient(row["raw_text"])

    true_qty = reference_number(row["quantity"])
    true_range = reference_number(row["range_end"])
    true_unit = normalize_unit(row["unit"])
    true_ing = normalize_text(row["ingredient"])

    qty_correct = (
        equal_numbers(true_qty, pred["quantity"])
        and equal_numbers(true_range, pred["range_end"])
    )

    unit_correct = true_unit == pred["unit"]
    ing_correct = true_ing == pred["ingredient"]

    results.append({
        "raw_text": row["raw_text"],
        "true_quantity": true_qty,
        "pred_quantity": pred["quantity"],
        "true_range_end": true_range,
        "pred_range_end": pred["range_end"],
        "true_unit": true_unit,
        "pred_unit": pred["unit"],
        "true_ingredient": true_ing,
        "pred_ingredient": pred["ingredient"],
        "quantity_correct": qty_correct,
        "unit_correct": unit_correct,
        "ingredient_correct": ing_correct,
        "exact_match": (
            qty_correct and
            unit_correct and
            ing_correct
        )
    })

results_df = pd.DataFrame(results)

# 8. Calculate field accuracy
metrics = {
    "model": "Rule-Based V2",
    "evaluation_split": "dev",
    "evaluated_records": len(results_df),
    "quantity_accuracy": float(
        results_df["quantity_correct"].mean()
    ),
    "unit_accuracy": float(
        results_df["unit_correct"].mean()
    ),
    "ingredient_accuracy": float(
        results_df["ingredient_correct"].mean()
    ),
    "exact_match": float(
        results_df["exact_match"].mean()
    )
}

# 9. Save results
results_df.to_csv(
    OUTPUT_DIR / "baseline_dev_predictions.csv",
    index=False,
    encoding="utf-8-sig"
)

results_df[
    ~results_df["exact_match"]
].to_csv(
    OUTPUT_DIR / "baseline_dev_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

with open(
    OUTPUT_DIR / "baseline_dev_metrics.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(metrics, f, indent=4)

with open(
    OUTPUT_DIR / "unit_dictionary.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        units,
        f,
        indent=4,
        ensure_ascii=False
    )

# 10. Print evaluation
print("\nDEVELOPMENT RESULTS")
print("-" * 60)

for key in [
    "quantity_accuracy",
    "unit_accuracy",
    "ingredient_accuracy",
    "exact_match"
]:
    print(
        f"{key:<30}: "
        f"{metrics[key] * 100:.2f}%"
    )

# 11. Demonstration examples
examples = [
    "2 tablespoons olive oil",
    "1 1/2 cups flour",
    "2-3 cloves garlic",
    "1/2 teaspoon salt",
    "200 grams chicken",
    "Salt to taste",
    "2 cups flour, sifted",
    "2 yemek kaşığı zeytinyağı",
    "1 su bardağı süt",
    "3 adet yumurta",
    "500 gram kıyma",
    "1,5 su bardağı un"
]

print("\nENGLISH AND TURKISH DEMO")
print("-" * 60)

for text in examples:

    pred = parse_ingredient(text)

    print(f"\nInput      : {text}")
    print(f"Quantity   : {pred['quantity']}")
    print(f"Range end  : {pred['range_end']}")
    print(f"Unit       : {pred['unit']}")
    print(f"Ingredient : {pred['ingredient']}")

print("\n" + "=" * 60)
print("RULE-BASED MODEL V2 COMPLETED")
print("=" * 60)
