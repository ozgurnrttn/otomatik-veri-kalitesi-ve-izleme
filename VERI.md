# Veri

**Kaynak:** İstanbul Büyükşehir Belediyesi Açık Veri Portalı, *Hourly Public Transport Data Set* (yayımlayan: BELBİM).
https://data.ibb.gov.tr/dataset/hourly-public-transport-data-set
**Lisans:** İBB Açık Veri Lisansı — https://data.ibb.gov.tr/license

Portalda 60 aylık kaynak var (Ocak 2020 – Kasım 2024 ve "Aralık 2024" adlı bir kaynak). Ham dosyalar ayda 1–1,8 GB, toplam yaklaşık 69 GB; depoya konmadı. `kod/01_akis_ozet.py` kaynak listesini CKAN API'den okur, her ayı indirir, boyutunu sunucunun bildirdiği `Content-Length` ile doğrular, özetler ve ham dosyayı siler.

## Depodaki özetler (`veri/ozet/`)

| Dosya | İçerik |
|---|---|
| `_kaynaklar.json` | Kaynak listesi: ad, URL, katalog boyutu |
| `<ay>_kalite.json` | Satır sayısı, başlık, boş değer sayıları, tekrar satır sayısı, geçersiz değer sayıları, kategori sayımları, katalog ve gerçek boyut |
| `<ay>_gun.parquet` | Gün × ulaşım türü × yol tipi: geçiş, yolcu, satır |
| `<ay>_saat.parquet` | Gün × saat: geçiş |
| `<ay>_hat.parquet` | Ulaşım türü × yol tipi × hat: geçiş, gün sayısı |

## Sütunlar (ham veri)

`transition_date, transition_hour, transport_type_id, road_type, line, transfer_type, number_of_passage, number_of_passenger, product_kind, transaction_type_desc, town, line_name, station_poi_desc_cd`

`transport_type_id`: 1 = OTOYOL (karayolu), 2 = RAYLI, 3 = DENİZ.
