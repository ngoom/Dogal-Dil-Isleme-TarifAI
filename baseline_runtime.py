
from pathlib import Path
from fractions import Fraction
import json
import re

BASE_DIR = Path(__file__).resolve().parent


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


with open(
    BASE_DIR / "results_v2" / "unit_dictionary.json",
    encoding="utf-8"
) as f:
    units = json.load(f)

UNIT_PATTERN = re.compile(
    r"^(" + "|".join(
        re.escape(u) for u in units
    ) + r")(?=$|\s|[.,()])"
)


def normalize_text(text):
    return re.sub(
        r"\s+", " ", str(text).casefold()
    ).strip()

def normalize_unit(unit):
    unit = normalize_text(unit)
    return UNIT_ALIASES.get(unit, unit)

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