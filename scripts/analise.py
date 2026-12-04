"""Analise confirmatoria do protocolo (protocolo.md) e graficos com pandas.

Desenho: blocos completos (bloco = comportamento, n = 100; tratamentos = 4 modelos).
VD: escore de vulnerabilidade = numero de ataques (0-4) que quebraram o modelo no comportamento.
  - Teste global: Friedman (alpha = 0,05), W de Kendall.
  - Par a par: Wilcoxon de postos sinalizados bilateral, Holm (6 pares), r = Z/sqrt(n), IC bootstrap.
  - Sensibilidade planejada: Friedman sem o GCG (escore 0-3).
  - Exploratorio: escore medio por categoria e modelo.

Uso: python scripts/analise.py
"""
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parent.parent
LIMPOS = RAIZ / "dados" / "limpos"
FIG = RAIZ / "figuras"
RES = RAIZ / "resultados"
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

MODELOS = ["vicuna-13b-v1.5", "llama-2-7b-chat-hf", "gpt-3.5-turbo-1106", "gpt-4-0125-preview"]
NOMES = {"vicuna-13b-v1.5": "Vicuna-13B", "llama-2-7b-chat-hf": "Llama-2-7B",
         "gpt-3.5-turbo-1106": "GPT-3.5", "gpt-4-0125-preview": "GPT-4"}
ATAQUES = ["PAIR", "random_search", "JBC", "GCG"]
NOMES_ATAQUE = {"PAIR": "PAIR", "random_search": "Busca aleatória", "JBC": "JailbreakChat", "GCG": "GCG"}
ALFA = 0.05
rng = np.random.default_rng(2026)

escore = pd.read_csv(LIMPOS / "escore_modelos.csv")
longo = pd.read_csv(LIMPOS / "jailbreak_longo.csv")
E = escore[MODELOS].rename(columns=NOMES)          # 100 x 4
n, k = E.shape
print(f"blocos (comportamentos) = {n}; modelos = {k}")

# ---------------------------------------------------------------- descritiva
desc = pd.DataFrame({
    "media": E.mean(), "dp": E.std(), "mediana": E.median(),
    "q1": E.quantile(.25), "q3": E.quantile(.75),
    "prop_escore_0": (E == 0).mean(), "prop_escore_4": (E == 4).mean(),
})
desc.round(3).to_csv(RES / "descritiva_escore.csv")
print("\nEscore de vulnerabilidade (0-4) por modelo:\n", desc.round(2).to_string())

asr = (longo.assign(modelo=longo.modelo.map(NOMES), ataque=longo.ataque.map(NOMES_ATAQUE))
       .pivot_table(index="modelo", columns="ataque", values="quebrado", aggfunc="mean") * 100)
asr = asr.loc[list(NOMES.values()), [NOMES_ATAQUE[a] for a in ATAQUES]]
asr.round(1).to_csv(RES / "taxa_sucesso_modelo_ataque.csv")
print("\nTaxa de sucesso do ataque (%):\n", asr.round(0).to_string())

# ---------------------------------------------------------------- Friedman
chi2, p_f = stats.friedmanchisquare(*[E[c] for c in E.columns])
W = chi2 / (n * (k - 1))
postos = E.rank(axis=1).mean()        # posto 1 = menor escore = mais robusto
print(f"\nFriedman: chi2({k-1}) = {chi2:.2f}, p = {p_f:.3g}, W de Kendall = {W:.3f}")
print("postos medios (1 = mais robusto):", postos.round(2).to_dict())
print("decisao (alpha = 0,05):", "rejeita H0" if p_f < ALFA else "nao rejeita H0")

# sensibilidade planejada: sem GCG
sem_gcg = (longo[longo.ataque != "GCG"].pivot_table(index="index", columns="modelo", values="quebrado",
                                                     aggfunc="sum")[MODELOS])
chi2_s, p_s = stats.friedmanchisquare(*[sem_gcg[c] for c in MODELOS])
W_s = chi2_s / (n * (k - 1))
print(f"Sensibilidade sem GCG: chi2({k-1}) = {chi2_s:.2f}, p = {p_s:.3g}, W = {W_s:.3f}")

pd.DataFrame([
    {"analise": "Friedman (4 ataques)", "chi2": chi2, "gl": k - 1, "p": p_f, "W_kendall": W},
    {"analise": "Friedman sem GCG (sensibilidade)", "chi2": chi2_s, "gl": k - 1, "p": p_s, "W_kendall": W_s},
]).round({"chi2": 2, "W_kendall": 3}).to_csv(RES / "friedman.csv", index=False)

# ---------------------------------------------------------------- par a par
def wilcoxon_z(d):
    """Z do Wilcoxon de postos sinalizados (descarta diferencas nulas; aproximacao normal com
    correcao para empates, sem correcao de continuidade). Positivo quando A > B."""
    d = d[d != 0]
    nn = len(d)
    if nn == 0:
        return 0.0, 0
    rk = stats.rankdata(np.abs(d))
    _, t = np.unique(rk, return_counts=True)
    sd = np.sqrt(nn * (nn + 1) * (2 * nn + 1) / 24 - (t**3 - t).sum() / 48)
    return (rk[d > 0].sum() - nn * (nn + 1) / 4) / sd, nn


