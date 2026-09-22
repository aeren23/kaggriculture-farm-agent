# Agent v2 (TOPRAK) — Teknik Tasarım

**Yazıldı:** 2026-09-23 · **Strateji ve takvim:** `docs/plans-2/step18-own-agent-strategy.md`
**Paket:** `agent2/` · **Gönderim:** `build/toprak_vX.tar.gz` (kökte `main.py` → `agent2` import eder)
**v1 ile ilişki:** v1 (`main.py` + `agent/`) değiştirilmez; v2 ayrı pakettir. v1'den yalnızca doğrulanmış
parçalar kopyalanıp uyarlanır (sabitler, koruma kontrolleri, testler).

---

## 1. Tasarım ilkeleri

1. **Kapalı döngü.** Her tur gözlemden karar; kayıtlı eylem bandı yok. Hafıza yalnızca gözlemden türetilebilen
   ya da kendi emirlerimizden gelen bilgi tutar.
2. **Motor-kesin.** Fizibilite ve değer hesapları motorun kendi formülleriyle yapılır. Her birim eylemi
   gönderilmeden önce modelde uygulanır; motor onu sessizce yok sayacaksa PASS'e çevrilir ve sayılır.
3. **Ekonomi önce.** Nakit atıl bırakılmaz; ama önümüzdeki 24 turun zorunlu giderleri (tohum, buğday yemi,
   işçi) her zaman ayrılır — v1'in nakit çukurunu önleyen kural.
4. **Deterministik.** Sıralı iterasyon, rastgelelik yok; aynı gözlem → aynı eylem (koltuk-tekrar tezgahı
   ancak böyle birebir çalışır).
5. **Asla tur kaybetme.** Her katman kendi istisnasını yakalar; en kötü durumda güvenli bir eylem döner.
6. **Ölçülebilir.** Her karar telemetriye yazılır; KPI'lar bölüm sonunda üretilir.

---

## 2. Motor kuralları kontrol listesi (1.32.7 — kaynak: `kaggriculture.py`)

Tasarımın her parçası bu listeye göre doğrulanır. Doküman ile motor çelişirse motor kazanır.

**Tahta ve hareket**
* 10×10; NW ücretsiz, sonra NE $1.000 → SW $2.000 → SE $4.000 (`LAND_ORDER`).
* Bölme erişim karoları (4,4) (5,4) (4,5) (5,5). DROP / PICKUP / bölmeye PLACE yalnızca bu karolarda.
* Hareket 4 yön, çarpışma yok, kilitli karoya girilebilir; karo işlemleri kilitli karoda boşa gider.
* Çiftçi her gün sonunda (4,4)'e döner. İşçiler pazar aşamasında HIRE ile gelir (bir sonraki turdan itibaren
  hareket eder), en az dolu bölme karosunda doğar, gün sonunda kaybolur; envanterleri bölmeye boşaltılır
  (kapasite aşımı kaybolur).

**Bitkiler**
* PLANT boş (None) karoya, tohum `private.seeds`'ten. **Atomik kural:** bir turdaki bir ürün için PLANT
  talebi eldeki tohumu 1 bile aşarsa o ürünün o turdaki **bütün** ekimleri iptal edilir.
* `consecutive_unwatered` ekim günü 1 başlar → **ekim günü sulanmalı**; gün sonunda sulanmamışsa +1, ≥2 → WEED.
* Tek seferlik (buğday/havuç/kavun): `yield_units=1` ile başlar; **pencere içindeki her sulama +1 (gübreliyse
  +2)**, `max_yield` ile sınırlı; pencere = yaş ∈ [⌈max_yield_day/2⌉, max_yield_day]. Hasat yaş ≥
  `first_yield_day`. `max_lifespan_step = (ekim_günü + max_yield_day + 1)·24` sonrası her 2 adımda −1 verim → 0'da WEED.
  Motor testi: buğday 2./4. yaşta 2/4 birim; havuç 3. yaşta 3; kavun 10. yaşta 6.
