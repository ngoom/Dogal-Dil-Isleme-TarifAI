
from pathlib import Path
from html import escape
import json
import pandas as pd
import streamlit as st

from baseline_runtime import parse_ingredient
from crf_runtime import parse_crf
from turkish_parser_v3 import parse_turkish

BASE = Path(__file__).resolve().parent

st.set_page_config(
    page_title="TarifAI | Akıllı Malzeme Analizi",
    page_icon="🍴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 1. PREMIUM DESIGN
# ==================================================

st.markdown("""
<style>

.block-container {
    max-width: 1450px;
    padding-top: 3rem;
    padding-bottom: 2rem;
}

[data-testid="stSidebar"] {
    background: #663D32;
    border-right: 1px solid #E7D1BF;
}

[data-testid="stSidebar"] hr {
    margin: 18px 0;
}

[data-testid="stSidebar"] label {
    font-size: 15px;
}

h1, h2, h3 {
    letter-spacing: -0.5px;
}

.hero {
    background: linear-gradient(
        120deg, #663D32, #A44F36, #C16B49
    );
    border: 1px solid #C16B4933;
    border-radius: 22px;
    padding: 32px;
    margin-bottom: 24px;
}

.hero h1 {
    color: #FFFFFF;
    font-size: 48px;
    margin: 8px 0;
    padding: 0;
}

.hero p {
    color: #73594D;
    font-size: 17px;
    line-height: 1.7;
    margin-bottom: 0;
}

.eyebrow {
    color: #A44F36;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 12px 0;
}

.brand-icon {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    background: #A44F36;
    display: flex;
    align-items: center;
    justify-content: center;
}

.brand-name {
    color: #59382E;
    font-size: 26px;
    font-weight: 800;
    line-height: 1.2;
}

.brand-label {
    color: #A44F36;
    font-size: 10px;
    letter-spacing: 1.5px;
}

.metric-card {
    background: #FFFFFF;
    border: 1px solid #E7D1BF;
    border-radius: 16px;
    padding: 20px;
    min-height: 130px;
    margin-bottom: 8px;
}

.metric-icon {
    color: #A44F36;
    font-size: 23px;
    margin-bottom: 10px;
}

.metric-label {
    color: #80665A;
    font-size: 13px;
}

.metric-value {
    color: #59382E;
    font-size: 30px;
    font-weight: 700;
    margin-top: 5px;
    overflow-wrap: anywhere;
}

.metric-note {
    color: #A44F36;
    font-size: 12px;
    margin-top: 5px;
}

.result-card {
    background: #FFFFFF;
    border: 1px solid #C16B4944;
    border-radius: 16px;
    padding: 22px;
    min-height: 135px;
    height: 100%;
}

.result-label {
    color: #80665A;
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 1px;
}

.result-value {
    color: #A44F36;
    font-size: 27px;
    font-weight: 700;
    margin-top: 14px;
    overflow-wrap: anywhere;
}

.method-card {
    background: #FFFFFF;
    border: 1px solid #E7D1BF;
    border-radius: 16px;
    padding: 22px;
    min-height: 155px;
}

.method-card h3 {
    color: #A44F36;
    margin-top: 0;
    padding-top: 0;
}

.method-card p {
    color: #73594D;
    line-height: 1.7;
}

.status-ready {
    color: #E8F5E9;
    background: #FFFFFF18;
    border: 1px solid #FFFFFF33;
    border-radius: 10px;
    padding: 12px;
    font-size: 13px;
    margin-top: 15px;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 10px;
    min-height: 44px;
    font-weight: 600;
}

.stButton > button[kind="primary"] {
    background: #A44F36;
    color: white;
    border: 1px solid #C16B49;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

hr {
    margin: 22px 0;
    border-color: #E7D1BF;
}

.footer {
    text-align: center;
    color: #80665A;
    font-size: 12px;
    padding: 16px 0;
}

</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>

[data-testid="stSidebar"] {
    color: #FFF7EE;
    background: #663D32;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #FFF0DF !important;
}

[data-testid="stSidebar"] hr {
    border-color: #FFFFFF33;
}

.brand-name {
    color: #FFFFFF;
}

.brand-label {
    color: #FAD8B8;
}

.brand-icon {
    background: #C16B49;
}

.hero {
    background: linear-gradient(
        120deg, #663D32, #A44F36, #C16B49
    );
    border: none;
}

.hero h1 {
    color: #FFFFFF;
}

.hero p {
    color: #FFF0DF;
}

.eyebrow {
    color: #FAD8B8;
}

.metric-card,
.result-card,
.method-card {
    background: #FFFFFF;
    border: 1px solid #E7D1BF;
    box-shadow: 0 4px 15px #663D3208;
}

.metric-value {
    color: #59382E;
}

.metric-label {
    color: #80665A;
}

.metric-icon,
.metric-note,
.result-value,
.method-card h3 {
    color: #A44F36;
}

.result-label {
    color: #80665A;
}

.method-card p {
    color: #73594D;
}

.stButton > button[kind="primary"] {
    background: #A44F36;
    border: 1px solid #A44F36;
    color: white;
}

.stButton > button[kind="primary"]:hover {
    background: #8C402C;
    border-color: #8C402C;
    color: white;
}

[data-testid="stHeader"] {
    background: #FFF7EE;
}

.status-ready {
    color: #FFF0DF;
    background: #FFFFFF15;
    border: 1px solid #FFFFFF33;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 2. LOAD SCIENTIFIC DATA
# ==================================================

@st.cache_data
def load_json(path):

    with open(BASE / path, encoding="utf-8") as f:
        return json.load(f)


final = load_json(
    "final_results_v2/final_evaluation_summary.json"
)

prep = load_json(
    "data_v2/preprocessing_summary.json"
)

bio = load_json(
    "bio_data_v2/bio_summary.json"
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

error_analysis = load_json(
    "analysis_v2/error_analysis_summary.json"
)

baseline_metrics = final["baseline"]
crf_metrics = final["crf"]


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

def integer_tr(value):

    return f"{int(value):,}".replace(",", ".")


def percentage(value):

    return f"%{value * 100:.2f}".replace(".", ",")


def format_number(value):

    if value is None or pd.isna(value):
        return "—"

    return f"{value:g}".replace(".", ",")


def format_quantity(result):

    first = result["quantity"]
    last = result["range_end"]

    if last is not None:

        return (
            f"{format_number(first)} – "
            f"{format_number(last)}"
        )

    return format_number(first)


def select_parser(language, model):

    if language == "Türkçe":
        return parse_turkish

    if model == "CRF":
        return parse_crf

    return parse_ingredient


def metric_card(label, value, icon="", note=""):

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-icon">{escape(str(icon))}</div>
            <div class="metric-label">{escape(str(label))}</div>
            <div class="metric-value">{escape(str(value))}</div>
            <div class="metric-note">{escape(str(note))}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def result_card(label, value):

    st.markdown(
        f"""
        <div class="result-card">
            <div class="result-label">{escape(str(label))}</div>
            <div class="result-value">{escape(str(value))}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_result(result):

    a, b, c = st.columns(3)

    with a:

        result_card(
            "Miktar",
            format_quantity(result)
        )

    with b:

        result_card(
            "Birim",
            result["unit"] or "Belirtilmemiş"
        )

    with c:

        result_card(
            "Malzeme",
            result["ingredient"] or "Bulunamadı"
        )

    with st.expander("Yapılandırılmış JSON Çıktısı"):

        st.json(result)


def page_header(title, description):

    st.title(title)
    st.caption(description)


def show_figure(name, download=False):

    path = BASE / "figures_v2" / f"{name}.png"

    if not path.exists():

        st.warning(
            f"Grafik bulunamadı: {name}"
        )

        return

    st.image(
        str(path),
        width="stretch"
    )

    if download:

        st.download_button(
            "PNG Grafiğini İndir",
            data=path.read_bytes(),
            file_name=path.name,
            mime="image/png",
            key=f"figure_{name}"
        )


def analyze_safely(parser, text):

    try:

        return parser(text)

    except Exception as exc:

        st.error(
            f"Analiz sırasında hata oluştu: {exc}"
        )

        return None


# ==================================================
# 4. PREMIUM SIDEBAR
# ==================================================

PAGES = {
    "Ana Sayfa": "⌂",
    "Malzeme Analizi": "◎",
    "Toplu Analiz": "▤",
    "Model Karşılaştırması": "⇄",
    "Bilimsel Sonuçlar": "▥"
}

if "navigation" not in st.session_state:

    st.session_state["navigation"] = "Ana Sayfa"


def navigate_to(page):

    st.session_state["navigation"] = page


with st.sidebar:

    st.markdown("""
    <div class="brand">
        <div class="brand-icon">
            <svg width="30" height="30"
                 viewBox="0 0 32 32"
                 fill="none"
                 stroke="white"
                 stroke-width="2"
                 stroke-linecap="round"
                 stroke-linejoin="round">
                <path d="M6 4v8a4 4 0 0 0 8 0V4"/>
                <path d="M10 4v24"/>
                <path d="M24 4c-5 4-6 10-6 13h6"/>
                <path d="M24 4v24"/>
                <circle cx="17" cy="8" r="1"
                        fill="white"/>
            </svg>
        </div>
        <div>
            <div class="brand-name">TarifAI</div>
            <div class="brand-label">NLP PLATFORM</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "Tarif Malzemelerini Yapılandırma"
    )

    st.divider()

    st.caption("ANA MENÜ")

    page = st.radio(
        "Navigasyon",
        list(PAGES.keys()),
        format_func=lambda x: f"{PAGES[x]}   {x}",
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("**Araştırma Bilgileri**")

    st.caption("Doğal Dil İşleme · Proje 04")

    st.caption(
        "Kural Tabanlı ve CRF Yaklaşımları"
    )

    st.caption(
        "Türkçe ve İngilizce Analiz"
    )

    st.markdown("""
    <div class="status-ready">
        ● Analiz motorları hazır
    </div>
    """, unsafe_allow_html=True)

    st.caption("TarifAI Premium · V2.1")


# ==================================================
# PAGE 1: ANA SAYFA
# ==================================================

if page == "Ana Sayfa":

    st.html(
        '<div class="hero">'
        '<div class="eyebrow">DOĞAL DİL İŞLEME · PROJE 04</div>'
        '<h1>TarifAI</h1>'
        '<p>Doğal dilden yapılandırılmış veriye.</p>'
        '<p>Tarif malzemelerini miktar, ölçü birimi ve '
        'malzeme adı olarak ayrıştıran akıllı analiz platformu.</p>'
        '</div>'
    )

    a, b, c, d = st.columns(4)

    with a:

        metric_card(
            "Orijinal Veri",
            integer_tr(prep["original_records"]),
            "▤",
            "NYT Ingredients"
        )

    with b:

        metric_card(
            "Temiz Veri",
            integer_tr(prep["cleaned_records"]),
            "✓",
            "Ön işleme sonrası"
        )

    with c:

        metric_card(
            "CRF Micro F1",
            percentage(
                crf_metrics["micro_metrics"]["f1"]
            ),
            "↗",
            "İngilizce test seti"
        )

    with d:

        metric_card(
            "Türkçe Tam Eşleşme",
            percentage(
                tr_general["exact_match"]
            ),
            "TR",
            "40 yeni sentetik örnek"
        )

    st.caption(
        "İngilizce ve Türkçe sonuçlar farklı "
        "test veri setlerinden elde edilmiştir."
    )

    left, right = st.columns(2)

    with left:

        st.button(
            "Malzeme Analizine Başla",
            type="primary",
            width="stretch",
            on_click=navigate_to,
            args=("Malzeme Analizi",)
        )

    with right:

        st.button(
            "Bilimsel Sonuçları İncele",
            width="stretch",
            on_click=navigate_to,
            args=("Bilimsel Sonuçlar",)
        )

    st.divider()

    st.subheader("Örnek Malzeme Ayrıştırma")

    st.code(
        "2 yemek kaşığı zeytinyağı",
        language=None
    )

    show_result(
        parse_turkish(
            "2 yemek kaşığı zeytinyağı"
        )
    )

    st.divider()

    st.subheader("Kullanılan Yöntemler")

    a, b = st.columns(2)

    with a:

        st.markdown("""
        <div class="method-card">
            <h3>Kural Tabanlı Yöntem</h3>
            <p>
                Düzenli ifadeler, birim sözlükleri
                ve dil kurallarıyla miktar,
                birim ve malzeme çıkarımı yapar.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with b:

        st.markdown("""
        <div class="method-card">
            <h3>CRF Modeli</h3>
            <p>
                Conditional Random Fields,
                BIO etiketleme ve bağlamsal
                kelime özellikleriyle dizisel
                sınıflandırma yapar.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("Araştırmanın Temel Sonucu")

    show_figure(
        "06_model_karsilastirmasi"
    )


# ==================================================
# PAGE 2: MALZEME ANALİZİ
# ==================================================

elif page == "Malzeme Analizi":

    page_header(
        "Malzeme Analizi",
        "Tarif ifadelerini yapılandırılmış "
        "verilere dönüştürün."
    )

    a, b = st.columns(2)

    with a:

        language = st.radio(
            "Dil Seçimi",
            ["Türkçe", "İngilizce"],
            horizontal=True
        )

    with b:

        if language == "İngilizce":

            model = st.selectbox(
                "Analiz Yöntemi",
                ["CRF", "Kural Tabanlı"]
            )

        else:

            model = "Türkçe V3"

            st.caption("Analiz Yöntemi")

            st.info(
                "Türkçe Kural Tabanlı V3"
            )

    if language == "Türkçe":

        examples = [
            "2 yemek kaşığı zeytinyağı",
            "1,5 su bardağı süt",
            "İki yüz elli gram peynir",
            "Yarım çay bardağı sıvı yağ",
            "2-3 adet domates",
            "İsteğe göre karabiber",
            "Bir buçuk su bardağı pirinç"
        ]

    else:

        examples = [
            "2 tablespoons olive oil",
            "1 1/2 cups olive oil",
            "2-3 cloves garlic",
            "Salt to taste",
            "200 grams chicken, diced",
            "2 cups finely chopped fresh tomatoes"
        ]

    example = st.selectbox(
        "Örnek Malzeme",
        examples,
        index=None,
        placeholder="Bir örnek seçin",
        key=f"example_{language}"
    )

    text = st.text_area(
        "Malzeme İfadesi",
        value=example or "",
        placeholder="Malzeme ifadesini buraya yazın...",
        height=110,
        key=f"single_{language}_{example}"
    )

    if st.button(
        "Malzemeyi Analiz Et",
        type="primary",
        width="stretch"
    ):

        if not text.strip():

            st.warning(
                "Lütfen bir malzeme ifadesi girin."
            )

        else:

            parser = select_parser(language, model)

            result = analyze_safely(
                parser,
                text.strip()
            )

            if result is not None:

                st.session_state["single_result"] = {
                    "text": text.strip(),
                    "language": language,
                    "model": model,
                    "result": result
                }

    saved = st.session_state.get(
        "single_result"
    )

    if saved and (
        saved["text"] == text.strip()
        and saved["language"] == language
        and saved["model"] == model
    ):

        result = saved["result"]

        st.divider()
        st.subheader("Analiz Sonucu")

        show_result(result)

        st.download_button(
            "JSON Olarak İndir",
            data=json.dumps(
                result,
                ensure_ascii=False,
                indent=4
            ).encode("utf-8"),
            file_name="malzeme.json",
            mime="application/json"
        )

        st.caption(
            "Sonuç otomatik olarak üretilmiştir. "
            "Gerekli durumlarda kontrol edilmelidir."
        )


# ==================================================
# PAGE 3: TOPLU ANALİZ
# ==================================================

elif page == "Toplu Analiz":

    page_header(
        "Toplu Malzeme Analizi",
        "Malzeme listelerini tek işlemde "
        "analiz edin ve dışa aktarın."
    )

    a, b = st.columns(2)

    with a:

        language = st.radio(
            "Dil Seçimi",
            ["Türkçe", "İngilizce"],
            horizontal=True
        )

    with b:

        if language == "İngilizce":

            model = st.selectbox(
                "Analiz Yöntemi",
                ["CRF", "Kural Tabanlı"]
            )

        else:

            model = "Türkçe V3"
            st.info("Türkçe Kural Tabanlı V3")

    if language == "Türkçe":

        default_text = (
            "2 adet yumurta\n"
            "1,5 su bardağı süt\n"
            "250 gram un\n"
            "Yarım çay bardağı sıvı yağ\n"
            "1 paket kabartma tozu\n"
            "2-3 adet domates\n"
            "İsteğe göre karabiber"
        )

    else:

        default_text = (
            "2 tablespoons olive oil\n"
            "3 cloves garlic\n"
            "1 cup milk\n"
            "200 grams chicken\n"
            "Salt to taste"
        )

    text = st.text_area(
        "Her Satıra Bir Malzeme Yazın",
        value=default_text,
        height=230,
        key=f"batch_{language}"
    )

    st.caption(
        "En fazla 1.000 malzeme satırı."
    )

    if st.button(
        "Tüm Malzemeleri Analiz Et",
        type="primary",
        width="stretch"
    ):

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        if not lines:

            st.warning("Malzeme listesi boş.")

        elif len(lines) > 1000:

            st.warning(
                "En fazla 1.000 satır girilebilir."
            )

        else:

            parser = select_parser(language, model)

            records = []
            failed = []

            with st.spinner(
                "Malzemeler analiz ediliyor..."
            ):

                for i, line in enumerate(lines, 1):

                    try:

                        result = parser(line)

                        records.append({
                            "No": i,
                            "Girdi": line,
                            "Miktar": result["quantity"],
                            "Üst sınır": result["range_end"],
                            "Birim": result["unit"],
                            "Malzeme": result["ingredient"]
                        })

                    except Exception:

                        failed.append(line)

            st.session_state["batch_result"] = {
                "text": text,
                "language": language,
                "model": model,
                "records": records,
                "failed": failed
            }

    saved = st.session_state.get(
        "batch_result"
    )

    if saved and (
        saved["text"] == text
        and saved["language"] == language
        and saved["model"] == model
    ):

        df = pd.DataFrame(
            saved["records"],
            columns=[
                "No",
                "Girdi",
                "Miktar",
                "Üst sınır",
                "Birim",
                "Malzeme"
            ]
        )

        a, b, c = st.columns(3)

        with a:

            metric_card(
                "İşlenen Kayıt",
                integer_tr(len(df)),
                "▤"
            )

        with b:

            metric_card(
                "Belirtilen Miktar",
                integer_tr(
                    df["Miktar"].notna().sum()
                ),
                "#"
            )

        with c:

            metric_card(
                "Belirtilen Birim",
                integer_tr(
                    (df["Birim"] != "").sum()
                ),
                "✓"
            )

        # Format display without changing raw data.

        display_df = df.copy()

        for column in ["Miktar", "Üst sınır"]:

            display_df[column] = (
                display_df[column]
                .map(format_number)
            )

        for column in ["Birim", "Malzeme"]:

            display_df[column] = (
                display_df[column]
                .replace("", "—")
            )

        st.dataframe(
            display_df,
            hide_index=True,
            width="stretch"
        )

        if saved["failed"]:

            st.warning(
                f"{len(saved['failed'])} kayıt "
                "işlenemedi."
            )

            with st.expander("İşlenemeyen Kayıtlar"):

                for line in saved["failed"]:
                    st.write(line)

        a, b = st.columns(2)

        with a:

            st.download_button(
                "CSV Olarak İndir",
                data=df.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="malzeme_listesi.csv",
                mime="text/csv",
                width="stretch"
            )

        with b:

            st.download_button(
                "JSON Olarak İndir",
                data=json.dumps(
                    saved["records"],
                    ensure_ascii=False,
                    indent=4
                ).encode("utf-8"),
                file_name="malzeme_listesi.json",
                mime="application/json",
                width="stretch"
            )


# ==================================================
# PAGE 4: MODEL KARŞILAŞTIRMASI
# ==================================================

elif page == "Model Karşılaştırması":

    page_header(
        "Model Karşılaştırması",
        "Kural tabanlı yöntem ile CRF modelinin "
        "İngilizce analiz sonuçlarını karşılaştırın."
    )

    examples = [
        "2 cups finely chopped fresh tomatoes",
        "2-3 cloves garlic",
        "1 1/2 cups olive oil",
        "200 grams chicken, diced"
    ]

    example = st.selectbox(
        "Karşılaştırma Örneği",
        examples
    )

    text = st.text_area(
        "İngilizce Malzeme İfadesi",
        value=example,
        height=100,
        key=f"comparison_{example}"
    )

    if st.button(
        "Modelleri Karşılaştır",
        type="primary",
        width="stretch"
    ):

        if not text.strip():

            st.warning("Lütfen bir ifade girin.")

        else:

            b = analyze_safely(
                parse_ingredient,
                text.strip()
            )

            c = analyze_safely(
                parse_crf,
                text.strip()
            )

            if b is not None and c is not None:

                st.session_state["comparison_result"] = {
                    "text": text.strip(),
                    "baseline": b,
                    "crf": c
                }

    saved = st.session_state.get(
        "comparison_result"
    )

    if saved and saved["text"] == text.strip():

        b = saved["baseline"]
        c = saved["crf"]

        comparison = pd.DataFrame([
            {
                "Alan": "Miktar",
                "Kural Tabanlı": format_quantity(b),
                "CRF": format_quantity(c)
            },
            {
                "Alan": "Birim",
                "Kural Tabanlı": b["unit"] or "—",
                "CRF": c["unit"] or "—"
            },
            {
                "Alan": "Malzeme",
                "Kural Tabanlı": b["ingredient"] or "—",
                "CRF": c["ingredient"] or "—"
            }
        ])

        st.subheader("Karşılaştırma Sonucu")

        st.dataframe(
            comparison,
            hide_index=True,
            width="stretch"
        )

        st.caption(
            "Bu örnek için referans etiket "
            "bulunmadığından doğruluk hesaplanmaz."
        )

    st.divider()

    st.subheader("Nihai Test Performansı")

    difference = (
        crf_metrics["micro_metrics"]["f1"]
        - baseline_metrics["micro_metrics"]["f1"]
    ) * 100

    a, b, c = st.columns(3)

    with a:

        metric_card(
            "Kural Tabanlı Micro F1",
            percentage(
                baseline_metrics["micro_metrics"]["f1"]
            ),
            "⌘"
        )

    with b:

        metric_card(
            "CRF Micro F1",
            percentage(
                crf_metrics["micro_metrics"]["f1"]
            ),
            "↗",
            f"+{difference:.2f} yüzde puan".replace(".", ",")
        )

    with c:

        metric_card(
            "Test Kaydı",
            integer_tr(final["test_records"]),
            "▤",
            "Ortak test veri seti"
        )

    show_figure(
        "06_model_karsilastirmasi"
    )

    fields = {
        "quantity": "Miktar",
        "unit": "Birim",
        "ingredient": "Malzeme"
    }

    metric_names = {
        "precision": "Kesinlik",
        "recall": "Duyarlılık",
        "f1": "F1-Skoru",
        "accuracy": "Doğruluk"
    }

    rows = []

    for field, label in fields.items():

        for metric, metric_label in metric_names.items():

            rows.append({
                "Alan": label,
                "Metrik": metric_label,
                "Kural Tabanlı": percentage(
                    baseline_metrics[
                        "field_metrics"
                    ][field][metric]
                ),
                "CRF": percentage(
                    crf_metrics[
                        "field_metrics"
                    ][field][metric]
                )
            })

    st.subheader("Ayrıntılı Performans Tablosu")

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch"
    )

    st.info(
        "CRF modeli genel performansta daha başarılıdır. "
        "Kural tabanlı yöntem ise miktar aralıkları "
        "gibi bazı durumlarda avantaj sağlamaktadır."
    )


# ==================================================
# PAGE 5: BİLİMSEL SONUÇLAR
# ==================================================

elif page == "Bilimsel Sonuçlar":

    page_header(
        "Bilimsel Sonuçlar",
        "Veri kalitesi, model performansı, "
        "hata analizi ve deneysel bulgular."
    )

    a, b, c = st.columns(3)

    with a:

        metric_card(
            "Temiz Veri",
            integer_tr(prep["cleaned_records"]),
            "▤"
        )

    with b:

        metric_card(
            "CRF Eğitim Kaydı",
            integer_tr(bio["train"]["accepted"]),
            "◎"
        )

    with c:

        metric_card(
            "Bilimsel Grafik",
            "10",
            "▥"
        )

    tabs = st.tabs([
        "Veri Seti",
        "Model Performansı",
        "Hata Analizi",
        "Türkçe Değerlendirme"
    ])

    # TAB 1

    with tabs[0]:

        st.subheader("Veri Ön İşleme")

        st.write(
            "Tekrarlanan, geçersiz ve çelişkili "
            "etiketlere sahip kayıtlar temizlenmiştir."
        )

        for name in [
            "01_veri_on_isleme",
            "02_veri_seti_dagilimi",
            "03_bio_etiket_dagilimi",
            "04_bio_kapsama_orani"
        ]:

            show_figure(name, download=True)
            st.divider()

    # TAB 2

    with tabs[1]:

        st.subheader("Model Optimizasyonu ve Test")

        for name in [
            "05_crf_optimizasyonu",
            "06_model_karsilastirmasi"
        ]:

            show_figure(name, download=True)
            st.divider()

        a, b = st.columns(2)

        with a:

            metric_card(
                "Kural Tabanlı Tam Eşleşme",
                percentage(
                    baseline_metrics["exact_match"]
                )
            )

        with b:

            metric_card(
                "CRF Tam Eşleşme",
                percentage(
                    crf_metrics["exact_match"]
                )
            )

    # TAB 3

    with tabs[2]:

        st.subheader("Alan Bazında Hata Analizi")

        for name in [
            "07_hata_analizi",
            "08_eslestirilmis_sonuclar"
        ]:

            show_figure(name, download=True)
            st.divider()

        ranges = error_analysis["quantity_ranges"]

        st.subheader("Miktar Aralıkları")

        a, b, c = st.columns(3)

        with a:

            metric_card(
                "Aralık İçeren Kayıt",
                integer_tr(ranges["records"])
            )

        with b:

            metric_card(
                "Kural Tabanlı Doğruluk",
                percentage(
                    ranges["baseline_quantity_accuracy"]
                )
            )

        with c:

            metric_card(
                "CRF Doğruluk",
                percentage(
                    ranges["crf_quantity_accuracy"]
                )
            )

        st.warning(
            "CRF eğitiminde miktar aralığı içeren "
            "örnekler BIO veri setinden çıkarılmıştır."
        )

    # TAB 4

    with tabs[3]:

        st.subheader(
            "Türkçe Ayrıştırıcı Geliştirme Sonuçları"
        )

        a, b, c = st.columns(3)

        with a:

            metric_card(
                "Türkçe V2",
                percentage(tr_v2["exact_match"]),
                note="60 sentetik örnek"
            )

        with b:

            metric_card(
                "Türkçe V3",
                percentage(tr_v3["exact_match"]),
                note="Aynı 60 örneğin yeniden testi"
            )

        with c:

            metric_card(
                "V3 Genelleme Testi",
                percentage(tr_general["exact_match"]),
                note="40 yeni sentetik örnek"
            )

        for name in [
            "09_turkce_model_sonuclari",
            "10_turkce_genelleme_testi"
        ]:

            show_figure(name, download=True)
            st.divider()

        st.caption(
            "Türkçe örnekler sentetik olarak "
            "oluşturulmuştur. Sonuçlar gerçek tarif "
            "verilerindeki genel başarıyı garanti etmez."
        )

    st.divider()

    st.subheader("Çalışmanın Sınırlılıkları")

    with st.expander(
        "Bilimsel Sınırlılıkları Görüntüle",
        expanded=True
    ):

        st.markdown("""
        - CRF modeli İngilizce verilerle eğitilmiştir.
        - BIO etiketleri otomatik oluşturulmuştur.
        - Miktar aralıklarında CRF performansı sınırlıdır.
        - Türkçe test verileri sentetik örneklerden oluşur.
        - Referans etiketlerde hatalar bulunabilir.
        - Çelişkili etiketli kayıtlar veri setinden çıkarılmıştır.
        - Türkçe V3 yeniden testi bağımsız bir test değildir.
        - Az görülen BIO etiketlerinde performans düşebilir.
        """)

    st.subheader("Araştırma Çıktıları")

    st.download_button(
        "Nihai Değerlendirme Sonuçlarını İndir",
        data=json.dumps(
            final,
            ensure_ascii=False,
            indent=4
        ).encode("utf-8"),
        file_name="final_evaluation_summary.json",
        mime="application/json"
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown("""
<div class="footer">
    TarifAI · Doğal Dil İşleme Projesi · 2026
    <br>
    Tarif Malzemelerini Yapılandırma
    | Kural Tabanlı ve CRF Yaklaşımları
</div>
""", unsafe_allow_html=True)
