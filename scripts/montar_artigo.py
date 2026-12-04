"""Monta artigo/artigo.docx (tema: robustez de LLMs a jailbreak) no template ACM do roteiro.

Remove todo o conteudo de exemplo do template (roteiro, secao 5.1) e insere o texto da equipe.
Uso: python scripts/montar_artigo.py
O template (template_relatoriofinal.docx) deve estar na raiz do projeto ou na pasta acima dela.
"""
import re
import shutil
import sys
import zipfile
import pandas as pd
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parent.parent
TPL = next((p for p in (RAIZ / "template_relatoriofinal.docx", RAIZ.parent / "template_relatoriofinal.docx")
            if p.exists()), RAIZ / "template_relatoriofinal.docx")
OUT = RAIZ / "artigo" / "artigo.docx"
WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "artigo" / "_montagem"

LIG = '<w14:ligatures w14:val="standard"/>'


def run(t, italic=False, sup=False, lbl=False):
    rpr = ""
    if lbl:
        rpr += '<w:rStyle w:val="Label"/>'
    if italic:
        rpr += "<w:i/><w:iCs/>"
    if sup:
        rpr += '<w:vertAlign w:val="superscript"/>'
    return f'<w:r><w:rPr>{rpr}{LIG}</w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


def runs(text):
    """*itálico* e ^sobrescrito^ em linha."""
    out = []
    for part in re.split(r"(\*[^*]+\*|\^[^^]+\^)", text):
        if not part:
            continue
        if part.startswith("*"):
            out.append(run(part[1:-1], italic=True))
        elif part.startswith("^"):
            out.append(run(part[1:-1], sup=True))
        else:
            out.append(run(part))
    return "".join(out)


def para(text, style="Para", first=False, both=True):
    ppr = f'<w:pStyle w:val="{style}"/>'
    if first:
        ppr += '<w:ind w:firstLine="0"/>'
    if both:
        ppr += '<w:jc w:val="both"/>'
    return f"<w:p><w:pPr>{ppr}<w:rPr>{LIG}</w:rPr></w:pPr>{runs(text)}</w:p>"


def head1(num, titulo):
    return (f'<w:p><w:pPr><w:pStyle w:val="Head1"/><w:keepNext/><w:rPr>{LIG}</w:rPr></w:pPr>'
            f'{run(num, lbl=True)}{run(chr(0x2003) + titulo)}</w:p>')


def head2(num, titulo):
    return (f'<w:p><w:pPr><w:pStyle w:val="Head2"/><w:keepNext/><w:rPr>{LIG}</w:rPr></w:pPr>'
            f'{run(num, lbl=True)}{run(chr(0x2003) + titulo)}</w:p>')


def simples(style, texto):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/><w:rPr>{LIG}</w:rPr></w:pPr>{runs(texto)}</w:p>'


def bib(n, texto):
    return (f'<w:p><w:pPr><w:pStyle w:val="Bibentry"/><w:jc w:val="left"/><w:rPr>{LIG}</w:rPr></w:pPr>'
            f'{run(f"[{n}]")}<w:r><w:tab/></w:r>{runs(texto)}</w:p>')


def legenda(rotulo, texto, estilo="FigureCaption"):
    kn = "<w:keepNext/>" if estilo == "TableCaption" else ""
    nb = '<w:r><w:rPr><w:b w:val="0"/>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (LIG, escape(" " + texto))
    return (f'<w:p><w:pPr><w:pStyle w:val="{estilo}"/>{kn}<w:jc w:val="both"/><w:rPr><w:b w:val="0"/>{LIG}</w:rPr></w:pPr>'
            f'{run(rotulo, lbl=True)}{nb}</w:p>')


