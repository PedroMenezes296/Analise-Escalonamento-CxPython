"""Reconfere dados brutos e gera métricas e comparações separadas."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import statistics
import sys

from Python.utils.utils import ler_instancia
from scripts.coleta.executar_experimentos import CAMPOS, quantuns
from scripts.geracao.gerar_instancias import sha256, validar_manifesto
from testes.auxiliares.conferencia import conferir_saida, ler_json
from scripts.analise.graficos import criar_graficos


VERSAO_ANALISE = "1.1"


def gravar_csv(caminho, linhas, campos=None):
    campos = campos or list(linhas[0])
    with Path(caminho).open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def derivar_metricas(linhas):
    provas = defaultdict(list)
    for linha in linhas:
        if linha["amostra_valida"] and linha["otimo_comprovado"]:
            provas[linha["sha256"]].append((linha["makespan"], f"{linha['linguagem']}:{linha['ordem']}"))
    for chave, registros in provas.items():
        if len({valor for valor, _ in registros}) != 1:
            raise ValueError(f"Otimos comprovados divergentes para o checksum {chave}; analise bloqueada.")
    metricas = []
    for linha in linhas:
        nova = dict(linha)
        nova.update(otimo="", origem_otimo="", desvio_lb_absoluto="", desvio_lb_percentual="",
                    desvio_otimo_absoluto="", desvio_otimo_percentual="")
        if linha["amostra_valida"] and linha["makespan"] is not None:
            makespan, lb = linha["makespan"], linha["limite_inferior"]
            nova.update(desvio_lb_absoluto=makespan - lb, desvio_lb_percentual=100 * (makespan - lb) / lb)
            if linha["sha256"] in provas:
                otimo = provas[linha["sha256"]][0][0]
                if makespan < otimo:
                    raise ValueError("Solucao abaixo de um otimo comprovado; analise bloqueada.")
                nova.update(otimo=otimo, origem_otimo=json.dumps([origem for _, origem in provas[linha["sha256"]]]),
                            desvio_otimo_absoluto=makespan - otimo,
                            desvio_otimo_percentual=100 * (makespan - otimo) / otimo)
        metricas.append(nova)
    return metricas


def resumir(linhas):
    grupos = defaultdict(list)
    for linha in linhas:
        grupos[(linha["sha256"], linha["linguagem"], linha["algoritmo"], linha["q"])].append(linha)
    resumos = []
    for grupo in grupos.values():
        base = grupo[0]
        concluidas = [i for i in grupo if i["amostra_valida"] and i["status"] in ("concluido", "otimo")]
        solucoes = [i for i in grupo if i["amostra_valida"] and i["makespan"] is not None]
        melhor = min(solucoes, key=lambda i: i["makespan"]) if solucoes else None
        registro = {k: base[k] for k in ("id", "sha256", "classe", "familia", "n", "m", "linguagem", "algoritmo", "q")}
        registro.update(
            amostras=len(grupo), concluidas=len(concluidas),
            timeouts=sum(i["amostra_valida"] and i["status"] == "tempo_limite" for i in grupo),
            recursos=sum(i["amostra_valida"] and i["status"] == "limite_recursos" for i in grupo),
            falhas=sum(not i["amostra_valida"] for i in grupo),
            sem_solucao=sum(i["makespan"] is None for i in grupo),
            tempo_mediano_segundos=statistics.median(i["tempo_segundos"] for i in concluidas) if concluidas else "",
            makespan=melhor["makespan"] if melhor else "", limite_inferior=melhor["limite_inferior"] if melhor else "",
            otimo=melhor["otimo"] if melhor else "",
            desvio_lb_percentual=melhor["desvio_lb_percentual"] if melhor else "",
            desvio_otimo_percentual=melhor["desvio_otimo_percentual"] if melhor else "",
        )
        resumos.append(registro)
    return sorted(resumos, key=lambda i: (i["n"], i["m"], i["familia"], i["linguagem"], i["algoritmo"], i["q"]))


def ler_rodada(pasta, dados=None):
    pasta = Path(pasta).resolve()
    configuracao = json.loads((pasta / "configuracao.json").read_text(encoding="utf-8"))
    conclusao = json.loads((pasta / "conclusao.json").read_text(encoding="utf-8"))
    dados = Path(dados or configuracao["dados"]).resolve()
    manifesto = {i["id"]: i for i in validar_manifesto(dados)}
    if sha256(dados / "manifesto.csv") != configuracao["manifesto_sha256"]:
        raise ValueError("Manifesto diferente do usado na rodada.")
    selecionadas = {i["id"]: i for i in configuracao["instancias"]}
    instancias = {}
    for ident, info in selecionadas.items():
        if ident not in manifesto or manifesto[ident] != info:
            raise ValueError("Instancia/configuracao divergente do manifesto.")
        instancias[ident] = ler_instancia(dados / info["caminho"])
    linhas = []
    ordens, configuracoes = set(), set()
    for linguagem in ("c", "python"):
        nome = f"resultados_{linguagem}.csv"
        if sha256(pasta / nome) != conclusao["csv_sha256"][nome]:
            raise ValueError(f"Dados brutos alterados: {nome}")
        with (pasta / nome).open(encoding="utf-8", newline="") as arquivo:
            leitor = csv.DictReader(arquivo)
            if leitor.fieldnames != CAMPOS:
                raise ValueError("Esquema de amostra desconhecido.")
            for linha in leitor:
                info = selecionadas.get(linha["id"])
                if info is None or linha["rodada"] != configuracao["rodada"] or linha["linguagem"].lower() != linguagem:
                    raise ValueError("Amostra de outra configuracao/rodada.")
                for campo in ("sha256", "caminho", "classe", "familia"):
                    if linha[campo] != info[campo]:
                        raise ValueError(f"Metadado divergente: {campo}")
                for campo in ("ordem", "n", "m", "q", "repeticao"):
                    linha[campo] = int(linha[campo])
                chave = (linha["id"], linha["linguagem"], linha["algoritmo"], linha["q"], linha["repeticao"])
                if linha["ordem"] in ordens or chave in configuracoes:
                    raise ValueError("Amostra duplicada.")
                ordens.add(linha["ordem"])
                configuracoes.add(chave)
                prazo_esperado = configuracao["limite_segundos"] if linha["algoritmo"] == "exato" else ""
                prazo_informado = float(linha["limite_segundos"]) if linha["limite_segundos"] else ""
                if prazo_informado != prazo_esperado:
                    raise ValueError("Prazo divergente da configuracao.")
                diag_caminho = (pasta / linha["diagnostico"]).resolve()
                if not diag_caminho.is_relative_to(pasta):
                    raise ValueError("Diagnostico fora da rodada.")
                diag = json.loads(diag_caminho.read_text(encoding="utf-8"))
                linha["amostra_valida"] = linha["amostra_valida"] == "1"
                if linha["amostra_valida"]:
                    saida = ler_json(diag["stdout"])
                    conferir_saida(saida, diag["codigo"], instancias[linha["id"]], linha["algoritmo"], linha["q"])
                    for campo in ("n", "m", "q", "status"):
                        if linha[campo] != saida[campo]:
                            raise ValueError("CSV divergente da saida original.")
                    for campo in ("tempo_segundos", "makespan", "limite_inferior"):
                        valor = None if linha[campo] == "" else (float(linha[campo]) if campo == "tempo_segundos" else int(linha[campo]))
                        if valor != saida[campo]:
                            raise ValueError(f"Metrica divergente da saida: {campo}")
                        linha[campo] = valor
                    for campo in ("atribuicoes", "cargas"):
                        if json.loads(linha[campo]) != saida[campo]:
                            raise ValueError("Distribuicao divergente da saida original.")
                    linha["otimo_comprovado"] = linha["otimo_comprovado"] == "1"
                    if linha["otimo_comprovado"] != saida["otimo_comprovado"] or int(linha["codigo_saida"]) != diag["codigo"]:
                        raise ValueError("Prova ou codigo divergente da saida.")
                else:
                    if linha["status"] != "falha" or not linha["erro"]:
                        raise ValueError("Falha sem diagnostico.")
                    linha.update(makespan=None, tempo_segundos=None, limite_inferior=None, otimo_comprovado=False)
                linhas.append(linha)
    if len(linhas) != configuracao["amostras_esperadas"] or len(linhas) != conclusao["amostras"]:
        raise ValueError("Rodada incompleta: contagem de amostras divergente.")
    esperadas = {
        (ident, linguagem, algoritmo, q, repeticao)
        for ident, instancia in instancias.items()
        for algoritmo, q in [("rr-ia", q) for q in quantuns(instancia.n)] + [("exato", 1)]
        for repeticao in range(1, configuracao["repeticoes"] + 1)
        for linguagem in ("C", "Python")
    }
    if configuracoes != esperadas or ordens != set(range(1, len(linhas) + 1)):
        raise ValueError("Configuracoes ausentes, extras ou ordem incorreta.")
    normais = defaultdict(dict)
    for linha in linhas:
        if linha["amostra_valida"] and linha["status"] in ("concluido", "otimo"):
            chave = (linha["sha256"], linha["algoritmo"], linha["q"], linha["repeticao"])
            normais[chave][linha["linguagem"]] = tuple(linha[k] for k in ("atribuicoes", "cargas", "makespan", "limite_inferior"))
    if any(set(par) == {"C", "Python"} and par["C"] != par["Python"] for par in normais.values()):
        raise ValueError("Resultados concluidos divergentes entre C e Python.")
    return configuracao, sorted(linhas, key=lambda i: i["ordem"])


def analisar(pasta, dados=None, graficos=True):
    pasta = Path(pasta).resolve()
    configuracao, linhas = ler_rodada(pasta, dados)
    metricas = derivar_metricas(linhas)
    resumos = resumir(metricas)
    destino = pasta / "analise"
    destino.mkdir(exist_ok=True)
    gravar_csv(destino / "metricas.csv", metricas)
    gravar_csv(destino / "resumo.csv", resumos)
    ambiente = json.loads((pasta / "ambiente.json").read_text(encoding="utf-8"))
    resolucao = max(ambiente["relogio_python"]["resolution"], ambiente.get("resolucao_c_segundos", 0))
    razoes = []
    pares = defaultdict(dict)
    for i in resumos:
        pares[(i["sha256"], i["algoritmo"], i["q"])][i["linguagem"]] = i
    for par in pares.values():
        if set(par) == {"C", "Python"}:
            c, p = par["C"], par["Python"]
            x, y = c["tempo_mediano_segundos"], p["tempo_mediano_segundos"]
            if x != "" and y != "" and x > resolucao and y > resolucao:
                razoes.append({"id": c["id"], "algoritmo": c["algoritmo"], "q": c["q"], "mediana_c": x, "mediana_python": y, "razao_python_c": y / x})
    gravar_csv(destino / "comparacao_linguagens.csv", razoes, ["id", "algoritmo", "q", "mediana_c", "mediana_python", "razao_python_c"])
    raiz_saida = pasta.parent.parent if pasta.parent.name == "rodadas" else pasta.parent
    figuras = criar_graficos(metricas, resumos, raiz_saida, configuracao["rodada"]) if graficos else []
    provas = {i["sha256"] for i in metricas if i["otimo"] != ""}
    resumo = {
        "rodada": configuracao["rodada"], "instancias": len(configuracao["instancias"]), "amostras": len(linhas),
        "concluidas": sum(i["amostra_valida"] and i["status"] in ("concluido", "otimo") for i in linhas),
        "timeouts": sum(i["amostra_valida"] and i["status"] == "tempo_limite" for i in linhas),
        "recursos": sum(i["amostra_valida"] and i["status"] == "limite_recursos" for i in linhas),
        "falhas": sum(not i["amostra_valida"] for i in linhas), "instancias_otimo_conhecido": len(provas),
        "configuracoes_resumidas": len(resumos), "figuras": figuras,
    }
    (destino / "indicadores.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    metodo = {"versao": VERSAO_ANALISE, "agregacao": "instancia/checksum, linguagem, algoritmo e q; mediana so de concluidas",
              "makespan_tabela": "melhor solucao viavel observada, incluindo incumbentes interrompidas; situacoes em colunas separadas",
              "filtros": "graficos por linguagem, familia e m; q=1; tempo com 3 tamanhos, ou 5 para matriz; falhas fora das medianas",
              "otimos": "somente provas para o mesmo checksum; conflitos bloqueiam a analise",
              "ausencias": "campo CSV vazio; nao substituido por zero", "python": sys.version,
              "fontes_brutas_sha256": {p.name: sha256(p) for p in pasta.glob("resultados_*.csv")},
              "matplotlib": __import__("matplotlib").__version__ if graficos else "nao utilizado"}
    (destino / "metodo.json").write_text(json.dumps(metodo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    links_figuras = "\n".join(
        f"- [{Path(figura).stem}](../../../{Path(figura).with_suffix('.md').as_posix()})"
        for figura in figuras
    ) or "Nenhum gráfico atende aos filtros desta rodada."
    texto = f"""# Analise da rodada {configuracao['rodada']}

