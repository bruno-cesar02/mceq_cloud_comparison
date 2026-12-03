"""Teste confirmatorio previsto no protocolo (recorte lhr, 10 MB, Google vs Amazon).

Regra do protocolo: t pareado (alpha = 0,05); se houver assimetria forte, o teste
alternativo e o Wilcoxon de postos sinalizados com Hodges-Lehmann. Decisao: pelo
alternativo (assimetria da diferenca > 1; ver descritiva.py). Testes rodados: 2
(Wilcoxon confirmatorio; t pareado reportado por transparencia).

Uso: python -I scripts/analise.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parent.parent
d = pd.read_csv(RAIZ / "dados" / "limpos" / "recorte_lhr_10MB.csv")
x = d.dif_ms.to_numpy(float)          # Google - Amazon, em ms
n = len(x)
rng = np.random.default_rng(2026)
B = 10_000

print(f"n pares = {n}; assimetria da diferenca = {stats.skew(x):.2f}")
(RAIZ / "figuras").mkdir(exist_ok=True)

# --- Confirmatorio: Wilcoxon bilateral, alpha = 0,05 ---
w = stats.wilcoxon(x, alternative="two-sided", method="approx")
# Z calculado direto (o p-valor fica abaixo do menor float): W+ = soma dos postos positivos
xnz = x[x != 0]
nn = len(xnz)
mu = nn * (nn + 1) / 4
rk = stats.rankdata(np.abs(xnz))
_, tc_ = np.unique(rk, return_counts=True)
sd = np.sqrt(nn * (nn + 1) * (2 * nn + 1) / 24 - (tc_**3 - tc_).sum() / 48)
wplus = rk[xnz > 0].sum()
z = (wplus - mu) / sd
print(f"\nWilcoxon (bilateral): W+ = {wplus:.1f}, Z = {z:.1f}, "
      f"p {'< 1e-300' if w.pvalue == 0 else f'= {w.pvalue:.3g}'}")
print(f"  r = Z/sqrt(n) = {z/np.sqrt(n):.3f}")
print("  decisao com alpha = 0,05:", "rejeita H0" if w.pvalue < .05 else "nao rejeita H0")

# Hodges-Lehmann: mediana das medias de Walsh (i <= j), em blocos para poupar memoria
xs = np.sort(x)
walsh = np.concatenate([(xs[i] + xs[i:]) / 2 for i in range(n)])
hl = float(np.median(walsh))
print(f"  Hodges-Lehmann (pseudo-mediana da diferenca) = {hl:.2f} ms")
wl = np.sort(walsh)                      # IC distribution-free do HL (aprox. normal)
N = len(wl)
k = int(np.floor(n * (n + 1) / 4 - 1.96 * np.sqrt(n * (n + 1) * (2 * n + 1) / 24)))
print(f"  IC 95% (postos das medias de Walsh) para HL = [{wl[k]:.2f}, {wl[N - 1 - k]:.2f}] ms")

# --- IC bootstrap (semente 2026): mediana da diferenca e d_z ---
idx = rng.integers(0, n, size=(B, n))
bs = x[idx]
med = np.median(bs, axis=1)
dz = bs.mean(axis=1) / bs.std(axis=1, ddof=1)
print(f"\nMediana da diferenca = {np.median(x):.1f} ms; IC bootstrap 95% = "
      f"[{np.percentile(med, 2.5):.1f}, {np.percentile(med, 97.5):.1f}]")
dz0 = x.mean() / x.std(ddof=1)
print(f"d_z (Cohen pareado) = {dz0:.2f}; IC bootstrap 95% = "
      f"[{np.percentile(dz, 2.5):.2f}, {np.percentile(dz, 97.5):.2f}]")

# --- Por transparencia: t pareado sobre a diferenca bruta ---
t = stats.ttest_1samp(x, 0.0)
m = x.mean()
se = x.std(ddof=1) / np.sqrt(n)
tc = stats.t.ppf(.975, n - 1)
print(f"\nt pareado: t({n-1}) = {t.statistic:.2f}, p = {t.pvalue:.3g}; media = {m:.2f} ms; "
      f"IC 95% = [{m - tc*se:.2f}, {m + tc*se:.2f}]")

# Resumo em arquivo
pd.DataFrame({
    "medida": ["n", "wilcoxon_stat", "wilcoxon_p", "r", "hodges_lehmann_ms", "mediana_dif_ms",
               "mediana_ic_inf", "mediana_ic_sup", "dz", "dz_ic_inf", "dz_ic_sup",
               "t", "t_p", "media_dif_ms"],
    "valor": [n, w.statistic, w.pvalue, z/np.sqrt(n), hl, np.median(x),
              np.percentile(med, 2.5), np.percentile(med, 97.5), dz0,
              np.percentile(dz, 2.5), np.percentile(dz, 97.5), t.statistic, t.pvalue, m],
}).to_csv(RAIZ / "figuras" / "teste_lhr_10MB.csv", index=False)
