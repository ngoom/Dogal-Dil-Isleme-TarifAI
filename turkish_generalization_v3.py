
from pathlib import Path
import json
import pandas as pd

from turkish_parser_v3 import parse_turkish

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "turkish_generalization_v3"

OUTPUT_DIR.mkdir(exist_ok=True)

# Input, quantity, range_end, unit, ingredient, category

DATASET = [

    # Standard quantities
    ("6 adet kuru kayısı", 6, None, "adet", "kuru kayısı", "Standart"),
    ("400 gram dana eti", 400, None, "gram", "dana eti", "Standart"),
    ("2 su bardağı kırmızı mercimek", 2, None, "su bardağı", "kırmızı mercimek", "Standart"),
    ("3 yemek kaşığı üzüm sirkesi", 3, None, "yemek kaşığı", "üzüm sirkesi", "Standart"),
    ("1 paket kuru maya", 1, None, "paket", "kuru maya", "Standart"),

    # Fractions and decimals
    ("2¼ bardak süt", 2.25, None, "bardak", "süt", "Kesir"),
    ("⅓ su bardağı tahin", 1/3, None, "su bardağı", "tahin", "Kesir"),
    ("0,75 litre et suyu", 0.75, None, "litre", "et suyu", "Kesir"),
    ("4 1/2 yemek kaşığı irmik", 4.5, None, "yemek kaşığı", "irmik", "Kesir"),
    ("Yarım demet taze soğan", 0.5, None, "demet", "taze soğan", "Kesir"),

    # Written numbers
    ("Kırk beş gram fındık", 45, None, "gram", "fındık", "Yazılı sayı"),
    ("Üç yüz gram somon", 300, None, "gram", "somon", "Yazılı sayı"),
    ("Doksan iki gram kakao", 92, None, "gram", "kakao", "Yazılı sayı"),
    ("Beş yüz yirmi gram un", 520, None, "gram", "un", "Yazılı sayı"),
    ("Bin gram patates", 1000, None, "gram", "patates", "Yazılı sayı"),

    # Quantity ranges
    ("5-7 adet çilek", 5, 7, "adet", "çilek", "Aralık"),
    ("50 ile 80 gram ceviz", 50, 80, "gram", "ceviz", "Aralık"),
    ("Üç ile beş dal fesleğen", 3, 5, "dal", "fesleğen", "Aralık"),
    ("0,5–1 litre sebze suyu", 0.5, 1, "litre", "sebze suyu", "Aralık"),
    ("Yarım ile bir bardak süt", 0.5, 1, "bardak", "süt", "Aralık"),

    # Abbreviations
    ("125gr margarin", 125, None, "gram", "margarin", "Kısaltma"),
    ("750ml ayran", 750, None, "mililitre", "ayran", "Kısaltma"),
    ("0,5kg elma", 0.5, None, "kilogram", "elma", "Kısaltma"),
    ("80 g bitter çikolata", 80, None, "gram", "bitter çikolata", "Kısaltma"),
    ("2 lt tavuk suyu", 2, None, "litre", "tavuk suyu", "Kısaltma"),

    # Preparation notes
    ("200 gram dilimlenmiş mantar", 200, None, "gram", "mantar", "Hazırlama"),
    ("2 adet haşlanmış yumurta", 2, None, "adet", "yumurta", "Hazırlama"),
    ("3 adet yıkanmış salatalık", 3, None, "adet", "salatalık", "Hazırlama"),
    ("1 kase ince kıyılmış lahana", 1, None, "kase", "lahana", "Hazırlama"),
    ("150 gram kavrulmuş badem", 150, None, "gram", "badem", "Hazırlama"),

    # Unspecified and approximate quantities
    ("Damak tadına göre kırmızı biber", None, None, "", "kırmızı biber", "Belirsiz miktar"),
    ("Maydanoz göz kararı", None, None, "", "maydanoz", "Belirsiz miktar"),
    ("Takriben 250 gram yoğurt", 250, None, "gram", "yoğurt", "Belirsiz miktar"),
    ("Biraz karabiber", None, None, "", "karabiber", "Belirsiz miktar"),
    ("Az miktarda tuz", None, None, "", "tuz", "Belirsiz miktar"),

    # Complex cases
    ("2 kahve fincanı Türk kahvesi", 2, None, "kahve fincanı", "türk kahvesi", "Karmaşık"),
    ("3 avuç kuru üzüm", 3, None, "avuç", "kuru üzüm", "Karmaşık"),
    ("4 adet yumurta (oda sıcaklığında)", 4, None, "adet", "yumurta", "Karmaşık"),
    ("1 yemek kaşığı zeytinyağı, soğuk sıkım", 1, None, "yemek kaşığı", "zeytinyağı", "Karmaşık"),
    ("2 büyük boy patates", 2, None, "", "patates", "Karmaşık")
]

assert len(DATASET) == 40
assert len({row[0] for row in DATASET}) == 40

