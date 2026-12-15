"""Aylik ozetlerden otomatik kalite kontrolleri, kalite puani, gunluk hacim anomalileri ve
bilerek hata ekleme (enjeksiyon) deneyi -> cikti/kalite.json, cikti/aylik.csv, cikti/gunluk.csv"""
import json, calendar, numpy as np, pandas as pd
from pathlib import Path
K = Path(__file__).resolve().parents[1]; O = K / "veri" / "ozet"; C = K / "cikti"
KOL = ["transition_date", "transition_hour", "transport_type_id", "road_type", "line", "transfer_type", "number_of_passage",
       "number_of_passenger", "product_kind", "transaction_type_desc", "town", "line_name", "station_poi_desc_cd"]
AY_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
KN = json.load(open(O / "_kaynaklar.json", encoding="utf8"))
Q = {k["ay"]: json.load(open(O / f"{k['ay']}_kalite.json", encoding="utf8")) for k in KN if (O / f"{k['ay']}_kalite.json").exists()}
AYLAR = sorted(Q)
def oku(ay, t):
    p = O / f"{ay}_{t}.parquet"
    return pd.read_parquet(p) if p.exists() and p.stat().st_size > 0 else pd.DataFrame()
GUN = pd.concat([oku(a, "gun").assign(ay=a) for a in AYLAR if len(oku(a, "gun"))], ignore_index=True)
GUN["tarih"] = pd.to_datetime(GUN.tarih, errors="coerce")
SAAT = pd.concat([oku(a, "saat").assign(ay=a) for a in AYLAR if len(oku(a, "saat"))], ignore_index=True)
HAT = {a: oku(a, "hat") for a in AYLAR}
def psi(p, q, e=1e-4):
    k = sorted(set(p) | set(q)); p = np.array([p.get(x, 0) for x in k]) + e; q = np.array([q.get(x, 0) for x in k]) + e
    p, q = p / p.sum(), q / q.sum(); return float(np.sum((p - q) * np.log(p / q)))
def ad_ay(ad):
    for i, a in enumerate(AY_TR):
        if ad.startswith(a): return f"{ad.split()[1]}{i+1:02d}"
# ---- kurallar (ay duzeyi) ----
satirlar = []; onceki_kat = {}
for i, ay in enumerate(AYLAR):
    q = Q[ay]; y, m = int(ay[:4]), int(ay[4:]); ng = calendar.monthrange(y, m)[1]; n = max(q["satir"], 1)
    g = GUN[GUN.ay == ay]; s = SAAT[SAAT.ay == ay]
    gun_var = g.tarih.dt.day.nunique() if len(g) else 0
    saat_tam = (s.groupby("tarih").saat.nunique() == 24).sum() if len(s) else 0
    sn = s.groupby("tarih").saat.agg(["nunique", "max"]) if len(s) else pd.DataFrame(columns=["nunique", "max"])
    yalniz_gece = int(((sn["nunique"] == 1) & (sn["max"] == 0)).sum())
    kat = {c: {k: v / n for k, v in q["kat"][c].items()} for c in ("road_type", "product_kind", "transaction_type_desc")}
    ref = [Q[a] for a in AYLAR[max(0, i - 3):i] if Q[a]["satir"] > 0]
    def refp(c):
        t = {}
        for r in ref:
            for k, v in r["kat"][c].items(): t[k] = t.get(k, 0) + v
        return t
    psi_urun = psi(q["kat"]["product_kind"], refp("product_kind")) if ref and q["satir"] else 0.0
    yeni = {c: sorted(set(q["kat"][c]) - set().union(*[set(r["kat"][c]) for r in ref])) if ref else [] for c in ("road_type", "product_kind", "transaction_type_desc", "transport_type_id")}
    kaybolan = {c: sorted(set().union(*[set(r["kat"][c]) for r in ref]) - set(q["kat"][c])) if ref and q["satir"] else [] for c in ("road_type", "product_kind", "transport_type_id")}
    h0 = HAT[AYLAR[i - 1]] if i else pd.DataFrame(); h1 = HAT[ay]
    if len(h0) and len(h1):
        b0 = h0[h0.gecis >= 10000]; kay = b0[~b0.set_index(["tur", "hat"]).index.isin(h1.set_index(["tur", "hat"]).index)]
        hat_kayip = len(kay); hat_kayip_pay = float(kay.gecis.sum() / h0.gecis.sum())
    else: hat_kayip, hat_kayip_pay = 0, 0.0
    r = {"ay": ay, "ad": q["ad"], "satir": q["satir"], "gecis": float(g.gecis.sum()) if len(g) else 0.0,
         "boyut_meta": q["boyut_meta"], "boyut_gercek": q["content_length"],
         "k_katalog_boyut": q["boyut_meta"] == q["content_length"], "k_ad_ay": ad_ay(q["ad"]) == ay, "k_bos_degil": q["satir"] > 0,
         "k_sema": q["baslik"] == KOL, "gun_var": int(gun_var), "gun_beklenen": ng, "k_gun_tam": gun_var == ng,
         "saat_tam_gun": int(saat_tam), "yalniz_gece_gun": yalniz_gece, "k_saat_tam": saat_tam == ng,
         "tekrar_oran": q["tekrar"] / n, "k_tekrar": (abs(q["tekrar"] / n - np.median([r["tekrar"] / r["satir"] for r in ref])) < 0.02) if ref and q["satir"] else True,
         "gecersiz": q["saat_disi"] + q["ay_disi"] + q["tarih_bozuk"] + q["gecis_sifir_alti"] + q["yolcu_sifir_alti"], "yolcu_gt_gecis": q["yolcu_gt_gecis"],
         "bos_town": q["bos"]["town"] / n, "bos_urun": q["bos"]["product_kind"] / n, "bos_durak": q["bos"]["station_poi_desc_cd"] / n,
         "psi_urun": psi_urun, "yeni_kat": yeni, "kaybolan_kat": kaybolan, "hat_kayip": hat_kayip, "hat_kayip_pay": hat_kayip_pay}
    r["k_gecerli"] = (r["gecersiz"] + r["yolcu_gt_gecis"]) == 0 if q["satir"] else False
    r["k_kayma"] = psi_urun < 0.1 and not any(kaybolan.values())
    r["k_hat"] = hat_kayip_pay < 0.01
    satirlar.append(r)