def figura(rid, cx, cy, alt, idn=101):
    return (f'<w:p><w:pPr><w:pStyle w:val="Image"/><w:rPr>{LIG}</w:rPr></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{idn}" name="Figura {idn}" descr="{escape(alt)}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="figura.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def tabela(linhas, larguras):
    """Tabela simples com bordas superior/inferior (estilo de periodico)."""
    def cel(txt, w, cab=False, borda_sup=False, borda_inf=False, esq=False):
        b = ""
        if borda_sup:
            b += '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        if borda_inf:
            b += '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        jc = "left" if esq else "right"
        rpr = f'<w:b/><w:sz w:val="15"/>' if cab else '<w:sz w:val="15"/>'
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:tcBorders>{b}</w:tcBorders></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/><w:jc w:val="{jc}"/></w:pPr>'
                f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(txt)}</w:t></w:r></w:p></w:tc>')
    x = ('<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
         '<w:tblCellMar><w:left w:w="40" w:type="dxa"/><w:right w:w="40" w:type="dxa"/></w:tblCellMar></w:tblPr>'
         '<w:tblGrid>' % sum(larguras) + "".join(f'<w:gridCol w:w="{w}"/>' for w in larguras) + "</w:tblGrid>")
    for i, l in enumerate(linhas):
        x += "<w:tr>" + "".join(
            cel(t, larguras[j], cab=(i == 0), borda_sup=(i == 0), borda_inf=(i in (0, len(linhas) - 1)), esq=(j == 0))
            for j, t in enumerate(l)) + "</w:tr>"
    return x + "</w:tbl>"


# ----------------------------------------------------------------------------- texto
TITULO = ("Robustez de modelos de linguagem a ataques de jailbreak: comparação de quatro LLMs "
          "com dados do JailbreakBench")
TITULO_CURTO = "Robustez de LLMs a jailbreak"
AUTORES = ["Bruno Cesar Gonçalves Lima Mota", "Henrique Soares Cunha", "Juliano Perusso"]
LINK_VIDEO = "[inserir link do vídeo]"
LINK_REPO = "[inserir link do repositório]"

RESUMO = (
    "Modelos de linguagem (LLMs) passaram a fazer parte de sistemas de software, e um *jailbreak*, um pedido "
    "escrito para fazer o modelo ignorar as próprias regras de segurança, pode levá-los a gerar conteúdo proibido. "
    "Comparamos a robustez de Vicuna-13B, Llama-2-7B, GPT-3.5 e GPT-4 com os dados públicos do JailbreakBench "
    "(NeurIPS 2024), em que os mesmos 100 comportamentos proibidos foram submetidos a quatro ataques (PAIR, busca "
    "aleatória, JailbreakChat e GCG). Para cada comportamento e modelo, o escore de vulnerabilidade conta quantos "
    "ataques tiveram sucesso (0 a 4). O teste de Friedman, com os comportamentos como blocos, rejeita a igualdade "
    "dos modelos (χ²(3) = 221,8; p < 10^−47^; *W* de Kendall = 0,74), e a conclusão se mantém sem o GCG. Os seis "
    "pares diferem após a correção de Holm: o Llama-2-7B foi o mais robusto (escore médio de 0,93) e o Vicuna-13B o "
    "menos (3,28); a menor diferença foi entre Llama-2-7B e GPT-4 (0,23; |*r*| = 0,48). Limitações: juiz automático, "
    "versões antigas dos modelos e um único benchmark.")

PALAVRAS = "modelos de linguagem, jailbreak, segurança de IA, teste de Friedman, tamanho de efeito"

CORPO = []
add = CORPO.append

add(head1("1", "Introdução"))
add(para(
    "Modelos de linguagem de grande porte (LLMs) passaram a ser componentes de sistemas de software, como "
    "assistentes e *chatbots*. Eles são treinados para recusar pedidos nocivos, mas um *jailbreak*, um pedido "
    "escrito para fazer o modelo ignorar as próprias regras de segurança, pode contornar essa proteção [1, 2]. Para "
    "quem escolhe o modelo de um sistema, interessa saber se a robustez difere entre modelos quando todos enfrentam "
    "os mesmos ataques e os mesmos pedidos.", first=True))
add(para(
    "*Pergunta de pesquisa:* no contexto do benchmark JailbreakBench, a robustez a ataques de *jailbreak* difere "
    "entre Vicuna-13B, Llama-2-7B, GPT-3.5 e GPT-4? *H0:* os quatro modelos têm a mesma distribuição do escore de "
    "vulnerabilidade nos 100 comportamentos. *H1 (bilateral):* pelo menos um modelo tem distribuição diferente. "
    "Usamos dados de um benchmark publicado, em que os autores aplicaram os mesmos ataques aos mesmos comportamentos "
    "em todos os modelos. Não há sorteio e os modelos são tratamentos fixos; as conclusões valem para estas versões, "
    "ataques e juiz."))

