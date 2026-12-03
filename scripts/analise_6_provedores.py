"""Ampliacao: 6 provedores (origem lhr, 10 MB), delineamento em blocos completos.

Planejado em protocolo.md (complementacao de 03/12/2026):
  - teste global: Friedman (bloco = instante, k = 6), alpha = 0,05, W de Kendall;
  - 15 comparacoes par a par: Wilcoxon bilateral, correcao de Holm, Hodges-Lehmann com IC 95% e r = Z/sqrt(n);
  - 3 graficos confirmatorios + 1 exploratorio (serie diaria), todos desenhados com pandas (.plot).

Uso: python -I scripts/analise_6_provedores.py
"""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "dados" / "brutos" / "chocolate_cloud_object_storage_transfer_speeds.csv"
LIMPO = RAIZ / "dados" / "limpos" / "lhr_10MB_6provedores.csv"
FIG = RAIZ / "figuras"
ORIGEM, SIZE = "lhr", 10_000_000
FIG.mkdir(exist_ok=True)

# ---------------------------------------------------------------- dados (pandas)
cols = ["timestamp", "origin_fly_region", "target_provider", "target_region",
        "distance_km", "size_bytes", "download_time_ms"]
df = pd.read_csv(BRUTO, usecols=cols)
df = df[(df.origin_fly_region == ORIGEM) & (df.size_bytes == SIZE)]
assert (df.groupby("target_provider").target_region.nunique() == 1).all(), "mais de uma regiao por provedor"
dist = df.groupby("target_provider").distance_km.first().sort_values()
ordem = list(dist.index)                                   # do mais perto ao mais longe

wide = df.pivot(index="timestamp", columns="target_provider", values="download_time_ms")[ordem]
assert wide.shape == (5461, 6) and wide.notna().all().all(), "bloco incompleto"
LIMPO.parent.mkdir(parents=True, exist_ok=True)
wide.to_csv(LIMPO)
n, k = len(wide), len(ordem)
print(f"blocos (instantes) = {n}; grupos = {k}: {ordem}")
print("distancias (km):", dist.to_dict())

# ---------------------------------------------------------------- descritiva
desc = wide.agg(["mean", "std", "median", "min", "max"]).T
desc["q1"] = wide.quantile(.25)
desc["q3"] = wide.quantile(.75)
desc["distance_km"] = dist
desc.round(2).to_csv(FIG / "descritiva_6provedores_lhr_10MB.csv")
print("\nDescritiva (ms):\n", desc.round(1).to_string())

# ---------------------------------------------------------------- teste global: Friedman
chi2, p_f = stats.friedmanchisquare(*[wide[c] for c in ordem])
W = chi2 / (n * (k - 1))
print(f"\nFriedman: chi2({k-1}) = {chi2:.1f}, p = {p_f:.3g}, W de Kendall = {W:.3f}")
print("postos medios (1 = mais rapido):", wide.rank(axis=1).mean().round(2).to_dict())


# ---------------------------------------------------------------- par a par
def wilcoxon_z(x):
    x = x[x != 0]
    nn = len(x)
    rk = stats.rankdata(np.abs(x))
    _, t = np.unique(rk, return_counts=True)
    sd = np.sqrt(nn * (nn + 1) * (2 * nn + 1) / 24 - (t**3 - t).sum() / 48)
    return (rk[x > 0].sum() - nn * (nn + 1) / 4) / sd


def hodges_lehmann(x):
    xs = np.sort(x)
    walsh = np.concatenate([(xs[i] + xs[i:]) / 2 for i in range(len(xs))])
    m = len(walsh)
    hl = float(np.median(walsh))
    kk = int(np.floor(len(xs) * (len(xs) + 1) / 4 - 1.96 * np.sqrt(len(xs) * (len(xs) + 1) * (2 * len(xs) + 1) / 24)))
    part = np.partition(walsh, [kk, m - 1 - kk])
    return hl, float(part[kk]), float(part[m - 1 - kk])


linhas = []
for a, b in combinations(ordem, 2):                          # a e mais perto que b; dif = a - b
    x = (wide[a] - wide[b]).to_numpy(float)
    z = wilcoxon_z(x)
    hl, lo, hi = hodges_lehmann(x)
    logp = np.log(2) + stats.norm.logsf(abs(z))              # p bilateral em log (evita underflow)
    linhas.append({"par": f"{a} - {b}", "hl_ms": hl, "ic_inf": lo, "ic_sup": hi, "z": z,
                   "r": z / np.sqrt(n), "logp": logp, "prop_a_menor": float((x < 0).mean())})
