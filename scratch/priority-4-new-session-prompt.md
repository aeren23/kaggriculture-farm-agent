CLAUDE.md'yi oku ve projenin kurallarını uygula. Bu session'ın görevi:
**Priority 4 (satış zamanlaması / sell timing optimization) için kaliteli bir uygulama
planı oluşturmak ve `docs/plans/priority-4/` altına kaydetmek.**

**Sadece plan yaz — kod değiştirme, implement etme.** Plan, docs/plans/priority-2-*
ve docs/plans/priority-3/opening-sequence.md dosyalarındaki formatı ve titizliği takip
etmeli (workstream'lere bölünmüş, her birinin GO/NO-GO kriteri yazılı, rule 7'ye göre
konfigürasyon belirtilmiş, kanıt zincirine dayalı).

## Önce doğrula, sonra planla — bu proje bunu zor yoldan öğrendi

Priority 3 için plan yazılmaya başlandığında, önceliğin "%80'inin zaten kapalı" olduğu
ortaya çıktı — crew ramp 2026-08-15'te zaten ölçülüp reddedilmişti, arazi ertelemesinin
büyük kısmı W2d ile zaten çözülmüştü. Eğer bu önce kontrol edilmeseydi, zaten cevabı
olan sorular yeniden ölçülerek zaman kaybedilecekti. **Priority 4 için de aynı disiplini
uygula: plan yazmadan önce, önceliğin premise'lerinin (satış zamanlamasının gerçekten
para kaybettirdiği, shop-cycle hizalamasının gerçekten işe yaradığı vb.) zaten ölçülüp
ölçülmediğini kontrol et.**

Kontrol etmen gereken yerler (bunlar önceki oturumlarda satış zamanlamasına değinen ama
onu doğrudan test etmemiş dosyalar — hepsini oku, hiçbirini varsayma):
- `docs/research/competitor-strategy-analysis.md` — "sell-timing" ve "volume" geçen
  bölümler
- `docs/research/strategy-analysis-critique.md` — "sell-timing" geçen bölümler (§2.3
  ve civarı)
- `docs/research/simulation-results-feed-gate.md` — satışla ilgili herhangi bir yan bulgu
- `agent/routing.py`'deki `_sell_orders` fonksiyonunun **mevcut halini** oku — zaten ne
  yapıyor, `sell_floor` mekanizması ne işe yarıyor, W2d/W2g sırasında buraya dokunulmuş mu

