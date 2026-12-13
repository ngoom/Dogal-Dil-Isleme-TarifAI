
from fractions import Fraction
import re
import unicodedata


def normalize_turkish(text):

    text = unicodedata.normalize("NFC", str(text))

    text = text.translate(
        str.maketrans({"I": "ı", "İ": "i"})
    ).lower()

    return re.sub(r"\s+", " ", text).strip()


UNIT_ALIASES = {
    "yemek kaşığı": "yemek kaşığı",
    "çorba kaşığı": "yemek kaşığı",
    "çay kaşığı": "çay kaşığı",
    "tatlı kaşığı": "tatlı kaşığı",
    "su bardağı": "su bardağı",
    "çay bardağı": "çay bardağı",
    "kahve fincanı": "kahve fincanı",
    "fincan": "fincan",
    "bardak": "bardak",
    "kaşık": "kaşık",
    "kilogram": "kilogram",
    "kilo": "kilogram",
    "kg": "kilogram",
    "gram": "gram",
    "gr": "gram",
    "g": "gram",
    "miligram": "miligram",
    "mg": "miligram",
    "litre": "litre",
    "lt": "litre",
    "l": "litre",
    "mililitre": "mililitre",
    "ml": "mililitre",
    "adet": "adet",
    "tane": "adet",
    "diş": "diş",
    "demet": "demet",
    "paket": "paket",
    "tutam": "tutam",
    "dilim": "dilim",
    "kase": "kase",
    "kâse": "kase",
    "avuç": "avuç",
    "damla": "damla",
    "dal": "dal",
    "parça": "parça",
    "baş": "baş",
    "kutu": "kutu",
    "şişe": "şişe",
    "konserve": "konserve",
    "çimdik": "çimdik"
}

UNITS = sorted(
    UNIT_ALIASES,
    key=lambda x: (-len(x), x)
)

UNIT_PATTERN = re.compile(
    r"^(" +
    "|".join(re.escape(u) for u in UNITS) +
    r")(?=$|\s|[.,()])"
)

WORD_NUMBERS = {
    "bir": "1",
    "iki": "2",
    "üç": "3",
    "dört": "4",
    "beş": "5",
    "altı": "6",
    "yedi": "7",
    "sekiz": "8",
    "dokuz": "9",
    "on": "10",
    "yarım": "1/2",
    "çeyrek": "1/4"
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
    rf"(?:\s*(?:-|–|—|ile)\s*({NUMBER}))?"
    r"(?![\d/])"
)


def normalize_quantity(text):

    for symbol, value in FRACTIONS.items():

        text = re.sub(
            rf"(\d){symbol}",
            rf"\1 {value}",
            text
        )

        text = text.replace(symbol, value)

    for word, value in WORD_NUMBERS.items():

        text = re.sub(
            rf"^{word}(?=\s|$)",
            value,
            text
        )

    text = re.sub(
        r"^(\d+)\s+buçuk\b",
        r"\1 1/2",
        text
    )

    return text


def numeric_value(text):

    try:

        text = text.replace(",", ".")

        return float(
            sum(
                Fraction(part)
                for part in text.split()
            )
        )

    except (ValueError, ZeroDivisionError):
        return None


def parse_turkish(text):

    text = normalize_turkish(text)
    text = normalize_quantity(text)

    quantity = None
    range_end = None
    unit = ""

    # Quantity extraction
    match = QTY_PATTERN.match(text)

    if match:

        quantity = numeric_value(match.group(1))

        if match.group(2):

            range_end = numeric_value(
                match.group(2)
            )

        if quantity is not None:

            text = text[match.end():].strip()

    # Remove an apostrophe after quantities
    text = text.lstrip("'’").strip()

    # Unit extraction
    unit_match = UNIT_PATTERN.match(text)

    if unit_match:

        unit = UNIT_ALIASES[
            unit_match.group(1)
        ]

        text = text[unit_match.end():].strip()

    # Remove parenthetical notes
    text = re.sub(r"\([^)]*\)", "", text)

    # Remove comments after comma
    text = text.split(",", 1)[0]

    # Remove common preparation descriptions
    preparation_pattern = (
        r"^(?:ince doğranmış|"
        r"iri doğranmış|"
        r"küçük doğranmış|"
        r"küp doğranmış|"
        r"rendelenmiş|"
        r"doğranmış|"
        r"eritilmiş|"
        r"ezilmiş|"
        r"haşlanmış|"
        r"elenmiş|"
        r"soyulmuş)\s+"
    )

    text = re.sub(
        preparation_pattern,
        "",
        text
    )

    # Remove optional quantity comments
    text = re.sub(
        r"^(?:isteğe göre|"
        r"damak tadına göre|"
        r"yeteri kadar|"
        r"göz kararı)\s+",
        "",
        text
    )

    text = re.sub(
        r"\s+(?:isteğe göre|"
        r"damak tadına göre|"
        r"yeteri kadar|"
        r"göz kararı)$",
        "",
        text
    )

    ingredient = normalize_turkish(text)
    ingredient = ingredient.strip(" .;:-")

    return {
        "quantity": quantity,
        "range_end": range_end,
        "unit": unit,
        "ingredient": ingredient
    }


if __name__ == "__main__":

    examples = [
        "2 yemek kaşığı zeytinyağı",
        "1 su bardağı süt",
        "3 adet yumurta",
        "500 gram kıyma",
        "1,5 su bardağı un",
        "Yarım çay bardağı sıvı yağ",
        "Çeyrek limon",
        "Bir tutam tuz",
        "İki diş sarımsak",
        "2-3 adet domates",
        "1 1/2 su bardağı şeker",
        "2 buçuk su bardağı un",
        "250g tereyağı",
        "1 kg patates",
        "3 adet ince doğranmış soğan",
        "2 yemek kaşığı eritilmiş tereyağı",
        "100 gram rendelenmiş kaşar peyniri",
        "İsteğe göre karabiber",
        "Yeteri kadar tuz",
        "1 demet maydanoz",
        "2 çorba kaşığı yoğurt",
        "200 ml krema",
        "3 tane biber",
        "1 paket vanilya",
        "½ su bardağı pirinç"
    ]

    print("=" * 65)
    print("TURKISH RECIPE PARSER V2")
    print("=" * 65)

    for i, text in enumerate(examples, 1):

        result = parse_turkish(text)

        print(f"\n[{i}] Girdi : {text}")
        print(f"Miktar     : {result['quantity']}")
        print(f"Üst sınır  : {result['range_end']}")
        print(f"Birim      : {result['unit']}")
        print(f"Malzeme    : {result['ingredient']}")

    print("\n" + "=" * 65)
    print("TURKISH PARSER V2 COMPLETED")
    print("=" * 65)