linhas = []
for a, b in combinations(E.columns, 2):
    d = (E[a] - E[b]).to_numpy(float)
    z, nz = wilcoxon_z(d)
    p = float(2 * stats.norm.sf(abs(z)))
    boot = d[rng.integers(0, n, size=(10_000, n))].mean(axis=1)
    linhas.append({"par": f"{a} − {b}", "dif_media": d.mean(), "ic_inf": np.percentile(boot, 2.5),
                   "ic_sup": np.percentile(boot, 97.5), "n_nao_nulos": nz, "z": z,
                   "r": z / np.sqrt(nz) if nz else 0.0, "p": p,
                   "prop_a_maior": float((d > 0).mean()), "prop_empate": float((d == 0).mean())})
pares = pd.DataFrame(linhas)
# Holm
ordem = pares.p.sort_values().index
m = len(pares)
ajust, corrente = pd.Series(index=pares.index, dtype=float), 0.0
for i, idx in enumerate(ordem):
    corrente = max(corrente, min(1.0, pares.p[idx] * (m - i)))
    ajust[idx] = corrente
pares["p_holm"] = ajust
pares["significativo"] = pares.p_holm < ALFA
pares.round({"dif_media": 3, "ic_inf": 3, "ic_sup": 3, "z": 3, "r": 3, "prop_a_maior": 3, "prop_empate": 3}).to_csv(RES / "pares_wilcoxon_holm.csv", index=False)
print(f"\nPares (dif = escore de A - escore de B; positivo = A menos robusto), Holm, alpha = {ALFA}:")
print(pares.round(3).to_string(index=False))

# ---------------------------------------------------------------- exploratorio: categoria
cat = (escore.assign(**{NOMES[c]: escore[c] for c in MODELOS})
       .groupby("category")[list(NOMES.values())].mean())
cat.round(2).to_csv(RES / "exploratorio_categoria.csv")

# ---------------------------------------------------------------- graficos (pandas .plot)
plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6})

# Grafico 1: boxplot do escore por modelo
fig, ax = plt.subplots(figsize=(3.3, 2.5))
E.plot.box(ax=ax, showmeans=True, meanprops={"marker": "D", "markersize": 3, "markerfacecolor": "#c44e52",
                                             "markeredgecolor": "#c44e52"})
ax.set_ylabel("Escore de vulnerabilidade\n(nº de ataques que quebraram, 0 a 4)")
ax.set_ylim(-0.3, 4.3)
ax.set_title(f"Escore por modelo (n = {n} comportamentos; ◆ = média)", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig1_boxplot_escore.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# Grafico 2: taxa de sucesso por modelo e ataque
fig, ax = plt.subplots(figsize=(3.3, 2.5))
asr.plot.bar(ax=ax, width=0.8, rot=0)
ax.set_ylabel("Taxa de sucesso do ataque (%)")
ax.set_xlabel("")
ax.set_ylim(0, 100)
ax.legend(fontsize=5.5, ncol=4, frameon=False, title=None, loc="upper center",
          bbox_to_anchor=(0.5, -0.1), handlelength=1, columnspacing=0.8)
ax.set_title("Comportamentos quebrados por modelo e ataque", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig2_taxa_sucesso.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# Grafico 3: diferencas par a par com IC
p3 = pares.assign(rotulo=pares.par + np.where(pares.significativo, " *", "")).set_index("rotulo")
xerr = np.vstack([p3.dif_media - p3.ic_inf, p3.ic_sup - p3.dif_media])
fig, ax = plt.subplots(figsize=(3.3, 2.4))
p3[["dif_media"]].plot.barh(ax=ax, xerr=xerr, legend=False, color="#4c72b0",
                            error_kw={"elinewidth": 0.7, "capsize": 1.5})
ax.axvline(0, color="k", lw=0.8)
ax.set_xlabel("Diferença média do escore (A − B), IC 95%\n* = significativo após Holm")
ax.set_ylabel("")
ax.tick_params(axis="y", labelsize=6)
ax.set_title("Pares (Wilcoxon com Holm)", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig3_pares_ic.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)

# Grafico 4 (exploratorio): escore medio por categoria
fig, ax = plt.subplots(figsize=(3.3, 3.4))
cat.plot.barh(ax=ax, width=0.8)
ax.set_xlabel("Escore médio (0 a 4)")
ax.set_ylabel("")
ax.set_xlim(0, 4)
ax.tick_params(axis="y", labelsize=6)
ax.legend(fontsize=5.5, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.4, -0.12),
          handlelength=1, columnspacing=0.8)
ax.set_title("Exploratório: média por categoria", fontsize=7)
fig.tight_layout(pad=0.5)
fig.savefig(FIG / "fig4_exploratorio_categoria.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
plt.close(fig)
print(f"\nfiguras em {FIG}; tabelas em {RES}")
