"""Contagens para congelar o recorte. Nao le nenhuma coluna de tempo/velocidade.

Uso: python -I scripts/contagens.py dados/brutos/chocolate_cloud_object_storage_transfer_speeds.csv
"""
import sys
import pandas as pd

COLS = ["timestamp", "origin_fly_region", "target_backend_id", "target_provider",
        "target_region", "distance_km", "size_bytes"]

df = pd.read_csv(sys.argv[1], usecols=COLS)
print("linhas:", len(df))
print("periodo:", df["timestamp"].min(), "->", df["timestamp"].max())
print("\norigens:", sorted(df["origin_fly_region"].unique()))
print("\nlinhas por provedor:\n", df["target_provider"].value_counts().to_string())
print("\nregioes por provedor:")
print(df.groupby("target_provider")["target_region"].nunique().to_string())
print("\nduplicatas na chave:", df.duplicated(["timestamp", "origin_fly_region",
      "target_backend_id", "size_bytes"]).sum())

sz = df["size_bytes"].value_counts()
print("\ntamanhos mais frequentes (bytes):\n", sz.head(8).to_string())

A, B, S = "Google", "Amazon", 10_000_000
sub = df[df["target_provider"].isin([A, B]) & (df["size_bytes"] == S)]
print(f"\nregioes {A}:", sorted(sub[sub.target_provider == A]["target_region"].unique()))
print(f"regioes {B}:", sorted(sub[sub.target_provider == B]["target_region"].unique()))

# pares completos por origem e par de regioes (so contagem e distancia)
a = sub[sub.target_provider == A].rename(columns={"target_region": "reg_A", "distance_km": "dist_A"})
b = sub[sub.target_provider == B].rename(columns={"target_region": "reg_B", "distance_km": "dist_B"})
m = a.merge(b, on=["timestamp", "origin_fly_region", "size_bytes"])
g = (m.groupby(["origin_fly_region", "reg_A", "reg_B", "dist_A", "dist_B"])
       .size().rename("pares").reset_index())
g["delta_dist"] = (g["dist_A"] - g["dist_B"]).abs()
print("\npares completos por origem (total):")
print(g.groupby("origin_fly_region")["pares"].sum().sort_values(ascending=False).to_string())
print("\nmelhores combinacoes (menor delta_dist, pares >= 100):")
print(g[g.pares >= 100].sort_values(["delta_dist", "pares"], ascending=[True, False])
      .head(15).to_string(index=False))
