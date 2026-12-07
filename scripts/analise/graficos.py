"""Gráficos por rodada, com filtros e contagens explícitos."""

from collections import defaultdict
import csv
from math import nan
from pathlib import Path
from statistics import median


PASTAS = {"C": "algoritmos_c", "Python": "algoritmos_python",
          "rr-ia": "rr_ia_c_python", "exato": "branch_bound_c_python"}
ESTADOS = (("concluidas", "Conclusão", "#167a80"),
           ("timeouts", "Tempo limite", "#e4ad39"),
           ("recursos", "Limite de recursos", "#c16b25"),
           ("falhas", "Falha externa", "#8b4b66"))


def resumo_amostras(linhas):
    concluidas = [r["tempo_segundos"] for r in linhas
                  if r["amostra_valida"] and r["status"] in ("concluido", "otimo")]
    return {"amostras": len(linhas), "concluidas": len(concluidas),
            "timeouts": sum(r["amostra_valida"] and r["status"] == "tempo_limite" for r in linhas),
            "recursos": sum(r["amostra_valida"] and r["status"] == "limite_recursos" for r in linhas),
            "falhas": sum(not r["amostra_valida"] for r in linhas),
            "mediana": median(concluidas) if concluidas else nan}


def criar_graficos(metricas, resumos, destino, rodada):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    destino = Path(destino)
    arquivos, gerados = [], set()
    matriz_principal = ("matriz" in rodada.lower() or "principal" in rodada.lower()
                        or len({r["id"] for r in metricas}) >= 81)
    minimo_tamanhos = 5 if matriz_principal else 3

    def salvar(pasta, nome, figura, pergunta, finalidade, leitura):
        pasta.mkdir(parents=True, exist_ok=True)
        figura.tight_layout()
        figura.savefig(pasta / f"{nome}.png", dpi=160, bbox_inches="tight")
        plt.close(figura)
        texto = (f"# {pergunta}\n\n![{pergunta}]({nome}.png)\n\n"
                 f"**Para que serve:** {finalidade}\n\n**Como ler:** {leitura}\n\n"
                 f"Fonte: rodada `{rodada}`. Medianas usam somente execuções concluídas. "
                 "Uma medição ausente permanece ausente.\n")
        (pasta / f"{nome}.md").write_text(texto, encoding="utf-8")
        arquivos.append(f"{pasta.name}/{nome}.png")
        gerados.add((pasta.name, nome))

    # As repetições são agrupadas pelo filtro inteiro; nenhuma mediana de
    # medianas é calculada quando há mais de uma instância do mesmo tamanho.
    grupos = defaultdict(list)
    for r in metricas:
        if r["q"] == 1:
            grupos[(r["linguagem"], r["familia"], r["m"], r["algoritmo"], r["n"])].append(r)
    series = {chave: resumo_amostras(linhas) for chave, linhas in grupos.items()}

    for linguagem in ("C", "Python"):
        pasta = destino / PASTAS[linguagem]
        filtros = sorted({(familia, m) for idioma, familia, m, _, _ in series if idioma == linguagem})
        paineis = {}
        for familia, m in filtros:
            valores = defaultdict(dict)
            for (idioma, fam, proc, algoritmo, n), valor in series.items():
                if (idioma, fam, proc) == (linguagem, familia, m):
                    valores[n][algoritmo] = valor
            pares = {n: par for n, par in valores.items() if set(par) == {"rr-ia", "exato"}}
            if len(pares) >= minimo_tamanhos:
                paineis[(familia, m)] = pares
        if paineis:
            figura, eixos = plt.subplots(len(paineis), 1, figsize=(9, max(4, 3.2 * len(paineis))), squeeze=False)
            detalhes = []
            for eixo, ((familia, m), valores) in zip(eixos[:, 0], paineis.items()):
                ns = sorted(valores)
                for algoritmo, nome, cor in (("rr-ia", "RR-IA", "#167a80"),
                                             ("exato", "Branch and Bound", "#c16b25")):
                    eixo.plot(ns, [valores[n][algoritmo]["mediana"] for n in ns], "o-", color=cor, label=nome)
                tempos = [valores[n][a]["mediana"] for n in ns for a in ("rr-ia", "exato")
                          if valores[n][a]["concluidas"] and valores[n][a]["mediana"] > 0]
                if tempos and max(tempos) / min(tempos) > 20:
                    eixo.set_yscale("log")
                for n in ns:
                    bb = valores[n]["exato"]
                    interrompidas = bb["timeouts"] + bb["recursos"] + bb["falhas"]
                    if interrompidas:
                        eixo.annotate(f"{interrompidas} int.", (n, .03),
                                      xycoords=("data", "axes fraction"), ha="center", color="#8b4b66")
                    for algoritmo in ("rr-ia", "exato"):
                        v = valores[n][algoritmo]
                        detalhes.append(f"{familia}, m={m}, n={n}, {algoritmo}: "
                                        f"{v['concluidas']}/{v['amostras']} conclusões, "
                                        f"{v['timeouts']} prazo, {v['recursos']} recursos, {v['falhas']} falhas")
                eixo.set(title=f"{familia}; m={m}; q=1", xlabel="Quantidade de tarefas (n)",
                         ylabel="Tempo mediano (s)", xticks=ns)
                eixo.grid(alpha=.25)
                eixo.legend()
            salvar(pasta, f"{rodada}_tempo_por_n", figura, f"Tempo por tamanho em {linguagem}",
                   "Compara o crescimento do tempo dos dois algoritmos na mesma linguagem.",
                   "Cada painel fixa família, m e q=1. 'int.' indica buscas exatas interrompidas "
                   "ou falhas externas; ponto sem conclusão não aparece. Escala logarítmica quando "
                   "a diferença é grande. " + "; ".join(detalhes) + ".")

        comprovados = [r for r in resumos if r["linguagem"] == linguagem and
                       r["algoritmo"] == "rr-ia" and r["q"] == 1 and
                       r["otimo"] != "" and r["desvio_otimo_percentual"] != ""]
        if comprovados:
            por_filtro = defaultdict(list)
            for r in comprovados:
                por_filtro[(r["familia"], r["m"])].append(r)
            figura, eixos = plt.subplots(len(por_filtro), 1,
                                        figsize=(9, max(4, 3.1 * len(por_filtro))), squeeze=False)
            detalhes = []
            for eixo, ((familia, m), casos) in zip(eixos[:, 0], sorted(por_filtro.items())):
                casos.sort(key=lambda r: (r["n"], r["id"]))
                xs = list(range(len(casos)))
                eixo.bar(xs, [r["desvio_otimo_percentual"] for r in casos], color="#167a80")
                eixo.set(title=f"{familia}; m={m}; q=1", xticks=xs,
                         xticklabels=[str(r["n"]) for r in casos],
                         xlabel="Quantidade de tarefas (n)", ylabel="Desvio ao ótimo (%)")
                eixo.grid(axis="y", alpha=.25)
                detalhes.extend(f"{r['id']}: {r['desvio_otimo_percentual']:.2f}% "
                                f"({r['concluidas']}/{r['amostras']} conclusões RR-IA)" for r in casos)
            salvar(pasta, f"{rodada}_desvio_otimo", figura,
                   f"Desvio do RR-IA ao ótimo em {linguagem}",
                   "Mostra quanto o makespan do RR-IA excede o ótimo comprovado.",
                   "Cada painel fixa família, m e q=1. Só entram instâncias com prova de ótimo; "
                   "zero é igualdade com o ótimo. " + "; ".join(detalhes) + ".")

        por_filtro = defaultdict(dict)
        for (idioma, familia, m, algoritmo, n), valor in series.items():
            if idioma == linguagem and algoritmo == "exato":
                por_filtro[(familia, m)][n] = valor
        if por_filtro:
            figura, eixos = plt.subplots(len(por_filtro), 1,
                                        figsize=(9, max(4, 3.1 * len(por_filtro))), squeeze=False)
            detalhes = []
            for eixo, ((familia, m), valores) in zip(eixos[:, 0], sorted(por_filtro.items())):
                ns = sorted(valores)
                base = [0] * len(ns)
                for campo, nome, cor in ESTADOS:
                    quantidades = [valores[n][campo] for n in ns]
                    eixo.bar([str(n) for n in ns], quantidades, bottom=base, label=nome, color=cor)
                    base = [x + y for x, y in zip(base, quantidades)]
                for n, total in zip(ns, base):
                    eixo.text(str(n), total, str(total), ha="center", va="bottom")
                    v = valores[n]
                    detalhes.append(f"{familia}, m={m}, n={n}: {v['amostras']} execuções "
                                    f"({v['concluidas']} conclusão; {v['timeouts']} prazo; "
                                    f"{v['recursos']} recursos; {v['falhas']} falha externa)")
                eixo.set(title=f"{familia}; m={m}; q=1", xlabel="Quantidade de tarefas (n)",
                         ylabel="Execuções do Branch and Bound", ylim=(0, max(base) * 1.22 or 1))
                eixo.legend(ncol=4, fontsize=8)
            salvar(pasta, f"{rodada}_conclusoes", figura,
                   f"Situação do Branch and Bound em {linguagem}",
                   "Conta cada execução por resultado e tamanho.",
                   "Cada painel fixa família, m e q=1. O número acima da barra é o total "
                   "de execuções, incluindo falhas externas. " + "; ".join(detalhes) + ".")

    for algoritmo in ("rr-ia", "exato"):
        filtros = sorted({(familia, m) for _, familia, m, alg, _ in series if alg == algoritmo})
        paineis = {}
        for familia, m in filtros:
            valores = defaultdict(dict)
            for (idioma, fam, proc, alg, n), valor in series.items():
                if (fam, proc, alg) == (familia, m, algoritmo):
                    valores[n][idioma] = valor
            pares = {n: par for n, par in valores.items() if set(par) == {"C", "Python"}}
            if len(pares) >= minimo_tamanhos:
                paineis[(familia, m)] = pares
        if not paineis:
            continue
        figura, eixos = plt.subplots(len(paineis), 1,
                                    figsize=(9, max(4, 3.1 * len(paineis))), squeeze=False)
        detalhes = []
        for eixo, ((familia, m), valores) in zip(eixos[:, 0], paineis.items()):
            ns = sorted(valores)
            xs = list(range(len(ns)))
            for idioma, deslocamento, cor in (("C", -.2, "#167a80"),
                                              ("Python", .2, "#c16b25")):
                eixo.bar([x + deslocamento for x in xs],
                         [valores[n][idioma]["mediana"] for n in ns], .4,
                         label=idioma, color=cor)
            tempos = [valores[n][idioma]["mediana"] for n in ns for idioma in ("C", "Python")
                      if valores[n][idioma]["concluidas"] and valores[n][idioma]["mediana"] > 0]
            if tempos and max(tempos) / min(tempos) > 20:
                eixo.set_yscale("log")
            for n in ns:
                for idioma in ("C", "Python"):
                    v = valores[n][idioma]
                    detalhes.append(f"{familia}, m={m}, n={n}, {idioma}: "
                                    f"{v['concluidas']}/{v['amostras']} conclusões, "
                                    f"{v['timeouts']} prazo, {v['recursos']} recursos, {v['falhas']} falhas")
            eixo.set(title=f"{familia}; m={m}; q=1", xticks=xs,
                     xticklabels=[str(n) for n in ns], xlabel="Quantidade de tarefas (n)",
                     ylabel="Tempo mediano (s)")
            eixo.legend()
        salvar(destino / PASTAS[algoritmo], f"{rodada}_tempo_linguagens", figura,
               f"Tempo de {algoritmo} em C e Python",
               "Compara o mesmo algoritmo e as mesmas configurações nas duas linguagens.",
               "Cada painel fixa família, m e q=1. Barras ausentes indicam nenhuma conclusão; "
               "a escala é logarítmica quando a diferença é grande. " + "; ".join(detalhes) + ".")

    # Só artefatos gerados anteriormente para esta rodada são removidos.
    for nome_pasta in PASTAS.values():
        pasta = destino / nome_pasta
        if pasta.exists():
            for caminho in pasta.glob(f"{rodada}_*"):
                if caminho.suffix in (".png", ".md") and (nome_pasta, caminho.stem) not in gerados:
                    caminho.unlink()
    return arquivos


