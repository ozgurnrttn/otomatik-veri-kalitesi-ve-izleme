# Otomatik Veri Kalitesi ve İzleme

İBB Açık Veri Portalı'ndaki saatlik toplu taşıma verisinin 60 aylık kaynağının hepsini (yaklaşık 69 GB, 702 milyon satır) indirip her aya aynı otomatik kalite kontrollerini uygulayan, günlük hacimde anomali arayan ve dedektörleri **bilerek bozulmuş veriyle** sınayan bir veri kalitesi hattı.
Site sayfası: https://ozgurnurettinozturk.com/otomatik-veri-kalitesi-ve-izleme

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | Veri hatları bozulduğunda çoğu zaman hata vermez: dosya gelir, pano dolar, yalnızca rakamlar yanlıştır. Bu sessiz hataları otomatik yakalamak. |
| **Yaklaşım** | İBB'nin saatlik toplu taşıma verisinin 60 aylık dosyasının hepsini (702 milyon satır) indirip her aya on otomatik kural ve takvimi bilen bir z-skoru uyguladım; dedektörü veriyi bilerek bozarak sınadım. |
| **Bulgu** | Altmış dosyanın ikisi boş, üçü yarım, biri yanlış adlı, biri katalogda yanlış boyutta; hiçbiri hata mesajı üretmiyor. Takvimi bilen dedektör yanlış alarmı yarıya indirdi; büyük hatalar neredeyse hep, küçük kayıplar çoğu zaman yakalanıyor. |
| **Önerilen aksiyon** | Her yeni aylık dosya panoya girmeden önce aynı kurallardan geçirilmeli; alarm eşiği takvime göre ayarlanmalı ve dedektörün başarısı düzenli olarak bilinen hatalar eklenerek ölçülmeli. |
<!-- /ozet -->

## Ne yapıyor?

1. **İndirme ve özet** (`01_akis_ozet.py`): kaynak listesi CKAN API'den; her dosya `curl` ile indirilir ve boyutu `Content-Length` ile doğrulanır (Python'un `urllib` akışı dosyaları ~224 MB'ta hata vermeden kesiyordu). PyArrow ile 64 MB'lık parçalar halinde okunur; günlük, saatlik ve hat bazında özet ve aylık kalite raporu yazılır, ham dosya silinir.
2. **Kurallar ve puan** (`02_kalite.py`): katalog, yapı ve içerik katmanlarında on kural; ağırlıklı aylık kalite puanı.
3. **Günlük anomali dedektörü**: aynı haftagününün önceki 8 haftasına göre sağlam z-skoru (toplam ve ulaşım türü bazında) ve kategori kombinasyonu kontrolü. İkinci sürüm resmî tatil ve bayram takvimini bilir ve geçen yılın aynı dönemiyle de karşılaştırır.
4. **Hata ekleme deneyi**: 49 eksiksiz ayın günlük özetlerine rastgele günlerde yedi tür bilinen hata eklenir (eksik gün, çift yükleme, ×10 birim hatası, bir türün o gün gelmemesi, kategori adı değişimi, %30 ve %15 kayıt kaybı); yakalama ve yanlış alarm oranı ölçülür.
5. **Grafik ve rapor** (`03_grafik.py`, `05_rapor.py`): tek dosyalık, çevrimdışı `rapor.html`.

`04_tekrar_incele.py`, birebir tekrar eden satırları tek bir ham dosyada inceler.

## Bulgular

- Kasım 2024 dosyası ve "Aralık 2024" adlı kaynak (dosya adı 202512) yalnızca başlık satırı içeriyor.
- Ağustos, Eylül ve Ekim 2024 yarım: günlerin çoğunda yalnızca 00 saati var (Ağustos'ta 31 günün 24'ü); Ekim 18'inde bitiyor.
- Ekim 2021'in katalog boyutu 41,5 MB, dosya 1,19 GB.
- Ürün türü boş gelen satırların payı Ocak–Şubat 2023 ve Haziran 2024'te %0,5'ten %5,5–8'e çıkıyor.
- Satırların %6–11'i birebir tekrar, ama geçişlerin yalnızca %1,3'ü (Şubat 2024). Büyük olasılıkla yayımlanmayan bir sütuna göre özetleme; hata olduğu kesin değil.

| Eklenen hata | İlk sürüm | Takvimi bilen sürüm |
|---|---|---|
| Eksik gün / kategori adı değişimi / türün o gün gelmemesi | %100 | %100 |
| Birim hatası (×10) | %99 | %94 |
| Bir günün iki kez yüklenmesi | %96 | %87 |
| Bir günde %30 kayıt kaybı | %59 | %46 |
| Bir günde %15 kayıt kaybı | %24 | %21 |
| **Yanlış alarm, olağan dönem (gün)** | **%14** | **%7** |

## Çalıştırma

```bash
pip install -r requirements.txt
cd kod
python 01_akis_ozet.py   # ~69 GB indirir, veri/ozet/ yazar (ham dosyalar IBB_TMP ya da sistem geçici klasöründe tutulup silinir; curl gerekir)
python 02_kalite.py      # cikti/kalite.json, aylik.csv, gunluk.csv
python 03_grafik.py      # cikti/grafik.json
python 05_rapor.py       # rapor.html
```

Özetler depoda olduğu için 1. adım atlanabilir; 2–5 birkaç dakikada çalışır. Deney sabit tohumla çalışır.

## Sınırlar

Kurallar verinin iç tutarlılığına bakar; bütün aylar aynı biçimde eksik sayılsaydı görülmezdi. Deney günlük özetler üzerinde. Eşikler (z > 4, tür bazında 6; PSI > 0,1) elle seçildi.

Veri: İBB Açık Veri Portalı (İBB Açık Veri Lisansı). Ayrıntı: [VERI.md](VERI.md).
