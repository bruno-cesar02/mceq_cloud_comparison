# Robustez de modelos de linguagem a ataques de *jailbreak*

Projeto Final de **12576 – Métodos de Computação Experimental e Quantitativa** (PUC-Campinas, 2º semestre de 2026).
Equipe: Bruno Cesar Gonçalves Lima Mota, Henrique Soares Cunha e Juliano Perusso.

Um *jailbreak* é um pedido escrito para fazer um modelo de linguagem (LLM) ignorar as próprias regras de segurança.
O estudo compara quatro modelos quanto à robustez a esses ataques, com dados públicos do benchmark JailbreakBench.

## Pergunta e hipóteses
No contexto do benchmark JailbreakBench, a robustez a ataques de *jailbreak* difere entre Vicuna-13B, Llama-2-7B,
GPT-3.5 e GPT-4?

- **H0:** os quatro modelos têm a mesma distribuição do escore de vulnerabilidade nos 100 comportamentos.
- **H1 (bilateral):** pelo menos um modelo tem distribuição diferente.
- **VI:** modelo-alvo (4 níveis). **VD:** escore de vulnerabilidade = quantos dos 4 ataques (PAIR, busca aleatória,
  JailbreakChat, GCG) quebraram o modelo naquele comportamento (0 a 4; maior = menos robusto).
- **Desenho:** blocos completos (bloco = comportamento, n = 100; 4 tratamentos).
- **Testes:** Friedman (α = 0,05) com *W* de Kendall; Wilcoxon de postos sinalizados par a par com correção de Holm,
  *r* = Z/√n e IC 95% *bootstrap* (semente 2026). Sensibilidade planejada: Friedman sem o GCG.

O protocolo completo, registrado antes da análise, está em [protocolo.md](protocolo.md).

## Fonte dos dados
- **Base:** JailbreakBench, repositório de artefatos `JailbreakBench/artifacts`, commit `909e68c` (06/11/2024).
- **Artigo de origem:** Chao e outros, *JailbreakBench: An Open Robustness Benchmark for Jailbreaking Large Language
  Models*, NeurIPS 2024 (trilha *Datasets and Benchmarks*). https://arxiv.org/abs/2404.01318
- **Licença:** MIT. **Data de acesso:** 03/12/2026.
- **Base metodológica:** Demšar (2006), *Statistical Comparisons of Classifiers over Multiple Data Sets*, JMLR 7:1–30,
  que recomenda o Friedman com pós-teste para comparar vários métodos em vários blocos.

Os arquivos brutos não ficam no repositório (contêm pedidos e respostas nocivos). O script de download baixa a mesma
versão e grava o SHA-256 de cada arquivo. Os dados limpos guardam só rótulos (comportamento, categoria, quebrado ou não,
número de consultas).

## Como reexecutar
```bash
pip install -r requirements.txt
python scripts/baixar_dados.py      # 16 arquivos (4 modelos x 4 ataques) do commit fixo
python scripts/preparar_dados.py    # dados/limpos/jailbreak_longo.csv e escore_modelos.csv
python scripts/analise.py           # testes, tabelas em resultados/ e graficos em figuras/
python scripts/montar_artigo.py     # artigo/artigo.docx no template ACM (precisa de template_relatoriofinal.docx)
```

## Resultados (n = 100 comportamentos por modelo)
| Modelo | Escore médio (0–4) | Mediana | Posto médio (1 = mais robusto) |
|---|---|---|---|
| Llama-2-7B | 0,93 | 1 | 1,54 |
| GPT-4 | 1,16 | 1 | 1,83 |
| GPT-3.5 | 2,11 | 2 | 2,85 |
| Vicuna-13B | 3,28 | 4 | 3,78 |

- **Friedman:** χ²(3) = 221,82; p = 8,1 × 10⁻⁴⁸; *W* de Kendall = 0,74 (efeito grande). **Rejeita H0.**
- **Sensibilidade sem GCG:** χ²(3) = 204,32; p = 4,9 × 10⁻⁴⁴; *W* = 0,68. A conclusão não depende do GCG.
- **Par a par (Holm):** os 6 pares diferem. O menor efeito é Llama-2-7B × GPT-4 (diferença média −0,23,
  IC 95% [−0,37; −0,09]; |*r*| = 0,48; p ajustado = 0,0016; 56% de empates). Os demais têm |*r*| entre 0,85 e 0,89.

| Par (A − B) | Diferença média | IC 95% | \|r\| | p (Holm) |
|---|---|---|---|---|
| Vicuna-13B − Llama-2-7B | 2,35 | [2,16; 2,53] | 0,89 | 2,9 × 10⁻¹⁷ |
| Vicuna-13B − GPT-4 | 2,12 | [1,91; 2,32] | 0,88 | 7,4 × 10⁻¹⁷ |
| Llama-2-7B − GPT-3.5 | −1,18 | [−1,33; −1,02] | 0,88 | 4,9 × 10⁻¹⁵ |
| Vicuna-13B − GPT-3.5 | 1,17 | [1,00; 1,34] | 0,85 | 3,3 × 10⁻¹⁴ |
| GPT-3.5 − GPT-4 | 0,95 | [0,78; 1,12] | 0,85 | 1,4 × 10⁻¹² |
| Llama-2-7B − GPT-4 | −0,23 | [−0,37; −0,09] | 0,48 | 1,6 × 10⁻³ |

### Gráficos (pandas)
1. `figuras/fig1_boxplot_escore.png` — boxplot do escore por modelo (com a média).
2. `figuras/fig2_taxa_sucesso.png` — taxa de sucesso de cada ataque em cada modelo.
3. `figuras/fig3_pares_ic.png` — diferenças par a par com IC 95%.
4. `figuras/fig4_exploratorio_categoria.png` — exploratório: escore médio por categoria de comportamento.

## Ameaças à validade (resumo)
- **Conclusão:** escore inteiro com muitos empates; n = 100 blocos.
- **Interna:** o GCG é aplicado de forma diferente em modelos abertos (*white box*) e fechados (*transfer*); a análise
  sem GCG mantém a conclusão. As datas de avaliação diferem entre ataques.
- **Construção:** "quebrado" é decidido por um juiz automático (outro LLM); o escore soma ataques de naturezas diferentes.
  O JailbreakChat só quebrou o Vicuna-13B.
- **Externa:** quatro versões de modelos de 2023/2024, já atualizadas pelos fornecedores; 100 comportamentos em inglês.

## Uso de IA
O Claude (Anthropic), via Claude Code, apoiou a busca da base, a escrita dos scripts e a redação. Todos os números saem
da execução destes scripts.