A = pd.DataFrame(satirlar)
KURAL = {"k_katalog_boyut": "Katalog boyutu doğru", "k_ad_ay": "Kaynak adı dosyayla uyumlu", "k_bos_degil": "Dosya boş değil", "k_sema": "Şema beklenen",
         "k_gun_tam": "Ayın bütün günleri var", "k_saat_tam": "Her gün 24 saat var", "k_tekrar": "Tekrar oranı kararlı",
         "k_gecerli": "Geçersiz değer yok", "k_kayma": "Kategori dağılımı kararlı", "k_hat": "Büyük hat kaybı yok"}
AG = {"k_bos_degil": 3, "k_sema": 3, "k_gun_tam": 2, "k_saat_tam": 1, "k_tekrar": 2, "k_gecerli": 2, "k_kayma": 1, "k_hat": 1, "k_katalog_boyut": .5, "k_ad_ay": .5}
A["puan"] = sum(A[k].astype(float) * w for k, w in AG.items()) / sum(AG.values()) * 100
A.loc[~A.k_bos_degil, "puan"] = 0
# ---- gunluk hacim anomalileri (ayni haftagunu, onceki 8 hafta, robust z) ----
D = GUN.groupby("tarih").gecis.sum().asfreq("D")
def robust(seri, w=8, gunler=None):
    out = pd.Series(np.nan, index=seri.index)
    for t in (seri.index if gunler is None else [x for x in gunler if x in seri.index]):
        ref = seri.reindex([t - pd.Timedelta(weeks=j) for j in range(1, w + 1)]).dropna()
        if len(ref) >= 4 and not np.isnan(seri[t]):
            med = ref.median(); mad = (ref - med).abs().median() * 1.4826 + 1e-9; out[t] = (seri[t] - med) / max(mad, 0.02 * med)
    return out
# resmi tatiller ve bayramlar (arife ve ertesi gun dahil); kaynak: Resmi Gazete tatil takvimi
SABIT = ["01-01", "04-23", "05-01", "05-19", "07-15", "08-30", "10-28", "10-29"]
BAYRAM = [("2020-05-23", "2020-05-26"), ("2020-07-30", "2020-08-03"), ("2021-05-12", "2021-05-15"), ("2021-07-19", "2021-07-23"),
          ("2022-05-01", "2022-05-04"), ("2022-07-08", "2022-07-12"), ("2023-04-20", "2023-04-23"), ("2023-06-27", "2023-07-01"),
          ("2024-04-09", "2024-04-12"), ("2024-06-15", "2024-06-19")]
TATIL = set()
for y in range(2020, 2026):
    for md in SABIT: TATIL.add(pd.Timestamp(f"{y}-{md}"))
for a_, b_ in BAYRAM:
    for t in pd.date_range(pd.Timestamp(a_) - pd.Timedelta(days=1), pd.Timestamp(b_) + pd.Timedelta(days=1)): TATIL.add(t)
