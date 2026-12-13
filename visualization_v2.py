
from pathlib import Path
import json
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "figures_v2"

OUTPUT_DIR.mkdir(exist_ok=True)

# Global visual settings
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False
})

BLUE = "#2563EB"
GREEN = "#059669"
ORANGE = "#D97706"
RED = "#DC2626"
GRAY = "#94A3B8"
NAVY = "#172554"

created = []


def load_json(relative_path):

    with open(
        BASE_DIR / relative_path,
        encoding="utf-8"
    ) as f:

        return json.load(f)


def save_figure(fig, name):

    fig.tight_layout()

    path = OUTPUT_DIR / f"{name}.png"

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    fig.savefig(
        OUTPUT_DIR / f"{name}.svg",
        bbox_inches="tight"
    )

    plt.close(fig)

    created.append(name)

    print(f"[OK] {name}")


def percentage_labels(ax, bars):

    ax.bar_label(
        bars,
        labels=[
            f"%{bar.get_height():.2f}"
            for bar in bars
        ],
        padding=4,
        fontsize=9
    )


def percentage_axis(ax):

    ax.set_ylim(0, 112)
    ax.set_ylabel("Başarı oranı (%)")
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)


def compare_bars(
    labels,
    first,
    second,
    first_name,
    second_name,
    title,
    filename
):

    fig, ax = plt.subplots(figsize=(11, 6))

    x = np.arange(len(labels))
    width = 0.34

    bars1 = ax.bar(
        x - width / 2,
        first,
        width,
        label=first_name,
        color=ORANGE
    )

    bars2 = ax.bar(
        x + width / 2,
        second,
        width,
        label=second_name,
        color=BLUE
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title(title, pad=20)

    percentage_axis(ax)

    percentage_labels(ax, bars1)
    percentage_labels(ax, bars2)

    ax.legend(loc="upper center", ncol=2)

    save_figure(fig, filename)


print("=" * 65)
print("RECIPE PARSER V2 - SCIENTIFIC VISUALIZATION")
print("=" * 65)

# Load actual project results

prep = load_json(
    "data_v2/preprocessing_summary.json"
)

bio = load_json(
    "bio_data_v2/bio_summary.json"
)

final = load_json(
    "final_results_v2/final_evaluation_summary.json"
)

original_crf = load_json(
    "results_v2/crf_dev_metrics.json"
)

optimized_crf = load_json(
    "results_optimized_v2/crf_dev_metrics.json"
)

errors = load_json(
    "analysis_v2/error_analysis_summary.json"
)

tr_v2 = load_json(
    "turkish_results_v2/turkish_metrics.json"
)

tr_v3 = load_json(
    "turkish_results_v3/turkish_metrics.json"
)

tr_general = load_json(
    "turkish_generalization_v3/generalization_metrics.json"
)

baseline = final["baseline"]
crf = final["crf"]

# ======================================================
# FIGURE 1 - Data preprocessing
# ======================================================

labels = [
    "Geçersiz kayıtlar",
    "Çelişkili kayıtlar",
    "Tekrarlanan kayıtlar",
    "Temiz veri seti"
]

values = [
    prep["invalid_records_removed"],
    prep["conflicting_records_removed"],
    prep["duplicate_records_removed"],
    prep["cleaned_records"]
]

assert sum(values) == prep["original_records"]

fig, ax = plt.subplots(figsize=(11, 6))

bars = ax.barh(
    labels,
    values,
    color=[GRAY, RED, ORANGE, GREEN]
)

ax.bar_label(
    bars,
    labels=[f"{v:,}" for v in values],
    padding=5
)

ax.set_xlim(0, max(values) * 1.2)
ax.set_title("Veri Ön İşleme Sonuçları")
ax.set_xlabel("Kayıt sayısı")
ax.grid(axis="x", alpha=0.2)
ax.set_axisbelow(True)

save_figure(fig, "01_veri_on_isleme")


# ======================================================
# FIGURE 2 - Dataset split
# ======================================================

split_values = [
    prep["train_records"],
    prep["dev_records"],
    prep["test_records"]
]

fig, ax = plt.subplots(figsize=(8, 7))

ax.pie(
    split_values,
    labels=[
        f"Eğitim ({split_values[0]:,})",
        f"Doğrulama ({split_values[1]:,})",
        f"Test ({split_values[2]:,})"
    ],
    autopct="%1.1f%%",
    startangle=90,
    colors=[BLUE, ORANGE, GREEN],
    wedgeprops={
        "width": 0.4,
        "edgecolor": "white"
    }
)

ax.text(
    0, 0.05,
    f"{sum(split_values):,}",
    ha="center",
    fontsize=23,
    fontweight="bold",
    color=NAVY
)

ax.text(
    0, -0.13,
    "Toplam kayıt",
    ha="center",
    color="#64748B"
)

ax.set_title("Veri Setinin Bölünmesi")

save_figure(fig, "02_veri_seti_dagilimi")


# ======================================================
# FIGURE 3 - BIO tag distribution
# ======================================================

distribution = bio["total_label_distribution"]

labels = list(distribution)
values = [distribution[k] for k in labels]

fig, ax = plt.subplots(figsize=(11, 6))

bars = ax.bar(
    labels,
    values,
    color=[
        GRAY if k == "O" else BLUE
        for k in labels
    ]
)

ax.set_yscale("log")
ax.set_ylim(50, max(values) * 2.5)

ax.bar_label(
    bars,
    labels=[f"{v:,}" for v in values],
    padding=5,
    fontsize=9
)

ax.set_title("BIO Etiketlerinin Dağılımı")
ax.set_ylabel("Etiket sayısı (logaritmik ölçek)")
ax.grid(axis="y", alpha=0.2)

save_figure(fig, "03_bio_etiket_dagilimi")


# ======================================================
# FIGURE 4 - BIO coverage
# ======================================================

fig, ax = plt.subplots(figsize=(9, 6))

labels = ["Eğitim", "Doğrulama", "Test"]

coverage = [
    bio[s]["coverage_percent"]
    for s in ["train", "dev", "test"]
]

rejected = [100 - v for v in coverage]

bars = ax.bar(
    labels,
    coverage,
    color=GREEN,
    label="Kabul edilen"
)

ax.bar(
    labels,
    rejected,
    bottom=coverage,
    color=ORANGE,
    label="Reddedilen"
)

ax.bar_label(
    bars,
    labels=[f"%{v:.2f}" for v in coverage],
    label_type="center",
    color="white",
    fontweight="bold"
)

ax.set_title("BIO Etiketleme Kapsama Oranı")
ax.set_ylabel("Oran (%)")
ax.set_ylim(0, 115)
ax.legend(loc="upper center", ncol=2)

save_figure(fig, "04_bio_kapsama_orani")


# ======================================================
# FIGURE 5 - CRF optimization
# ======================================================

compare_bars(
    ["Token F1", "Macro F1", "Entity F1", "Dizi doğruluğu"],
    [
        original_crf["weighted_token_f1"] * 100,
        original_crf["macro_token_f1"] * 100,
        original_crf["micro_entity_metrics"]["f1"] * 100,
        original_crf["sequence_accuracy"] * 100
    ],
    [
        optimized_crf["weighted_token_f1"] * 100,
        optimized_crf["macro_token_f1"] * 100,
        optimized_crf["micro_entity_metrics"]["f1"] * 100,
        optimized_crf["sequence_accuracy"] * 100
    ],
    "100 iterasyon",
    "250 iterasyon",
    "CRF Model Optimizasyonu",
    "05_crf_optimizasyonu"
)


# ======================================================
# FIGURE 6 - Final model comparison
# ======================================================

fields = ["quantity", "unit", "ingredient"]

b_values = [
    baseline["field_metrics"][f]["f1"] * 100
    for f in fields
]

c_values = [
    crf["field_metrics"][f]["f1"] * 100
    for f in fields
]

b_values.extend([
    baseline["micro_metrics"]["f1"] * 100,
    baseline["exact_match"] * 100
])

c_values.extend([
    crf["micro_metrics"]["f1"] * 100,
    crf["exact_match"] * 100
])

compare_bars(
    [
        "Miktar F1",
        "Birim F1",
        "Malzeme F1",
        "Micro F1",
        "Tam eşleşme"
    ],
    b_values,
    c_values,
    "Kural Tabanlı",
    "CRF",
    "Modellerin Nihai Test Performansı",
    "06_model_karsilastirmasi"
)


# ======================================================
# FIGURE 7 - Error comparison
# ======================================================

fig, ax = plt.subplots(figsize=(10, 6))

x = np.arange(3)
width = 0.34

b_errors = [
    errors["Rule-Based"][f]["errors"]
    for f in fields
]

c_errors = [
    errors["CRF"][f]["errors"]
    for f in fields
]

bars1 = ax.bar(
    x - width / 2,
    b_errors,
    width,
    color=ORANGE,
    label="Kural Tabanlı"
)

bars2 = ax.bar(
    x + width / 2,
    c_errors,
    width,
    color=BLUE,
    label="CRF"
)

ax.bar_label(bars1, padding=4)
ax.bar_label(bars2, padding=4)

ax.set_xticks(x)
ax.set_xticklabels(["Miktar", "Birim", "Malzeme"])
ax.set_ylim(0, max(b_errors + c_errors) * 1.2)

ax.set_title("Alan Bazında Hata Analizi")
ax.set_ylabel("Hata sayısı")
ax.legend()
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)

