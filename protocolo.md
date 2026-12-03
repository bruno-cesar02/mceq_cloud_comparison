# Protocolo do Projeto Final — MCEQ 12576 (PUC-Campinas, 2º sem. 2026)

- **Equipe / Membros:** Bruno Cesar Gonçalves Lima Mota, Henrique Soares Cunha, Juliano Perusso
- **Data de registro:** 20/11/2026 (antes da leitura dos tempos de download)

## Campos herdados da Ficha de Hipótese (Semana 4) atualizados
- **Problema (lacuna):** Comparar o tempo de acesso a arquivos em serviços de armazenamento para apoiar decisões de engenharia de software com base em medições empíricas públicas.
- **Pergunta de pesquisa:** No contexto de acesso a armazenamento de objetos em nuvem a partir de uma origem fixa (`lhr`, Londres), o tempo de download de um objeto de 10 MB difere entre o Google (`europe-west1`) e a Amazon (`eu-west-1`)?
- **H0:** $\mu_{\text{Google}} = \mu_{\text{Amazon}}$
- **H1 (bilateral):** $\mu_{\text{Google}} \neq \mu_{\text{Amazon}}$
- **VI (fator) e níveis:** Provedor de armazenamento em nuvem (Google vs. Amazon).
- **VD (variável de resposta) e unidade:** `download_time_ms` (tempo de download integral do objeto, em milissegundos).
- **Controle / Moderadora:** Origem fixa (`lhr` — Londres), tamanho fixo do objeto (`10 MB`), pareamento pelo mesmo instante (`timestamp`).
- **O que mudou em relação à ficha e por quê:** A ficha original comparava disco local vs. Google Drive (unilateral). Como não existe base pública com medições individuais desse cenário e o projeto proíbe coleta própria, adaptamos a VI para Google vs. Amazon e a VD para `download_time_ms` usando base pública. A H1 passou a bilateral por não haver direção teórica prévia estabelecida. Uma primeira regra de escolha de origem (maior número de pares) empatou entre três origens e foi substituída antes da leitura dos tempos pela menor diferença de distância até a origem (`lhr`).

## Campos do desenho e análise
- **Base escolhida:** Chocolate Cloud Object Storage Transfer Speeds Dataset (`v1.0.0`), Chocolate Cloud ApS (Dinamarca), DOI `10.5281/zenodo.18412125`, acesso em `20/11/2026`, licença `CC BY 4.0`.
- **Justificativa da base:** Proveniência institucional clara com DOI persistente, licença aberta (`CC BY 4.0`), 897.852 medições pareadas por instante e presença das variáveis necessárias (`timestamp`, origem, destino, tamanho, `download_time_ms`).
- **Tipo de estudo:** Observacional (sem atribuição aleatória de provedores; conclusões sem afirmações causais).
- **Desenho:** Pareado (medições simultâneas no mesmo `timestamp` a partir de `lhr`).
- **Unidade de análise e n por grupo:** Par de medições no mesmo instante (`n = 5.461` pares completos após aplicação do recorte).
- **Teste previsto, $\alpha$ e estatística:** Teste *t* pareado ($\alpha = 0,05$, bilateral) sobre a diferença $\text{Google} - \text{Amazon}$.
- **Teste alternativo (se pressupostos falharem):** Teste de postos sinalizados de Wilcoxon (bilateral, $\alpha = 0,05$) e estimador de Hodges-Lehmann caso a distribuição apresente assimetria acentuada/cauda longa.
- **Tamanho de efeito e IC:** $r = Z/\sqrt{n}$ e $d_z$ de Cohen, com intervalos de confiança de 95% via bootstrap (10.000 reamostras, semente fixa `2026`).
- **Ameaças à validade iniciais:**
  - *Conclusão:* Possível autocorrelação temporal entre medições consecutivas.
  - *Interna:* Diferença de 207 km entre `europe-west1` (319 km) e `eu-west-1` (526 km) até Londres, além de rotas de rede distintas.
  - *Construção:* Medição de armazenamento de objetos via gateways Fly.io (não Google Drive) e ausência de descrição da ferramenta de medição no Readme da base.
  - *Externa:* Recorte restrito a uma origem (`lhr`), dois provedores, tamanho de 10 MB e período de out/2024 a jan/2025.

## Complementações datadas

### 03/12/2026 — ampliação para 6 provedores (pedida na orientação do professor)
O resultado Google vs Amazon já era conhecido quando esta ampliação foi registrada; os demais pares, não. Foi acrescentada uma análise com os 6 provedores que a base tem na origem `lhr`, 10 MB: OVH `GRA` (188 km), Google `europe-west1` (319 km), Microsoft `WEST EUROPE` (380 km), Amazon `eu-west-1` (526 km), Exoscale `Geneva` (757 km) e Scaleway `Warsaw` (1.472 km). Cada um tem uma única região nesse recorte e está presente em todos os 5.461 instantes (confirmado por contagem, sem ler tempos). A base e a versão são as mesmas; nenhuma outra origem ou tamanho entra na amostra.

- **Desenho:** blocos completos (bloco = instante; k = 6 tratamentos; n = 5.461 blocos, muito acima de 30 por grupo).
- **H0 global:** os 6 provedores têm a mesma distribuição de tempo de download. **H1:** pelo menos um difere.
- **Teste global:** Friedman, $\alpha = 0,05$; tamanho de efeito: *W* de Kendall.
- **Comparações par a par (15 pares):** Wilcoxon de postos sinalizados bilateral com correção de Holm (família de 15), com Hodges-Lehmann e IC 95% (postos das médias de Walsh) e $r = Z/\sqrt{n}$.
- **Gráficos (pandas):** (1) boxplots dos 6 provedores; (2) diferenças par a par com IC; (3) tempo mediano contra distância; (4) mediana diária ao longo do tempo (exploratório).
- Tudo o que não está listado aqui é exploratório e deve ser rotulado assim. Testes confirmatórios da ampliação: 1 global + 15 par a par. O resultado Google vs Amazon passa a ser um dos 15 pares.

### 20/11/2026 — regra de escolha da origem (antes da leitura dos tempos)
A primeira regra (origem com mais pares completos) empatou entre `lhr`, `fra` e `sjc` (diferença menor que 1%) e foi substituída por: (a) menor diferença de `distance_km` entre as regiões dos dois provedores; (b) desempate pelo número de pares completos. Recorte congelado: origem `lhr`, Google `europe-west1` (319 km), Amazon `eu-west-1` (526 km), diferença de 207 km, 10.000.000 bytes, n = 5.461 pares.