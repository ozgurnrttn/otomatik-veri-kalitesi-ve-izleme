"""SVG grafikler (renkler CSS degiskenlerinden) -> cikti/grafik.json"""
import json, numpy as np, pandas as pd
from pathlib import Path
K = Path(__file__).resolve().parents[1]; q = json.load(open(K / "cikti" / "kalite.json", encoding="utf8"))
A = pd.DataFrame(q["aylar"]); G = pd.read_csv(K / "cikti" / "gunluk.csv", parse_dates=["tarih"])
KR = {"tr": q["kural"], "en": {"k_katalog_boyut": "Catalogue size correct", "k_ad_ay": "Resource name matches file", "k_bos_degil": "File not empty",
      "k_sema": "Expected schema", "k_gun_tam": "All days present", "k_saat_tam": "24 hours every day", "k_tekrar": "Duplicate rows < 0.1%",
      "k_gecerli": "No invalid values", "k_kayma": "Stable category mix", "k_hat": "No large line loss"}}
HT = {"tr": q["hata"], "en": {"eksik_gun": "A whole day missing", "cift_gun": "A day loaded twice", "birim": "Unit error in one mode (×10)",
      "tur_kesik": "One mode missing for a day", "ad_degisim": "Category renamed", "kayip30": "30% of a day's records lost", "kayip15": "15% of a day's records lost"}}
def nf(x, dil, n=1): s = f"{x:,.{n}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".") if dil == "tr" else s
def svg(W, H, ic, lab): return f'<svg class="grafik" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{lab}" xmlns="http://www.w3.org/2000/svg" font-family="inherit">{ic}</svg>'
def tx(x, y, s, c="var(--ch-tx)", fs=12, a="start", fw=400): return f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{fs}" text-anchor="{a}" font-weight="{fw}">{s}</text>'
def isi(dil):
    kur = list(q["kural"]); n = len(A); L, T = 190, 26; cw = (730 - L - 8) / n; rh = 22; H = T + rh * len(kur) + 34; s = ""
    for j, k in enumerate(kur):
        y = T + rh * j; s += tx(L - 8, y + 15, KR[dil][k], fs=11.5, a="end")
        for i, r in A.iterrows():
            ok = bool(r[k]); s += f'<rect x="{L+i*cw+0.5:.1f}" y="{y+1}" width="{max(cw-1,1):.1f}" height="{rh-2}" fill="{"var(--ch-grid)" if ok else "var(--ch-c)"}"' + ("/>" if ok else f'><title>{r.ay[:4]}-{r.ay[4:]}: {KR[dil][k]}</title></rect>')
    for i, r in A.iterrows():
        if r.ay.endswith("01"): s += tx(L + i * cw + 1, T - 8, r.ay[:4], "var(--ch-tx2)", 11)
    y = T + rh * len(kur) + 16; s += f'<rect x="{L}" y="{y-10}" width="12" height="12" rx="2" fill="var(--ch-c)"/>' + tx(L + 18, y, "Kural ihlali" if dil == "tr" else "Rule violated", fs=11.5)
    s += f'<rect x="{L+130}" y="{y-10}" width="12" height="12" rx="2" fill="var(--ch-grid)"/>' + tx(L + 148, y, "Geçti" if dil == "tr" else "Passed", fs=11.5)
    return svg(730, H, s, "Kalite isi haritasi")
def seri(dil):
    W, H, L, R, T, B = 730, 290, 52, 12, 14, 30; g = G.dropna(subset=["gecis"]); x0, x1 = L, W - R
    t0, t1 = g.tarih.min(), g.tarih.max(); sx = lambda t: x0 + (x1 - x0) * (t - t0) / (t1 - t0); ymax = 10e6; sy = lambda v: T + (H - T - B) * (1 - v / ymax); s = ""
    for v in range(0, 11, 2): s += f'<line x1="{x0}" x2="{x1}" y1="{sy(v*1e6):.1f}" y2="{sy(v*1e6):.1f}" stroke="var(--ch-grid)"/>' + tx(x0 - 8, sy(v * 1e6) + 4, (f"{v} mn" if dil == "tr" else f"{v}m"), "var(--ch-tx2)", 11, "end")
    for y in range(t0.year, t1.year + 1):
        t = pd.Timestamp(f"{y}-01-01")
        if t0 <= t <= t1: s += tx(sx(t), H - 10, y, "var(--ch-tx2)", 11, "middle")
    seg, cur = [], []
    full = G.set_index("tarih").gecis
    for t, v in full.items():
        if np.isnan(v): (seg.append(cur) if cur else None); cur = []
        else: cur.append(f"{sx(t):.1f},{sy(v):.0f}")
    if cur: seg.append(cur)
    s += "".join(f'<polyline fill="none" stroke="var(--ch-a)" stroke-opacity=".35" stroke-width="1" points="{" ".join(p)}"/>' for p in seg)
    rm = full.rolling(7, min_periods=7).mean(); seg2, cur = [], []
    for t, v in rm.items():
        if np.isnan(v): (seg2.append(cur) if cur else None); cur = []
        else: cur.append(f"{sx(t):.1f},{sy(v):.0f}")
    if cur: seg2.append(cur)
    s += "".join(f'<polyline fill="none" stroke="var(--ch-a)" stroke-width="2" points="{" ".join(p)}"/>' for p in seg2)
    for _, r in g[g.anomali].iterrows(): s += f'<circle cx="{sx(r.tarih):.0f}" cy="{sy(r.gecis):.0f}" r="2.6" fill="var(--ch-c)"><title>{r.tarih.date()}</title></circle>'
    s += f'<circle cx="{x0+10}" cy="{T+6}" r="3.5" fill="var(--ch-c)"/>' + tx(x0 + 18, T + 10, "Anomali işaretlenen gün" if dil == "tr" else "Day flagged as anomaly", fs=11.5) + f'<line x1="{x0+200}" x2="{x0+222}" y1="{T+6}" y2="{T+6}" stroke="var(--ch-a)" stroke-width="2"/>' + tx(x0 + 228, T + 10, "7 günlük ortalama" if dil == "tr" else "7-day average", fs=11.5)
    return svg(W, H, s, "Gunluk gecis")
