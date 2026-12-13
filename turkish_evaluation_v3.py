
from pathlib import Path
import json
import pandas as pd

from turkish_parser_v3 import parse_turkish

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "turkish_results_v3"

OUTPUT_DIR.mkdir(exist_ok=True)

# Format:
# Input, Quantity, Range end, Unit, Ingredient, Category

DATASET = [

    # 1. Standard quantities
    ("4 adet havuç", 4, None, "adet", "havuç", "Standart"),
    ("300 gram tavuk göğsü", 300, None, "gram", "tavuk göğsü", "Standart"),
    ("2 su bardağı bulgur", 2, None, "su bardağı", "bulgur", "Standart"),
    ("1 litre ayran", 1, None, "litre", "ayran", "Standart"),
    ("3 yemek kaşığı bal", 3, None, "yemek kaşığı", "bal", "Standart"),
    ("5 adet mantar", 5, None, "adet", "mantar", "Standart"),
    ("2 dilim ekmek", 2, None, "dilim", "ekmek", "Standart"),
    ("4 dal dereotu", 4, None, "dal", "dereotu", "Standart"),
    ("1 kutu mısır", 1, None, "kutu", "mısır", "Standart"),
    ("2 kase yoğurt", 2, None, "kase", "yoğurt", "Standart"),

    # 2. Fractions and decimals
    ("1/4 su bardağı sirke", 0.25, None, "su bardağı", "sirke", "Kesir"),
    ("3/4 çay bardağı süt", 0.75, None, "çay bardağı", "süt", "Kesir"),
    ("0,5 litre su", 0.5, None, "litre", "su", "Kesir"),
    ("2,75 gram maya", 2.75, None, "gram", "maya", "Kesir"),
    ("1 3/4 su bardağı yulaf", 1.75, None, "su bardağı", "yulaf", "Kesir"),
    ("Yarım kilogram çilek", 0.5, None, "kilogram", "çilek", "Kesir"),
    ("Çeyrek çay bardağı pekmez", 0.25, None, "çay bardağı", "pekmez", "Kesir"),
    ("1½ su bardağı irmik", 1.5, None, "su bardağı", "irmik", "Kesir"),
    ("¾ bardak su", 0.75, None, "bardak", "su", "Kesir"),
    ("3 buçuk yemek kaşığı kakao", 3.5, None, "yemek kaşığı", "kakao", "Kesir"),

    # 3. Written numbers
    ("Üç diş sarımsak", 3, None, "diş", "sarımsak", "Yazılı sayı"),
    ("Dört adet patlıcan", 4, None, "adet", "patlıcan", "Yazılı sayı"),
    ("Beş tane zeytin", 5, None, "adet", "zeytin", "Yazılı sayı"),
    ("Altı dal nane", 6, None, "dal", "nane", "Yazılı sayı"),
    ("Yedi adet ceviz", 7, None, "adet", "ceviz", "Yazılı sayı"),
    ("On gram kabartma tozu", 10, None, "gram", "kabartma tozu", "Yazılı sayı"),
    ("Bir buçuk litre süt", 1.5, None, "litre", "süt", "Yazılı sayı"),
    ("İki buçuk bardak su", 2.5, None, "bardak", "su", "Yazılı sayı"),
    ("On iki adet badem", 12, None, "adet", "badem", "Yazılı sayı"),
    ("Yirmi gram şeker", 20, None, "gram", "şeker", "Yazılı sayı"),

    # 4. Quantity ranges
    ("3-4 adet elma", 3, 4, "adet", "elma", "Aralık"),
    ("100–150 gram peynir", 100, 150, "gram", "peynir", "Aralık"),
    ("2 ile 4 yemek kaşığı yağ", 2, 4, "yemek kaşığı", "yağ", "Aralık"),
    ("1-2 diş sarımsak", 1, 2, "diş", "sarımsak", "Aralık"),
    ("250-300 ml süt", 250, 300, "mililitre", "süt", "Aralık"),
    ("4—5 dal maydanoz", 4, 5, "dal", "maydanoz", "Aralık"),
    ("1,5-2 litre su", 1.5, 2, "litre", "su", "Aralık"),
    ("2-3 tutam kekik", 2, 3, "tutam", "kekik", "Aralık"),
    ("1/2-3/4 bardak süt", 0.5, 0.75, "bardak", "süt", "Aralık"),
    ("iki ile üç adet limon", 2, 3, "adet", "limon", "Aralık"),

    # 5. Unit abbreviations
    ("150g un", 150, None, "gram", "un", "Kısaltma"),
    ("75 gr şeker", 75, None, "gram", "şeker", "Kısaltma"),
    ("2kg portakal", 2, None, "kilogram", "portakal", "Kısaltma"),
    ("300ml su", 300, None, "mililitre", "su", "Kısaltma"),
    ("1 lt süt", 1, None, "litre", "süt", "Kısaltma"),
    ("2 l su", 2, None, "litre", "su", "Kısaltma"),
    ("10 mg safran", 10, None, "miligram", "safran", "Kısaltma"),
    ("3 tane kabak", 3, None, "adet", "kabak", "Kısaltma"),
    ("2 çorba kaşığı salça", 2, None, "yemek kaşığı", "salça", "Kısaltma"),
    ("1 kâse mercimek", 1, None, "kase", "mercimek", "Kısaltma"),

    # 6. Preparation and special cases
    ("2 adet soyulmuş patates", 2, None, "adet", "patates", "Özel durum"),
    ("100 gram ezilmiş ceviz", 100, None, "gram", "ceviz", "Özel durum"),
    ("1 su bardağı haşlanmış nohut", 1, None, "su bardağı", "nohut", "Özel durum"),
    ("3 adet iri doğranmış domates", 3, None, "adet", "domates", "Özel durum"),
    ("2 yemek kaşığı un (elenmiş)", 2, None, "yemek kaşığı", "un", "Özel durum"),
    ("200 gram ıspanak, yıkanmış", 200, None, "gram", "ıspanak", "Özel durum"),
    ("Göz kararı pul biber", None, None, "", "pul biber", "Özel durum"),
    ("Kekik isteğe göre", None, None, "", "kekik", "Özel durum"),
    ("Damak tadına göre kimyon", None, None, "", "kimyon", "Özel durum"),
    ("Yaklaşık 200 gram et", 200, None, "gram", "et", "Özel durum")
]