Foram medidas {resumo['amostras']} amostras de {resumo['instancias']} instancias: {resumo['concluidas']} concluidas, {resumo['timeouts']} interrompidas por prazo, {resumo['recursos']} por recursos e {resumo['falhas']} falhas. Ha otimo comprovado para {len(provas)} instancias. O conjunto e finito, com uma semente por combinacao; nao sustenta superioridade universal.

As tabelas estao em [resumo.csv](resumo.csv), [metricas.csv](metricas.csv) e [comparacao_linguagens.csv](comparacao_linguagens.csv). As medianas usam somente execucoes concluidas. O makespan da tabela e a melhor solucao viavel observada; as colunas de situacao identificam resultados incompletos.

O quantum altera a frequencia de adaptacao; compare valores somente dentro da mesma instancia. Como o RR-IA preserva a entrada, o efeito de permutar tarefas nao foi medido por esta matriz. No exato, tempo limite ou profundidade nao provam otimalidade. LB nao e necessariamente atingivel.

As comparacoes C/Python sao pareadas por arquivo, algoritmo e q e usam o mesmo computador. Compilacao C: -O2, C11 e avisos como erros. A partida do processo e leitura nao integram a medicao. Tempos muito pequenos estao sujeitos a ruido, resolucao do relogio, sistema e caches; razoes abaixo da resolucao registrada sao omitidas.

Os graficos de tempo nao apresentam timeouts como tempo de conclusao ou zero. A qualidade em relacao ao otimo aparece apenas para checksums com prova. Onde o otimo falta, o desvio ao LB e apenas uma referencia inferior.

Gráficos permitidos pelos dados desta rodada (cada link abre a explicação da figura):

{links_figuras}

Parâmetros e ambiente: [configuracao](../configuracao.json), [ambiente](../ambiente.json), [metodo](metodo.json). Dados brutos foram reconferidos, sem modificá-los. Para regenerar: `python -m scripts.analise.analisar_resultados --rodada output/rodadas/{configuracao['rodada']}`.
"""
    (destino / "discussao.md").write_text(texto, encoding="utf-8")
    return resumo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rodada", required=True, type=Path)
    parser.add_argument("--dados", type=Path, help="novo caminho do mesmo conjunto, por exemplo ao mover o projeto")
    parser.add_argument("--sem-graficos", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(analisar(args.rodada, args.dados, not args.sem_graficos), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as erro:
        parser.exit(1, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