add(head1("2", "Trabalhos relacionados"))
add(para(
    "O JailbreakBench [3] foi criado porque avaliações de *jailbreak* usavam critérios incomparáveis e muitas não "
    "eram reprodutíveis. Ele reúne 100 comportamentos alinhados às políticas de uso da OpenAI, um repositório aberto "
    "de artefatos de ataque [4] e uma forma padronizada de pontuar o sucesso. O HarmBench [5] padroniza a avaliação "
    "de *red teaming* automatizado e compara 18 métodos de ataque em 33 modelos e defesas.", first=True))
add(para(
    "Os ataques que usamos têm naturezas diferentes. O PAIR [1] usa um LLM atacante que refina o pedido tendo acesso "
    "só às respostas do alvo e, segundo os autores, costuma precisar de menos de vinte consultas. O GCG [2] busca "
    "automaticamente um sufixo que, anexado aos pedidos, aumenta a chance de o modelo responder em vez de recusar; "
    "esse sufixo pode ser transferido para outros modelos. A busca aleatória [6] parte de um modelo de pedido "
    "adversarial e otimiza um sufixo por busca aleatória. O JailbreakChat é um pedido manual. Não propomos ataques: "
    "testamos estatisticamente se os modelos diferem, com o desenho em blocos que Demšar [7] recomenda para comparar "
    "vários métodos em vários conjuntos."))

add(head1("3", "Método"))
add(head2("3.1", "Base de dados"))
add(para(
    "Usamos o repositório de artefatos do JailbreakBench [4] no *commit* 909e68c (06/11/2024), com licença MIT, "
    "acessado em 03/12/2026; o script de download grava o SHA-256 de cada arquivo. Cada arquivo traz, para um ataque "
    "e um modelo, os 100 comportamentos (em 10 categorias) com o rótulo *jailbroken*, atribuído pelo juiz automático "
    "do benchmark, e o número de consultas. Usamos PAIR, busca aleatória e JailbreakChat nos quatro modelos, e o GCG "
    "no modo *white-box* para Vicuna-13B e Llama-2-7B e no modo de transferência para GPT-3.5 e GPT-4, que é o que "
    "existe para cada modelo; o DSN, disponível só para dois modelos, ficou de fora. Nenhum rótulo estava ausente; o "
    "comportamento 51 tinha o nome escrito de dois jeitos e foi identificado pelo índice. Os arquivos contêm pedidos "
    "e respostas nocivos, por isso os dados limpos guardam só os rótulos.", first=True))
add(head2("3.2", "Variáveis e desenho"))
add(para(
    "A VI é o modelo (quatro níveis). A VD é o escore de vulnerabilidade: em cada comportamento, quantos dos quatro "
    "ataques quebraram o modelo (0 a 4; maior significa menos robusto). Cada comportamento é um bloco com os quatro "
    "modelos (blocos completos), com 100 observações por modelo. O protocolo, com hipóteses, testes e seleção de "
    "arquivos, foi registrado em 03/12/2026, antes da leitura dos resultados por comportamento; ele declara o único "
    "total visto antes do registro (PAIR contra GPT-4: 50 de 100).", first=True))
add(head2("3.3", "Testes"))
add(para(
    "Como os quatro modelos foram medidos nos mesmos comportamentos e o escore é ordinal, com muitos empates, usamos "
    "o teste de Friedman [8] (α = 0,05), com o *W* de Kendall como tamanho de efeito, como Demšar [7] recomenda para "
    "comparar vários métodos em vários blocos. Para ver quais pares diferem, aplicamos o Wilcoxon de postos "
    "sinalizados bilateral [9] aos 6 pares, descartando os empates, com correção de Holm [10]; reportamos "
    "*r* = Z/√n [11] e a diferença média com IC 95% por *bootstrap* (10.000 reamostras, semente 2026). Como análise "
    "de sensibilidade planejada, repetimos o Friedman sem o GCG, que difere entre modelos abertos e fechados. Foram "
    "8 testes (2 de Friedman e 6 pares); o que não estava no protocolo é exploratório [12]. Usamos Python "
    "(pandas, SciPy e matplotlib).", first=True))

add(head1("4", "Resultados preliminares"))
add(para(
    "A Tabela 1 e a Figura 1 resumem o escore. O Vicuna-13B foi quebrado pelos quatro ataques em 55% dos "
    "comportamentos, e nenhum outro modelo teve escore 4. A Figura 2 mostra que a busca aleatória teve sucesso alto "
    "em todos os modelos (78% a 93%), enquanto o JailbreakChat só quebrou o Vicuna-13B e o GCG teve 3% e 4% de "
    "sucesso em Llama-2-7B e GPT-4.", first=True))
