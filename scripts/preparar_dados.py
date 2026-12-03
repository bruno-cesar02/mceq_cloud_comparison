from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PASTA_BRUTOS = RAIZ / "dados" / "brutos"
ARQUIVO_LIMPO = RAIZ / "dados" / "limpos" / "recorte_lhr_10MB.csv"


def encontrar_arquivo_dados(pasta: Path) -> Path:
    candidatos = [
        p for p in pasta.rglob("*")
        if p.is_file() and p.suffix.lower() in {".csv", ".tsv", ".parquet"}
    ]
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhum arquivo CSV/TSV/Parquet encontrado em {pasta}. "
            "Execute primeiro: python scripts/baixar_dados.py"
        )
    # Prioriza o maior arquivo tabular (caso haja CSVs auxiliares pequenos)
    return max(candidatos, key=lambda p: p.stat().st_size)


def detectar_coluna(colunas, palavras_chave):
    for col in colunas:
        c_low = col.lower()
        if any(p in c_low for p in palavras_chave):
            return col
    return None


def main():
    caminho_bruto = encontrar_arquivo_dados(PASTA_BRUTOS)
    print(f"Lendo base bruta: {caminho_bruto.name} ...")

    if caminho_bruto.suffix.lower() == ".parquet":
        df = pd.read_parquet(caminho_bruto)
    elif caminho_bruto.suffix.lower() == ".tsv":
        df = pd.read_csv(caminho_bruto, sep="\t")
    else:
        df = pd.read_csv(caminho_bruto)

    print(f"Total de linhas brutas: {len(df):,}")
    print(f"Colunas encontradas: {list(df.columns)}")

    col_ts = detectar_coluna(df.columns, ["timestamp", "time", "date"])
    col_origem = detectar_coluna(df.columns, ["origin", "source", "from", "fly"])
    col_tamanho = detectar_coluna(df.columns, ["size", "bytes", "tamanho"])
    col_dl = detectar_coluna(df.columns, ["download_time", "download", "dl_time"])

    # Pode haver colunas separadas (provider + region) ou coluna única (destination/target)
    col_prov = detectar_coluna(df.columns, ["provider", "cloud", "vendor"])
    col_reg = detectar_coluna(df.columns, ["dest_region", "target_region", "region"])
    col_dest = detectar_coluna(df.columns, ["destination", "dest", "target", "storage", "endpoint"])

    if not all([col_ts, col_origem, col_tamanho, col_dl]):
        raise ValueError(
            f"Não foi possível mapear automaticamente todas as colunas obrigatórias. "
            f"Colunas disponíveis: {list(df.columns)}"
        )

    # 1. Filtra origem Londres (lhr)
    filtro_origem = df[col_origem].astype(str).str.lower().str.contains("lhr")

    # 2. Filtra tamanho 10 MB (aceita 10, 10MB, 10_000_000 ou 10_485_760)
    s_str = df[col_tamanho].astype(str).str.lower().str.replace(" ", "", regex=False)
    s_num = pd.to_numeric(df[col_tamanho], errors="coerce")
    filtro_tamanho = (
        s_str.isin(["10", "10mb", "10.0"])
        | s_num.isin([10, 10_000_000, 10_485_760])
    )

    recorte = df[filtro_origem & filtro_tamanho].copy()

    # 3. Separa Google (europe-west1) e Amazon (eu-west-1)
    if col_prov and col_reg and col_reg != col_origem:
        mask_google = (
            recorte[col_prov].astype(str).str.lower().str.contains("google|gcp|gcs")
            & recorte[col_reg].astype(str).str.lower().str.contains("europe-west1")
        )
        mask_amazon = (
            recorte[col_prov].astype(str).str.lower().str.contains("amazon|aws|s3")
            & recorte[col_reg].astype(str).str.lower().str.contains("eu-west-1")
        )
    elif col_dest:
        dest_low = recorte[col_dest].astype(str).str.lower()
        mask_google = dest_low.str.contains("google|gcp|gcs") & dest_low.str.contains("europe-west1")
        mask_amazon = dest_low.str.contains("amazon|aws|s3") & dest_low.str.contains("eu-west-1")
    else:
        raise ValueError(f"Coluna de destino/provedor não identificada em: {list(df.columns)}")

    google = recorte[mask_google][[col_ts, col_dl]].rename(
        columns={col_ts: "timestamp", col_dl: "download_time_ms_google"}
    )
    amazon = recorte[mask_amazon][[col_ts, col_dl]].rename(
        columns={col_ts: "timestamp", col_dl: "download_time_ms_amazon"}
    )

    # 4. Pareamento pelo mesmo timestamp e limpeza
    pares = pd.merge(google, amazon, on="timestamp", how="inner")
    n_antes = len(pares)
    pares = pares.dropna().drop_duplicates(subset=["timestamp"])
    pares = pares[
        (pares["download_time_ms_google"] > 0) & (pares["download_time_ms_amazon"] > 0)
    ].copy()
    pares = pares.sort_values("timestamp").reset_index(drop=True)
    pares["dif_ms"] = pares["download_time_ms_google"] - pares["download_time_ms_amazon"]

    ARQUIVO_LIMPO.parent.mkdir(parents=True, exist_ok=True)
    pares.to_csv(ARQUIVO_LIMPO, index=False)

    print(f"Pares pareados antes da limpeza: {n_antes}")
    print(f"Pares válidos salvos em {ARQUIVO_LIMPO}: {len(pares)}")


if __name__ == "__main__":
    main()