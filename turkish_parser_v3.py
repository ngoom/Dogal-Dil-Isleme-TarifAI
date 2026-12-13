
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

ONES = {
    "bir": 1,
    "iki": 2,
    "üç": 3,
    "dört": 4,
    "beş": 5,
    "altı": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9
}

TENS = {
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kırk": 40,
    "elli": 50,
    "altmış": 60,
    "yetmiş": 70,
    "seksen": 80,
    "doksan": 90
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


def convert_number_words(text):

    words = text.split()

    if not words:
        return text

    if words[0] == "yarım":
        return " ".join(["1/2"] + words[1:])

    if words[0] == "çeyrek":
        return " ".join(["1/4"] + words[1:])

    value = 0
    i = 0

    # Hundreds
    if words[0] == "yüz":

        value = 100
        i = 1

    elif (
        len(words) > 1
        and words[0] in ONES
        and words[1] == "yüz"
    ):

        value = ONES[words[0]] * 100
        i = 2

    # Tens
    if i < len(words) and words[i] in TENS:

        value += TENS[words[i]]
        i += 1

    # Ones
    if i < len(words) and words[i] in ONES:

        value += ONES[words[i]]
        i += 1

    if i == 0:
        return text

    return " ".join(
        [str(value)] + words[i:]
    )


def normalize_quantity(text):

    # Remove approximate quantity prefixes
    text = re.sub(
        r"^(?:yaklaşık|ortalama|takriben)\s+",
        "",
        text
    )

    # Unicode fractions
    for symbol, value in FRACTIONS.items():

        text = re.sub(
            rf"(\d){symbol}",
            rf"\1 {value}",
            text
        )

        text = text.replace(symbol, value)

    # Convert initial written number
    text = convert_number_words(text)

    # Convert second written number in ranges
    range_match = re.match(
        r"^(\d+(?:[.,]\d+)?)"
        r"\s*(ile|[-–—])\s*(.+)$",
        text
    )

    if range_match:

        first, separator, rest = range_match.groups()

        rest = convert_number_words(rest)

        text = f"{first} {separator} {rest}"

    # Mixed numbers
    text = re.sub(
        r"^(\d+)\s+buçuk\b",
        r"\1 1/2",
        text
    )

    return text


NUMBER = (
    r"(?:\d+\s+\d+/\d+|"
    r"\d+/\d+|\d+(?:[.,]\d+)?)"
)

QTY_PATTERN = re.compile(
    rf"^({NUMBER})"
    rf"(?:\s*(?:-|–|—|ile)\s*({NUMBER}))?"
    r"(?![\d/])"
)


def numeric_value(text):

    try:

        return float(
            sum(
                Fraction(part)
                for part in text.replace(",", ".").split()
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

            range_end = numeric_value(match.group(2))

        if quantity is not None:

            text = text[match.end():].strip()

    text = text.lstrip("'’").strip()

    # Unit extraction
    unit_match = UNIT_PATTERN.match(text)

    if unit_match:

        unit = UNIT_ALIASES[unit_match.group(1)]

        text = text[unit_match.end():].strip()

    # Remove parenthetical notes
    text = re.sub(r"\([^)]*\)", "", text)

    # Remove preparation comments after comma
    text = text.split(",", 1)[0]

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
        r"soyulmuş|"
        r"yıkanmış|"
        r"dilimlenmiş)\s+"
    )

    text = re.sub(
        preparation_pattern,
        "",
        text
    )

    # Remove optional quantity expressions
    optional = (
        r"(?:isteğe göre|"
        r"damak tadına göre|"
        r"yeteri kadar|"
        r"göz kararı)"
    )

    text = re.sub(
        rf"^{optional}\s+",
        "",
        text
    )

    text = re.sub(
        rf"\s+{optional}$",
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
        "On iki adet badem",
        "Yirmi gram şeker",
        "iki ile üç adet limon",
        "Yaklaşık 200 gram et",
        "Yüz elli gram un",
        "İki yüz elli gram peynir",
        "Otuz beş gram tereyağı",
        "Ortalama 300 ml süt",
        "Dört ile altı adet biber",
        "Bir buçuk su bardağı pirinç"
    ]

    print("=" * 65)
    print("TURKISH RECIPE PARSER V3")
    print("=" * 65)

    for text in examples:

        result = parse_turkish(text)

        print(f"\nGirdi     : {text}")
        print(f"Miktar    : {result['quantity']}")
        print(f"Üst sınır : {result['range_end']}")
        print(f"Birim     : {result['unit']}")
        print(f"Malzeme   : {result['ingredient']}")

    print("\n" + "=" * 65)
    print("TURKISH PARSER V3 COMPLETED")
    print("=" * 65)
