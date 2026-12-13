# 🍴 TarifAI — Tarif Malzemelerini Yapılandırma

**Doğal Dil İşleme | Proje 04 | 2026**

**Sürüm:** V2.1 — Terracotta Edition

## Canlı Uygulama (Live Demo)

TarifAI uygulamasına herhangi bir kurulum yapmadan erişebilirsiniz.

**[TarifAI — Canlı Uygulamayı Aç](https://tarifai-nlp.streamlit.app)**

## 1. Proje Hakkında

TarifAI, doğal dilde yazılmış yemek tarifi malzemelerini otomatik olarak analiz eden ve yapılandırılmış verilere dönüştüren bir doğal dil işleme (NLP) projesidir.

Projenin temel amacı, malzeme ifadelerinden aşağıdaki bilgileri çıkarmaktır:

- Miktar (Quantity)
- Üst miktar sınırı (Quantity Range)
- Ölçü birimi (Unit)
- Malzeme adı (Ingredient)

Proje kapsamında kural tabanlı yöntem ile Conditional Random Fields (CRF) modeli geliştirilmiş, değerlendirilmiş ve karşılaştırılmıştır. Ayrıca Türkçe malzeme ifadeleri için ayrı bir kural tabanlı ayrıştırıcı geliştirilmiştir.

## 2. Örnek Girdi ve Çıktılar

| Girdi | Miktar | Üst Sınır | Birim | Malzeme |
|---|---:|---:|---|---|
| 2 tablespoons olive oil | 2 | — | tablespoon | olive oil |
| 1 1/2 cups olive oil | 1.5 | — | cup | olive oil |
| 2-3 cloves garlic | 2 | 3 | clove | garlic |
| 2 yemek kaşığı zeytinyağı | 2 | — | yemek kaşığı | zeytinyağı |
| İki yüz elli gram peynir | 250 | — | gram | peynir |
| İsteğe göre karabiber | — | — | — | karabiber |

Bu örnekler, sistemin farklı analiz yöntemleriyle desteklediği girdi ve çıktı biçimlerini göstermektedir.

## 3. Veri Seti

İngilizce veri seti olarak New York Times tarafından yayımlanan Ingredient Phrase Tagger veri seti kullanılmıştır.

**Veri kaynağı:**

https://github.com/nytimes/ingredient-phrase-tagger

### 3.1. Veri Ön İşleme

Veri ön işleme aşamasında:

- Eksik ve geçersiz kayıtlar incelenmiştir.
- Metin normalizasyonu uygulanmıştır.
- Tekrarlanan kayıtlar temizlenmiştir.
- Çelişkili etiketlere sahip kayıt grupları çıkarılmıştır.
- Eğitim, doğrulama ve test veri setleri oluşturulmuştur.
- Normalize edilmiş aynı ifadelerin farklı veri bölümlerinde bulunması engellenmiştir.

| Veri Ön İşleme Aşaması | Kayıt Sayısı |
|---|---:|
| Orijinal veri seti | 179.207 |
| Geçersiz kayıtlar | 539 |
| Geçerli kayıtlar | 178.668 |
| Çelişkili gruplardan çıkarılan kayıtlar | 78.442 |
| Tekrarlanan kayıtlar | 20.878 |
| Nihai temiz veri seti | 79.348 |

### 3.2. Veri Seti Dağılımı

| Veri Bölümü | Kayıt Sayısı | Oran |
|---|---:|---:|
| Eğitim | 63.478 | %80 |
| Doğrulama | 7.935 | %10 |
| Test | 7.935 | %10 |
| Toplam | 79.348 | %100 |

![Veri Seti Dağılımı](figures_v2/02_veri_seti_dagilimi.png)

## 4. Kullanılan Yöntemler

### 4.1. Kural Tabanlı Yöntem

Kural tabanlı yaklaşımda düzenli ifadeler (Regular Expressions), ölçü birimi sözlükleri ve metin işleme kuralları kullanılmıştır.

Yöntem; tam sayıları, ondalıklı sayıları, kesirleri, karışık kesirleri, miktar aralıklarını ve ölçü birimlerini analiz etmektedir.

İngilizce kural tabanlı yöntem için 111 girdiden oluşan bir ölçü birimi sözlüğü hazırlanmıştır.

### 4.2. Conditional Random Fields (CRF)

CRF modeli, malzeme ifadelerini dizisel etiketleme (Sequence Labeling) problemi olarak ele almaktadır.

Modelde aşağıdaki BIO etiketleri kullanılmıştır:

| Etiket | Açıklama |
|---|---|
| B-QTY | Miktar başlangıcı |
| I-QTY | Miktar devamı |
| B-UNIT | Birim başlangıcı |
| I-UNIT | Birim devamı |
| B-ING | Malzeme adı başlangıcı |
| I-ING | Malzeme adı devamı |
| O | Diğer kelimeler |

Model özellikleri arasında kelime bilgileri, kelime biçimleri, ön ekler, son ekler, kelime konumları ve komşu kelimelerin özellikleri bulunmaktadır.

Otomatik BIO etiketleme sonucunda 68.533 kayıt kabul edilmiştir.

| Veri Bölümü | BIO Etiketli Kayıt |
|---|---:|
| Eğitim | 54.840 |
| Doğrulama | 6.826 |
| Test | 6.867 |
| Toplam | 68.533 |

BIO etiketleme için güvenilir biçimde hizalanamayan örnekler ve miktar aralığı içeren kayıtlar CRF eğitim verisinden çıkarılmıştır.

### 4.3. CRF Model Optimizasyonu

| Parametre | İlk Model | Optimize Edilmiş Model |
|---|---|---|
| Algoritma | L-BFGS | L-BFGS |
| C1 | 0.1 | 0.1 |
| C2 | 0.1 | 0.1 |
| Maksimum iterasyon | 100 | 250 |
| Doğrulama Entity Micro F1 | %88,90 | %89,01 |

Nihai model, doğrulama veri setindeki performansına göre seçilmiştir.

![CRF Optimizasyonu](figures_v2/05_crf_optimizasyonu.png)

## 5. Deneysel Sonuçlar

Kural tabanlı yöntem ve optimize edilmiş CRF modeli, aynı 7.935 İngilizce test kaydı üzerinde karşılaştırılmıştır.

### 5.1. Nihai Test Performansı

| Değerlendirme Metriği | Kural Tabanlı | CRF |
|---|---:|---:|
| Miktar F1 | %93,86 | %93,18 |
| Birim F1 | %85,09 | %91,52 |
| Malzeme F1 | %41,48 | %69,33 |
| Micro F1 | %71,57 | %83,64 |
| Macro F1 | %73,48 | %84,68 |
| Tam Eşleşme | %34,18 | %60,29 |

CRF modeli, genel Micro F1 performansında kural tabanlı yönteme göre 12,07 yüzde puanlık artış sağlamıştır.

![Model Karşılaştırması](figures_v2/06_model_karsilastirmasi.png)

### 5.2. Hata Analizi

| Hata Türü | Kural Tabanlı | CRF |
|---|---:|---:|
| Miktar hatası | 549 | 597 |
| Birim hatası | 1.498 | 830 |
| Malzeme hatası | 4.651 | 2.504 |
| Toplam alan hatası | 6.698 | 3.931 |

CRF modeli, toplam alan hatalarında yaklaşık %41,31 oranında azalma sağlamıştır.

Kural tabanlı yönteme kıyasla 2.072 ek malzeme ifadesi CRF modeli tarafından tam ve doğru biçimde yapılandırılmıştır.

Miktar aralıklarının analizinde ise kural tabanlı yöntemin daha başarılı olduğu gözlemlenmiştir.

![Hata Analizi](figures_v2/07_hata_analizi.png)

## 6. Türkçe Malzeme Ayrıştırma

Türkçe malzeme ifadeleri için ayrı bir kural tabanlı ayrıştırıcı geliştirilmiştir.

Türkçe ayrıştırıcı; yazıyla belirtilen sayıları, kesirleri, ondalıklı miktarları, ölçü birimlerini ve miktar aralıklarını desteklemektedir.

| Deney | Örnek Sayısı | Tam Eşleşme |
|---|---:|---:|
| Türkçe V2 | 60 | %93,33 |
| Türkçe V3 — aynı örneklerin yeniden testi | 60 | %100 |
| Türkçe V3 — yeni örneklerle test | 40 | %82,50 |

Türkçe V3 modelinin %100 sonucu, geliştirme sürecinde kullanılan aynı 60 örneğin yeniden değerlendirilmesiyle elde edilmiştir. Bu nedenle bağımsız test başarısı olarak yorumlanmamalıdır.

40 yeni sentetik örnek üzerinde gerçekleştirilen değerlendirmede %82,50 tam eşleşme elde edilmiştir.

![Türkçe Genelleme Testi](figures_v2/10_turkce_genelleme_testi.png)

## 7. TarifAI Web Uygulaması

Projenin deneysel sonuçlarını ve analiz yöntemlerini kullanıcıya sunmak amacıyla Streamlit tabanlı bir web uygulaması geliştirilmiştir.

Uygulama beş temel bölümden oluşmaktadır:

| Bölüm | İşlev |
|---|---|
| Ana Sayfa | Proje tanıtımı ve temel araştırma sonuçları |
| Malzeme Analizi | Tek bir malzeme ifadesinin analizi |
| Toplu Analiz | Birden fazla malzeme ifadesinin analizi |
| Model Karşılaştırması | İngilizce CRF ve kural tabanlı yöntem karşılaştırması |
| Bilimsel Sonuçlar | Grafikler, performans sonuçları ve hata analizi |

Uygulama Türkçe ve İngilizce malzeme ifadelerini desteklemektedir. Analiz sonuçları JSON ve CSV formatlarında dışa aktarılabilmektedir.

## 8. Kullanılan Teknolojiler

- Python 3.14.4
- Streamlit
- Pandas
- NumPy
- Scikit-learn
- Scikit-learn-crfsuite
- Joblib
- Matplotlib
- Regular Expressions
- Git ve GitHub

Kullanılan Python paketlerinin sürümleri `requirements.txt` dosyasında bulunmaktadır.

## 9. Kurulum ve Çalıştırma

### 9.1. Gereksinimler

- Python 3.14
- Git
- Python sanal ortamı
- Gerekli Python paketleri

### 9.2. Projenin İndirilmesi

GitHub üzerinden **Code → Download ZIP** seçeneği kullanılarak proje indirilebilir.

İndirilen ZIP dosyası bir klasöre çıkarılmalıdır.

### 9.3. Sanal Ortam Oluşturma

Windows PowerShell:

    python -m venv venv

### 9.4. Bağımlılıkların Kurulması

    .\venv\Scripts\python.exe -m pip install -r requirements.txt

### 9.5. Uygulamanın Başlatılması

    .\venv\Scripts\python.exe -m streamlit run app.py

Uygulamanın varsayılan yerel adresi:

http://localhost:8501

Windows kullanıcıları gerekli kurulumları tamamladıktan sonra `run.bat` dosyasına çift tıklayarak uygulamayı başlatabilir.

Eğitilmiş model, gerekli yerel dosyalar ve bağımlılıklar mevcut olduğunda uygulamanın çalıştırılması için yeniden model eğitimi veya internet bağlantısı gerekmez.

## 10. Deneylerin Yeniden Üretilmesi

Orijinal veri seti aşağıdaki adresten indirilmelidir:

https://raw.githubusercontent.com/NYTimes/ingredient-phrase-tagger/master/nyt-ingredients-snapshot-2015.csv

Dosya, proje ana dizinine `nyt_ingredients.csv` adıyla kaydedilmelidir.

Projenin deneysel aşamaları aşağıdaki sırayla çalıştırılabilir.

### Veri Hazırlama

    .\venv\Scripts\python.exe preprocess_v2.py
    .\venv\Scripts\python.exe data_quality_v2.py
    .\venv\Scripts\python.exe bio_tagging_v2.py

### Model Geliştirme

    .\venv\Scripts\python.exe baseline_v2.py
    .\venv\Scripts\python.exe crf_model_v2.py
    .\venv\Scripts\python.exe crf_optimized_v2.py

### Nihai Değerlendirme

    .\venv\Scripts\python.exe final_evaluation_v2.py
    .\venv\Scripts\python.exe error_analysis_v2.py

### Türkçe Değerlendirme

    .\venv\Scripts\python.exe turkish_evaluation_v2.py
    .\venv\Scripts\python.exe turkish_evaluation_v3.py
    .\venv\Scripts\python.exe turkish_generalization_v3.py

### Görselleştirme

    .\venv\Scripts\python.exe visualization_v2.py

### Uygulama Motorunun Hazırlanması

    .\venv\Scripts\python.exe prepare_app_v2.py

Veri bölme işlemlerinde `random_state=42` kullanılmıştır.

İşletim sistemi, donanım ve kütüphane sürümleri eğitim süresini ve yeniden üretim sonuçlarını etkileyebilir.

## 11. Proje Dosyaları

| Dosya veya Klasör | Açıklama |
|---|---|
| app.py | Streamlit web uygulaması |
| preprocess_v2.py | Veri temizleme ve ön işleme |
| data_quality_v2.py | Veri kalitesi analizi |
| bio_tagging_v2.py | Otomatik BIO etiketleme |
| baseline_v2.py | İngilizce kural tabanlı yöntem |
| crf_model_v2.py | İlk CRF modeli |
| crf_optimized_v2.py | Optimize edilmiş CRF modeli |
| final_evaluation_v2.py | Nihai model değerlendirmesi |
| error_analysis_v2.py | Hata analizi |
| turkish_parser_v2.py | Türkçe ayrıştırıcı V2 |
| turkish_parser_v3.py | Türkçe ayrıştırıcı V3 |
| visualization_v2.py | Bilimsel grafik üretimi |
| baseline_runtime.py | Kural tabanlı uygulama motoru |
| crf_runtime.py | CRF uygulama motoru |
| prepare_app_v2.py | Uygulama motorlarının hazırlanması |
| models_v2/ | İlk eğitilmiş CRF modeli |
| models_optimized_v2/ | Nihai eğitilmiş CRF modeli |
| final_results_v2/ | Nihai değerlendirme çıktıları |
| figures_v2/ | Bilimsel grafikler |
| requirements.txt | Python paketleri ve sürümleri |
| run.bat | Windows hızlı başlatma dosyası |
| .streamlit/ | Uygulama tema ayarları |

## 12. Çalışmanın Sınırlılıkları

- CRF modeli yalnızca İngilizce verilerle eğitilmiştir.
- Türkçe ayrıştırıcı makine öğrenmesi tabanlı değil, kural tabanlıdır.
- Türkçe değerlendirme veri setleri sentetik örneklerden oluşmaktadır.
- Türkçe sonuçlar gerçek tariflerdeki genel başarıyı garanti etmemektedir.
- BIO etiketleri otomatik olarak oluşturulmuştur.
- Çelişkili kayıtların çıkarılması veri dağılımını etkileyebilir.
- CRF modelinin miktar aralıklarındaki performansı sınırlıdır.
- Az görülen BIO etiketlerinde model performansı düşebilmektedir.
- Orijinal veri setinde hatalı referans etiketleri bulunabilir.

## 13. Gelecek Çalışmalar

Gelecekte gerçek Türkçe tariflerden daha kapsamlı ve manuel olarak etiketlenmiş bir veri seti oluşturulması, çok dilli modellerin değerlendirilmesi ve miktar aralıklarına yönelik hibrit yöntemlerin geliştirilmesi planlanmaktadır.

Bu çalışmalar mevcut proje kapsamında tamamlanmış sonuçlar değil, gelecekteki geliştirme önerileridir.

## 14. Üretken Yapay Zekâ Kullanım Beyanı

Projenin geliştirilmesi sırasında üretken yapay zekâ araçlarından kod geliştirme, hata ayıklama, yöntemlerin açıklanması, sentetik Türkçe değerlendirme örneklerinin oluşturulması, görselleştirme ve dokümantasyon aşamalarında destek alınmıştır.

Raporlanan deneysel metrikler, çalıştırılan değerlendirme kodlarının ürettiği sonuçlara dayanmaktadır. Sentetik değerlendirme örnekleri ile gerçek veri setinden elde edilen sonuçlar ayrı olarak değerlendirilmiştir.

## 15. Kaynaklar

1. New York Times — Ingredient Phrase Tagger: https://github.com/nytimes/ingredient-phrase-tagger
2. Scikit-learn: https://scikit-learn.org/
3. sklearn-crfsuite: https://sklearn-crfsuite.readthedocs.io/
4. Streamlit: https://docs.streamlit.io/
5. Lafferty, J., McCallum, A. ve Pereira, F. (2001). Conditional Random Fields: Probabilistic Models for Segmenting and Labeling Sequence Data.

## 16. Geliştirici

**Omar Abdelhakim**

Afyon Kocatepe Üniversitesi — Bilgisayar Mühendisliği

Doğal Dil İşleme — 2026

---

TarifAI — Doğal dilden yapılandırılmış veriye.