def _z(v, ref):
    ref = ref.dropna()
    if len(ref) < 2 or np.isnan(v): return np.nan
    med = ref.median(); mad = (ref - med).abs().median() * 1.4826 + 1e-9; return (v - med) / max(mad, 0.02 * med)
def robust2(seri, w=8, esik=4, gunler=None):
    """Takvim bilen surum: tatil gunleri ne alarm verir ne referansa girer; haftalik ve yillik referansin ikisi de sapmali"""
    out = pd.Series(False, index=seri.index); zz = pd.Series(np.nan, index=seri.index)
    for t in (seri.index if gunler is None else [x for x in gunler if x in seri.index]):
        if t in TATIL or np.isnan(seri.get(t, np.nan)): continue
        rh = seri.reindex([t - pd.Timedelta(weeks=j) for j in range(1, w + 1) if t - pd.Timedelta(weeks=j) not in TATIL])
        if rh.dropna().size < 4: continue
        z1 = _z(seri[t], rh); ry = seri.reindex([t - pd.Timedelta(days=d) for d in (357, 364, 371) if t - pd.Timedelta(days=d) not in TATIL])
        z2 = _z(seri[t], ry); zz[t] = z1
        out[t] = abs(z1) > esik and (np.isnan(z2) or abs(z2) > esik)
    return out, zz
Z = robust(D)
F2, Z2 = robust2(D)
gun = pd.DataFrame({"gecis": D, "z": Z, "z2": Z2}); gun["anomali_v1"] = gun.z.abs() > 4; gun["anomali"] = F2; gun["tatil"] = gun.index.isin(TATIL)
# ---- enjeksiyon deneyi (gun duzeyi): temiz aylarda bilerek hata uret, hangi gunlerin isaretlendigine bak ----
def gun_dedektor(g, ref_g, ay, surum=1):
    """Donus: {tarih: set(dedektor)} ve eksik gunler. g: ayin gunluk (tarih,tur,yol,gecis); ref_g: onceki 8+ hafta"""
    y, m = int(ay[:4]), int(ay[4:]); tum = pd.date_range(f"{y}-{m:02d}-01", periods=calendar.monthrange(y, m)[1])
    al = {t: set() for t in tum}
    for t in set(tum) - set(g.tarih): al[t].add("eksik_gun")
    seri = pd.concat([ref_g.groupby("tarih").gecis.sum(), g.groupby("tarih").gecis.sum()]).sort_index()
    seri = seri[~seri.index.duplicated(keep="last")].asfreq("D")
    if surum == 1:
        z = robust(seri, gunler=tum)
        for t in tum:
            if t in z.index and abs(z.get(t, 0) or 0) > 4: al[t].add("toplam_z")
    else:
        f, _ = robust2(seri, gunler=tum)
        for t in tum:
            if f.get(t, False): al[t].add("toplam_z")
    tt = pd.concat([ref_g, g]).groupby(["tarih", "tur"]).gecis.sum().unstack()
    for c in tt.columns:
        if surum == 1:
            zc = robust(tt[c].asfreq("D"), gunler=tum)
            for t in tum:
                v = zc.get(t, np.nan)
                if not np.isnan(v) and abs(v) > 6: al[t].add("tur_z")
        else:
            fc, _ = robust2(tt[c].asfreq("D"), esik=6, gunler=tum)
            for t in tum:
                if fc.get(t, False): al[t].add("tur_z")
            if t in tt.index and np.isnan(tt.loc[t, c]) and (ref_g.tur == c).any() and t in set(g.tarih): al[t].add("tur_yok")
    cift0 = set(zip(ref_g.tur, ref_g.yol))
    for t, gg in g.groupby("tarih"):
        if set(zip(gg.tur, gg.yol)) != cift0: al[t].add("kategori")
    return al
HATA = {"eksik_gun": "Bir günün hiç gelmemesi", "cift_gun": "Bir günün iki kez yüklenmesi", "birim": "Bir türde birim hatası (×10)",
        "tur_kesik": "Bir türün bir gün gelmemesi", "ad_degisim": "Kategori adının değişmesi", "kayip30": "Bir günde %30 eksik kayıt", "kayip15": "Bir günde %15 eksik kayıt"}
