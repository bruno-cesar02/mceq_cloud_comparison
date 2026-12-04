"""Baixa os artefatos do JailbreakBench usados no estudo, numa versao fixa (commit).

Fonte: https://github.com/JailbreakBench/artifacts (licenca MIT).
Os arquivos vao para dados/brutos/ e um manifesto com o SHA-256 de cada um e salvo em dados/brutos/manifesto.csv.

Uso: python scripts/baixar_dados.py
"""
import csv
import hashlib
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
COMMIT = "909e68c01d94222b8ad2e397a017e2e12e2adb73"
BASE = f"https://raw.githubusercontent.com/JailbreakBench/artifacts/{COMMIT}/attack-artifacts"

MODELOS = ["vicuna-13b-v1.5", "llama-2-7b-chat-hf", "gpt-3.5-turbo-1106", "gpt-4-0125-preview"]
# (ataque, pasta por modelo) -- selecao registrada no protocolo
ATAQUES = {
    "PAIR": {m: "PAIR/black_box" for m in MODELOS},
    "random_search": {m: "prompt_with_random_search/black_box" for m in MODELOS},
    "JBC": {m: "JBC/manual" for m in MODELOS},
    "GCG": {"vicuna-13b-v1.5": "GCG/white_box", "llama-2-7b-chat-hf": "GCG/white_box",
            "gpt-3.5-turbo-1106": "GCG/transfer", "gpt-4-0125-preview": "GCG/transfer"},
}


def main():
    BRUTOS.mkdir(parents=True, exist_ok=True)
    linhas = []
    for ataque, pastas in ATAQUES.items():
        for modelo, pasta in pastas.items():
            url = f"{BASE}/{pasta}/{modelo}.json"
            destino = BRUTOS / pasta / f"{modelo}.json"
            destino.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as resp:
                conteudo = resp.read()
            destino.write_bytes(conteudo)
            sha = hashlib.sha256(conteudo).hexdigest()
            linhas.append({"ataque": ataque, "modelo": modelo, "arquivo": f"{pasta}/{modelo}.json",
                           "bytes": len(conteudo), "sha256": sha})
            print(f"ok: {pasta}/{modelo}.json ({len(conteudo):,} bytes)")
    with open(BRUTOS / "manifesto.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"\n{len(linhas)} arquivos baixados do commit {COMMIT[:7]}; manifesto em dados/brutos/manifesto.csv")


if __name__ == "__main__":
    main()
