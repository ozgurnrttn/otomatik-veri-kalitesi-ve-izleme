"""IBB saatlik toplu tasima verisini (60 aylik CSV) diske yazmadan akisla okur; her ay icin
(curl ile tam indirip boyutu dogrulayarak) gunluk ozet, saat profili, hat ozeti ve ham kalite olcumlerini veri/ozet/<ay>.* dosyalarina yazar.
Kullanim: python 01_akis_ozet.py [YYYYMM ...]   (bos: hepsi, var olanlari atlar)"""
import io, json, subprocess, sys, time, urllib.request
import pyarrow as pa, pyarrow.csv as pacsv
import numpy as np, pandas as pd
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "veri" / "ozet"; O.mkdir(parents=True, exist_ok=True)
API = "https://data.ibb.gov.tr/api/3/action/package_show?id=hourly-public-transport-data-set"
UA = {"User-Agent": "Mozilla/5.0"}
KOL = ["transition_date", "transition_hour", "transport_type_id", "road_type", "line", "transfer_type", "number_of_passage",
       "number_of_passenger", "product_kind", "transaction_type_desc", "town", "line_name", "station_poi_desc_cd"]
KAT = ["transport_type_id", "road_type", "transfer_type", "product_kind", "transaction_type_desc", "town"]

def kaynaklar():
    j = json.load(urllib.request.urlopen(urllib.request.Request(API, headers=UA), timeout=60))
    out = []
    for r in j["result"]["resources"]:
        ay = r["url"].rsplit("_", 1)[-1][:6]
        out.append({"ay": ay, "ad": r["name"], "boyut_meta": r.get("size"), "url": r["url"], "degisti": r.get("last_modified") or r.get("created")})
    return out

import os, tempfile
TMP = Path(os.environ.get("IBB_TMP", Path(tempfile.gettempdir()) / "ibb_tmp")); TMP.mkdir(parents=True, exist_ok=True)  # ham dosyalar burada gecici tutulur

def indir(k):
    """curl ile tam indirir; boyutu Content-Length ile dogrular, eksikse kaldigi yerden devam eder."""
    h = urllib.request.urlopen(urllib.request.Request(k["url"], headers=UA, method="HEAD"), timeout=60)
    cl = int(h.headers.get("Content-Length", -1)); p = TMP / f"{k['ay']}.csv"
    for _ in range(8):
        subprocess.run(["curl", "-s", "-A", UA["User-Agent"], "--retry", "5", "-C", "-", "-o", str(p), k["url"]], check=False)
        if p.exists() and p.stat().st_size == cl: return p, cl
        time.sleep(5)
    raise RuntimeError(f"eksik indirme {p.stat().st_size if p.exists() else 0}/{cl}")

