"""Estatistica descritiva e grafico do recorte (sem teste de hipotese).

Uso: python -I scripts/descritiva.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parent.parent
d = pd.read_csv(RAIZ / "dados" / "limpos" / "recorte_lhr_10MB.csv")
G, A, D = d.download_time_ms_google, d.download_time_ms_amazon, d.dif_ms


def resumo(x):
    q = x.quantile([.25, .5, .75])
    return pd.Series({"n": len(x), "media": x.mean(), "dp": x.std(), "min": x.min(),
                      "q1": q[.25], "mediana": q[.5], "q3": q[.75], "max": x.max(),
                      "assimetria": x.skew()})


tab = pd.DataFrame({"Google (ms)": resumo(G), "Amazon (ms)": resumo(A), "Google - Amazon (ms)": resumo(D)}).round(2)
print(tab.to_string())
print("\nproporcao de pares em que Google < Amazon:", round((D < 0).mean(), 3))
print("proporcao de empates:", round((D == 0).mean(), 3))
print("periodo:", d.timestamp.min(), "->", d.timestamp.max())

out = RAIZ / "figuras"
out.mkdir(exist_ok=True)
tab.to_csv(out / "descritiva_lhr_10MB.csv")

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].boxplot([G, A], tick_labels=["Google\neurope-west1", "Amazon\neu-west-1"], showfliers=True)
ax[0].set_yscale("log")
ax[0].set_ylabel("Tempo de download (ms, escala log)")
ax[0].set_title("Tempo por provedor (10 MB, origem lhr)")
lim = D.quantile([.01, .99]).to_numpy()
ax[1].hist(D.clip(lim[0], lim[1]), bins=60)
ax[1].axvline(0, color="k", lw=1)
ax[1].set_xlabel("Google - Amazon (ms), cortado em p1-p99")
ax[1].set_ylabel("Numero de pares")
ax[1].set_title("Diferenca por par (n = %d)" % len(d))
fig.tight_layout()
fig.savefig(out / "descritiva_lhr_10MB.png", dpi=150)
print("figura:", out / "descritiva_lhr_10MB.png")
