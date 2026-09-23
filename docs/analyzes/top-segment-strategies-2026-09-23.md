# Üst segment stratejileri — 130 maçlık analiz (2026-09-23)

> Amaç (kullanıcı, 09-23): üst segmentin maçlarını ve stratejilerini elde edip analiz etmek, bulguları
> TOPRAK'a (Agent v2, `agent2/`) uygulamak. Bu doküman veriyi, bulguları ve TOPRAK'ta ölçülen sonuçları
> birlikte kaydeder. Kimlikler/değişken adları İngilizce bırakıldı.

## 0. Özet

* **Üst segment maçları için yüksek puanlı bir slot gerekmiyor.** Kaggle'ın `ListEpisodes` servisi her
  gönderim için açık; `tools/corpus/ladder_crawl.py` dmitrii'nin maçlarından başlayıp her adımda en yüksek
  puanlı rakibe geçerek zirveye ulaştı: 4.385 maç, 2.700'ünde iki taraf da ≥2900. Buradan 130 maç (iki
  taraf da ≥2950, 09-17 → 09-21, 24 takım) indirildi ve **130/130'u motorda birebir doğrulandı**.
* **Üst segment aynı tahtayı oynuyor, farkı yürütme yapıyor.** Medyan profil: 8 inek, 5 koyun, 2 kaz;
  150 buğday, 42 havuç, 31 çilek, 12 kavun, 7 domates ekimi; arazi 6. ve 9. gün; günde ~11 eleman.
* **Sürü kasabaya göre kuruluyor:** 9. gündeki süt dükkanı sayısı ile inek sayısı arasında korelasyon
  **+0.84**, iplik dükkanı ile koyun **+0.79** (3 süt dükkanında 13.8 inek, hiç yokken 5.1).
* **Aynı maçta kazanan–kaybeden farkı** (130 maç, işaret testi): kazanan daha çok süt (84/45),
  buğday (90/39), çilek (78/49) hasat ediyor; yün (90/40), kavun (86/44) ve çilekte (83/47) daha iyi fiyat
  alıyor; daha **az domates** (37/83) ve daha **az kavun** (36/75) ekiyor; 9. güne kadar daha çok inek alıyor
  (61/31); araziyi daha erken alıyor (28/10).
* **TOPRAK'a aktarılan:** sürü tahmininin amacı "bizim gelir" yerine **"bizim gelir − rakibin geliri"**
  yapıldı (ortak pazarda eklediğimiz her birim rakibin birimini de ucuzlatıyor): marj **+$4.3k**, 12 seed'in
  10'unda iyileşme. **Aktarılamayan** (ölçüldü, kaybettirdi): 2 yaşında buğday gübrelemek (−$2.1k), 6./9.
  gün arazi (−$3.1k), hasat/teslime zaman değeri (−$0.4k…−$3.2k), çilek tohumunu hayvandan önce almak (−$0.5k).
* **Asıl darboğaz ekip verimi.** Aynı sayıda birim-turla üst segment ~3.700 üretken eylem yapıyor, TOPRAK
  ~2.900: yürüyüş %44'e karşı %51, PAS %4.8'e karşı %7. Üst segmentin pratikleri (daha çok gübreleme, erken
  arazi) ek iş getiriyor ve bizim ekip bunu kaldıramıyor — bu yüzden taşınmıyorlar.

## 1. Veri ve yöntem

| adım | araç | çıktı |
|---|---|---|
| merdiven taraması | `tools/corpus/ladder_crawl.py` (429 geri çekilmeli) | `data/external/ladder_0923.json`: 4.385 maç |
| seçim | iki taraf ≥2950, 09-17 sonrası, takım başına ≤30 | 130 maç, 24 takım |
| indirme | `tools/replay/fetch_compact.py` (OneDrive dışında: `C:/Users/alihe/kagg_data/top_0923`) | 130 sıkıştırılmış kayıt |
| strateji çıkarımı | `tools/replay/strategy_extract.py` (günlük dükkan listesi, alım, ekim, satış, hasat) | 130/130 doğrulandı |
| rapor | `tools/replay/strategy_report.py`, `winner_vs_loser.py`, `crop_practice.py` | bu doküman |

