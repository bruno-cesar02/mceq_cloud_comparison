# Comparação do tempo de download de objetos de 10 MB na nuvem

Repositório de reprodutibilidade do Projeto Final da disciplina **12576 - Métodos de Computação Experimental e Quantitativa** da PUC-Campinas, 2º semestre de 2026.

O estudo observa o tempo de download de objetos de 10 MB em provedores de armazenamento em nuvem a partir de uma origem fixa em Londres. A análise começou com Google e Amazon e foi ampliada para os 6 provedores da base, a pedido do professor (ver "Ampliação" abaixo).

## Equipe

- Bruno Cesar Gonçalves Lima Mota
- Henrique Soares Cunha
- Juliano Perusso

## Pergunta de pesquisa

No contexto de acesso a armazenamento de objetos em nuvem a partir da origem fixa `lhr` (Londres), o tempo de download de um objeto de 10 MB difere entre o Google (`europe-west1`) e a Amazon (`eu-west-1`)?

- **Hipótese nula (H0):** $\mu_{\text{Google}} = \mu_{\text{Amazon}}$
- **Hipótese alternativa (H1):** $\mu_{\text{Google}} \neq \mu_{\text{Amazon}}$
- **Tipo de estudo:** observacional
- **Desenho:** pareado pelo mesmo `timestamp`
- **Tamanho da amostra:** 5.461 pares completos
- **Nível de significância:** $\alpha = 0,05$
- **Teste principal previsto:** teste *t* pareado bilateral
- **Teste alternativo:** Wilcoxon pareado bilateral

> **Decisão registrada:** a diferença Google − Amazon tem assimetria de cerca de 27, então o teste confirmatório é o **Wilcoxon** (com Hodges-Lehmann). O *t* pareado é reportado só por transparência.

### Ampliação: 6 provedores (03/12/2026)

Na origem `lhr`, com 10 MB, a base tem 6 provedores medidos em todos os 5.461 instantes: OVH (188 km), Google (319 km), Microsoft (380 km), Amazon (526 km), Exoscale (757 km) e Scaleway (1.472 km). Isso forma um delineamento em blocos completos.

- **H0 global:** os 6 provedores têm a mesma distribuição de tempos. **H1:** pelo menos um difere.
- **Teste global:** Friedman. **Par a par:** Wilcoxon bilateral nos 15 pares, com correção de Holm.
- **Gráficos:** feitos com `DataFrame.plot` do pandas (`scripts/analise_6_provedores.py`).

O método completo, incluindo critérios de seleção, tamanho de efeito e ameaças à validade, está documentado em [protocolo.md](protocolo.md).

## Fonte dos dados