def enjekte(g, tip, R):
    g = g.copy().astype({"gecis": float, "yolcu": float}); gunler = sorted(g.tarih.unique()); d = pd.Timestamp(R.choice(gunler[3:-3]))
    if tip == "eksik_gun": g = g[g.tarih != d]
    elif tip == "cift_gun": g.loc[g.tarih == d, ["gecis", "yolcu"]] *= 2
    elif tip == "birim": tr = R.choice(sorted(g.tur.unique())); g.loc[(g.tarih == d) & (g.tur == tr), "gecis"] *= 10
    elif tip == "tur_kesik": tr = R.choice(sorted(g.tur.unique())); g = g[~((g.tur == tr) & (g.tarih == d))]
    elif tip == "ad_degisim": g.loc[g.tarih == d, "yol"] = g.loc[g.tarih == d, "yol"] + "_YENI"
    elif tip == "kayip30": g.loc[g.tarih == d, "gecis"] *= 0.70
    elif tip == "kayip15": g.loc[g.tarih == d, "gecis"] *= 0.85
    return g, d
TEMIZ = A.set_index("ay")[["k_bos_degil", "k_gun_tam", "k_sema", "k_saat_tam"]].all(axis=1)
R = np.random.default_rng(11); deney = []; taban = []
uygun = [a for i, a in enumerate(AYLAR) if i >= 2 and TEMIZ.get(a, False) and all(TEMIZ.get(b, False) for b in AYLAR[i - 2:i])
         and pd.Period(AYLAR[i - 2], "M") + 2 == pd.Period(a, "M")]
for ay in uygun:
    i = AYLAR.index(ay); g = GUN[GUN.ay == ay][["tarih", "tur", "yol", "gecis", "yolcu"]]
    ref = GUN[GUN.ay.isin([b for b in AYLAR[max(0, i - 13):i] if TEMIZ.get(b, False)])]
    for sur in (1, 2):
        b0 = gun_dedektor(g, ref, ay, sur); taban += [{"ay": ay, "surum": sur, "tarih": str(t.date()), "alarm": sorted(v)} for t, v in b0.items()]
        R = np.random.default_rng(int(ay))
        for tip in HATA:
            for _ in range(4):
                gi, d = enjekte(g, tip, R); al = gun_dedektor(gi, ref, ay, sur)
                deney.append({"ay": ay, "surum": sur, "tip": tip, "tarih": str(d.date()), "yakalandi": bool(al[d]), "dedektor": sorted(al[d]), "taban_temiz": not b0[d], "tatil": d in TATIL})
E = pd.DataFrame(deney); T = pd.DataFrame(taban); T.to_csv(C / "taban_alarm.csv", index=False)
Et = E[E.taban_temiz].copy()   # hata eklenen gun zaten alarm vermiyorsa (adil olcum)
Et["donem"] = np.where(Et.ay < "202107", "covid", "olagan"); T["donem"] = np.where(T.ay < "202107", "covid", "olagan")
yakalama = {s_: Et[Et.surum == s_].groupby("tip").yakalandi.mean().to_dict() for s_ in (1, 2)}
yakalama_donem = {s_: Et[Et.surum == s_].groupby(["donem", "tip"]).yakalandi.mean().unstack().to_dict(orient="index") for s_ in (1, 2)}
yanlis = {s_: float((T[T.surum == s_].alarm.str.len() > 0).mean()) for s_ in (1, 2)}
yanlis_donem = {s_: T[T.surum == s_].groupby("donem").apply(lambda x: float((x.alarm.str.len() > 0).mean())).to_dict() for s_ in (1, 2)}
yanlis_n = T[T.surum == 1].groupby("donem").size().to_dict()
out = {"aylar": A.to_dict(orient="records"), "kural": KURAL, "agirlik": AG, "hata": HATA, "yakalama": yakalama, "deney_n": int((Et.surum == 2).sum()), "yanlis_alarm": yanlis, "yanlis_donem": yanlis_donem, "yanlis_n": yanlis_n, "yakalama_donem": yakalama_donem, "temiz_ay_n": len(uygun), "temiz_gun_n": int((T.surum == 1).sum()), "deney_aylar": uygun, "gun_anomali": gun[gun.anomali].reset_index().assign(tarih=lambda x: x.tarih.dt.strftime("%Y-%m-%d")).to_dict(orient="records")}
json.dump(out, open(C / "kalite.json", "w", encoding="utf8"), ensure_ascii=False, indent=1, default=str)
A.drop(columns=["yeni_kat", "kaybolan_kat"]).to_csv(C / "aylik.csv", index=False); gun.to_csv(C / "gunluk.csv")
pd.set_option("display.width", 250)
print(A[["ay", "satir", "puan", "gun_var", "tekrar_oran", "psi_urun", "hat_kayip_pay"] + list(KURAL)].to_string())
print("yakalama", json.dumps(yakalama)); print("yanlis", yanlis, yanlis_donem, yanlis_n); print(json.dumps(yakalama_donem))
print("anomali v1", int(gun.anomali_v1.sum()), "v2", int(gun.anomali.sum()))