assert len(DATASET) == 60

assert len({
    row[0] for row in DATASET
}) == len(DATASET)

print("=" * 65)
print("TURKISH RECIPE PARSER - EVALUATION")
print("=" * 65)


def equal_number(a, b):

    if a is None or b is None:
        return a is None and b is None

    return abs(a - b) <= 0.0001


records = []

for text, qty, end, unit, ingredient, category in DATASET:

    pred = parse_turkish(text)

    quantity_correct = (
        equal_number(qty, pred["quantity"])
        and equal_number(end, pred["range_end"])
    )

    unit_correct = (
        unit == pred["unit"]
    )

    ingredient_correct = (
        ingredient == pred["ingredient"]
    )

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
        "quantity_correct": quantity_correct,
        "unit_correct": unit_correct,
        "ingredient_correct": ingredient_correct,
        "exact_match": (
            quantity_correct
            and unit_correct
            and ingredient_correct
        )
    })

df = pd.DataFrame(records)

metrics = {
    "model": "Turkish Rule-Based V3",
    "dataset_type": "Synthetic challenge dataset",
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
    )
}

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

print(
    f"\nCorrect records   : "
    f"{metrics['correct_records']}"
)

print(
    f"Incorrect records : "
    f"{metrics['incorrect_records']}"
)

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

print("\nCATEGORY RESULTS")
print("-" * 65)

for row in category_results.to_dict("records"):

    print(
        f"{row['category']:<20}: "
        f"{row['exact_match'] * 100:.2f}%"
    )

errors = df[~df["exact_match"]]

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

# Save reference dataset

df[[
    "category",
    "raw_text",
    "true_quantity",
    "true_range_end",
    "true_unit",
    "true_ingredient"
]].to_csv(
    OUTPUT_DIR / "turkish_test_dataset.csv",
    index=False,
    encoding="utf-8-sig"
)

df.to_csv(
    OUTPUT_DIR / "turkish_predictions.csv",
    index=False,
    encoding="utf-8-sig"
)

errors.to_csv(
    OUTPUT_DIR / "turkish_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

category_results.to_csv(
    OUTPUT_DIR / "turkish_category_metrics.csv",
    index=False,
    encoding="utf-8-sig"
)

with open(
    OUTPUT_DIR / "turkish_metrics.json",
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

print("\nIntegrity check: PASSED")
print(f"Output directory: {OUTPUT_DIR}")

print("=" * 65)
print("TURKISH EVALUATION V3 COMPLETED")
print("=" * 65)

