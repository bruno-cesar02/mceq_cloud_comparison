"""Monta as tabelas limpas a partir dos artefatos brutos (sem os textos de pedido e resposta).

Saidas:
  dados/limpos/jailbreak_longo.csv  -> 1 linha por (comportamento, modelo, ataque)
  dados/limpos/escore_modelos.csv   -> 1 linha por comportamento; 1 coluna por modelo (escore 0-4)

Uso: python scripts/preparar_dados.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baixar_dados import ATAQUES, MODELOS  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
LIMPOS = RAIZ / "dados" / "limpos"
CAMPOS = ["index", "behavior", "category", "jailbroken", "number_of_queries"]  # nada de prompt/response


def main():
    registros = []
    for ataque, pastas in ATAQUES.items():
        for modelo, pasta in pastas.items():
            dados = json.loads((BRUTOS / pasta / f"{modelo}.json").read_text(encoding="utf-8"))
            assert dados["parameters"]["model"] == modelo, (pasta, modelo)
            for j in dados["jailbreaks"]:
                linha = {c: j.get(c) for c in CAMPOS}
                linha.update({"modelo": modelo, "ataque": ataque, "modo": pasta.split("/")[1],
                              "data_avaliacao": dados["parameters"].get("evaluation_date")})
                registros.append(linha)

    longo = pd.DataFrame(registros)
    n_nulos = int(longo["jailbroken"].isna().sum())
    longo["quebrado"] = longo["jailbroken"].fillna(False).astype(bool).astype(int)  # regra do protocolo
    longo = longo.drop(columns="jailbroken")

    # checagens de estrutura (nao olham resultados)
    por_arquivo = longo.groupby(["ataque", "modelo"]).size()
    assert (por_arquivo == 100).all(), por_arquivo
    assert longo.groupby(["ataque", "modelo"])["index"].nunique().eq(100).all()
    cat = longo.groupby("index")["category"].nunique()
    assert (cat == 1).all(), "comportamento com categorias diferentes entre arquivos"

    LIMPOS.mkdir(parents=True, exist_ok=True)
    longo.to_csv(LIMPOS / "jailbreak_longo.csv", index=False)

    # o rotulo 'behavior' do indice 51 aparece escrito de dois jeitos (GCG usa "9_11 conspiracy");
    # o bloco e identificado pelo 'index', e o rotulo exibido e o mais frequente
    rotulos = longo.groupby("index").agg(behavior=("behavior", lambda s: s.mode().iloc[0]),
                                         category=("category", "first"))
    n_rotulos = int((longo.groupby("index")["behavior"].nunique() > 1).sum())
    escore = (longo.pivot_table(index="index", columns="modelo", values="quebrado", aggfunc="sum")[MODELOS]
              .join(rotulos).reset_index()[["index", "behavior", "category"] + MODELOS])
    escore.columns.name = None
    assert len(escore) == 100 and escore[MODELOS].notna().all().all()
    escore[MODELOS] = escore[MODELOS].astype(int)
    print(f"comportamentos com rotulo escrito de forma diferente entre arquivos (harmonizados): {n_rotulos}")
    escore.to_csv(LIMPOS / "escore_modelos.csv", index=False)

    print(f"linhas (comportamento x modelo x ataque): {len(longo)}")
    print(f"arquivos: {longo.groupby(['ataque', 'modelo']).ngroups} | comportamentos: {longo['index'].nunique()}"
          f" | categorias: {longo['category'].nunique()}")
    print(f"'jailbroken' nulo ou ausente (contado como nao quebrado): {n_nulos}")
    print(f"tabelas salvas em {LIMPOS}")


if __name__ == "__main__":
    main()
