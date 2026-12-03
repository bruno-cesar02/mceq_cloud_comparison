import hashlib
import json
import urllib.request
import zipfile
import gzip
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_BRUTOS = RAIZ / "dados" / "brutos"
PASTA_BRUTOS.mkdir(parents=True, exist_ok=True)

RECORD_ID = "18412125"
API_URL = f"https://zenodo.org/api/records/{RECORD_ID}"


def calcular_md5(caminho: Path) -> str:
    h = hashlib.md5()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    print(f"Consultando metadados no Zenodo (DOI 10.5281/zenodo.{RECORD_ID})...")
    req = urllib.request.Request(API_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        dados = json.loads(resp.read().decode("utf-8"))

    arquivos = dados.get("files", [])
    if not arquivos:
        raise RuntimeError("Nenhum arquivo encontrado no registro do Zenodo.")

    for arq in arquivos:
        nome = arq["key"]
        url_download = arq["links"]["self"]
        checksum_esperado = arq.get("checksum", "").replace("md5:", "")
        destino = PASTA_BRUTOS / nome

        print(f"\nBaixando: {nome} ...")
        urllib.request.urlretrieve(url_download, destino)

        md5_local = calcular_md5(destino)
        print(f"MD5 calculado: {md5_local}")
        if checksum_esperado:
            status = "OK" if md5_local == checksum_esperado else f"DIVERGENTE (esperado: {checksum_esperado})"
            print(f"Verificação MD5: {status}")

        if destino.suffix.lower() == ".zip":
            print(f"Extraindo {nome}...")
            with zipfile.ZipFile(destino, "r") as zf:
                zf.extractall(PASTA_BRUTOS)
        elif destino.suffix.lower() == ".gz":
            saida_csv = PASTA_BRUTOS / destino.stem
            print(f"Descompactando {nome} -> {saida_csv.name}...")
            with gzip.open(destino, "rb") as f_in, open(saida_csv, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)

    print("\nDownload concluído em dados/brutos/.")


if __name__ == "__main__":
    main()