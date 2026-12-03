from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parent.parent
d = pd.read_csv(RAIZ / "dados" / "limpos" / "recorte_lhr_10MB.csv")
G, A, D = d.download_time_ms_google, d.download_time_ms_amazon, d.dif_ms

plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6})
fig, ax = plt.subplots(2, 1, figsize=(3.3, 3.0), gridspec_kw={"height_ratios": [1, 1.6]})

# (a) boxplot dos tempos, escala logarítmica
ax[0].boxplot([G, A], vert=False, tick_labels=["Google", "Amazon"], whis=(1, 99),
              flierprops={"markersize": 1.5, "alpha": .4})
ax[0].set_xscale("log")
ax[0].set_xlabel("Tempo de download (ms, escala log)")
ax[0].set_title("(a) Tempo por provedor (hastes: p1 e p99)", fontsize=7)

# (b) histograma da diferença Google - Amazon por par
lo, hi = D.quantile([.01, .99])
ax[1].hist(D.clip(lo, hi), bins=50, color="#4c72b0")
ax[1].axvline(0, color="k", lw=0.8)
ax[1].axvline(D.median(), color="#c44e52", lw=1, ls="--", label=f"mediana = {D.median():.0f} ms")
ax[1].set_xlabel("Google $-$ Amazon (ms; valores cortados em p1 e p99)")
ax[1].set_ylabel("Pares")
ax[1].set_title(f"(b) Diferença por par (n = {len(d)})", fontsize=7)
ax[1].legend(frameon=False, fontsize=6.5)

fig.tight_layout(pad=0.5)
(RAIZ / "figuras").mkdir(parents=True, exist_ok=True)
fig.savefig(RAIZ / "figuras" / "figura_artigo.png", dpi=300)
print("Figura salva em figuras/figura_artigo.png")