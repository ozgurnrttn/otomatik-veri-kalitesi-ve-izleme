"""Rapor ve site sayfasi icin ortak govde (TR / EN). Rakamlar cikti/*.json'dan."""
import json, pandas as pd
from pathlib import Path
K = Path(__file__).resolve().parents[1]
q = json.load(open(K / "cikti" / "kalite.json", encoding="utf8")); G = json.load(open(K / "cikti" / "grafik.json", encoding="utf8"))
ti = json.load(open(K / "cikti" / "tekrar_incele.json", encoding="utf8"))
A = pd.DataFrame(q["aylar"]).set_index("ay"); gun = pd.read_csv(K / "cikti" / "gunluk.csv", parse_dates=["tarih"]).set_index("tarih")
def tr(x, n=1): return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")
def en(x, n=1): return f"{x:,.{n}f}".replace("-", "−")
NS = int((A.satir > 0).sum()); SAT = A.satir.sum(); GEC = A.gecis.sum(); GB = A.boyut_gercek.sum() / 1e9
Y1, Y2 = q["yakalama"]["1"], q["yakalama"]["2"]; F1, F2 = q["yanlis_donem"]["1"], q["yanlis_donem"]["2"]
N100 = int((A.puan == 100).sum()); IHL = {k: int((~A[k]).sum()) for k in q["kural"]}
G8, G9, G10 = (A.loc[a] for a in ("202408", "202409", "202410"))
K21 = A.loc["202110"]; BOSU = {a: A.loc[a, "bos_urun"] for a in ("202212", "202301", "202302", "202406")}
OCAK, NIS = gun.loc["2020-01", "gecis"].mean(), gun.loc["2020-04", "gecis"].mean(); TEM24 = gun.loc["2024-07", "gecis"].mean(); AGU24 = gun.loc["2024-08", "gecis"].mean()
TK0, TK1 = A.tekrar_oran[A.satir > 0].iloc[:6].mean(), A.tekrar_oran[A.satir > 0].max()
AN1, AN2 = int(gun.anomali_v1.sum()), int(gun.anomali.sum())
def fig(b, svg): return f'<figure class="post-visual"><figcaption class="post-visual-title">{b}</figcaption><div class="vk-chart">{svg}</div></figure>'
def govde(dil):
    g = G[dil]; T = dil == "tr"; f = tr if T else en; p = (lambda x, n=0: "%" + tr(x * 100, n)) if T else (lambda x, n=0: en(x * 100, n) + "%")
    KR = {"tr": q["kural"], "en": {"k_katalog_boyut": "Catalogue size correct", "k_ad_ay": "Resource name matches file", "k_bos_degil": "File not empty",
          "k_sema": "Expected schema", "k_gun_tam": "All days present", "k_saat_tam": "24 hours every day", "k_tekrar": "Stable duplicate rate",
          "k_gecerli": "No invalid values", "k_kayma": "Stable category mix", "k_hat": "No large line loss"}}[dil]
    NE = {"tr": {"k_katalog_boyut": "Katalogdaki boyut, sunucunun bildirdiği dosya boyutuyla aynı", "k_ad_ay": "Kaynağın adındaki ay, dosya adındaki ayla aynı",
                 "k_bos_degil": "Dosyada en az bir veri satırı var", "k_sema": "13 sütun, beklenen ad ve sırada", "k_gun_tam": "Ayın her günü için kayıt var",
                 "k_saat_tam": "Her günün 24 saatinin hepsinde kayıt var", "k_tekrar": "Birebir tekrar oranı önceki üç ayın ortancasından 2 puandan fazla sapmıyor",
                 "k_gecerli": "Saat 0–23, tarih ayın içinde, sayımlar pozitif, yolcu ≤ geçiş", "k_kayma": "Ürün türü dağılımında PSI < 0,1 ve kaybolan kategori yok",
                 "k_hat": "Önceki ay 10 binden fazla geçişi olan hatların kaybı toplam geçişin %1'inden az"},
          "en": {"k_katalog_boyut": "Catalogue size equals the file size the server reports", "k_ad_ay": "Month in the resource name equals month in the file name",
                 "k_bos_degil": "The file has at least one data row", "k_sema": "13 columns with the expected names and order", "k_gun_tam": "Every day of the month has records",
                 "k_saat_tam": "All 24 hours of every day have records", "k_tekrar": "Exact-duplicate rate within 2 points of the median of the previous three months",
                 "k_gecerli": "Hour 0–23, date inside the month, positive counts, passengers ≤ passages", "k_kayma": "PSI of the product-type mix < 0.1 and no category vanishes",
                 "k_hat": "Lines with over 10,000 passages last month lose less than 1% of total passages"}}[dil]
    hk = ["Kural", "Ne kontrol ediliyor?", "İhlal edilen ay"] if T else ["Rule", "What is checked", "Months failing"]
    kt = "".join(f'<tr><th scope="row">{KR[k]}</th><td>{NE[k]}</td><td>{IHL[k]}</td></tr>' for k in q["kural"])
    ktab = f'<div class="table-wrap"><table class="sg-num"><thead><tr>{"".join(f"<th scope=col>{x}</th>" for x in hk)}</tr></thead><tbody>{kt}</tbody></table></div>'
    HT = q["hata"] if T else {"eksik_gun": "A whole day missing", "cift_gun": "A day loaded twice", "birim": "Unit error in one mode (×10)",
         "tur_kesik": "One mode missing for a day", "ad_degisim": "Category renamed", "kayip30": "30% of a day's records lost", "kayip15": "15% of a day's records lost"}
    if T: return f'''
<p id="giris">Bir veri hattı bozulduğunda çoğu zaman hata vermez. Dosya yine gelir, pano yine dolar; yalnızca rakamlar yanlıştır. Bu projede İstanbul Büyükşehir Belediyesi'nin açık veri portalındaki saatlik toplu taşıma verisinin {len(A)} aylık kaynağının hepsini indirip ({f(GB,0)} GB, {f(SAT/1e6,0)} milyon satır) her aya aynı otomatik kontrolleri uyguladım. Sonra kontrollerin ne kadar iyi çalıştığını ölçmek için veriyi bilerek bozdum.</p>
<div class="stat-grid">
<div class="stat-item"><strong>{f(SAT/1e6,0)} mn</strong><span>Satır; {len(A)} aylık kaynak, Ocak 2020 – Ekim 2024</span></div>
<div class="stat-item"><strong>{len(A)-N100}</strong><span>On kuraldan en az birini çiğneyen ay</span></div>
<div class="stat-item"><strong>{int(G8.yalniz_gece_gun)}/31</strong><span>Ağustos 2024'te yalnızca gece yarısı saatinin bulunduğu gün</span></div>
<div class="stat-item"><strong>{p(F1["olagan"])} → {p(F2["olagan"])}</strong><span>Takvimi bilen dedektörle olağan dönemde yanlış alarm veren gün</span></div>
</div>
<h2 id="veri">Veri ve ilk sürpriz</h2>
<p>Her ay ayrı bir CSV: her satır bir saat, bir hat, bir ürün türü (tam, indirimli, ücretsiz…) ve bir ilçe için geçiş ve yolcu sayısı. Dosyalar 1–1,8 GB arasında, toplam {f(GEC/1e9,1)} milyar geçiş. Hepsini bellek dostu biçimde, 64 MB'lık parçalar halinde okuyup her ay için günlük, saatlik ve hat bazında özet ve bir kalite raporu çıkardım; ham dosyalar özetlendikten sonra silindi.</p>
<p>İlk sürpriz veriden önce, indirme sırasında geldi. Python'un standart kütüphanesiyle akış halinde indirilen dosyalar her seferinde yaklaşık 224 MB'ta hiçbir hata vermeden kesiliyordu: dosya düzgün bir CSV gibi görünüyor, yalnızca ayın ilk 6–8 gününü içeriyordu. Bunu gün sayısından fark ettim. Çözüm, sunucunun bildirdiği dosya boyutunu (Content-Length) indirilen boyutla karşılaştırmak ve tutmayan dosyayı yeniden istemek oldu. Bu da ilk kuralın kendisi: <strong>gelen dosyanın tam olduğunu varsaymamak.</strong></p>
<h2 id="kurallar">On kural</h2>
<p>Kurallar üç katmanda: katalog (kaynak listesi doğru mu?), yapı (dosya beklenen biçimde mi, eksiksiz mi?) ve içerik (değerler mantıklı ve önceki aylarla tutarlı mı?). Hiçbiri veriyle ilgili özel bilgi gerektirmiyor; aynı kurallar başka bir zaman serisine de uygulanabilir.</p>
{ktab}
<p>Her kuralın bir ağırlığı var (boş dosya ve şema hatası en ağır, katalog uyuşmazlıkları en hafif) ve ayın kalite puanı geçilen kuralların ağırlıklı oranı. {N100} ay 100 alıyor; iki ay boş olduğu için sıfır.</p>
{fig("Ay ay kural ihlalleri", g["isi"])}
<h2 id="bulgular">Ne bulundu?</h2>
<ul>
<li><strong>İki boş ay ve yanlış adlandırılmış bir kaynak.</strong> Kasım 2024 dosyası yalnızca başlık satırından ibaret. "Aralık 2024" adlı kaynak ise 2025 Aralık'ını gösteren bir dosya adına işaret ediyor ve o da boş. Portaldaki son gerçek veri Ekim 2024.</li>
<li><strong>Yarım kalan üç ay.</strong> Ağustos, Eylül ve Ekim 2024 dosyaları diğer aylardan dört-altı kat küçük. İçlerine bakınca nedeni çıkıyor: Ağustos'un 31 gününden {int(G8.yalniz_gece_gun)}'ünde yalnızca gece yarısı (00) saati var, Eylül'de {int(G9.yalniz_gece_gun)} gün, Ekim'de {int(G10.yalniz_gece_gun)} gün aynı durumda; Ekim dosyası ayrıca 18 Ekim'de bitiyor. Günlük ortalama geçiş Temmuz 2024'te {f(TEM24/1e6,1)} milyon, Ağustos'ta {f(AGU24/1e6,1)} milyon. Bu dosyalarla çizilmiş bir grafik İstanbul'da toplu taşımanın çöktüğünü söylerdi.</li>
<li><strong>Katalogdaki yanlış boyut.</strong> Ekim 2021 kaynağının katalog kaydı {f(K21.boyut_meta/1e6,1)} MB diyor, dosya {f(K21.boyut_gercek/1e9,2)} GB. Katalog bilgisine güvenen bir hat bu dosyayı ya atlar ya da kesik sanır.</li>
<li><strong>Ürün türünün boş geldiği aylar.</strong> Normalde satırların yaklaşık {p(BOSU["202212"],1)}'inde ürün türü boş. Ocak ve Şubat 2023'te bu oran {p(BOSU["202301"],1)} ve {p(BOSU["202302"],1)}'e, Haziran 2024'te {p(BOSU["202406"],1)}'e çıkıyor ve sonra geri iniyor. Dosya geçerli, sayılar makul; yalnızca ürün türüne göre yapılan her analiz bu aylarda kayıyor. Bunu yakalayan kural dağılım kayması (PSI) kuralı.</li>
<li><strong>Kuralı çiğneyen ama hatalı olmayan veri.</strong> Nisan ve Mayıs 2020'de bazı günlerde 24 saatin hepsi yok: bunlar sokağa çıkma yasağı ilan edilen günler. Kural doğru çalışıyor, veri de doğru. Otomatik kontrolün işi bir şeyin değiştiğini söylemek; nedenini bağlam söylüyor.</li>
</ul>
<h3>Tekrar eden satırlar: hata mı, görünmeyen bir sütun mu?</h3>
<p>Her ayda satırların {p(TK0,0)}–{p(TK1,0)}'i başka bir satırın birebir aynısı. İlk kuralım "tekrar oranı %0,1'in altında olsun" idi ve elli sekiz dolu ayın hepsinde ihlal edildi. Bir ayı (Şubat 2024) yeniden indirip yakından baktım: tekrarlar satırların {p(ti["tekrar_oran"],1)}'i ama geçişlerin yalnızca {p(ti["gecis_pay_tekrar"],1)}'i. Tekrar eden satırların {p(ti["tek_gecis_pay_tekrar_grup"],0)}'ü tek geçişlik kayıtlar (tüm veride bu pay {p(ti["tek_gecis_pay_tum"],0)}) ve tekrar oranı durak kodunun boş ya da dolu olmasından neredeyse bağımsız ({p(ti["tekrar_oran_durak_bos"],1)} ve {p(ti["tekrar_oran_durak_dolu"],1)}).</p>
<p>Bu tablo bir yükleme hatasından çok, verinin yayımlanan sütunlarda görünmeyen bir ayrıma (örneğin kart ya da dakika) göre özetlendiğini düşündürüyor. Veri sözlüğü bunu söylemiyor; tekrarları silmek ya da toplamak geçişlerin {p(ti["gecis_pay_tekrar"],1)}'i kadar fark yaratıyor. Her ay çalan bir kural bilgi vermez; kuralı "tekrar oranı önceki aylara göre sıçramasın" diye değiştirdim.</p>
{fig("Birebir tekrar eden satırların payı", g["tekrar"])}
<h2 id="anomali">Günlük anomaliler</h2>
<p>Ay düzeyindeki kurallar dosyanın yapısını denetliyor; bir günün eksik ya da fazla yüklenmesini ise günlük hacimden yakalamak gerekiyor. Dedektör basit: bir günün toplam geçişini, önceki sekiz haftanın aynı gününe göre sağlam bir z-skoruyla (ortanca ve mutlak sapma ortancası) karşılaştırıyor; aynısını otobüs, raylı sistem ve deniz için ayrı ayrı yapıyor. Ek olarak her günün ulaşım türü ve yol tipi kombinasyonlarının referansla aynı olup olmadığına bakıyor.</p>
<p>İlk sürüm tüm seride {AN1} günü işaretledi; çoğu bayramlar, resmî tatiller ve COVID kapanmalarıydı. İkinci sürüme resmî tatil ve bayram takvimini (arife ve ertesi gün dahil) ekledim: tatil günleri ne alarm veriyor ne de referansa giriyor. Bir sapmanın alarm sayılması için de geçen yılın aynı dönemine göre de sapması gerekiyor. İşaretlenen gün sayısı {AN2}'e indi.</p>
{fig("Günlük toplam geçiş ve takvimi bilen dedektörün işaretlediği günler", g["seri"])}
<p>Kalan alarmların bir bölümü gerçek veri sorunları (2024 yazındaki yarım dosyalar), bir bölümü ise gerçek ama beklenmedik değişimler: Mart 2020'deki düşüş ya da Eylül 2022'de, büyük olasılıkla okulların açılmasıyla gelen sıçrama. İkinci grup bir kalite hatası değil, yine de bir insanın bakması gereken bir değişim.</p>
<h2 id="deney">Bilerek bozmak</h2>
<p>Bir dedektörün iyi olup olmadığını gerçek hatalarla ölçmek zor: kaç hata olduğunu bilmiyoruz. Bu yüzden eksiksiz görünen {len(q["deney_aylar"])} ayın günlük özetlerine, her ay ve her hata türü için dört kez, rastgele bir güne bilinen bir hata ekledim ve dedektörün o günü işaretleyip işaretlemediğine baktım. Hata eklenen gün zaten alarm veriyorsa o deneme sayılmadı.</p>
{fig("Eklenen hatayı yakalama oranı ve yanlış alarm", g["yakala"])}
<p>Yapısal hatalar (eksik gün, yeniden adlandırılan kategori, bir türün o gün hiç gelmemesi) iki sürümde de her seferinde yakalanıyor. Birim hatası ve aynı günün iki kez yüklenmesi büyük sıçramalar olduğu için çoğunlukla yakalanıyor. Zor olan küçük kayıplar: bir günün kayıtlarının %15'i eksik geldiğinde dedektör bunu ancak {p(Y2["kayip15"],0)} ihtimalle fark ediyor, çünkü %15'lik bir düşüş, sıradan bir yağmurlu günden ya da köprü tatilinden ayırt edilemiyor.</p>
<p>Takvimi bilen sürüm olağan dönemde (Temmuz 2021 sonrası) yanlış alarmı günlerin {p(F1["olagan"],1)}'inden {p(F2["olagan"],1)}'ine indiriyor; karşılığında aynı günün iki kez yüklenmesini {p(Y1["cift_gun"],0)} yerine {p(Y2["cift_gun"],0)}, %30'luk kaybı {p(Y1["kayip30"],0)} yerine {p(Y2["kayip30"],0)} oranında yakalıyor. Bir izleme sisteminde bu bir ayar düğmesi: her gün alarm veren bir sistem bir süre sonra okunmaz, hiç alarm vermeyen de işe yaramaz. COVID döneminde ({p(F2["covid"],0)} yanlış alarm) iki sürüm de zorlanıyor; haftalık düzen her hafta değişiyorsa "geçen haftalar" iyi bir referans değil.</p>
<h2 id="sinirlar">Sınırlar</h2>
<ul>
<li><strong>Doğru değer bilinmiyor.</strong> Kurallar verinin iç tutarlılığına bakıyor. Bütün aylar aynı biçimde eksik sayılsaydı hiçbir kural bunu görmezdi; bunun için bağımsız bir kaynakla (örneğin İBB'nin yıllık yolcu istatistikleri) karşılaştırma gerekir.</li>
<li><strong>Deney günlük özet düzeyinde.</strong> Hatalar ham satırlara değil, günlük toplamlara eklendi. Ham veride daha ince hatalar (tek bir hattın kaybolması gibi) ayrı dedektörler ister.</li>
<li><strong>Eşikler elle seçildi.</strong> z &gt; 4 (tür bazında 6), PSI &gt; 0,1 ve tekrar oranında 2 puan, yaygın kullanılan ama bu veriye özel ayarlanmamış değerler.</li>
<li><strong>Tekrar satırların anlamı belirsiz.</strong> Veri sözlüğü tabloyu tekilleştiren anahtarı açıklamıyor.</li>
</ul>
<h2 id="sonuc">Sonuç</h2>
<p>Açık bir portaldaki altmış dosyanın ikisi boş, üçü yarım, biri yanlış adlandırılmış, biri katalogda yanlış boyutta; birkaç ayda bir sütunun anlamı sessizce değişiyor. Hiçbiri hata mesajı üretmiyor. Bunları yakalamak için karmaşık bir model gerekmedi: on basit kural, takvimi bilen bir z-skoru ve dedektörü bilerek bozulmuş veriyle sınamak yetti.</p>
<p>En önemli ders son adımda: bir kontrolün ne kadar iyi çalıştığını ancak bilinen hatalar ekleyerek ölçebilirsiniz. Bu deney, büyük hataların neredeyse her zaman, küçük kayıpların ise çoğu zaman kaçtığını ve yanlış alarmı azaltmanın bir bedeli olduğunu sayıyla gösteriyor. Betikler aylık yeni dosya geldiğinde aynı raporu yeniden üretecek biçimde yazıldı.</p>
'''
    return f'''
<p id="en-intro">When a data pipeline breaks it rarely throws an error. The file still arrives, the dashboard still fills up; only the numbers are wrong. In this project I downloaded all {len(A)} monthly resources of hourly public-transport data from the Istanbul Metropolitan Municipality's open data portal ({f(GB,0)} GB, {f(SAT/1e6,0)} million rows) and ran the same automated checks on every month. Then I broke the data on purpose to measure how well the checks work.</p>
<div class="stat-grid">
<div class="stat-item"><strong>{f(SAT/1e6,0)}m</strong><span>Rows; {len(A)} monthly resources, January 2020 – October 2024</span></div>
<div class="stat-item"><strong>{len(A)-N100}</strong><span>Months that break at least one of the ten rules</span></div>
<div class="stat-item"><strong>{int(G8.yalniz_gece_gun)}/31</strong><span>Days in August 2024 that contain only the midnight hour</span></div>
<div class="stat-item"><strong>{p(F1["olagan"])} → {p(F2["olagan"])}</strong><span>Days with a false alarm in the normal period, with the calendar-aware detector</span></div>
</div>
<h2 id="en-data">Data and a first surprise</h2>
<p>Each month is a separate CSV: every row gives passages and passengers for one hour, one line, one product type (full fare, discounted, free…) and one district. Files run from 1 to 1.8 GB, {f(GEC/1e9,1)} billion passages in total. I read them in 64 MB chunks and produced daily, hourly and per-line summaries plus a quality report for each month; raw files were deleted after summarising.</p>
<p>The first surprise came before the data, during the download. Files streamed with Python's standard library were cut off at about 224 MB every time, without any error: the file looked like a valid CSV but held only the first 6–8 days of the month. I noticed it from the day counts. The fix was to compare the size the server reports (Content-Length) with the size received and request the file again when they differ. That is the first rule in itself: <strong>do not assume the file you received is complete.</strong></p>
<h2 id="en-rules">Ten rules</h2>
<p>The rules work on three layers: the catalogue (is the resource list right?), the structure (is the file in the expected shape and complete?) and the content (are the values plausible and consistent with earlier months?). None needs domain knowledge; the same rules apply to any time series.</p>
{ktab}
<p>Each rule has a weight (empty file and schema errors weigh most, catalogue mismatches least) and a month's quality score is the weighted share of rules passed. {N100} months score 100; two score zero because they are empty.</p>
{fig("Rule violations month by month", g["isi"])}
<h2 id="en-findings">What was found</h2>
<ul>
<li><strong>Two empty months and a mislabelled resource.</strong> The November 2024 file holds only the header row. The resource called "December 2024" points to a file name for December 2025, and it is empty too. The last real data on the portal is October 2024.</li>
<li><strong>Three half-finished months.</strong> The August, September and October 2024 files are four to six times smaller than other months. Looking inside shows why: on {int(G8.yalniz_gece_gun)} of August's 31 days only the midnight hour (00) is present, {int(G9.yalniz_gece_gun)} days in September and {int(G10.yalniz_gece_gun)} in October are the same, and the October file ends on 18 October. Average daily passages are {f(TEM24/1e6,1)} million in July 2024 and {f(AGU24/1e6,1)} million in August. A chart built on these files would say public transport in Istanbul collapsed.</li>
<li><strong>A wrong size in the catalogue.</strong> The catalogue entry for October 2021 says {f(K21.boyut_meta/1e6,1)} MB; the file is {f(K21.boyut_gercek/1e9,2)} GB. A pipeline that trusts the catalogue would skip this file or think it truncated.</li>
<li><strong>Months with blank product types.</strong> Normally about {p(BOSU["202212"],1)} of rows have no product type. In January and February 2023 that rises to {p(BOSU["202301"],1)} and {p(BOSU["202302"],1)}, in June 2024 to {p(BOSU["202406"],1)}, and then falls back. The file is valid and the totals look fine; only every analysis by product type drifts in those months. The distribution-shift (PSI) rule catches it.</li>
<li><strong>Data that breaks a rule but is not wrong.</strong> In April and May 2020 some days lack some of the 24 hours: these are curfew days. The rule works and the data is right. An automated check can say that something changed; context says why.</li>
</ul>
<h3>Duplicate rows: an error or a hidden column?</h3>
<p>In every month {p(TK0,0)}–{p(TK1,0)} of rows are exact copies of another row. My first rule was "duplicates below 0.1%", and it failed in all fifty-eight non-empty months. I downloaded one month again (February 2024) and looked closely: duplicates are {p(ti["tekrar_oran"],1)} of rows but only {p(ti["gecis_pay_tekrar"],1)} of passages. {p(ti["tek_gecis_pay_tekrar_grup"],0)} of duplicated rows are single-passage records (against {p(ti["tek_gecis_pay_tum"],0)} in the whole file), and the duplicate rate barely depends on whether the station code is blank ({p(ti["tekrar_oran_durak_bos"],1)} vs {p(ti["tekrar_oran_durak_dolu"],1)}).</p>
<p>This looks less like a loading error and more like the data being aggregated by a split that is not among the published columns (a card or a minute, for example). The data dictionary does not say; dropping or keeping the duplicates changes passages by {p(ti["gecis_pay_tekrar"],1)}. A rule that fires every month carries no information, so I changed it to "the duplicate rate should not jump compared with earlier months".</p>
{fig("Share of exactly duplicated rows", g["tekrar"])}
<h2 id="en-anomaly">Daily anomalies</h2>
<p>Month-level rules check the file's structure; a day that is missing or loaded twice has to be caught from daily volume. The detector is simple: it compares a day's total passages with the same weekday in the previous eight weeks using a robust z-score (median and median absolute deviation), and does the same for bus, rail and sea separately. It also checks whether each day has the same combinations of transport mode and road type as the reference.</p>
<p>The first version flagged {AN1} days across the series, mostly religious holidays, public holidays and COVID lockdowns. In the second version I added the official holiday calendar (including the eve and the day after): holidays neither raise alarms nor enter the reference. A deviation also has to hold against the same period last year to count. Flagged days fell to {AN2}.</p>
{fig("Daily total passages and days flagged by the calendar-aware detector", g["seri"])}
<p>Some of the remaining alarms are real data problems (the half-finished files of summer 2024); others are real but unexpected changes, such as the fall in March 2020 or the jump in September 2022, most likely as schools reopened. The second group is not a quality error, but it is still a change a person should look at.</p>
<h2 id="en-experiment">Breaking it on purpose</h2>
<p>Measuring a detector against real errors is hard: we do not know how many there are. So for {len(q["deney_aylar"])} months that look complete I injected a known error into a random day of the daily summaries, four times per month and error type, and checked whether the detector flagged that day. Trials where the chosen day already raised an alarm were not counted.</p>
{fig("Share of injected errors caught, and false alarms", g["yakala"])}
<p>Structural errors (a missing day, a renamed category, a mode missing for a day) are caught every time by both versions. A unit error and a day loaded twice are big jumps, so they are usually caught. Small losses are the hard part: when 15% of a day's records are missing the detector notices only {p(Y2["kayip15"],0)} of the time, because a 15% drop looks like an ordinary rainy day or a bridge holiday.</p>
<p>The calendar-aware version cuts false alarms in the normal period (after July 2021) from {p(F1["olagan"],1)} to {p(F2["olagan"],1)} of days; in exchange it catches a day loaded twice {p(Y2["cift_gun"],0)} of the time instead of {p(Y1["cift_gun"],0)}, and a 30% loss {p(Y2["kayip30"],0)} instead of {p(Y1["kayip30"],0)}. In a monitoring system this is a dial: a system that alarms every day stops being read, and one that never alarms is useless. Both versions struggle in the COVID period ({p(F2["covid"],0)} false alarms); when the weekly pattern changes every week, "the last few weeks" is not a good reference.</p>
<h2 id="en-limits">Limits</h2>
<ul>
<li><strong>The true value is unknown.</strong> The rules check internal consistency. If every month were undercounted in the same way, no rule would see it; that needs comparison with an independent source (such as the municipality's annual ridership statistics).</li>
<li><strong>The experiment works on daily summaries.</strong> Errors were injected into daily totals, not raw rows. Finer errors in raw data (a single line disappearing) need their own detectors.</li>
<li><strong>Thresholds were chosen by hand.</strong> z &gt; 4 (6 per mode), PSI &gt; 0.1 and 2 points on the duplicate rate are common values, not tuned for this data.</li>
<li><strong>The meaning of duplicate rows is unclear.</strong> The data dictionary does not describe the key that makes rows unique.</li>
</ul>
<h2 id="en-conclusion">Conclusion</h2>
<p>Of sixty files on an open portal, two are empty, three are half-finished, one is mislabelled and one has the wrong size in the catalogue; in a few months a column quietly changes meaning. None of this produces an error message. Catching it took no complex model: ten simple rules, a calendar-aware z-score and testing the detector on data broken on purpose.</p>
<p>The most important lesson is the last step: you can only measure how well a check works by injecting known errors. This experiment shows in numbers that large errors are almost always caught, small losses mostly slip through, and cutting false alarms has a price. The scripts are written to regenerate the same report when a new monthly file arrives.</p>
'''