res = pd.DataFrame(linhas)

# Holm em escala log: ordena, multiplica por (m - i), garante monotonia, limita a 1
m = len(res)
ordem_p = res.logp.sort_values().index
adj = pd.Series(index=res.index, dtype=float)
corrente = -np.inf
for i, idx in enumerate(ordem_p):
    corrente = max(corrente, min(0.0, res.logp[idx] + np.log(m - i)))
    adj[idx] = corrente
res["log10_p_holm"] = adj / np.log(10)
res["significativo"] = adj < np.log(0.05)
res = res.drop(columns="logp").round({"hl_ms": 2, "ic_inf": 2, "ic_sup": 2, "z": 1, "r": 3, "log10_p_holm": 1,
                                       "prop_a_menor": 3})
res.to_csv(FIG / "pares_6provedores_lhr_10MB.csv", index=False)
print(f"\nComparacoes par a par ({m} pares, Holm, alpha = 0,05). dif = (mais perto) - (mais longe):")
print(res.to_string(index=False))
print("pares significativos:", int(res.significativo.sum()), "de", m)

# ---------------------------------------------------------------- graficos (pandas .plot)
plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6})
rotulos = {c: f"{c}\n{int(dist[c])} km" for c in ordem}

# Grafico 1: boxplots dos 6 provedores
fig, ax = plt.subplots(figsize=(3.3, 2.5))
wide.rename(columns=rotulos).plot.box(ax=ax, whis=(1, 99), logy=True, flierprops={"markersize": 1.2, "alpha": .3})
ax.set_ylabel("Tempo de download (ms, escala log)")
ax.set_title("Tempo por provedor (10 MB, origem lhr; hastes p1 a p99)", fontsize=7)
ax.tick_params(axis="x", labelsize=6)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig6_boxplots.png", dpi=300)
plt.close(fig)

# Grafico 2: diferenca par a par com IC 95%
r2 = res.sort_values("hl_ms").reset_index(drop=True)
xerr = np.vstack([r2.hl_ms - r2.ic_inf, r2.ic_sup - r2.hl_ms])
fig, ax = plt.subplots(figsize=(3.3, 3.4))
r2.set_index("par")[["hl_ms"]].plot.barh(ax=ax, xerr=xerr, legend=False, color="#4c72b0",
                                         error_kw={"elinewidth": 0.7, "capsize": 1.5})
ax.axvline(0, color="k", lw=0.8)
ax.set_xlabel("Diferença típica (Hodges-Lehmann, ms) e IC 95%\n(provedor mais perto $-$ mais longe)")
ax.set_ylabel("")
ax.tick_params(axis="y", labelsize=5.5)
ax.set_title("Comparações par a par (Wilcoxon, Holm)", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig6_pares_ic.png", dpi=300)
plt.close(fig)

# Grafico 3: mediana contra distancia
resumo = pd.DataFrame({"mediana": wide.median(), "distance_km": dist})
fig, ax = plt.subplots(figsize=(3.3, 2.3))
resumo.plot.scatter(x="distance_km", y="mediana", ax=ax, s=14, color="#c44e52")
for nome, linha in resumo.iterrows():
    ax.annotate(nome, (linha.distance_km, linha.mediana), textcoords="offset points", xytext=(3, 3), fontsize=6)
ax.set_xlabel("Distância até a origem (km)")
ax.set_ylabel("Tempo mediano (ms)")
ax.set_ylim(bottom=0)
ax.set_title("Tempo mediano e distância (cada ponto é um provedor)", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig6_mediana_distancia.png", dpi=300)
plt.close(fig)

# Grafico 4 (exploratorio): mediana diaria no tempo
diaria = wide.copy()
diaria.index = pd.to_datetime(diaria.index, utc=True)
fig, ax = plt.subplots(figsize=(3.3, 2.3))
diaria.resample("D").median().plot(ax=ax, lw=0.7)
ax.set_ylabel("Mediana diária (ms)")
ax.set_xlabel("")
ax.legend(fontsize=5.5, ncol=3, frameon=False)
ax.set_title("Exploratório: mediana diária por provedor", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig6_serie_diaria.png", dpi=300)
plt.close(fig)
print("\nfiguras salvas em", FIG)