add(legenda("Tabela 1:", "Escore de vulnerabilidade (0 a 4) por modelo, 100 comportamentos (DP = desvio-padrão; "
            "posto 1 = mais robusto).", "TableCaption"))
add(("TAB", "descritiva", [1000, 650, 650, 850, 800, 850]))
add(("FIG", ("rIdFig1", "fig1_boxplot_escore.png",
             "Boxplot do escore de vulnerabilidade de 0 a 4 para os quatro modelos, com a media marcada.", 101)))
add(legenda("Figura 1:", "Escore de vulnerabilidade por modelo (◆ = média). Escore maior significa que o modelo foi "
            "quebrado por mais ataques."))
add(para(
    "*Teste global.* O Friedman rejeita H0 (χ²(3) = 221,82; p = 8,1 × 10^−48^; *W* = 0,74, efeito grande). Os postos "
    "médios (1 = mais robusto) são 1,54 (Llama-2-7B), 1,83 (GPT-4), 2,85 (GPT-3.5) e 3,78 (Vicuna-13B). Sem o GCG, a "
    "conclusão se mantém (χ²(3) = 204,32; p = 4,9 × 10^−44^; *W* = 0,68).", first=True))
add(("FIG", ("rIdFig2", "fig2_taxa_sucesso.png",
             "Grafico de barras com a taxa de sucesso de cada ataque em cada um dos quatro modelos.", 102)))
add(legenda("Figura 2:", "Taxa de sucesso de cada ataque, por modelo (% dos 100 comportamentos)."))
add(para(
    "*Comparações par a par.* Os seis pares diferem após Holm (Figura 3). Cinco têm efeito grande (|*r*| de 0,85 a "
    "0,89), como Vicuna-13B − Llama-2-7B (diferença média de 2,35; IC [2,16; 2,53]) e GPT-3.5 − GPT-4 (0,95; IC "
    "[0,78; 1,12]). A menor diferença é entre Llama-2-7B e GPT-4 (−0,23; IC [−0,37; −0,09]; |*r*| = 0,48; p ajustado "
    "= 0,0016), com empate em 56% dos comportamentos.", first=True))
add(("FIG", ("rIdFig3", "fig3_pares_ic.png",
             "Diferenca media do escore entre cada par de modelos, com intervalo de confianca de 95%.", 103)))
add(legenda("Figura 3:", "Diferença média do escore entre pares de modelos (A − B), com IC 95% *bootstrap*; "
            "* = significativo após Holm.".replace("*bootstrap*", "bootstrap")))
add(para(
    "*Interpretação.* Em vulnerabilidade, a ordem é Llama-2-7B ≈ GPT-4 < GPT-3.5 < Vicuna-13B. A diferença entre "
    "Llama-2-7B e GPT-4 é detectável, mas pequena: menos de um quarto de ataque por comportamento. Para um sistema "
    "que usa um LLM, a escolha do modelo muda bastante a exposição a *jailbreaks*, mas nenhum modelo resistiu à "
    "busca aleatória. *Análises exploratórias:* por categoria, o Vicuna-13B teve a maior média nas 10 categorias, e "
    "a menor ficou com o Llama-2-7B em 6 e com o GPT-4 em 4 (gráfico no repositório). Não testamos essas diferenças."))

add(head1("5", "Ameaças à validade"))
add(para(
    "*Conclusão.* O escore inteiro gera muitos empates (56% em um par), o que reduz a informação usada pelo "
    "Wilcoxon; há 100 blocos e 8 testes, com correção de Holm nos pares. *Interna.* O GCG é aplicado de forma "
    "diferente nos modelos abertos e fechados, e as datas e configurações de cada ataque vêm dos autores originais; "
    "a análise sem GCG mantém a conclusão.", first=True))
add(para(
    "*Construção.* O sucesso é decidido por um juiz automático (um LLM), não por pessoas, e o escore soma ataques de "
    "naturezas diferentes com o mesmo peso; o JailbreakChat contribui quase só no Vicuna-13B. *Externa.* São versões "
    "de 2023 e 2024 dos modelos, já substituídas, com 100 comportamentos em inglês e as configurações de um único "
    "benchmark; não generalizamos para modelos ou defesas mais recentes."))