def ozetle(k):
    t0 = time.time(); p, cl = indir(k); t1 = time.time()
    q = {"ay": k["ay"], "ad": k["ad"], "boyut_meta": k["boyut_meta"], "content_length": cl, "degisti": k["degisti"], "satir": 0, "bos": {c: 0 for c in KOL},
         "saat_disi": 0, "ay_disi": 0, "tarih_bozuk": 0, "gecis_sifir_alti": 0, "yolcu_sifir_alti": 0, "yolcu_gt_gecis": 0,
         "kat": {c: {} for c in KAT}, "baslik": None, "indirme_sn": round(t1 - t0, 1)}
    gun, saat, hat, hs = [], [], [], []
    with open(p, encoding="utf-8", errors="replace") as f: q["baslik"] = f.readline().strip().split(",")
    if q["baslik"] != KOL: print("  BASLIK FARKLI", q["baslik"], flush=True)
    co = pacsv.ConvertOptions(column_types={c: pa.string() for c in q["baslik"]}, strings_can_be_null=True, null_values=[""])
    rd = pacsv.open_csv(p, read_options=pacsv.ReadOptions(block_size=64 << 20), convert_options=co,
                        parse_options=pacsv.ParseOptions(invalid_row_handler=lambda r: "skip"))
    q["bozuk_satir"] = 0; batch = None
    for batch in rd:
        ch = batch.to_pandas()
        if not len(ch): continue
        q["satir"] += len(ch)
        for c in ch.columns:
            if c in q["bos"]: q["bos"][c] += int(ch[c].isna().sum())
        hs.append(pd.util.hash_pandas_object(ch, index=False).values)
        d = pd.to_datetime(ch.transition_date, format="%Y-%m-%d", errors="coerce"); q["tarih_bozuk"] += int(d.isna().sum())
        q["ay_disi"] += int((d.dt.strftime("%Y%m") != k["ay"]).sum() - d.isna().sum())
        h = pd.to_numeric(ch.transition_hour, errors="coerce"); q["saat_disi"] += int((~h.between(0, 23)).sum())
        g = pd.to_numeric(ch.number_of_passage, errors="coerce"); y = pd.to_numeric(ch.number_of_passenger, errors="coerce")
        q["gecis_sifir_alti"] += int((g <= 0).sum()); q["yolcu_sifir_alti"] += int((y <= 0).sum()); q["yolcu_gt_gecis"] += int((y > g).sum())
        for c in KAT:
            for v, n in ch[c].fillna("<BOS>").value_counts().items(): q["kat"][c][v] = q["kat"][c].get(v, 0) + int(n)
        x = pd.DataFrame({"tarih": ch.transition_date, "saat": h, "tur": ch.transport_type_id, "yol": ch.road_type, "hat": ch.line_name,
                          "gecis": g, "yolcu": y})
        gun.append(x.groupby(["tarih", "tur", "yol"], dropna=False).agg(gecis=("gecis", "sum"), yolcu=("yolcu", "sum"), satir=("gecis", "size")).reset_index())
        saat.append(x.groupby(["tarih", "saat"], dropna=False).agg(gecis=("gecis", "sum")).reset_index())
        hat.append(x.groupby(["tur", "yol", "hat"], dropna=False).agg(gecis=("gecis", "sum"), gun=("tarih", "nunique")).reset_index())
    rd.close(); del rd, batch; import gc; gc.collect(); p.unlink()
    hs = np.concatenate(hs) if hs else np.array([], dtype="uint64")
    q["tekrar"] = int(len(hs) - len(np.unique(hs))); q["bayt"] = cl; q["sure_sn"] = round(time.time() - t0, 1)
    sm = lambda L, keys, agg: (pd.concat(L).groupby(keys, dropna=False).agg(agg).reset_index() if L else pd.DataFrame())
    sm(gun, ["tarih", "tur", "yol"], {"gecis": "sum", "yolcu": "sum", "satir": "sum"}).to_parquet(O / f"{k['ay']}_gun.parquet")
    sm(saat, ["tarih", "saat"], {"gecis": "sum"}).to_parquet(O / f"{k['ay']}_saat.parquet")
    sm(hat, ["tur", "yol", "hat"], {"gecis": "sum", "gun": "max"}).to_parquet(O / f"{k['ay']}_hat.parquet")
    (O / f"{k['ay']}_kalite.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf8")
    return q

if __name__ == "__main__":
    K = kaynaklar(); (O / "_kaynaklar.json").write_text(json.dumps(K, ensure_ascii=False, indent=1), encoding="utf8")
    sec = sys.argv[1:] or [k["ay"] for k in K]
    for k in K:
        if k["ay"] not in sec or (O / f"{k['ay']}_kalite.json").exists(): continue
        for dene in range(3):
            try:
                q = ozetle(k); print(k["ay"], q["satir"], q["bayt"], q["tekrar"], q["sure_sn"], flush=True); break
            except Exception as e:
                print(k["ay"], "HATA", repr(e)[:200], flush=True); time.sleep(10)
