"""Tek dosyalik, cevrimdisi rapor -> rapor.html"""
from pathlib import Path
from _govde import govde
K = Path(__file__).resolve().parents[1]; css = (K / "kod" / "stil.css").read_text(encoding="utf8")
g = govde("tr")
html = f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Otomatik Veri Kalitesi ve İzleme — İBB toplu taşıma verisi</title><style>{css}</style></head><body>
<header class="ust"><div class="ic"><p class="etiket">Python · Veri kalitesi · İBB açık veri</p><h1>Otomatik Veri Kalitesi ve İzleme</h1>
<p>Altmış dosya, on kural ve bilerek bozulan veri. Özgür Nurettin Öztürk · 19 Aralık 2026</p></div></header>
<main>{g}</main>
<footer>Veri: İBB Açık Veri Portalı, <em>Hourly Public Transport Data Set</em> (BELBİM) (İBB Açık Veri Lisansı). Bu rapor <code>kod/01_akis_ozet.py → 05_rapor.py</code> ile yeniden üretilir.</footer></body></html>'''
(K / "rapor.html").write_text(html, encoding="utf8"); print(len(html))
