
from pathlib import Path
import ast
import py_compile

BASE = Path(__file__).resolve().parent


def extract(source_file, names):

    source = (BASE / source_file).read_text(
        encoding="utf-8-sig"
    )

    tree = ast.parse(source)
    found = {}

    for node in tree.body:

        if isinstance(node, ast.FunctionDef):
            name = node.name

        elif isinstance(node, ast.Assign):

            if not isinstance(node.targets[0], ast.Name):
                continue

            name = node.targets[0].id

        else:
            continue

        if name in names:

            found[name] = ast.get_source_segment(
                source, node
            )

    missing = set(names) - set(found)

    if missing:

        raise RuntimeError(
            f"Missing definitions: {missing}"
        )

    return "\n\n".join(
        found[name] for name in names
    )


# =====================================================
# 1. Prepare Rule-Based Runtime
# =====================================================

baseline_header = '''
from pathlib import Path
from fractions import Fraction
import json
import re

BASE_DIR = Path(__file__).resolve().parent
'''

baseline_constants = extract(
    "baseline_v2.py",
    [
        "UNIT_ALIASES",
        "FRACTIONS",
        "NUMBER",
        "QTY_PATTERN"
    ]
)

dictionary_code = '''
with open(
    BASE_DIR / "results_v2" / "unit_dictionary.json",
    encoding="utf-8"
) as f:
    units = json.load(f)

UNIT_PATTERN = re.compile(
    r"^(" + "|".join(
        re.escape(u) for u in units
    ) + r")(?=$|\\s|[.,()])"
)
'''

baseline_functions = extract(
    "baseline_v2.py",
    [
        "normalize_text",
        "normalize_unit",
        "numeric_value",
        "normalize_fractions",
        "parse_ingredient"
    ]
)

baseline_path = BASE / "baseline_runtime.py"

baseline_path.write_text(
    "\n\n".join([
        baseline_header,
        baseline_constants,
        dictionary_code,
        baseline_functions
    ]),
    encoding="utf-8"
)


# =====================================================
# 2. Prepare CRF Runtime
# =====================================================

crf_header = '''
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
'''

crf_functions = extract(
    "final_evaluation_v2.py",
    [
        "TOKEN_PATTERN",
        "tokenize",
        "word_shape",
        "is_number",
        "token_features",
        "word2features",
        "sent2features",
        "decode_spans",
        "normalize_text",
        "parse_crf_quantity",
        "parse_crf"
    ]
)

crf_path = BASE / "crf_runtime.py"

crf_path.write_text(
    crf_header + "\n\n" + crf_functions,
    encoding="utf-8"
)


# =====================================================
# 3. Syntax Validation
# =====================================================

py_compile.compile(
    str(baseline_path),
    doraise=True
)

py_compile.compile(
    str(crf_path),
    doraise=True
)


# =====================================================
# 4. Import Runtime Models
# =====================================================

from baseline_runtime import parse_ingredient
from crf_runtime import parse_crf
from turkish_parser_v3 import parse_turkish


# =====================================================
# 5. Inference Tests
# =====================================================

print("=" * 65)
print("RECIPE PARSER - APPLICATION ENGINE")
print("=" * 65)

tests = [
    (
        "Rule-Based",
        parse_ingredient,
        "2 tablespoons olive oil"
    ),
    (
        "CRF",
        parse_crf,
        "2 tablespoons olive oil"
    ),
    (
        "Turkish V3",
        parse_turkish,
        "2 yemek kaşığı zeytinyağı"
    )
]

for name, parser, text in tests:

    result = parser(text)

    assert set(result) == {
        "quantity",
        "range_end",
        "unit",
        "ingredient"
    }

    print(f"\nModel: {name}")
    print(f"Input: {text}")
    print(f"Output: {result}")


# =====================================================
# 6. Final Validation
# =====================================================

assert baseline_path.exists()
assert crf_path.exists()

print("\n" + "-" * 65)

print("Runtime modules: CREATED")
print("Syntax validation: PASSED")
print("Inference smoke test: PASSED")
print("Model retraining: NONE")

print("=" * 65)
print("APPLICATION ENGINE COMPLETED")
print("=" * 65)
