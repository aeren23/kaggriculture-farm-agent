# Step 18 — Kendi Ajanımız: Strateji, Vizyon ve 7 Günlük Plan

**Yazıldı:** 2026-09-23 · **Kod teslim son tarihi:** 2026-09-30 23:59 UTC (hedef: 30 Eylül 12:00 UTC)
**Çalışma adı:** Agent v2 — **TOPRAK** (paket: `agent2/`) · **Teknik tasarım:** `docs/architecture/agent-v2-design.md`
**Önceki plan:** `step17-the-bench-is-the-live-game.md` (ölçüm altyapısı ve public paket sıralaması — bu plan onun üstüne kurulur)

---

## 0. Karar ve gerekçesi

**Karar (kullanıcı, 2026-09-23):** Final sıralamaya girecek ajan **bize ait** olacak. En iyi public paketi göndermek
yalnızca rakip ve maç analizi için bir araçtır; onunla elde edilen sıralama, aynı kodu çalıştıran yüzlerce takımın
ortalamasına bağlı, geçici ve bize ait olmayan bir sıralamadır. Ajanımız kusursuz olmasa bile, canlı maçlardan
analizle hatalarını bulup adım adım ilerleyeceğiz.

**Bu kararın veriyle desteklenen tarafı:**

* Public soy (tetsu/v54/v57/dmitrii…) **kayıtlı rota bantları** üzerine kurulu: aynı açılış, aynı tarla, sadece
  pazar zamanlaması parametrelerinde silahlanma yarışı. Bizim bandımız neredeyse bir ayna dünyası (step17 §1) —
  public paket, onu kullanan kalabalığın ortalamasına mahkûm.
* Top-10 **uyarlanabilir (kapalı döngü)** ajanlardan oluşuyor: kendi maçları arasında eylemleri 3–26. turda
  ayrışıyor (step17 §2). Kalabalığın tavanını aşmanın tek yolu, gözleme göre karar veren kendi ajanımız.
* Bir aylık emeğin kalıcı karşılığı; bir ajan, bir ölçüm altyapısı ve savunulabilir bir mühendislik hikâyesi.

**Dürüst çerçeve.** Ajanımız bugün public ajanların ~5'te 1'i kadar para kazanıyor (§1). 7 günde bu farkı
kapatmak büyük bir iş; top-10 bu takvimde gerçekçi değil (≤%1). Plan, **en iyi elde edilebilir sonuca**
odaklanır: public soyla başa baş (≈2300–2450) güçlü bir hedef, onu geçmek (≈2600+) iddialı bir hedeftir.
Her gün canlıda oynayan, ölçülen ve iyileşen bir ajan — ve gerçek yarış bittiğinde elimizde kalan bir sistem.

---

## 1. Başlangıç noktası: ölçülmüş teşhis

**Kapalı döngü düello (4 seed × 2 koltuk):** mevcut ajanımız (main.py + agent/, "v1") **dmitrii ve tetsu_new'e
karşı 0-16**, banka medyanı **$32.7k** — rakiplerinki **$152k**.

**Tavan sondası:** v1'in yalnızca niyet katmanını büyütmek (3 bölge, dolu tarla, çilek, kaz-koyun) ajanı
**kötüleştirdi**: $32.7k → $20.5k / $16.6k / $11.7k. Yani darboğaz önce yürütme ve ekonomi, sonra strateji.

**Tek maç otopsisi (seed 4001, v1 vs tetsu_new, kesin yeniden-simülasyon):**

| gösterge | v1 (bizim) | güçlü public (dmitrii/tetsu) |
|---|---:|---:|
| banka | $25k | $96–156k |
| ekip eylemi — üretken / boşta (PASS) / yürüme | **%23 / %35 / %42** | **%48 / %9 / %43** |
| sulama · hasat · bakım · gübre toplama · besleme | 537 · 171 · 148 · 146 · 149 | 1,095 · 462 · 397 · 379 · 370 |
| gübreleme | 0 | 71 |
| boş karo (6.–25. gün) | 27–40 | 0–1 |
| 10. gündeki sürü | 3 inek | 9 inek, 5 koyun, 2 kaz |
| arazi | 0. gün (tek) | 6. ve 9–11. gün |
| buğday hasadı / ekim | 2 birim (erken hasat) | ~4 birim (4. günde) |
| nakit (3.–10. gün) | $600–$13k atıl | ~$0 (tamamen yatırımda) |

