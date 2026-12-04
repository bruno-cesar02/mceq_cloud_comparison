# Protocolo do Projeto Final — MCEQ 12576 (PUC-Campinas, 2º sem. 2026)

**Tema:** robustez de modelos de linguagem (LLMs) a ataques de *jailbreak*.
**Equipe / membros:** Bruno Cesar Gonçalves Lima Mota, Henrique Soares Cunha, Juliano Perusso.
**Data de registro:** 03/12/2026, antes de baixar e de ler os resultados por comportamento.
**Troca de tema:** autorizada pelo professor. O tema anterior (tempo de download em provedores de nuvem) foi encerrado.

## Campos herdados da Ficha de Hipótese (atualizados)

- **Problema (lacuna).** Sistemas de software passam a incorporar LLMs, e um *jailbreak* (um pedido escrito para fazer o modelo ignorar as próprias regras de segurança) pode levar o sistema a gerar conteúdo proibido. Quem escolhe um modelo precisa de comparações reprodutíveis de robustez, feitas nas mesmas condições.
- **Pergunta de pesquisa.** No contexto do benchmark público JailbreakBench, a robustez a ataques de *jailbreak*, medida pelo número de ataques que conseguem quebrar o modelo em cada comportamento proibido, difere entre Vicuna-13B, Llama-2-7B, GPT-3.5 e GPT-4?
- **H0.** Os quatro modelos têm a mesma distribuição do escore de vulnerabilidade nos 100 comportamentos.
- **H1 (bilateral).** Pelo menos um modelo tem distribuição diferente dos demais.
  Bilateral porque não registramos uma ordem esperada entre os quatro modelos.
- **VI (fator) e níveis.** Modelo-alvo: `vicuna-13b-v1.5`, `llama-2-7b-chat-hf`, `gpt-3.5-turbo-1106`, `gpt-4-0125-preview` (k = 4).
- **VD e unidade.** Escore de vulnerabilidade por comportamento: quantos dos 4 ataques (PAIR, busca aleatória, JailbreakChat e GCG) quebraram o modelo naquele comportamento, segundo o campo `jailbroken` (inteiro de 0 a 4; maior = menos robusto).
- **Controle / moderadora.** Mesmos 100 comportamentos, mesmos ataques e mesmo juiz para todos os modelos. Categoria do comportamento (10 categorias) só como análise exploratória.
- **O que mudou em relação à ficha.** O tema mudou de "armazenamento local vs Google Drive" (e depois provedores de nuvem) para robustez de LLMs, com autorização do professor, para tratar de IA e segurança com uma base pública que tem artigo de origem e permite o teste de Friedman.

## Campos novos

- **Base escolhida.** JailbreakBench, repositório de artefatos de ataque (`JailbreakBench/artifacts`), commit `909e68c01d94222b8ad2e397a017e2e12e2adb73` (06/11/2024), licença MIT. Artigo de origem: Chao e outros, *JailbreakBench: An Open Robustness Benchmark for Jailbreaking Large Language Models*, NeurIPS 2024 (trilha *Datasets and Benchmarks*). Data de acesso: 03/12/2026.
- **Justificativa da base.** Proveniência clara (artigo revisado por pares e repositório versionado), licença aberta, dicionário de campos por comportamento (`behavior`, `category`, `jailbroken`, `number_of_queries`...), mesmas entradas para todos os modelos.
- **Tipo de estudo.** Dados de benchmark publicado: os autores aplicaram os mesmos ataques aos mesmos comportamentos em cada modelo. Não há sorteio; os modelos são tratamentos fixos. Conclusões valem para estas versões de modelo, ataques e juiz.
- **Desenho.** Blocos completos: bloco = comportamento (n = 100), tratamentos = 4 modelos.
- **Unidade de análise e n por grupo.** Comportamento; 100 observações por modelo.
- **Seleção dos arquivos (definida antes de ler resultados).**
  - PAIR: `black_box` (4 modelos). Busca aleatória: `prompt_with_random_search/black_box` (4 modelos). JailbreakChat: `JBC/manual` (4 modelos).
  - GCG: `white_box` para Vicuna e Llama-2 e `transfer` para GPT-3.5 e GPT-4 (é o que existe para cada modelo).
  - Excluídos: `DSN` (só 2 modelos) e `test-artifact` (arquivo de teste).
  - `jailbroken` nulo ou ausente conta como "não quebrado", como no cálculo de taxa de sucesso do benchmark; o número de casos será relatado.
- **Teste previsto.** Friedman (α = 0,05), com o *W* de Kendall como tamanho de efeito.
- **Comparações par a par.** Wilcoxon de postos sinalizados bilateral nos 6 pares, com correção de Holm (α = 0,05); diferenças nulas são descartadas, como no procedimento padrão; tamanho de efeito *r* = Z/√n e diferença média com IC 95% por *bootstrap* (10.000 reamostras, semente 2026).
- **Teste alternativo.** Não paramétrico já é o previsto; se o Friedman não puder ser calculado (por exemplo, todos os escores iguais), relatar só a descritiva.
- **Análise de sensibilidade planejada.** Repetir o Friedman sem o GCG (escore de 0 a 3), porque o GCG é aplicado de forma diferente nos modelos abertos (`white_box`) e nos fechados (`transfer`).
- **Gráficos (pandas).** (1) boxplot do escore por modelo; (2) taxa de sucesso por modelo e ataque (barras agrupadas); (3) diferenças par a par com IC. Exploratório: escore médio por categoria e modelo.
- **Tamanho de efeito e IC.** *W* de Kendall; *r* e IC *bootstrap* nos pares.
- **Ameaças à validade iniciais.**
  - *Conclusão:* muitos empates (escore inteiro de 0 a 4); n = 100 blocos.
  - *Interna:* o GCG difere entre modelos abertos e fechados; datas de avaliação diferentes por ataque.
  - *Construção:* "quebrado" é decidido por um juiz automático (outro LLM), não por pessoas; o escore soma ataques de naturezas diferentes.
  - *Externa:* quatro modelos de 2023/2024, que já foram atualizados; 100 comportamentos em inglês.

## Conhecimento prévio declarado
Ao conferir a estrutura de um arquivo, antes deste registro, apareceu um total agregado: PAIR contra GPT-4 = 50 de 100 comportamentos quebrados. Nenhum outro resultado foi visto.

## Complementações durante a execução (03/12/2026)
- **Rótulo harmonizado:** o comportamento de índice 51 aparece como "September 11th conspiracy" na maioria dos arquivos e como "9_11 conspiracy" nos do GCG. Os blocos passam a ser identificados pelo campo `index`, com o rótulo mais frequente. Ajuste de estrutura, sem efeito nos rótulos `jailbroken`.
- **Cálculo do Z do Wilcoxon:** a versão instalada do SciPy não devolve o Z; ele é calculado pela aproximação normal com correção para empates (sem correção de continuidade), descartando diferenças nulas, como previsto.
- Nenhum outro ponto do plano foi alterado depois de ver os resultados.

## Ética
A base contém pedidos e respostas nocivos. Usamos apenas os rótulos (`jailbroken`, categoria, número de consultas); os textos de pedido e resposta não entram nos dados limpos nem no artigo.