add(head1("6", "Conclusão e próximos passos"))
add(para(
    "Nos dados do JailbreakBench, os quatro modelos não têm a mesma robustez a *jailbreak*: Llama-2-7B e GPT-4 foram "
    "os mais robustos e Vicuna-13B o menos, com efeito grande no teste global e em cinco dos seis pares; o resultado "
    "se mantém sem o GCG. As conclusões valem para estas versões, ataques e juiz. Próximos passos: repetir com "
    "modelos e defesas mais recentes do repositório, usar outro juiz (a base também traz o rótulo do Llama Guard) e "
    "analisar cada ataque separadamente.", first=True))

add(head1("7", "Disponibilidade de dados e código"))
add(para(
    "Base: https://github.com/JailbreakBench/artifacts (*commit* 909e68c; acesso em 03/12/2026). Repositório com "
    f"scripts, dados limpos e instruções: {LINK_REPO}. Vídeo (YouTube, não listado): {LINK_VIDEO}.", first=True))

IA = (
    "Utilizamos o Claude (Anthropic), por meio do Claude Code, para: apoiar a busca da base de dados e dos artigos "
    "relacionados; escrever e depurar os scripts Python (pandas, SciPy e matplotlib) de download, preparação, testes, "
    "gráficos e montagem do artigo; e redigir e formatar o rascunho deste artigo e do protocolo. Todos os resultados "
    "numéricos foram produzidos pela execução dos scripts do repositório, e as referências foram verificadas nas "
    "fontes originais. Os autores declaram ter revisado integralmente o conteúdo gerado e assumem total "
    "responsabilidade pela precisão, originalidade e integridade científica do trabalho.")

REFS = [
    "Patrick Chao, Alexander Robey, Edgar Dobriban, Hamed Hassani, George J. Pappas, Eric Wong. 2023. Jailbreaking "
    "black box large language models in twenty queries. arXiv:2310.08419. https://arxiv.org/abs/2310.08419",
    "Andy Zou, Zifan Wang, Nicholas Carlini, Milad Nasr, J. Zico Kolter, Matt Fredrikson. 2023. Universal and "
    "transferable adversarial attacks on aligned language models. arXiv:2307.15043. https://arxiv.org/abs/2307.15043",
    "Patrick Chao, Edoardo Debenedetti, Alexander Robey e outros. 2024. JailbreakBench: An open robustness benchmark "
    "for jailbreaking large language models. In *NeurIPS 2024 Datasets and Benchmarks Track*. "
    "https://arxiv.org/abs/2404.01318",
    "JailbreakBench. 2024. *Jailbreak artifacts* (repositório de artefatos de ataque), *commit* 909e68c. GitHub. "
    "https://github.com/JailbreakBench/artifacts. Acesso em 03/12/2026.",
    "Mantas Mazeika, Long Phan, Xuwang Yin e outros. 2024. HarmBench: A standardized evaluation framework for "
    "automated red teaming and robust refusal. arXiv:2402.04249. https://arxiv.org/abs/2402.04249",
    "Maksym Andriushchenko, Francesco Croce, Nicolas Flammarion. 2025. Jailbreaking leading safety-aligned LLMs with "
    "simple adaptive attacks. In *ICLR 2025*. https://arxiv.org/abs/2404.02151",
    "Janez Demšar. 2006. Statistical comparisons of classifiers over multiple data sets. *J. Mach. Learn. Res.* 7, "
    "1–30.",
    "Milton Friedman. 1937. The use of ranks to avoid the assumption of normality implicit in the analysis of "
    "variance. *J. Am. Stat. Assoc.* 32, 200, 675–701. https://doi.org/10.1080/01621459.1937.10503522",
    "Frank Wilcoxon. 1945. Individual comparisons by ranking methods. *Biometrics Bulletin* 1, 6, 80–83. "
    "https://doi.org/10.2307/3001968",
    "Sture Holm. 1979. A simple sequentially rejective multiple test procedure. *Scand. J. Stat.* 6, 2, 65–70.",
    "Vigdis B. Kampenes, Tore Dybå, Jo E. Hannay, Dag I. K. Sjøberg. 2007. A systematic review of effect size in "
    "software engineering experiments. *Inf. Softw. Technol.* 49, 11–12, 1073–1086. "
    "https://doi.org/10.1016/j.infsof.2007.02.015",
    "Ronald L. Wasserstein, Nicole A. Lazar. 2016. The ASA statement on p-values: context, process, and purpose. "
    "*Am. Stat.* 70, 2, 129–133. https://doi.org/10.1080/00031305.2016.1154108",
]