save_figure(fig, "07_hata_analizi")


# ======================================================
# FIGURE 8 - Paired comparison
# ======================================================

paired = final["paired_comparison"]

values = [
    paired["both_correct"],
    paired["crf_only_correct"],
    paired["baseline_only_correct"],
    paired["both_wrong"]
]

assert sum(values) == final["test_records"]

fig, ax = plt.subplots(figsize=(10, 7))

ax.pie(
    values,
    labels=[
        f"İkisi de doğru ({values[0]:,})",
        f"Yalnızca CRF doğru ({values[1]:,})",
        f"Yalnızca kural tabanlı doğru ({values[2]:,})",
        f"İkisi de yanlış ({values[3]:,})"
    ],
    autopct="%1.1f%%",
    colors=[GREEN, BLUE, ORANGE, GRAY],
    startangle=90,
    wedgeprops={
        "width": 0.45,
        "edgecolor": "white"
    }
)

ax.text(
    0, 0,
    f"{sum(values):,}\nTest kaydı",
    ha="center",
    va="center",
    fontsize=17,
    fontweight="bold"
)

ax.set_title("Modellerin Eşleştirilmiş Sonuçları")

save_figure(fig, "08_eslestirilmis_sonuclar")


# ======================================================
# FIGURE 9 - Turkish parser results
# ======================================================