- **Conjunto de dados:** Chocolate Cloud Object Storage Transfer Speeds Dataset
- **Versão registrada:** `v1.0.0`
- **Autoria:** Chocolate Cloud ApS
- **DOI:** [10.5281/zenodo.18412125](https://doi.org/10.5281/zenodo.18412125)
- **Licença:** Creative Commons Attribution 4.0 (`CC BY 4.0`)
- **Data de acesso:** 20/11/2026

Os dados brutos não são mantidos no repositório. Eles podem ser baixados automaticamente com o script `scripts/baixar_dados.py`.

> O README oficial da base não especifica o software ou a ferramenta utilizada pelos gateways Fly.io nas medições. Essa ausência é registrada no protocolo como ameaça à validade de construção.

## Estrutura do repositório

```text
.
|-- README.MD
|-- protocolo.md
|-- requirements.txt
|-- dados/
|   |-- brutos/       # dados originais obtidos do Zenodo
|   `-- limpos/       # recorte pareado usado nas analises
|-- figuras/          # figuras geradas pelos scripts
`-- scripts/
    |-- baixar_dados.py
    |-- contagens.py
    |-- preparar_dados.py
    |-- descritiva.py
    |-- analise.py
    |-- gerar_figura.py
    `-- analise_6_provedores.py
```

### Scripts

- `baixar_dados.py`: consulta o registro do Zenodo, baixa os arquivos em `dados/brutos/` e verifica o checksum MD5.
- `preparar_dados.py`: filtra origem `lhr`, objeto de 10 MB e os dois provedores/regiões; pareia as medições pelo `timestamp` e gera `dados/limpos/recorte_lhr_10MB.csv`.
- `contagens.py`: só conta (provedores, origens, pares completos). Não lê nenhuma coluna de tempo; sustentou a escolha do recorte antes da análise.
- `descritiva.py`: estatística descritiva do recorte Google × Amazon e gráfico exploratório inicial.
- `analise.py`: testes do recorte Google × Amazon (Wilcoxon bilateral, Hodges-Lehmann, *r*, *d*z, IC bootstrap com semente 2026 e *t* pareado por transparência).
- `analise_6_provedores.py`: ampliação com 6 provedores (Friedman, 15 pares com Holm) e 4 gráficos em pandas.

> `preparar_dados.py` agora usa os nomes exatos das colunas da base. A versão anterior detectava colunas por palavra-chave, escolhia `origin_fly_region` como região do destino e gerava 0 pares.
- `gerar_figura.py`: gera `figuras/figura_artigo.png` a partir do conjunto limpo.

## Requisitos

- Python 3.10 ou superior
- Pacotes listados em `requirements.txt`

## Reprodução

### 1. Criar e ativar um ambiente virtual

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar as dependências

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Baixar os dados brutos

```bash
python scripts/baixar_dados.py
```

O script também verifica o MD5 informado pelo Zenodo.

### 4. Preparar o recorte pareado

```bash
python scripts/preparar_dados.py
```

O resultado será salvo em:

```text
dados/limpos/recorte_lhr_10MB.csv
```

### 5. Executar as análises

```bash
python scripts/contagens.py dados/brutos/chocolate_cloud_object_storage_transfer_speeds.csv  # opcional: contagens
python scripts/descritiva.py            # descritiva Google x Amazon
python scripts/analise.py               # testes Google x Amazon
python scripts/analise_6_provedores.py  # ampliacao com 6 provedores e 4 graficos
```

### 6. Gerar a figura

```bash
python scripts/gerar_figura.py
```

O gráfico será salvo em:

```text
figuras/figura_artigo.png
```

## Saídas esperadas

- `dados/limpos/recorte_lhr_10MB.csv`: pares completos de Google e Amazon pelo mesmo `timestamp`
- `figuras/figura_artigo.png`: comparação visual dos tempos e das diferenças por par
- Saída no terminal dos scripts: total de registros, pares válidos e resultados das verificações

## Números esperados (para conferir a reexecução)

| Medida | Valor |
|---|---|
| Pares Google × Amazon | 5.461 |
| Médias Google / Amazon (ms) | 182,42 / 130,82 |
| Wilcoxon bilateral | Z = 62,9; p < 1e-300; r = 0,85 |
| Hodges-Lehmann | 47,0 ms, IC 95% [46,5; 48,0] |
| d_z de Cohen | 0,70, IC 95% [0,50; 1,13] |
| Friedman (6 provedores) | χ²(5) = 14.381,9; W de Kendall = 0,53 |
| Medianas (ms) | OVH 147; Google 173; Microsoft 162; Amazon 119; Exoscale 168; Scaleway 219 |
| Pares significativos após Holm | 15 de 15 |
| Menor e maior efeito | Google–Exoscale 3,0 ms (\|r\| = 0,07); Amazon–Scaleway 99,5 ms (\|r\| = 0,86) |

Saídas da ampliação em `figuras/`: `pares_6provedores_lhr_10MB.csv`, `descritiva_6provedores_lhr_10MB.csv` e `fig6_*.png`.

## Delineamento do recorte

| Critério | Valor |
|---|---|
| Origem | `lhr` (Londres) |
| Tamanho do objeto | 10 MB |
| Destino Google | `europe-west1` |
| Destino Amazon | `eu-west-1` |
| Pareamento | Mesmo `timestamp` |
| Unidade de análise | Um par Google-Amazon |
| Resposta | `dif_ms = download_time_ms_google - download_time_ms_amazon` |

As diferenças e os testes devem ser interpretados como associações observacionais. Como os provedores não foram atribuídos aleatoriamente, os resultados não permitem inferir causalidade.