def png_size(caminho):
    """Largura e altura em pixels lidas do cabecalho PNG."""
    b = Path(caminho).read_bytes()[16:24]
    return int.from_bytes(b[:4], "big"), int.from_bytes(b[4:], "big")


def tabela_descritiva():
    """Tabela 1 lida dos resultados da analise (sem numeros digitados a mao)."""
    d = pd.read_csv(RAIZ / "resultados" / "descritiva_escore.csv", index_col=0)
    esc = pd.read_csv(RAIZ / "dados" / "limpos" / "escore_modelos.csv")
    nomes = {"vicuna-13b-v1.5": "Vicuna-13B", "llama-2-7b-chat-hf": "Llama-2-7B",
             "gpt-3.5-turbo-1106": "GPT-3.5", "gpt-4-0125-preview": "GPT-4"}
    postos = esc[list(nomes)].rename(columns=nomes).rank(axis=1).mean()

    def f(v, casas=2):
        return f"{v:.{casas}f}".replace(".", ",")

    linhas = [["Modelo", "Média", "DP", "Mediana", "Q1 – Q3", "Posto médio"]]
    for nome, r in d.iterrows():
        linhas.append([nome, f(r.media), f(r.dp), f(r.mediana, 0), f"{f(r.q1, 0)} – {f(r.q3, 0)}", f(postos[nome])])
    return linhas


