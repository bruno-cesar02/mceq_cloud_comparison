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