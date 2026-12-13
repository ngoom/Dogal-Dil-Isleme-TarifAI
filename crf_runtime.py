
from pathlib import Path
import re
import joblib
import baseline_runtime as baseline

BASE_DIR = Path(__file__).resolve().parent

model = joblib.load(
    BASE_DIR
    / "models_optimized_v2"
    / "crf_v2.joblib"
)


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