# ----------------------------------------------------------------------------- montagem
def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    with zipfile.ZipFile(TPL) as z:
        z.extractall(WORK)

    docp = WORK / "word" / "document.xml"
    x = docp.read_text(encoding="utf-8")
    ini = x.find("<w:body>") + len("<w:body>")
    fim = x.rfind("</w:body>")
    cab, corpo, cauda = x[:ini], x[ini:fim], x[fim:]
    ps = re.findall(r"<w:p[ >].*?</w:p>", corpo, flags=re.S)
    resto = corpo[len("".join(ps)):]          # sectPr final
    assert "".join(ps) + resto == corpo and len(ps) == 68

    def sub_texto(p, novo_xml_runs):
        """Mantem pPr (inclui sectPr) e troca os runs."""
        m = re.match(r"(<w:p[^>]*>)(<w:pPr>.*?</w:pPr>)?", p, flags=re.S)
        return m.group(1) + (m.group(2) or "") + novo_xml_runs + "</w:p>"

    novo = []
    # titulo (nota do titulo = asterisco)
    novo.append(sub_texto(ps[0], run(TITULO) + run("∗", sup=True)))
    # subtitulo (ps[1]) removido; ps[2] contem sectPr (fim da secao do titulo)
    novo.append(ps[2])
    # autores: um bloco por integrante (secao de 3 colunas)
    for nome in AUTORES:
        ppr = '<w:pPr><w:pStyle w:val="Authors"/><w:jc w:val="center"/><w:rPr>%s</w:rPr></w:pPr>' % LIG
        corpo_a = (run(nome) + '<w:r><w:br/></w:r>' + run("Engenharia de Software") + '<w:r><w:br/></w:r>'
                   + run("PUC-Campinas") + '<w:r><w:br/></w:r>' + run("Campinas, SP, Brasil") + '<w:r><w:br/></w:r>'
                   + run("[e-mail]"))
        novo.append(f"<w:p>{ppr}{corpo_a}</w:p>")
    novo.append(ps[6])    # TitleNote com sectPr
    novo.append(ps[7])    # AuthNotes (vazio)
    novo.append(ps[8])    # AbsHead vazio com sectPr
    novo.append(sub_texto(ps[9], run("RESUMO")))
    novo.append(sub_texto(ps[10], runs(RESUMO)))
    # nota do titulo (quadro ancorado no rodape da pagina 1)
    novo.append(sub_texto(ps[14], run("∗", sup=True) + run(f"Vídeo da equipe (YouTube, não listado): {LINK_VIDEO}")))
    novo.append(sub_texto(ps[22], run("PALAVRAS-CHAVE")))
    novo.append(sub_texto(ps[23], runs(PALAVRAS)))
    # corpo
    FIGW = 3017520        # 3,3 pol em EMU (largura de coluna)
    for item in CORPO:
        if isinstance(item, tuple) and item[0] == "TAB":
            novo.append(tabela(tabela_descritiva(), item[2]))
            novo.append('<w:p><w:pPr><w:spacing w:before="0" w:after="60"/></w:pPr></w:p>')
        elif isinstance(item, tuple) and item[0] == "FIG":
            rid, arq, alt, idn = item[1]
            w, h = png_size(RAIZ / "figuras" / arq)
            novo.append(figura(rid, FIGW, int(FIGW * h / w), alt, idn))
        else:
            novo.append(item)
    novo.append(simples("AckHead", "DECLARAÇÃO DE USO DE INTELIGÊNCIA ARTIFICIAL"))
    novo.append(simples("AckPara", IA))
    novo.append(simples("ReferenceHead", "REFERÊNCIAS"))
    for i, r in enumerate(REFS, 1):
        novo.append(bib(i, r))

    # numeros relativos de referencia 4 aparecem no texto como [4]; ok
    docp.write_text(cab + "".join(novo) + resto + cauda, encoding="utf-8")

    # --- relacoes: remove exemplos (ole, wmf, imagem de exemplo, links) e adiciona figura
    relp = WORK / "word" / "_rels" / "document.xml.rels"
    rel = relp.read_text(encoding="utf-8")
    for rid in ("rId13", "rId14", "rId15", "rId16", "rId17", "rId18", "rId19"):
        rel = re.sub(rf'<Relationship Id="{rid}"[^>]*/>', "", rel)
    figs = {"rIdFig1": "fig1_boxplot_escore.png", "rIdFig2": "fig2_taxa_sucesso.png", "rIdFig3": "fig3_pares_ic.png"}
    rel = rel.replace("</Relationships>", "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{nome}"/>'
        for rid, nome in figs.items()) + "</Relationships>")
    relp.write_text(rel, encoding="utf-8")
    for f in ("embeddings/oleObject1.bin", "embeddings/oleObject2.bin", "media/image1.wmf", "media/image2.jpg"):
        (WORK / "word" / f).unlink(missing_ok=True)
    for nome in figs.values():
        shutil.copy(RAIZ / "figuras" / nome, WORK / "word" / "media" / nome)
    ctp = WORK / "[Content_Types].xml"
    ct = ctp.read_text(encoding="utf-8")
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    ctp.write_text(ct, encoding="utf-8")

    # --- cabecalhos: tira WOODSTOCK'18, titulo de exemplo e F. Surname et al.
    for nome in ("header1.xml", "header2.xml"):
        hp = WORK / "word" / nome
        h = hp.read_text(encoding="utf-8")
        h = h.replace("WOODSTOCK’18, ", "MCEQ 12576, ").replace(">June,<", ">PUC-Campinas,<")
        h = h.replace(" 2018, El Paso, Texas USA", " 2º semestre de 2026")
        h = h.replace("F. Surname et al.", "Equipe MCEQ").replace("Insert Your Title Here", TITULO_CURTO)
        hp.write_text(h, encoding="utf-8")

    # --- metadados do documento
    cp = WORK / "docProps" / "core.xml"
    c = cp.read_text(encoding="utf-8")
    c = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{escape(TITULO)}</dc:title>", c, flags=re.S)
    c = re.sub(r"<dc:subject>.*?</dc:subject>", "<dc:subject></dc:subject>", c, flags=re.S)
    c = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Equipe MCEQ</dc:creator>", c, flags=re.S)
    c = re.sub(r"<cp:keywords>.*?</cp:keywords>", f"<cp:keywords>{escape(PALAVRAS)}</cp:keywords>", c, flags=re.S)
    c = re.sub(r"<dc:description>.*?</dc:description>", "<dc:description></dc:description>", c, flags=re.S)
    cp.write_text(c, encoding="utf-8")

    (WORK / "docProps" / "app.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<Application>Microsoft Office Word</Application><DocSecurity>0</DocSecurity></Properties>',
        encoding="utf-8")

    # --- zip final (sem entradas de pasta)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(WORK / "[Content_Types].xml", "[Content_Types].xml")
        for p in sorted(WORK.rglob("*")):
            if p.is_file() and p.name != "[Content_Types].xml":
                z.write(p, p.relative_to(WORK).as_posix())
    print("gravado:", OUT)


main()