def criar_graficos_apresentacao(raiz):
    """Reúne os nove tamanhos medidos para o roteiro, sem alterar as rodadas."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    raiz = Path(raiz)
    rodadas = ("comparacao_tamanhos", "apresentacao_medias",
               "apresentacao_grandes", "apresentacao_m4_m8")
    dados = {}
    for rodada in rodadas:
        caminho = raiz / "rodadas" / rodada / "analise" / "resumo.csv"
        with caminho.open(encoding="utf-8", newline="") as arquivo:
            for linha in csv.DictReader(arquivo):
                if linha["familia"] != "dispersas" or linha["q"] != "1":
                    continue
                chave = (int(linha["m"]), int(linha["n"]),
                         linha["linguagem"], linha["algoritmo"])
                if chave in dados:
                    raise ValueError(f"Configuração repetida: {chave}")
                dados[chave] = linha

    rechecagens = defaultdict(list)
    caminho = raiz / "rodadas/rechecagem_profundidade/resultados.csv"
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (int(linha["m"]), int(linha["n"]), linha["linguagem"])
            rechecagens[chave].append(linha)
    esperadas = {(m, n, linguagem) for m in (2, 4, 8)
                 for n in (500, 1000) for linguagem in ("C", "Python")}
    if set(rechecagens) != esperadas:
        raise ValueError("A rechecagem não contém as 12 configurações esperadas.")
    for (m, n, linguagem), linhas in rechecagens.items():
        original = dados[m, n, linguagem, "exato"]
        otimos = {linha["makespan"] for linha in linhas}
        if (len(linhas) != 3 or {linha["repeticao"] for linha in linhas} != {"1", "2", "3"}
                or any(linha["sha256"] != original["sha256"] or linha["q"] != "1"
                       or linha["status"] != "otimo" or linha["otimo_comprovado"] != "1"
                       or linha["makespan"] != linha["limite_inferior"] for linha in linhas)
                or len(otimos) != 1):
            raise ValueError(f"Rechecagem inconsistente: m={m}, n={n}, {linguagem}")
        exato = original.copy()
        exato.update(tempo_mediano_segundos=median(float(linha["tempo_segundos"])
                                                   for linha in linhas),
                     makespan=next(iter(otimos)), otimo=next(iter(otimos)),
                     concluidas="3", recursos="0", timeouts="0")
        dados[m, n, linguagem, "exato"] = exato
        rr = dados[m, n, linguagem, "rr-ia"].copy()
        rr["otimo"] = exato["otimo"]
        rr["desvio_otimo_percentual"] = (
            (int(rr["makespan"]) / int(exato["otimo"]) - 1) * 100
        )
        dados[m, n, linguagem, "rr-ia"] = rr

    # Uma prova isolada fornece o ótimo, sem criar uma mediana de conclusão.
    caminho = raiz / "rodadas/rechecagem_tempo_m8/resultados.csv"
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        provas = [linha for linha in csv.DictReader(arquivo)
                  if linha["m"] == "8" and linha["n"] == "80"
                  and linha["linguagem"] == "C" and linha["status"] == "otimo"]
    if len(provas) != 1 or provas[0]["makespan"] != provas[0]["limite_inferior"]:
        raise ValueError("Prova isolada de m=8, n=80 ausente ou inconsistente.")
    otimo = provas[0]["makespan"]
    for linguagem in ("C", "Python"):
        exato = dados[8, 80, linguagem, "exato"].copy()
        if provas[0]["sha256"] != exato["sha256"]:
            raise ValueError("A prova isolada usa outra entrada.")
        exato["otimo"] = otimo
        dados[8, 80, linguagem, "exato"] = exato
        rr = dados[8, 80, linguagem, "rr-ia"].copy()
        rr["otimo"] = otimo
        rr["desvio_otimo_percentual"] = (int(rr["makespan"]) / int(otimo) - 1) * 100
        dados[8, 80, linguagem, "rr-ia"] = rr

    tamanhos = (6, 10, 14, 20, 40, 80, 200, 500, 1000)
    cores = {"C": "#167a80", "Python": "#c16b25",
             "rr-ia": "#167a80", "exato": "#c16b25"}
    arquivos = []

    def salvar(pasta, nome, titulo, figura, explicacao):
        pasta.mkdir(parents=True, exist_ok=True)
        figura.tight_layout()
        figura.savefig(pasta / f"{nome}.png", dpi=160, bbox_inches="tight")
        plt.close(figura)
        (pasta / f"{nome}.md").write_text(
            f"# {titulo}\n\n![{titulo}]({nome}.png)\n\n{explicacao}\n\n"
            "Fonte: resumos das rodadas `comparacao_tamanhos`, `apresentacao_medias`, "
            "`apresentacao_grandes` e `apresentacao_m4_m8`, mais a rechecagem "
            "`rechecagem_profundidade` para o exato com n=500 e 1000 e a prova "
            "isolada em `rechecagem_tempo_m8` para m=8, n=80. Cada ponto de tempo "
            "usa três repetições da mesma entrada dispersa; medianas incluem apenas "
            "conclusões. A rechecagem do exato usou profundidade n+1 e prazo de 10 s; "
            "as medições anteriores usaram profundidade 256 e prazo de 1 s. "
            "A prova isolada de m=8, n=80 informa o ótimo e o desvio, mas deixa "
            "ausente a mediana de tempo da busca interrompida na rodada original. "
            "As rodadas foram coletadas separadamente.\n", encoding="utf-8")
        arquivos.append(pasta / f"{nome}.png")

    for m in (2, 4, 8):
        for n in tamanhos:
            for linguagem in ("C", "Python"):
                for algoritmo in ("rr-ia", "exato"):
                    if (m, n, linguagem, algoritmo) not in dados:
                        raise ValueError(f"Resultado ausente: m={m}, n={n}, {linguagem}, {algoritmo}")

        pasta = raiz / "algoritmos_c"
        figura, eixo = plt.subplots(figsize=(10, 4.5))
        for algoritmo, rotulo in (("rr-ia", "RR-IA"), ("exato", "Branch and Bound")):
            valores = [dados[m, n, "C", algoritmo]["tempo_mediano_segundos"] for n in tamanhos]
            tempos = [float(valor) * 1000 if valor else nan for valor in valores]
            eixo.plot(range(len(tamanhos)), tempos, "o-", label=rotulo, color=cores[algoritmo])
        eixo.set(xticks=range(len(tamanhos)), xticklabels=tamanhos,
                 xlabel="Quantidade de tarefas (n)", ylabel="Tempo mediano (ms)",
                 title=f"Algoritmos em C — m={m}, q=1")
        eixo.set_yscale("log")
        eixo.grid(alpha=.25)
        eixo.legend()
        nome = f"apresentacao_consolidada_m{m:02d}_tempo_por_n"
        salvar(pasta, nome, f"Tempo dos algoritmos em C, m={m}", figura,
               "Cada série usa a mesma entrada para ambos os algoritmos. "
               "A escala vertical é logarítmica. A ausência do ponto do exato "
               "significa que não houve conclusão nas três tentativas; não representa tempo zero.")

        figura, eixo = plt.subplots(figsize=(10, 4.5))
        desvios = [dados[m, n, "C", "rr-ia"]["desvio_otimo_percentual"] for n in tamanhos]
        eixo.bar(range(len(tamanhos)), [float(valor) if valor else nan for valor in desvios],
                 color=cores["rr-ia"])
        eixo.set(xticks=range(len(tamanhos)), xticklabels=tamanhos,
                 xlabel="Quantidade de tarefas (n)", ylabel="Desvio ao ótimo (%)",
                 title=f"Desvio do RR-IA em C — m={m}, q=1")
        eixo.grid(axis="y", alpha=.25)
        nome = f"apresentacao_consolidada_m{m:02d}_desvio_otimo"
        salvar(pasta, nome, f"Desvio do RR-IA ao ótimo, m={m}", figura,
               "Barras aparecem apenas quando o ótimo da entrada foi comprovado. "
               "Uma barra de altura zero indica igualdade com o ótimo; "
               "a falta de barra indica ótimo desconhecido.")

        for algoritmo, pasta_nome, titulo in (
            ("rr-ia", "rr_ia_c_python", "RR-IA"),
            ("exato", "branch_bound_c_python", "Branch and Bound"),
        ):
            figura, eixo = plt.subplots(figsize=(10, 4.5))
            for linguagem, deslocamento in (("C", -.2), ("Python", .2)):
                valores = [dados[m, n, linguagem, algoritmo]["tempo_mediano_segundos"]
                           for n in tamanhos]
                tempos = [float(valor) * 1000 if valor else nan for valor in valores]
                eixo.bar([x + deslocamento for x in range(len(tamanhos))], tempos,
                         width=.4, label=linguagem, color=cores[linguagem])
            eixo.set(xticks=range(len(tamanhos)), xticklabels=tamanhos,
                     xlabel="Quantidade de tarefas (n)", ylabel="Tempo mediano (ms)",
                     title=f"{titulo} em C e Python — m={m}, q=1")
            eixo.set_yscale("log")
            eixo.grid(axis="y", alpha=.25)
            eixo.legend()
            nome = f"apresentacao_consolidada_m{m:02d}_tempo_linguagens"
            salvar(raiz / pasta_nome, nome, f"{titulo} em C e Python, m={m}", figura,
                   "Cada par de barras compara o mesmo algoritmo e a mesma entrada. "
                   "A escala vertical é logarítmica. Barra ausente significa "
                   "nenhuma conclusão nas três tentativas daquela linguagem.")
    return arquivos


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Gráficos consolidados da apresentação")
    parser.add_argument("--apresentacao", type=Path, required=True,
                        help="pasta de saída que contém as rodadas")
    args = parser.parse_args()
    for caminho in criar_graficos_apresentacao(args.apresentacao):
        print(caminho)