fig, ax = plt.subplots(figsize=(10, 6))

labels = [
    "V2\n60 örnek",
    "V3\nAynı 60 örnek",
    "V3\nYeni 40 örnek"
]

values = [
    tr_v2["exact_match"] * 100,
    tr_v3["exact_match"] * 100,
    tr_general["exact_match"] * 100
]

bars = ax.bar(
    labels,
    values,
    color=[ORANGE, BLUE, GREEN],
    width=0.5
)

percentage_axis(ax)
percentage_labels(ax, bars)

ax.set_title("Türkçe Ayrıştırıcı Değerlendirmesi")

fig.text(
    0.5,
    0.01,
    "Sentetik test verileri kullanılmıştır. "
    "İkinci sonuç bağımsız test değildir.",
    ha="center",
    fontsize=9,
    color="#64748B"
)

fig.subplots_adjust(bottom=0.15)

save_figure(fig, "09_turkce_model_sonuclari")


# ======================================================
# FIGURE 10 - Turkish generalization categories
# ======================================================

category_data = pd.read_csv(
    BASE_DIR
    / "turkish_generalization_v3"
    / "generalization_category_metrics.csv"
)

category_data = category_data.sort_values(
    "exact_match"
)

fig, ax = plt.subplots(figsize=(11, 7))

values = category_data["exact_match"] * 100

bars = ax.barh(
    category_data["category"],
    values,
    color=[
        GREEN if v == 100 else BLUE
        for v in values
    ]
)

ax.bar_label(
    bars,
    labels=[f"%{v:.1f}" for v in values],
    padding=5
)

ax.set_xlim(0, 115)
ax.set_xlabel("Tam eşleşme oranı (%)")
ax.set_title("Türkçe Genelleme Testi - Kategori Bazında")
ax.grid(axis="x", alpha=0.2)
ax.set_axisbelow(True)

save_figure(fig, "10_turkce_genelleme_testi")


# Final integrity check

assert len(created) == 10

for name in created:

    assert (OUTPUT_DIR / f"{name}.png").exists()
    assert (OUTPUT_DIR / f"{name}.svg").exists()

print("\n" + "=" * 65)
print("VISUALIZATION SUMMARY")
print("=" * 65)

print(f"Scientific figures : {len(created)}")
print(f"PNG files          : {len(created)}")
print(f"SVG files          : {len(created)}")
print("PNG resolution     : 300 DPI")
print("Language           : Turkish")
print("Integrity check    : PASSED")
print(f"Output directory   : {OUTPUT_DIR}")

print("=" * 65)
print("SCIENTIFIC VISUALIZATION V2 COMPLETED")
print("=" * 65)