def tekrar(dil):
    W, H, L, R, T, B = 730, 220, 52, 12, 14, 30; a = A[A.satir > 0].reset_index(drop=True); n = len(A); x0, x1 = L, W - R
    sx = lambda i: x0 + (x1 - x0) * i / (n - 1); mx = max(0.12, a.tekrar_oran.max() * 1.1); sy = lambda v: T + (H - T - B) * (1 - v / mx); s = ""
    for v in np.arange(0, mx, 0.04): s += f'<line x1="{x0}" x2="{x1}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="var(--ch-grid)"/>' + tx(x0 - 8, sy(v) + 4, ("%" + nf(v * 100, dil, 0)) if dil == "tr" else nf(v * 100, dil, 0) + "%", "var(--ch-tx2)", 11, "end")
    idx = {r.ay: i for i, r in A.iterrows()}
    for i, r in A.iterrows():
        if r.ay.endswith("01"): s += tx(sx(i), H - 10, r.ay[:4], "var(--ch-tx2)", 11, "middle")
    s += f'<polyline fill="none" stroke="var(--ch-c)" stroke-width="2" points="' + " ".join(f"{sx(idx[r.ay]):.1f},{sy(r.tekrar_oran):.1f}" for _, r in a.iterrows()) + '"/>'
    return svg(W, H, s, "Tekrar orani")
def yakala(dil):
    y1, y2 = q["yakalama"]["1"], q["yakalama"]["2"]; tip = sorted(y1, key=lambda k: (-y1[k], k))
    W, L, gh = 730, 250, 40; H = 44 + gh * (len(tip) + 1) + 10; sx = lambda v: L + (W - L - 60) * v; s = ""
    pc = lambda v: ("%" + nf(v * 100, dil, 0)) if dil == "tr" else nf(v * 100, dil, 0) + "%"
    s += f'<rect x="{L}" y="6" width="12" height="12" rx="2" fill="var(--ch-b)"/>' + tx(L + 18, 16, "İlk sürüm" if dil == "tr" else "First version", fs=11.5)
    s += f'<rect x="{L+120}" y="6" width="12" height="12" rx="2" fill="var(--ch-a)"/>' + tx(L + 138, 16, "Takvimi bilen sürüm" if dil == "tr" else "Calendar-aware version", fs=11.5)
    rows = [(HT[dil][k], y1[k], y2[k]) for k in tip] + [("Yanlış alarm (olağan dönem, gün)" if dil == "tr" else "False alarms (normal period, days)", q["yanlis_donem"]["1"]["olagan"], q["yanlis_donem"]["2"]["olagan"])]
    for i, (ad, a1, a2) in enumerate(rows):
        yy = 34 + gh * i + (10 if i == len(rows) - 1 else 0)
        if i == len(rows) - 1: s += f'<line x1="20" x2="{W-10}" y1="{yy-8}" y2="{yy-8}" stroke="var(--ch-grid)"/>'
        s += tx(L - 10, yy + 17, ad, fs=12, a="end", fw=600 if i == len(rows) - 1 else 400)
        for j, (v, c) in enumerate(((a1, "var(--ch-b)"), (a2, "var(--ch-a)"))):
            s += f'<rect x="{L}" y="{yy+j*15}" width="{sx(1)-L:.1f}" height="13" rx="2" fill="var(--ch-grid)"/><rect x="{L}" y="{yy+j*15}" width="{max(sx(v)-L,1):.1f}" height="13" rx="2" fill="{c}"/>'
            s += tx(sx(1) + 8, yy + j * 15 + 11, pc(v), fs=11.5, fw=600)
    return svg(W, H, s, "Yakalama ve yanlis alarm")
out = {d: {"isi": isi(d), "seri": seri(d), "tekrar": tekrar(d), "yakala": yakala(d)} for d in ("tr", "en")}
json.dump(out, open(K / "cikti" / "grafik.json", "w", encoding="utf8"), ensure_ascii=False); print({k: len(v) for k, v in out["tr"].items()})