**Güçlü bir ajanın gelir anatomisi** (dmitrii, 158 gerçek maç, medyan) — hedef budur:

    çilek 25.2k · yün 17.1k · gübre 15.2k · kavun 14.3k · buğday 14.1k · süt 13.9k · havuç 6.4k · yumurta 4.5k
    = gelir ~130k   −  alımlar 21.7k − işçi 4.4k − arazi 3.0k   =   banka ~96k

**Açılış anatomisi** (dmitrii, seed 4001): 0. gün 2 inek + 2 koyun + 8 buğday + 12 kavun; ilk 6 gün kasa ~$0–1.1k
(her şey yatırımda); **1. günden itibaren günde $300–1.100 gübre geliri**; 10. güne kadar 9 inek + 5 koyun;
çilek 5. günde başlıyor, 12. günde 33 karo; tarla sezon boyunca %100 dolu; 10. günden sonra nakit patlıyor.

**Teşhisin özü — üç kök neden:**

1. **Ekonomi motoru geç kuruluyor.** Her hayvan her gün 1 gübre (~$45–100) + ürün üretir; sürü ilk günlerde
   kurulmazsa bileşik büyüme hiç başlamaz. v1 nakdi tohuma yatırıp sürüyü 12. güne erteliyor.
2. **Ekip verimsiz.** Aynı sayıda eylemin yarısı boşa gidiyor (PASS %35). Tarla dolsa bile sulanamaz.
3. **Tarla boş ve yanlış zamanlanıyor.** Boş karo, tek arazi, erken hasat (buğday 2 yerine 4 birim verebilir),
   gübre hiç kullanılmıyor.

---

## 2. Vizyon: altı tez

**T1 — Kapalı döngü, bant yok.** Ajan her turda gözlemden karar verir; kayıtlı eylem bandı kullanmaz. Public soyun
yapısal tavanı (kalabalığın ortalaması) bize uygulanmaz; bozulan bir planı onaran, fırsatı gören bir ajan.

**T2 — Motor-kesin karar.** Oyun motorunun bütün kuralları (fiyat eğrileri, verim pencereleri, atomik PLANT,
besleme envanterden, bölme kapasitesi, lockstep pazar) ajanın içinde birebir modellenir. **Hiçbir eylem sessizce
boşa gitmez** (CLAUDE.md kural 3); her eylem gönderilmeden önce model üzerinde doğrulanır.

**T3 — Ekonomi önce: sürü ilk, bileşik büyüme.** Açılış bir yatırım problemidir: $3.000 ile en hızlı nakit
üreten motoru kur (hayvan → günlük gübre + ürün), nakdi atıl bırakma, kazandıkça yeniden yatır. Top bantta da
aynı imza var: 400. turda geride, sonda önde (step17 §2).

**T4 — Verim makinesi: ekip.** Ajanın gücü, günde ~240 birim-eylemin ne kadarının üretken olduğudur. Görev
üretimi + yakınlık/öncelik/son-teslim tabanlı atama + işçi sayısını iş yükünden hesaplama. Hedef üretken pay
≥%45.

**T5 — Farklılaşmış portföy (niş).** Ayna kalabalığı aynı malları aynı miktarda üretip (çilek/süt/yün) taşırıyor;
domates bandımızda $150–300'e satılıyor ve kimse yetiştirmiyor. Ajanımız her mal için **arz-talep projeksiyonu**
yapar: talep = görünen dükkânlar (+beklenen yeni dükkânlar), arz = rakibin görünen tarlası/sürüsü + bizim üretim.
Ekim kararını buna göre verir — yarışı kopyalarla kazanmaya çalışmak yerine, onların olmadığı yerde üretir.
(Domates gelir kapısı fikri public'te shiiin9'a aittir; bizimki her mal için genel, kendi uygulamamızdır.)

