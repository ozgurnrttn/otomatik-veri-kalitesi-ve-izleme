"""Tek bir aylik ham dosyada birebir tekrar satirlari inceler: durak kodu bos/dolu ayrimi, gecis payi.
Kullanim: python 04_tekrar_incele.py <hourly_transportation_YYYYMM.csv>  -> cikti/tekrar_incele.json"""
import sys, json, pyarrow.csv as pc
from pathlib import Path
KOL = ["transition_date", "transition_hour", "transport_type_id", "road_type", "line", "transfer_type", "number_of_passage",
       "number_of_passenger", "product_kind", "transaction_type_desc", "town", "line_name", "station_poi_desc_cd"]
d = pc.read_csv(sys.argv[1], convert_options=pc.ConvertOptions(column_types={c: "string" for c in KOL})).to_pandas()
dup = d.duplicated(keep="first"); bos = d.station_poi_desc_cd.isna() | (d.station_poi_desc_cd.str.strip() == ""); p = d.number_of_passage.astype(int)
k = d.duplicated(keep=False)
out = {"dosya": Path(sys.argv[1]).name, "satir": len(d), "tekrar": int(dup.sum()), "tekrar_oran": float(dup.mean()),
       "durak_bos_pay": float(bos.mean()), "tekrar_oran_durak_bos": float(dup[bos].mean()), "tekrar_oran_durak_dolu": float(dup[~bos].mean()),
       "gecis_pay_tekrar": float(p[dup].sum() / p.sum()), "tek_gecis_pay_tekrar_grup": float((p[k] == 1).mean()), "tek_gecis_pay_tum": float((p == 1).mean())}
json.dump(out, open(Path(__file__).resolve().parents[1] / "cikti" / "tekrar_incele.json", "w", encoding="utf8"), indent=1); print(out)