Kaggle API bir veri patlamasından sonra uzun süre HTTP 429 veriyor; taramayı yavaş tempoda (≥3 sn) yapın.

## 2. Üst segment profili (medyan, 260 koltuk)

| metrik | TÜMÜ | Boey (%100) | M&M&P&Q (%90) | DSM (%63) | TOPRAK (yerel, tetsu'ya karşı) |
|---|---:|---:|---:|---:|---:|
| inek / koyun / kaz | 8 / 5 / 2 | 8 / 6 / – | 9 / 5 / 0 | 10 / 3 / 2.5 | 6 / 4 / 5.5 |
| 9. güne kadar inek | 8 | 7 | 9 | 9 | 6 |
| buğday / havuç / çilek / kavun / domates ekimi | 150 / 42 / 31 / 12 / 7 | | 166 / 63 / 36.5 / 9 / 0 | 158 / 60.5 / 31 / 12 / 11 | 140 / 68 / 32 / 10 / 0 |
| arazi #1 / #2 günü | 6 / 9 | | 5 / 8 | 6 / 9 | 8 / 11 |
| eleman/gün (0-9 / 10-19 / 20-29) | 6.7 / 10.8 / 10.8 | | 6.2 / 10.4 / 10.1 | 6.8 / 11 / 10.8 | 5.3 / 11.6 / 10.6 |
| buğday hasadı | 593 | | 720 | 616 | 368 |
| çilek hasadı (yatak başı) | 220 (7.1) | | 280 (7.7) | 226 | 198 (6.2) |
| süt / yün hasadı | 203 / 91 | | 226 / 130 | 222 / 83 | 140 / 122 |
| $/birim çilek / kavun / süt / yün | 138 / 200 / 97 / 108 | | 134 / 230 / 94 / 109 | 134 / 201 / 95 / 102 | 121 / 192 / 67 / 125 |
| gübre: toplanan / satılan | 378 / 216 | | 357 / 190 | 384 / 194 | 344 / 292 |

Kavunun %60'ı 10. günde, %15'i 11. günde satılıyor; buğdayın %25'i son iki günde (sezon sonu boşaltması).

## 3. Sürü kasabayı izliyor

| 9. gün süt dükkanı | koltuk | inek | koyun | kaz | kasa |
|---:|---:|---:|---:|---:|---:|
| 0 | 60 | 5.1 | 7.5 | 3.9 | 91.6k |
| 1 | 112 | 8.0 | 6.4 | 2.8 | 99.3k |
| 2 | 70 | 10.8 | 6.2 | 1.8 | 110.0k |
| 3 | 18 | 13.8 | 4.0 | 0.8 | 118.1k |

İplik dükkanı 0 → 4.6 koyun; 1 → 11.0; 2 → 19.7. TOPRAK'ın `forecast.py`'si aynı yönde çalışıyor (sabit
plana göre +$6.9k, 09-23 ilk ölçüm).

## 4. Ürün pratiği (`crop_practice.py`, 60 koltuk; M&M&P&Q ayrıca)

* **Buğday:** koltuk başına ~60 gübreleme 2 yaşında (M&M&P&Q: 74 + 16 üç yaşında). Hasat 3 yaşında 4.14
  birim (M&M: 4.32), 4 yaşında 4.90 (M&M: 5.37). TOPRAK: 3 yaşında 3 birim, gübresiz.
* **Çilek:** 9 ve 13 yaşında gübre (her yatak iki kez); her üretimin ertesi günü hasat (10/12/14/16 yaş,
  ~2 birim) → yatak başı ~8. TOPRAK aynı şemayı uyguluyor; farkımız ekim günü (hasat ortalaması bizde 23.3.
  gün, tetsu 21.1, üst segment 20.1) ve erken ölen yataklar.
* **Havuç:** 2 yaşında gübre, 3 yaşında 3.2 birim.
* **Sulama:** koltuk başına 1.287 (buğday 541, çilek 386, havuç 157, kavun 131, domates 97); TOPRAK ~740.

## 5. Ekip: eylem karışımı (120 koltuk)

| | birim-tur | yürüyüş | PAS | sulama | hasat | CARE | FEED | toplama | ekim | gübre |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| üst segment | 7.196 | %44 | %4.8 | 1.287 | 497 | 305 | 304 | 370 | 280 | 163 |
| TOPRAK | ~6.970 | %51 | %7 | ~737 | ~348 | ~317 | ~275 | ~288 | ~209 | ~40 |

## 6. Kazanan − kaybeden (aynı maç, 130 maç)

| metrik | ort. fark | kazanan fazla / az |
|---|---:|---:|
| buğday hasadı | +62.6 | 90 / 39 |
| süt hasadı | +13.9 | 84 / 45 |
| çilek hasadı | +8.9 | 78 / 49 |
| $/birim yün | +6.4 | 90 / 40 |
| $/birim kavun | +7.5 | 86 / 44 |
| $/birim çilek | +5.3 | 83 / 47 |
| 9. güne kadar inek | +0.5 | 61 / 31 |
| domates ekimi | −3.7 | 37 / 83 |
| kavun ekimi | −1.6 | 36 / 75 |
| 1. arazi günü (erken = −) | −0.1 | 10 / 28 |
| gelir: çilek / süt / yün | +2.9k / +2.5k / +2.5k | 87/43, 89/40, 87/43 |
| gelir: domates / kavun | −1.6k / −1.1k | 38/85, 47/83 |

## 7. TOPRAK'ta ölçülenler (marj, tetsu_new'a karşı, 12 sabit-kasaba seed'i 4000-4011)

| değişiklik | ortalama marj | karar |
|---|---:|---|
| taban (gelir amaçlı sürü) | −$45.4k | — |
| **sürü = gelir − rakip geliri** (`MARGIN_WEIGHT` 1.0) | **−$41.1k** | **kalıcı** (10/12 seed iyileşti) |
| aynısı, ağırlık 0.5 / 1.5 | −$42.0k* / −$41.7k | 1.0 seçildi |
| 2 yaşında buğday+havuç gübresi | −$43.2k | silindi |
| aynısı, gübre maliyeti ×0.5 | −$48.7k | silindi |
| arazi 6./9. gün, tampon $300 | −$44.2k | silindi |
| hasat zaman değeri 0.1 / 0.3 | −$41.5k / −$44.3k | silindi |
| hasat+teslim zaman değeri 0.1 / 0.3 | −$41.8k / −$43.0k | silindi |
| çilek tohumu hayvanlardan önce | −$41.5k | silindi |

\* 0.5 ağırlık için yalnızca banka raporlandı (ort. $81.9k); marj tahmini.

## 8. Sonuç ve sıradaki adım

1. Üst segmentten kopyalanabilecek tek tek pratikler bizim ajanda taşınmıyor, çünkü hepsi ek ekip işi
   istiyor ve bizim ekip (yürüyüş %51) bunu karşılayamıyor. CLAUDE.md kural 10'daki "birlikte türetilmiş
   paket" gözlemi burada da geçerli: pratikler kendi ekip motorlarıyla birlikte çalışıyor.
2. **Kaldıraç ekip verimi:** aynı birim-turdan ~800 üretken eylem daha. Somut hedefler: yürüyüşü %51'den
   %44'e, PAS'ı %7'den %4'e indirmek; bölge içinde yakın-komşu yerine gün boyu rota planı; hasatla teslimi
   birleştirmek (üst segment günde ~5 PLACE/DROP yapıyor).
3. Ekip verimi arttıkça bu dokümandaki pratikler (2 yaşında buğday gübresi, erken arazi, yatak başı 8
   çilek) yeniden ölçülmeli; bugünkü ret, bugünkü ekip kapasitesine bağlı.
4. Domates ekmemek ve kavunu 10–12 yatakta tutmak doğru (TOPRAK zaten 0 domates, 10 kavun).