# Verify that these inputs are different from V2 evaluation inputs
old_dataset = pd.read_csv(
    BASE_DIR
    / "turkish_results_v2"
    / "turkish_test_dataset.csv",
    keep_default_na=False
)

old_texts = {
    text.casefold().strip()
    for text in old_dataset["raw_text"]
}

new_texts = {
    row[0].casefold().strip()
    for row in DATASET
}

assert not old_texts.intersection(new_texts)


def equal_number(a, b):

    if a is None or b is None:
        return a is None and b is None

    return abs(a - b) <= 0.0001


records = []

for text, qty, end, unit, ingredient, category in DATASET:

    pred = parse_turkish(text)

    qty_correct = (
        equal_number(qty, pred["quantity"])
        and equal_number(end, pred["range_end"])
    )

    unit_correct = unit == pred["unit"]

    ing_correct = ingredient == pred["ingredient"]

    records.append({
        "category": category,
        "raw_text": text,
        "true_quantity": qty,
        "pred_quantity": pred["quantity"],
        "true_range_end": end,
        "pred_range_end": pred["range_end"],
        "true_unit": unit,
        "pred_unit": pred["unit"],
        "true_ingredient": ingredient,
        "pred_ingredient": pred["ingredient"],
        "quantity_correct": qty_correct,
        "unit_correct": unit_correct,
        "ingredient_correct": ing_correct,
        "exact_match": (
            qty_correct
            and unit_correct
            and ing_correct
        )
    })

df = pd.DataFrame(records)

metrics = {
    "model": "Turkish Rule-Based V3",
    "dataset_type": "New synthetic challenge dataset",
    "total_records": len(df),
    "quantity_accuracy": float(
        df["quantity_correct"].mean()
    ),
    "unit_accuracy": float(
        df["unit_correct"].mean()
    ),
    "ingredient_accuracy": float(
        df["ingredient_correct"].mean()
    ),
    "exact_match": float(
        df["exact_match"].mean()
    ),
    "correct_records": int(
        df["exact_match"].sum()
    ),
    "incorrect_records": int(
        (~df["exact_match"]).sum()
    ),
    "overlap_with_previous_evaluation": 0
}

category_results = (
    df.groupby("category")
    .agg(
        records=("exact_match", "size"),
        quantity_accuracy=("quantity_correct", "mean"),
        unit_accuracy=("unit_correct", "mean"),
        ingredient_accuracy=("ingredient_correct", "mean"),
        exact_match=("exact_match", "mean")
    )
    .reset_index()
)

errors = df[~df["exact_match"]]

print("=" * 65)
print("TURKISH PARSER V3 - GENERALIZATION TEST")
print("=" * 65)

print("\nOVERALL RESULTS")
print("-" * 65)

for field in [
    "quantity_accuracy",
    "unit_accuracy",
    "ingredient_accuracy",
    "exact_match"
]:

    print(
        f"{field:<30}: "
        f"{metrics[field] * 100:.2f}%"
    )

print(f"\nCorrect records   : {metrics['correct_records']}")
print(f"Incorrect records : {metrics['incorrect_records']}")

print("\nCATEGORY RESULTS")
print("-" * 65)

for row in category_results.to_dict("records"):

    print(
        f"{row['category']:<25}: "
        f"{row['exact_match'] * 100:.2f}%"
    )

print("\nERROR EXAMPLES")
print("-" * 65)

for row in errors.to_dict("records"):

    print(f"\nGirdi: {row['raw_text']}")

    print(
        f"Expected : {row['true_quantity']} | "
        f"{row['true_range_end']} | "
        f"{row['true_unit']} | "
        f"{row['true_ingredient']}"
    )

    print(
        f"Predicted: {row['pred_quantity']} | "
        f"{row['pred_range_end']} | "
        f"{row['pred_unit']} | "
        f"{row['pred_ingredient']}"
    )

df.to_csv(
    OUTPUT_DIR / "generalization_predictions.csv",
    index=False,
    encoding="utf-8-sig"
)

df[[
    "category",
    "raw_text",
    "true_quantity",
    "true_range_end",
    "true_unit",
    "true_ingredient"
]].to_csv(
    OUTPUT_DIR / "generalization_dataset.csv",
    index=False,
    encoding="utf-8-sig"
)

errors.to_csv(
    OUTPUT_DIR / "generalization_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

category_results.to_csv(
    OUTPUT_DIR / "generalization_category_metrics.csv",
    index=False,
    encoding="utf-8-sig"
)

with open(
    OUTPUT_DIR / "generalization_metrics.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        metrics,
        f,
        indent=4,
        ensure_ascii=False
    )

assert (
    metrics["correct_records"]
    + metrics["incorrect_records"]
    == len(DATASET)
)

print("\nPrevious evaluation overlap: 0")
print("Integrity check: PASSED")
print(f"Output directory: {OUTPUT_DIR}")

print("=" * 65)
print("TURKISH GENERALIZATION V3 COMPLETED")
print("=" * 65)