**T6 — Her canlı maç bir ders.** Her gün canlı maçlarımızı indirip kesin kalemlere ayırıyoruz (step17 araçları):
nerede, hangi üründe, hangi saatte kaybettiğimizi dolar bazında görüyoruz. En büyük 1–3 sızıntıyı düzeltip ertesi
gün yeni sürümü gönderiyoruz. İki aktif slot her zaman **kendi v(n−1) ve v(n)** sürümümüzdür: eş zamanlı A/B.

---

## 3. Sahiplik ve etik çizgisi

* **Ajanımızda public kod veya kayıtlı eylem bandı yok.** Public paketler ve replay'ler **rakip, ölçüm ve bilgi**
  kaynağıdır: oyunu anlamak (hangi mal ne kazandırır, açılış ekonomisi, fiyat mekaniği) meşru analizdir.
* Bir fikir public bir kaynaktan ilham aldıysa dokümanda kaynağı yazılır (ör. domates gelir kapısı → shiiin9).
* Yeniden kullanılan tek şey **kendi v1 kodumuzun** doğrulanmış parçaları (sabitler, koruma kontrolleri, testler)
  ve bu projenin ölçüm araçlarıdır.
* Motor kuralları `kaggle_environments` (Apache-2.0) kaynağından alınır; canlıda import edilebildiği doğrulandı
  (v1'in canary'si: `CANARY_ENGINE_IMPORT=OK`), yoksa gömülü kopya kullanılır.

---

## 4. Mimari (özet — ayrıntı `agent-v2-design.md`)

    gözlem ──► L1 Durum + Hafıza (rakip satış çıkarımı, kendi emir geçmişi)
                  │
                  ├─► L2 Strateji   : sezon planı — arazi günleri, sürü hedefleri, ürün karışımı (θ parametreleri)
                  ├─► L3 Tarla      : hangi boş karoya hangi ürün/yapı, yeniden ekim, hasat yaşı, kesim tarihleri
                  ├─► L4 Ekip       : görev üretimi (son teslimli) → atama → hareket; işçi sayısı iş yükünden
                  ├─► L5 Pazar      : satış (projeksiyon + yarış), alış (tohum = o turun ekimi kadar, hayvan, buğday),
                  │                   işe alım, arazi, kuyruk sırası
                  └─► L6 Koruma     : her eylem motor modelinde doğrulanır; geçersiz → PASS + kayıt
    L0 Motor modeli (kesin formüller) ve L7 Telemetri tüm katmanların altında.

**v1'den korunanlar:** `constants.py` (motor gerçekleri), `actions.py` koruma kontrolleri, `state.py`
ayrıştırıcı, test altyapısı. **Yeniden yazılanlar:** ekip zamanlayıcı (routing), strateji/portföy, pazar.

---

## 5. Ölçüm sistemi (hazır — step17'de kuruldu)

| araç | ne yapar | v2 için kullanımı |
|---|---|---|
| `tools/replay/resim_ledger.py` | bir maçı motordan birebir yeniden oynatır, her birim satışı/alımı/hasadı kaydeder | kayıp anatomisi, KPI'lar |
| `tools/replay/ledger_batch.py` + `margin_decomp.py` + `team_profiles.py` | toplu kesin döküm, farkın kalemlere ayrılması, tarla profili | günlük canlı analiz |
| `tools/bench/duel_fast.py` | iki gerçek ajan, kapalı döngü, iki koltuk, hızlı | **ana kapı** (rakipler tepki verir) |
| `tools/bench/seat_replay.py` | adayı gerçek canlı maçlarımızda bizim koltuğumuza koyar | ikincil kapı (rakip üretimi ≥%98 kalan maçlarda) |
| `tools/corpus/our_live_episodes.py` + `tools/replay/fetch_compact.py` | canlı bölüm listesi ve replay indirme/kompaktlama | her sabah |
| `tools/replay/identify_opponents.py` | rakibin hangi paketi çalıştırdığını davranıştan bulur | panel seçimi |

**Eklenecek:** `tools/replay/farm_kpi.py` — bölüm başına yürütme/ekonomi KPI'ları (üretken eylem payı, kaçırılan
sulama, ölen bitki/kaçan hayvan, hasat yaşı dağılımı, doluluk, sürü büyümesi, nakit eğrisi, gübre geliri) ve
**referansla fark raporu** (aynı seed'de dmitrii'ye karşı).

