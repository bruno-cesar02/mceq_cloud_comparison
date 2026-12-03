"""Prepara o recorte pareado Google vs Amazon (origem lhr, 10 MB).

Usa os nomes exatos das colunas do dicionario de variaveis da base (Readme do Zenodo).
A versao anterior detectava colunas por palavra-chave e escolhia `origin_fly_region` como regiao
do destino, o que gerava 0 pares.

Uso: python scripts/preparar_dados.py
"""
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PASTA_BRUTOS = RAIZ / "dados" / "brutos"
ARQUIVO_LIMPO = RAIZ / "dados" / "limpos" / "recorte_lhr_10MB.csv"

ORIGEM = "lhr"
TAMANHO_BYTES = 10_000_000
GOOGLE = ("Google", "europe-west1")
AMAZON = ("Amazon", "eu-west-1")

COLUNAS = ["timestamp", "origin_fly_region", "target_provider", "target_region",
           "size_bytes", "download_time_ms"]


def encontrar_arquivo_dados(pasta: Path) -> Path:
    candidatos = [
        p for p in pasta.rglob("*")
        if p.is_file() and p.suffix.lower() == ".csv" and "sample" not in p.name.lower()
    ]
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhum CSV encontrado em {pasta}. Execute primeiro: python scripts/baixar_dados.py"
        )
    return max(candidatos, key=lambda p: p.stat().st_size)  # o CSV completo da base


def main():
    caminho_bruto = encontrar_arquivo_dados(PASTA_BRUTOS)
    print(f"Lendo base bruta: {caminho_bruto.name} ...")
    df = pd.read_csv(caminho_bruto, usecols=COLUNAS)
    print(f"Total de linhas brutas: {len(df):,}")

    recorte = df[(df.origin_fly_region == ORIGEM) & (df.size_bytes == TAMANHO_BYTES)]
    google = recorte[(recorte.target_provider == GOOGLE[0]) & (recorte.target_region == GOOGLE[1])]
    amazon = recorte[(recorte.target_provider == AMAZON[0]) & (recorte.target_region == AMAZON[1])]
    print(f"Linhas Google: {len(google)} | linhas Amazon: {len(amazon)}")
    print(f"Duplicatas de timestamp (Google/Amazon): "
          f"{int(google.timestamp.duplicated().sum())}/{int(amazon.timestamp.duplicated().sum())}")

    google = google[["timestamp", "download_time_ms"]].rename(columns={"download_time_ms": "download_time_ms_google"})
    amazon = amazon[["timestamp", "download_time_ms"]].rename(columns={"download_time_ms": "download_time_ms_amazon"})

    # Pareamento pelo mesmo timestamp e limpeza
    pares = pd.merge(google, amazon, on="timestamp", how="inner")
    n_antes = len(pares)
    pares = pares.dropna().drop_duplicates(subset=["timestamp"])
    pares = pares[(pares.download_time_ms_google > 0) & (pares.download_time_ms_amazon > 0)].copy()
    pares = pares.sort_values("timestamp").reset_index(drop=True)
    pares["dif_ms"] = pares.download_time_ms_google - pares.download_time_ms_amazon

    ARQUIVO_LIMPO.parent.mkdir(parents=True, exist_ok=True)
    pares.to_csv(ARQUIVO_LIMPO, index=False)

    print(f"Pares pareados antes da limpeza: {n_antes}")
    print(f"Pares válidos salvos em {ARQUIVO_LIMPO}: {len(pares)}")
    if len(pares) == 0:
        raise SystemExit("Nenhum par encontrado: confira os nomes de provedor e região.")


if __name__ == "__main__":
    main()