Eğer bu dosyalarda satış zamanlamasının zaten ölçülüp reddedildiğine veya kısmen
uygulandığına dair bir iz bulursan (Priority 3'teki crew ramp gibi), planı buna göre
küçült — tekrar ölçme, sadece kaydı düzelt ve gerçekten açık kalan kısmı planla.

## Bilmen gereken proje durumu (ama körü körüne güvenme — `docs/state.md`'den doğrula)

- `master` branch, commit `4b899e2` civarında (branch geçmişi için `git log --oneline -15`
  çalıştır). Priority 1 shipped (~$750 etki), **Priority 2 (çilek) NO-GO ve kapalı**,
  **Priority 3 (arazi/ekip) NO-GO ve kapalı** — ikisi de hiçbir kod göndermeden kapandı.
  Baseline şu an: `pass` $68,221 (sd $4,874), `mirror` $49,834 (sd $3,311, worst $43,898),
  sağlık 0/0. Bu proje artık `master`'ın kendi canlı submission'ından (`$70,915`/`$49,212`,
  ama sd $14,132 ile 3/8 seed'de çöken) daha tutarlı.
- **Değişmez kural, W2g'de öğrenildi:** hiçbir zaman ortalamaya (mean) bakarak karar
  verme. Her ölçüm mean + sd + worst-seed birlikte raporlanmalı — `master`'ın kendi
  mirror ortalaması daha yüksekti ama 3/8 seed'de ~$31k'ya çöküyordu, bu ancak dağılıma
  bakılınca görüldü.
- **Rule 9 (ölçek yanılgısı) bu projede beş kereden fazla tekrarlandı** — bir konfigürasyonda
  ölçülen bir rakamın başka bir konfigürasyonda geçerli olduğunu varsaymak. Priority 4
  için de aynı tuzağa dikkat: "top agents shop-cycle'a hizalıyor" iddiası muhtemelen
  belirli bir crop/fiyat rejiminde ölçülmüş olabilir, senin baseline'ında geçerli olmayabilir.
- **Sert kapı, asla gevşetilmez:** `plants_lost_unwatered == 0` ve `animals_lost_unfed == 0`.
  Bu proje boyunca üç kez gevşetilmeye çalışıldı, üçünde de geri alındı.

## Priority 4'ün ham tanımı (strategic_gap_analysis.md'den, doğrulanmamış varsayım olarak oku)

> **Problem:** Sürekli satış yapıyoruz. Üst düzey ajanlar satışları shop tüketim
> döngüleriyle hizalıyor (shop için her 4 tur, town center için her 24 tur).
> **Değişiklik:** `agent/routing.py`'deki `_sell_orders`'a satış-zamanlama mantığı ekle —
> kendi satışlarımızın fiyat çökmesine yol açmaması için premium malları ölçülü satmak.
> **Beklenen etki:** Orta düzey — kendi satışlarımızın neden olduğu fiyat aşınmasını azaltır.

Bu bir **hipotez**, ölçülmüş bir sonuç değil — Priority 2'nin orijinal "blocker" iddiaları
gibi (ikisi de ölçülünce yanlış çıktı). Plan, bu hipotezi doğrulanmadan gerçek kabul etmemeli.

## Planın içermesi gerekenler

1. **Motor gerçeğini oku, dokümana güvenme.** `TOWN_SHOP_SELL_INTERVAL=4`,
   `TOWN_CENTER_SELL_INTERVAL=24` iddiası `agent/constants.py`'de var — ama gerçek satış
   mekaniğinin nasıl işlediğini (`market_price`, `_town_consume`, sipariş kuyruğundaki
   SELL'lerin nasıl işlendiği) `kaggle_environments/envs/kaggriculture/kaggriculture.py`'den
   doğrula, CLAUDE.md'nin kendi kuralı gereği ("engine kazanır, dokümantasyon değil").
2. **Mevcut `_sell_orders`'ı analiz et** — zaten `sell_floor` ile bir fiyat tabanı
   uyguluyor mu, satış miktarını zaten kısıtlıyor mu? Sıfırdan mı başlanacak yoksa
   üzerine mi eklenecek?
3. **Ölçülebilir bir hipotez ve GO/NO-GO barı yaz** — Priority 3'teki gibi, ölçüm
   çalışmadan ÖNCE yazılı olarak sabitlenmiş bir kriter (rule 7 + W2g'nin dağılım şartı:
   mirror sd mevcut baseline'dan kötüleşmemeli, worst-seed düşmemeli).
4. **Ucuz/riski düşük bir ilk adım tanımla** (Priority 3'teki P3-0/P3-1 gibi) — büyük bir
   Layer B değişikliğine atlamadan önce, mevcut mekanizmalarla (varsa) test edilebilecek
   bir şey var mı kontrol et.
5. **8-seed + iki kol (mirror kararlı, pass rapor edilir) ölçüm planı**, `docs/research/`
   altına yeni bir script önerisiyle (mevcut sim script'lerinin desenini takip ederek —
   `docs/research/sim_priority3_*.py` dosyalarına bak, hepsi aynı planning-pass deseniyle
   yazılmış: `dataclasses.replace` ile `intent`'i sarmalayıp `agent/portfolio.py`'ye
   dokunmadan test ediyorlar).
6. **Kapanış listesi (rule 8)** — hangi dökümanların güncellenmesi gerektiği:
   `docs/state.md`, `docs/project_log.md`, `docs/research/strategic_gap_analysis.md`'nin
   Priority 4 girdisi. (`docs/project_plan.md`'nin Priority 2/3/4'ü hiç takip etmediğini
   zaten biliyoruz — aynı desen burada da geçerli, ama yine de kontrol et.)

## Son not

Kendi bulgularının ne kadarının "zaten biliniyor" ne kadarının gerçekten yeni olduğunu
net ayır. Eğer ölçüm sırasında kendi ölçtüğün rakamı beklenenden çok farklı bulursan
(rule 6: >2× sapma), durup açıkla — sonucu görmezden gelip devam etme.