**Test paneli (kapalı döngü):** tetsu_new, v54, nathan, v57, dmitrii — her biri 8 seed × 2 koltuk. Panel her gün
yeni public sürümlerle güncellenir.

---

## 6. Kapılar ve KPI hedefleri

### 6.1 Yürütme / ekonomi KPI'ları (solo ve düello, 8 seed)

| KPI | v1 bugün | referans (dmitrii) | v2.0 hedefi | v2.2+ hedefi |
|---|---:|---:|---:|---:|
| ölen bitki / kaçan hayvan | 0 / 0 | 0 / 0 | **0 / 0** | 0 / 0 |
| sessiz no-op (bölüm başına) | – | – | **≤5** | ≤2 |
| üretken eylem payı | %23 | %48 | ≥%38 | ≥%45 |
| boşta (PASS) payı | %35 | %9 | ≤%20 | ≤%12 |
| boş karo (6.–25. gün ort.) | 27–40 | 0–1 | ≤5 | ≤2 |
| 10. gün sürü | 3 | 16 | ≥12 | ≥15 |
| gübre geliri | ~$6k | $15.2k | ≥$10k | ≥$14k |
| ikinci / üçüncü bölge günü | – / – | 6 / 9–11 | ≤7 / ≤12 | ≤6 / ≤10 |
| banka (tetsu_new'e karşı düello) | $25k | $96–156k | ≥$60k | ≥$90k |

### 6.2 Rekabet kapıları (kapalı döngü panel)

| kapı | tanım | anlamı |
|---|---|---|
| **G0** | solo 8 seed: 0 kayıp, ≤5 no-op, zaman aşımı yok | canlıya çıkabilir (güvenli) |
| **G1** | tetsu_new'e karşı banka ≥$60k, ≥%10 galibiyet | ilk canlı gönderim (v2.0) |
| **G2** | tetsu_new'e karşı ≥%30 | eski public dalgayla yarışır (~2000–2200) |
| **G3** | tetsu_new'e karşı ≥%50, v57'ye karşı ≥%25 | public soyla başa baş (~2300–2450) |
| **G4** | dmitrii'ye karşı ≥%40 | public zirveye yakın (~2600+) |

Her gönderim, bir önceki sürümümüze karşı **düelloda gerilemiyorsa** ve G0'ı geçiyorsa yapılır.

---

## 7. Takvim (günlük)

> Günler Türkiye saatiyle; son gönderim **30 Eylül 12:00 UTC (15:00 TR)**. Günlük gönderim limiti 5, aktif 2.
> Her yeni gönderim en eski aktif slotu devreden çıkarır; bu yüzden aktif ikili her zaman v(n−1)/v(n) olur.
> dmitrii, ikinci kendi gönderimimize kadar canlıda kalır ve bu sürede güncel alana karşı oynadığı maçlar
> analiz verimize eklenir.

**Gün 1 — 23 Eylül (Çarşamba): Temel + Ekip v0**
* `agent2/` iskeleti; L0 motor modeli (motor fonksiyonlarını import et, yoksa gömülü); L1 durum + telemetri.
* L4 ekip v0: görev üretimi (sulama, hasat, besleme + buğday taşıma, bakım, gübre toplama, ekim, yapı, hayvan
  yerleştirme, ot kazma, bölmeye teslim), öncelik + mesafe tabanlı atama, çatışmasız rezervasyon.
* L6 koruma: her eylem motor modelinde ön-doğrulama; birim testleri.
* Açılış v0 (T3): 0. gün işçi + 2 inek + 2 koyun + buğday/kavun; gübre döngüsü 1. günden.
* **Kapı G0.**

**Gün 2 — 24 Eylül: Tarla + Pazar v1 → ilk canlı gönderim**
* L3 tarla v1: doluluk hedefi, yeniden ekim, hasat yaşı optimizasyonu (buğday 4. gün, havuç 3., kavun 10.),
  sezon sonu kesim tarihleri, arazi 6. ve ~10. gün (nakit koşullu).
* L5 pazar v1: sürekli satış (bölme kapasitesi güvenliği), buğday açığı takviyesi, işçi sayısı iş yükünden,
  tohum = o turun ekimi kadar (atomik PLANT güvenliği), son 2 gün tasfiye.
* **Kapı G1 → v2.0 canlıya** (tetsu_new slotunun yerine).

**Gün 3 — 25 Eylül: İlk canlı analiz + ekonomi ayarı**
* Canlı analiz #1 (§8): v2.0'ın ilk ~60–80 maçı.
* Ekonomi: sürü hedefleri, çilek bloğu (5.–12. gün), gübre politikası (gübre ancak marjinal hasat değeri satış
  fiyatını aşıyorsa kullanılır — motor modeliyle kesin hesap).
* **Kapı G2 → v2.1 canlıya** (dmitrii slotunun yerine; v2.0/v2.1 eş zamanlı A/B başlar).

**Gün 4 — 26 Eylül: Pazar v2 — projeksiyon ve yarış**
* Rakip satış çıkarımı (kamu verisinden kesin: Δenvanter + kasaba tüketimi − bizim satış).
* Mal başına fiyat projeksiyonu; sat/bekle kararı; kendi lockstep simülasyonumuzla kuyruk sırası.
* **Kapı G3 denemesi → v2.2.**

**Gün 5 — 27 Eylül: Niş portföy + parametre araması**
* T5: arz-talep projeksiyonuyla ekim karışımı (domates/yumurta/havuç kararları, rakibin görünen arzına göre).
* Gece: θ parametre araması (kapalı döngü, panel, ayrılmış seed'lerle doğrulama).
* **v2.3.**

**Gün 6 — 28 Eylül: Sağlamlık + canlı düzeltmeler**
* Bütün dükkân çekilişleri, iki koltuk, determinizm (sıralı iterasyon), zaman bütçesi (≤%30 kullanım), hata
  toleransı (her katman kendi istisnasını yutar, tur asla kaybedilmez).
* Canlı analiz #3–4'ün en büyük sızıntıları. **v2.4.**

**Gün 7 — 29 Eylül: Son ayar + karar kapısı**
* Son 48 saatin canlı verisiyle final aday ikilisi. Gönderim-öncesi 6 kapı (`presubmit_check.py`).
* **Karar kapısı (kullanıcı):** final iki slot = kendi ajanımızın en iyi iki *farklı* sürümü.

**30 Eylül: Final.** 12:00 UTC'ye kadar son gönderimler; akşam yalnızca doğrulama bölümlerini izleme.

---

## 8. Canlı analiz döngüsü (her sabah, ~45 dk)

1. **Veri:** `our_live_episodes.py <v(n-1)> <v(n)>` → `fetch_compact.py` (OneDrive dışı dizine).
2. **Kesin döküm:** `ledger_batch.py` → `margin_decomp.py` (kaybın kalemleri) + `team_profiles.py`
   (tarla/sürü/arazi/fiyat profili) + `farm_kpi.py` (yürütme KPI'ları).
3. **Eş zamanlı A/B:** v(n) ile v(n−1) yalnızca **ortak rakipler ve eşleşen bant** üzerinden karşılaştırılır
   (zamanlar arası karşılaştırma geçersiz — step16 §7).
4. **Sızıntı listesi:** kayıpların dolar etkisine göre sıralı ilk 3 neden (ör. "sürü 10. günde 8 hayvanda
   kalıyor → süt −$4k"; "çilek rakipten 1 tur sonra satılıyor → −$300").
5. **Düzeltme → kapılar:** birim testi → solo G0 → düello paneli → (uygunsa) koltuk-tekrar.
6. **Gönderim:** gerilemiyorsa yeni sürüm; günlüğe kayıt (`docs/project_log.md`).

Her gün sonunda `docs/state.md` güncellenir; her sürümün ne değiştirdiği ve ölçülen etkisi günlüğe yazılır.

---

## 9. Kapsam merdiveni (zaman daralırsa neyin korunacağı)

| öncelik | içerik | sürüm |
|---|---|---|
| **MUTLAKA** | motor-kesin koruma; ekip zamanlayıcı (sulama/hasat/besleme/bakım/toplama/ekim/yerleştirme/yapı); sürü-önce açılış; dolu tarla; 2–3 bölge; sürekli satış; iş yükünden işçi; tasfiye | v2.0 |
| **GEREKLİ** | hasat yaşı; gübre politikası; çilek bloğu; buğday arz planı; rakip satış çıkarımı; fiyat projeksiyonu | v2.1–2.2 |
| **İYİ OLUR** | yarış rezervasyonu + kuyruk sırası; niş portföy (domates); parametre araması; 4. bölge değerlendirmesi | v2.3+ |

---

## 10. Riskler ve önlemler

| risk | olasılık | önlem |
|---|---|---|
| Ekip zamanlayıcı hataları (bitki ölümü, kilitlenme) | yüksek | motor-kesin koruma, birim testleri, KPI telemetrisi, önce basit sonra akıllı |
| Nakit çukuru (v1'in çöküşü) | orta | açılış bütçe planı: her alım, önümüzdeki 24 turun zorunlu giderlerinden sonra kalan nakitle sınırlı |
| Zaman aşımı (1 sn/tur, 1.6 vCPU) | düşük | tur başına bütçe ölçümü; ağır hesaplar günde bir (0. saat); arama yok ya da sınırlı |
| Determinizm kaybı | düşük | sıralı sözlük/küme iterasyonu, rastgelelik yok |
| Takvim | yüksek | kapsam merdiveni; her gün gönderilebilir bir sürüm |
| Tezgaha aşırı uyum | orta | kapalı döngü panel + ayrılmış seed'ler + canlı A/B |
| Canlı derecelendirme oynaklığı (yerleşme-sonra-düşüş) | kesin | yalnızca eş zamanlı ikili ve ortak rakipler karşılaştırılır |

---

## 11. Beklentiler (dürüst)

| sonuç (30 Eylül itibarıyla, kendi ajanımızla) | olasılık |
|---|---:|
| G1 — canlıya çıkan, güvenli, kendi ajanımız | ~%90 |
| G2 — eski public dalgayla yarışır (~2000–2200) | ~%60 |
| G3 — public soyla başa baş (~2300–2450) | ~%30 |
| G4 — public zirveye yakın (~2600+) | ~%10 |
| Top-10 | ≤%1 |

**Neden yine de doğru yol:** (a) sıralama bize ait olur; (b) kapalı döngü ajan, kalabalığın tavanıyla
sınırlı değildir — 7 günde değilse bile doğru yöndedir; (c) motor-kesin model, kesin döküm, canlıyı birebir
üreten tezgah ve kapalı döngü düello, herhangi bir Kaggle simülasyon yarışmasına taşınabilir bir çerçevedir.

---

## 12. 30 Eylül sonrası

* **1–15 Ekim değerlendirme penceresi:** final iki sürümümüz yüzlerce maç oynar; her gün indirip kesin
  analizle final raporu hazırlarız (ne işe yaradı, ne yaramadı, dolar bazında).
* **Nihai rapor / portföy:** "Kendi tarım ajanımı nasıl kurdum ve canlı maç analiziyle nasıl geliştirdim" —
  mimari, ölçüm altyapısı, T1–T6 tezlerinin sonuçları. İsteğe bağlı olarak yarışma sonrası public notebook.
* **Kod tabanı:** `agent2/` + `tools/` bir yeniden kullanılabilir çerçeve olarak belgelenir.

---

## 13. Bu plan neyle çürütülür (erken uyarılar)

* **Gün 2 sonunda G0 geçilmediyse** (ekip zamanlayıcı güvenli değil): kapsam merdiveninin yalnızca MUTLAKA
  satırına odaklanılır; strateji işleri ertelenir.
* **Gün 3 sonunda banka düelloda <$40k ise:** sorun ekonomi/yürütmededir, pazar değil — Gün 4'ün pazar işi
  ekonomiye kaydırılır.
* **v(n), v(n−1)'e karşı canlıda ortak rakiplerde geriliyorsa:** tezgah bu değişikliği temsil etmiyor demektir;
  değişiklik geri alınır ve tezgah o boyutta düzeltilir.
