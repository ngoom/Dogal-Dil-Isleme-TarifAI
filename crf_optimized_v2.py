
from pathlib import Path
from collections import Counter
import json
import re
import time
import joblib
import sklearn_crfsuite

from sklearn_crfsuite import metrics

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "bio_data_v2"
RESULTS_DIR = BASE_DIR / "results_optimized_v2"
MODELS_DIR = BASE_DIR / "models_optimized_v2"

RESULTS_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

LABELS = [
    "B-QTY", "I-QTY",
    "B-UNIT", "I-UNIT",
    "B-ING", "I-ING",
    "O"
]

print("=" * 65)
print("RECIPE PARSER V2 - CRF MACHINE LEARNING MODEL")
print("=" * 65)

start_time = time.perf_counter()


# 1. Load BIO datasets
def load_jsonl(path):

    with open(path, "r", encoding="utf-8") as f:

        return [
            json.loads(line)
            for line in f
            if line.strip()
        ]


train = load_jsonl(
    DATA_DIR / "train_bio.jsonl"
)

dev = load_jsonl(
    DATA_DIR / "dev_bio.jsonl"
)

print(f"\nTraining sequences   : {len(train):,}")
print(f"Development sequences: {len(dev):,}")


# 2. Word shape
def word_shape(word):

    return re.sub(
        r"[A-Za-z]", "x",
        re.sub(r"\d", "d", word)
    )


# 3. Identify numerical tokens
def is_number(word):

    return bool(
        re.fullmatch(
            r"\d+(?:[.,]\d+)?|\d+/\d+|"
            r"[¼½¾⅓⅔⅛⅜⅝⅞]",
            word
        )
    )


# 4. Extract token features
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

    # Previous token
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

    # Second previous token
    if i > 1:

        features["-2:word"] = (
            tokens[i - 2].casefold()
        )

    # Next token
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

    # Second next token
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


# 5. Prepare model inputs
print("\n[1/6] Extracting training features...")

X_train = [
    sent2features(row["tokens"])
    for row in train
]

y_train = [
    row["tags"]
    for row in train
]

print("Training features: OK")

print("\n[2/6] Extracting development features...")

X_dev = [
    sent2features(row["tokens"])
    for row in dev
]

y_dev = [
    row["tags"]
    for row in dev
]

print("Development features: OK")


# 6. Validate datasets
assert len(X_train) == len(y_train)
assert len(X_dev) == len(y_dev)

assert all(
    len(x) == len(y)
    for x, y in zip(X_train, y_train)
)

assert all(
    len(x) == len(y)
    for x, y in zip(X_dev, y_dev)
)

train_texts = {
    row["raw_text"].casefold()
    for row in train
}

dev_texts = {
    row["raw_text"].casefold()
    for row in dev
}

assert not train_texts.intersection(dev_texts)

print("Dataset validation: PASSED")


# 7. Train the CRF model
print("\n[3/6] Training CRF model...")

training_start = time.perf_counter()

crf = sklearn_crfsuite.CRF(
    algorithm="lbfgs",
    c1=0.1,
    c2=0.1,
    max_iterations=250,
    all_possible_transitions=True,
    verbose=True
)

crf.fit(X_train, y_train)

training_seconds = (
    time.perf_counter() - training_start
)

print("\nCRF training completed.")
print(f"Training time: {training_seconds:.2f} seconds")


# 8. Save model
print("\n[4/6] Saving trained model...")

model_path = MODELS_DIR / "crf_v2.joblib"

joblib.dump(crf, model_path)

print(f"Model saved: {model_path}")


# 9. Predict development sequences
print("\n[5/6] Evaluating development dataset...")

y_pred = crf.predict(X_dev)

assert len(y_pred) == len(y_dev)

token_accuracy = metrics.flat_accuracy_score(
    y_dev, y_pred
)

weighted_f1 = metrics.flat_f1_score(
    y_dev,
    y_pred,
    average="weighted",
    labels=LABELS,
    zero_division=0
)

macro_f1 = metrics.flat_f1_score(
    y_dev,
    y_pred,
    average="macro",
    labels=LABELS,
    zero_division=0
)

report = metrics.flat_classification_report(
    y_dev,
    y_pred,
    labels=LABELS,
    digits=4,
    zero_division=0
)

print("\nTOKEN CLASSIFICATION REPORT")
print("-" * 65)
print(report)


# 10. Extract exact entity spans
def extract_spans(tags):

    spans = set()

    start = None
    entity = None

    for i, tag in enumerate(tags + ["O"]):

        if tag.startswith("I-"):

            current = tag[2:]

            if entity == current:
                continue

        if entity is not None:

            spans.add(
                (entity, start, i)
            )

            entity = None
            start = None

        if (
            tag.startswith("B-")
            or tag.startswith("I-")
        ):

            entity = tag[2:]
            start = i

    return spans