* Süregelen (domates/çilek): `first_yield_day`'den sonra her `interval` günde bir üretim (+1, gübreli ve sulanmış
  günde +2), toplam `max_yield` üretim (4); son üretimden sonra çürüme.
* FERTILIZE: envanterden 1 gübre, `fertilized_until_day = gün+2`.

**Hayvanlar**
* BUY_ANIMAL hayvanı **bölmeye** koyar (kapasite 100'e sayılır) → PICKUP → yapının üstünde PLACE
  (inek/koyun → PASTURE, kaz → COOP). Yapı: boş karoda BUILD_PASTURE / BUILD_COOP.
* FEED: birimin **envanterindeki** 1 buğday (bölmedeki sayılmaz). Gün sonunda beslenmemiş ardışık ≥2 → kaçar.
  Yerleştirildiği gün sayılmaz.
* Üretim: yerleştirmeden `first_yield_day` sonra (kaz 4, koyun 6, **inek 8**) her `interval` günde (1/3/2)
  +1 + bekleyen bakım bonusu (yalnız beslenmiş üretim gününde), `max_held` (4/6/6) ile sınırlı.
  Bakım + besleme aynı gün → bekleyen bonus +1.
* **Gübre: her hayvan her gün sonunda `fertilizer_available=True`** → COLLECT_FERTILIZER ile +1. İneğin sütü
  8. günde başlasa da gübresi ilk günden gelir — açılışta sürünün değeri buradan.

**Pazar**
* Tur başına en fazla 10 emir; kuyruk sıra sıra, her sırada iki oyuncunun emri **birim birim eş zamanlı**
  (aynı fiyat); HIRE / BUY_LAND atomik. Önceki sıradaki satış, sonraki sıradaki satıştan önce ve daha yüksek
  fiyatla gerçekleşir.
* SELL yalnız bölmeden; $1 fiyatla satış envanteri artırmaz. BUY_PRODUCT yalnız WHEAT/FERTILIZER, alış sonrası
  envanterden fiyatlanır. BUY_SEED sabit fiyat.
* Fiyat = `base ± amp·f(|envanter − I0|)` (I0=10.000), taban $1; mal başına eğri `MARKET_PARAMS`.
* Kasaba: 3., 6., …, 24. günlerde bir dükkân (yerine koymalı çekiliş, en fazla 8); her dükkân 4 adımda bir her
  malından 1 (tek mallı dükkân 2) tüketir; merkez 24 adımda bir gübre hariç her maldan 1.
* İşçi maliyeti: o gün önceden alınanlara göre fib (1,1,2,3,5,8,13,21,34,55,89…).
* Ödül = son para; satılmamış stok 0 değer.

---

## 3. Paket yapısı

    agent2/
      __init__.py
      engine.py      L0  motor formülleri: import (kaggle_environments) ya da gömülü kopya; fiyat, verim yolu,
                         hayvan üretimi, lockstep pazar simülasyonu, kasaba tüketimi, işçi maliyeti
      state.py       L1  gözlem ayrıştırma → World; Memory (rakip satış çıkarımı, emir geçmişi, plan durumu)
      strategy.py    L2  SeasonPlan(θ): arazi günleri, sürü hedefleri zaman çizelgesi, ürün karışımı, kesimler
      board.py       L3  karo tahsisi: hangi boş karoya ne; yeniden ekim; hasat yaşı; yapı yerleri
      crew.py        L4  görev üretimi, atama, hareket; iş yükü → işçi talebi
      market.py      L5  satış/alış/işe alım/arazi emirleri; projeksiyon; kuyruk sırası
      guard.py       L6  eylem ön-doğrulama (motor modeli), PASS'e çevirme, sayaç
      telemetry.py   L7  KPI sayaçları, karar kaydı
      params.py          θ varsayılanları (tek yerde; kural 4: sihirli sayı yok)
    main.py (paket kökü)  agent(obs, config) → agent2.decide(obs, config)

**Bağımlılık yönü tek yönlü:** main → decide → (strategy, board, crew, market) → (state, engine, guard, params).
Yalnız `state.py` ham gözleme dokunur (CLAUDE.md kural 2).

---

## 4. Tur akışı

    decide(obs):
      world  = state.parse(obs, memory)                # L1
      memory.update(world)                             # rakip satışları, gün başı işleri
      if world.hour == 0 or plan is stale:
          plan   = strategy.day_plan(world, memory)    # L2: bugünkü hedefler (arazi, sürü, ekim kotası)
          layout = board.assign(world, plan)           # L3: bugünkü karo planı (ekim/yapı/hasat hedefleri)
          demand = crew.workload(world, layout)        # iş yükü → işçi talebi
      tasks  = crew.tasks(world, layout, memory)       # L4: son teslimli görevler
      units  = crew.assign_and_step(world, tasks)      # her birim: eylem ya da hedefe bir adım
      units  = guard.validate_units(world, units)      # L6
      orders = market.orders(world, plan, units, demand, memory)   # L5 (units'in bölme etkisi projekte edilir)
      orders = guard.validate_market(world, orders)
      telemetry.log(...)
      return {"farmer": units[0], "hands": units[1:], "market": orders}

**Zaman bütçesi:** hedef tur başına ≤50 ms (limit 1.000 ms, 1.6 vCPU); gün başı (0. saat) planlaması ≤300 ms.

---

## 5. L2 — Strateji: sezon planı (θ)

Sezon planı sabit bir bant değil, **hedef fonksiyonlarıdır**: `hedef(gün, durum)`. Başlangıç θ değerleri
ölçülmüş güçlü ajan profillerinden (step17 §2, dmitrii açılışı) türetilir; sonra kapalı döngü aramayla
ayarlanır.

| parametre | başlangıç | not |
|---|---|---|
| açılış (0. gün) | 2 inek + 2 koyun, 8 buğday + 12 kavun, işçi ~5 | sürü önce; gübre 1. günden |
| sürü hedefi (10. gün) | inek 8–9, koyun 4–5, kaz 2–3 | beslenebilirlik kapısıyla (buğday arzı) |
| arazi | NE ~6. gün, SW ~9–11. gün, SE yok | nakit koşullu, 24 tur zorunlu gider ayrıldıktan sonra |
| çilek bloğu | 5.–12. gün arası ~24–33 karo | gübreli: üretim başına +2 |
| buğday | yem ihtiyacı + satış; hasat 4. yaşta | sürü × 1/gün + stok |
| kavun | ~12 karo, erken; 10. yaşta hasat | yalnız merkez tüketir: sınırlı ödül |
| havuç / domates | projeksiyon kararı (T5) | rakibin görünen arzına ve dükkânlara göre |
| sezon sonu kesimi | ürün, olgunlaşıp 29. günde satılamayacaksa ekilmez | `first_yield_day` kuralı |

**Bütçe kuralı (nakit çukuru önlemi):** her alım kararı `nakit − rezerv(24 tur)` ile sınırlıdır;
rezerv = bugünkü/yarınki ekim tohumları + yem açığı × buğday fiyatı + işçi maliyeti.

---

## 6. L3 — Tarla planlayıcı

* **Doluluk hedefi:** açık her karo, bir sonraki 1–2 turda ekim/yapı hedefiyle işaretlenir. Hedef: 6. günden
  itibaren boş karo ≤2.
* **Karo seçimi:** bölmeye yakın karolar sık ziyaret gerektiren işlere (hayvanlar: günlük besleme/bakım/toplama)
  ayrılır; uzak karolar tek seferlik ürünlere. Kümelenme: aynı ürün bitişik → sulama turu kısa.
* **Hasat yaşı:** tek seferlik ürün, en yüksek verime ulaştığı yaşta (buğday 4, havuç 3, kavun 10–12) ama
  çürüme başlamadan hasat edilir; erken hasat ancak karo acil gerekiyorsa (değer karşılaştırması).
* **Gübre politikası:** bir gübre, `Δverim × projekte fiyat > gübrenin satış fiyatı + işçilik` ise kullanılır —
  verim yolu motor modeliyle hesaplanır (çilek/domates üretim günleri, buğday penceresi).
* **Yeniden ekim:** hasatla boşalan karo aynı gün yeniden ekilir (ekim günü sulama kuralıyla birlikte).

---

## 7. L4 — Ekip zamanlayıcı (en kritik parça)

**Görev modeli:** `Task(kind, tile, deadline_step, value, needs)`
* `WATER` (bugün bitmeli; ekim günü de dahil), `HARVEST` (optimal yaş penceresi), `FEED` (bugün; birim
  envanterinde buğday gerektirir → önce `PICKUP WHEAT` alt görevi), `CARE`, `COLLECT_FERTILIZER`,
  `HARVEST_ANIMAL` (`max_held`'e yaklaşınca öncelik artar), `PLANT` (tohum rezervi), `BUILD_*`,
  `PLACE_ANIMAL` (önce bölmeden PICKUP), `DIG` (ot), `DELIVER` (aynı gün satılacak ürünü bölmeye bırak),
  `FERTILIZE`.
* **Öncelik sınıfları:** P0 bugünkü son sulama/besleme (ölüm riski) › P1 hayvan hasadı `max_held`'e yakın ›
  P2 olgun hasat › P3 ekim (boş karo maliyeti) › P4 bakım/gübre toplama › P5 yapı/yerleştirme › P6 teslim.

**Atama (her tur):**
1. Her birim için geçerli görevlerin maliyeti: `yürüme_mesafesi + ek_adım − değer·ağırlık`, son teslim
   yaklaştıkça ceza.
2. Açgözlü eşleme (öncelik sırasıyla, en ucuz birim-görev çiftleri), **rezervasyon** ile aynı görevi iki birim
   almaz. Birim hedefe varmışsa eylemi yapar, değilse bir adım yürür (Manhattan; x sonra y).
3. **Yakınlık kümeleri:** bir birim bir karodaki işi bitirince komşu karodaki aynı türden işe geçer
   (sulama/toplama turları) — v1'in yürüme israfını azaltır.
4. **Buğday lojistiği:** besleme turundan önce birim bölmeden yeterli buğdayı PICKUP eder (sürü büyüklüğüne
   göre), fazlasını gün sonu otomatik boşaltma bölmeye geri koyar.

**İş yükü modeli → işçi talebi:** gün başında zorunlu işlerin (sulama, besleme+buğday alma, bakım, toplama,
hasat, ekim) toplam eylem sayısı + tahmini yürüme ≈ gereken birim-tur; işçi sayısı = ⌈toplam / 24⌉ − 1,
marjinal fib maliyeti marjinal değeri aşmayana kadar (tipik 9–12).

**Doğrulanacak KPI'lar:** kaçırılan sulama 0, beslenmemiş hayvan 0, üretken pay ≥%40, PASS ≤%15.

---

## 8. L5 — Pazar

**v1 (Gün 2):**
* **Satış:** her turda projekte bölme stoğunun (bu turun DROP/teslim etkisiyle) satılabilir kısmı; bölme
  kapasitesi %80'i aşarsa zorunlu satış; son 2 gün tam tasfiye (en yüksek değerli mallar önce, erken sıra).
* **Tohum:** tam olarak bu turun PLANT sayısı kadar (+1 tampon değil — atomik kuralı PLANT sayısıyla birebir
  eşleştirerek güvence altına al; tampon gerekiyorsa bir sonraki turun ekimi için).
* **Buğday:** yem açığı (sürü × gün − stok − beklenen hasat) varsa takviye alış.
* **Hayvan / arazi / işçi:** strateji hedeflerine göre, bütçe kuralıyla.

**v2 (Gün 4):**
* **Rakip satış çıkarımı (kesin):** `rakip_satış[g] = envanter'[g] − envanter[g] + kasaba_tüketimi[g] −
  bizim_satış[g]` ($1 üstünde kesin).
* **Fiyat projeksiyonu:** her mal için önümüzdeki H turda envanter = şimdiki − talep (dükkânlar + merkez)
  + bizim plan + rakip tahmini (görünen olgunlaşan bitkiler ve sürüsü × üretim hızı, gözlenen satış gecikmesi).
* **Sat/bekle:** şimdiki birim fiyat ≥ H tur sonraki beklenen fiyat (rakip satış riskiyle) ise sat; yoksa
  bekle (kapasite ve son gün kısıtlarıyla).
* **Kuyruk sırası:** kendi lockstep simülasyonumuzla, rakibin olası listesine karşı satış emirlerinin sırası.
  Alış/işe alım emirleri, finansmanı sağlayan satışlardan önce konmaz.

**v3 (Gün 5, T5 niş):** her mal için "karo-gün başına projekte değer" → boşalan karoya en yüksek değerli ürün;
domates kararı talep/arz projeksiyonuyla (rakip domates ekiyorsa değer düşer).

---

## 9. L6 — Koruma

`guard.validate_units` her birim eylemini motorun `_apply_unit_action` mantığının bir kopyasıyla (ya da import
edilen fonksiyonla, derin kopya üzerinde) sınar: karo türü, konum, envanter, tohum, bölme kapasitesi, olgunluk,
kilitli karo. Etkisiz olacak eylem → `PASS`, `telemetry.noop[op] += 1`. Atomik PLANT: turdaki PLANT sayısı
ürün başına tohumu aşarsa fazlası PASS'e çevrilir (hepsinin iptal edilmesi yerine).

---

## 10. Test ve doğrulama

| seviye | araç | ölçüt |
|---|---|---|
| birim | `tests/test_agent2_*.py` | her görev türü için motor üzerinde senaryo testi (ekim günü sulama, besleme için buğday alma, atomik PLANT, hayvan yerleştirme, hasat yaşı, bütçe kuralı) |
| solo | `pass` rakibe karşı 8 seed | G0: 0 kayıp, ≤5 no-op, zaman bütçesi |
| kapalı döngü | `duel_fast.py` panel | G1–G4 (strateji dokümanı §6) |
| canlı tekrar | `seat_replay.py` (rakip üretimi ≥%98 olan maçlarda) | ikincil |
| canlı | eş zamanlı v(n−1)/v(n), ortak rakipler | nihai hakem |
| gönderim | `presubmit_check.py` | 6/6 |

**Deterministiklik testi:** aynı seed'de iki çalıştırma birebir aynı eylem akışını üretmeli; koltuk-tekrar
tezgahında kendi canlı maçlarımızı %100 yeniden üretmeli.

---

## 11. Parametre araması (Gün 5+)

θ vektörü (arazi günleri, sürü hedefleri, çilek bloğu, hasat yaşları, işçi tavanı, satış eşikleri) için
kapalı döngü panelde rastgele arama / CMA-ES; her aday 16–32 bölüm; kazanan **ayrılmış seed'lerde** yeniden
ölçülür (step16 dersi: örneklem içi 8W-0L, dışarıda +$0 olabilir). Değerlendirme hızı: ~12 sn/bölüm,
8 işçi → ~40 bölüm/dk.

---

## 12. Kaynaklar

* Motor: `kaggle_environments/envs/kaggriculture/kaggriculture.py` (1.32.7).
* Ölçümler: step17 (canlı tezgah, düello, public sıralama), bu doküman §2 (motor testleri).
* Profil hedefleri: dmitrii canlı tezgah medyanları (strateji dokümanı §1), 09-21 üst bant profilleri.
* Fikir atıfları: domates gelir kapısı (shiiin9, public) → bizde genel arz-talep projeksiyonu; kuyruk sırası
  lockstep optimizasyonu (shiiin9 "Layer D") → bizde kendi lockstep simülasyonumuz.