# 11. Entity-level evaluation
entity_counts = {
    field: Counter()
    for field in ["QTY", "UNIT", "ING"]
}

sequence_matches = 0

prediction_records = []
error_records = []

for row, true_tags, pred_tags in zip(
    dev, y_dev, y_pred
):

    true_tags = list(true_tags)
    pred_tags = list(pred_tags)

    true_spans = extract_spans(true_tags)
    pred_spans = extract_spans(pred_tags)

    sequence_correct = true_tags == pred_tags

    sequence_matches += int(
        sequence_correct
    )

    for field in entity_counts:

        gold = {
            s for s in true_spans
            if s[0] == field
        }

        predicted = {
            s for s in pred_spans
            if s[0] == field
        }

        entity_counts[field]["tp"] += len(
            gold & predicted
        )

        entity_counts[field]["fp"] += len(
            predicted - gold
        )

        entity_counts[field]["fn"] += len(
            gold - predicted
        )

    record = {
        "raw_text": row["raw_text"],
        "tokens": row["tokens"],
        "true_tags": true_tags,
        "predicted_tags": pred_tags,
        "sequence_correct": sequence_correct
    }

    prediction_records.append(record)

    if not sequence_correct:
        error_records.append(record)


def calculate_prf(counts):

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

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn
    }


entity_results = {
    field: calculate_prf(counts)
    for field, counts in entity_counts.items()
}

micro_counts = Counter()

for counts in entity_counts.values():
    micro_counts.update(counts)

micro_entity = calculate_prf(
    micro_counts
)

sequence_accuracy = (
    sequence_matches / len(dev)
)


# 12. Save evaluation results
print("\n[6/6] Saving results...")

summary = {
    "model": "CRF V2",
    "evaluation_split": "dev_bio",
    "training_records": len(train),
    "evaluated_records": len(dev),
    "training_seconds": training_seconds,
    "token_accuracy": float(token_accuracy),
    "weighted_token_f1": float(weighted_f1),
    "macro_token_f1": float(macro_f1),
    "sequence_accuracy": sequence_accuracy,
    "entity_metrics": entity_results,
    "micro_entity_metrics": micro_entity,
    "correct_sequences": sequence_matches,
    "incorrect_sequences": len(error_records),
    "model_size_mb": (
        model_path.stat().st_size / 1024**2
    ),
    "parameters": {
        "algorithm": "lbfgs",
        "c1": 0.1,
        "c2": 0.1,
        "max_iterations": 250,
        "all_possible_transitions": True
    }
}

with open(
    RESULTS_DIR / "crf_dev_metrics.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        summary,
        f,
        indent=4,
        ensure_ascii=False
    )

with open(
    RESULTS_DIR / "crf_token_report.txt",
    "w",
    encoding="utf-8"
) as f:

    f.write(report)


def save_jsonl(records, path):

    with open(path, "w", encoding="utf-8") as f:

        for record in records:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )


save_jsonl(
    prediction_records,
    RESULTS_DIR / "crf_dev_predictions.jsonl"
)

save_jsonl(
    error_records,
    RESULTS_DIR / "crf_dev_errors.jsonl"
)


# 13. Print final summary
print("\n" + "=" * 65)
print("CRF V2 - DEVELOPMENT RESULTS")
print("=" * 65)

print(
    f"Training records       : {len(train):,}"
)

print(
    f"Development records    : {len(dev):,}"
)

print(
    f"Token accuracy         : {token_accuracy * 100:.2f}%"
)

print(
    f"Weighted token F1      : {weighted_f1 * 100:.2f}%"
)

print(
    f"Macro token F1         : {macro_f1 * 100:.2f}%"
)

print(
    f"Sequence accuracy      : {sequence_accuracy * 100:.2f}%"
)

print("\nENTITY-LEVEL RESULTS")
print("-" * 65)

print(
    f"{'Field':<12}"
    f"{'Precision':>12}"
    f"{'Recall':>12}"
    f"{'F1-Score':>12}"
)

for field, result in entity_results.items():

    print(
        f"{field:<12}"
        f"{result['precision'] * 100:>11.2f}%"
        f"{result['recall'] * 100:>11.2f}%"
        f"{result['f1'] * 100:>11.2f}%"
    )

print("-" * 65)

print(
    f"Micro entity F1        : "
    f"{micro_entity['f1'] * 100:.2f}%"
)

print(
    f"Correct sequences      : {sequence_matches:,}"
)

print(
    f"Incorrect sequences    : {len(error_records):,}"
)

print(
    f"Training time          : {training_seconds:.2f} sec"
)

print(
    f"Model size             : "
    f"{summary['model_size_mb']:.2f} MB"
)

print(
    f"Total execution time   : "
    f"{time.perf_counter() - start_time:.2f} sec"
)

print("\nModel saved successfully.")
print("Development results saved successfully.")
print("Final test dataset not used.")

print("=" * 65)
print("CRF MODEL V2 COMPLETED")
print("=" * 65)
