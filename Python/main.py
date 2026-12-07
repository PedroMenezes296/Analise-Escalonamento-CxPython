"""Interface de terminal: entrada, execucao medida, verificacao e JSON v1."""

import argparse
import json
from math import isfinite
from pathlib import Path
import re
import sys
from time import perf_counter

# Permite tanto "python Python/main.py" quanto "python -m Python.main".
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Python.branch_bound.branch_bound import branch_bound
from Python.rr_adaptativo.rr_adaptativo import rr_adaptativo
from Python.utils.utils import (
    Resultado, SITUACOES, calcular_limite_inferior, ler_instancia, ler_quantum,
    validar_solucao,
)


def criar_parser():
    parser = argparse.ArgumentParser(
        description="Escalonamento de tarefas em processadores identicos.",
        add_help=False, allow_abbrev=False,
        epilog=(
            "Exemplos:\n"
            "  python Python/main.py --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2\n"
            "  python Python/main.py --entrada testes/casos/exemplo.txt --algoritmo exato --limite-segundos 30"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--help", action="store_true", help="mostrar esta ajuda")
    parser.add_argument("--entrada", metavar="CAMINHO", help="arquivo de instancia")
    parser.add_argument("--algoritmo", metavar="rr-ia|exato", help="algoritmo a executar")
    parser.add_argument(
        "--quantum", metavar="Q",
        help="quantidade de tarefas por ciclo, sem preempcao; padrao 1 no exato",
    )
    parser.add_argument(
        "--limite-segundos", metavar="T", help="prazo positivo e finito, somente no exato",
    )
    return parser


def _ler_prazo(texto):
    if texto is None:
        return None
    formato = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
    if re.fullmatch(formato, texto) is None:
        raise ValueError("O prazo deve ser um numero decimal positivo e finito.")
    valor = float(texto)
    if not isfinite(valor) or valor <= 0:
        raise ValueError("O prazo deve ser positivo e finito.")
    return valor


def _agora():
    instante = perf_counter()
    if not isfinite(instante):
        raise OSError("Relogio monotono indisponivel.")
    return instante


def _erro(mensagem, codigo):
    print(f"Erro: {mensagem}", file=sys.stderr)
    return codigo


def _montar_saida(algoritmo, instancia, q, resultado, limite, tempo):
    if not isinstance(resultado, Resultado) or resultado.situacao not in SITUACOES:
        raise ValueError("O algoritmo devolveu um resultado invalido.")
    campos = (resultado.atribuicoes, resultado.cargas, resultado.makespan)
    possui_solucao = all(campo is not None for campo in campos)
    if not possui_solucao:
        if any(campo is not None for campo in campos):
            raise ValueError("O resultado contem uma solucao incompleta.")
        if resultado.situacao not in ("tempo_limite", "limite_recursos"):
            raise ValueError("Execucao concluida sem solucao.")
        if resultado.limite_inferior == 0 and resultado.situacao == "limite_recursos":
            resultado.limite_inferior = limite
    if resultado.limite_inferior != limite:
        raise ValueError("Limite inferior diferente da instancia.")
    if possui_solucao:
        validar_solucao(instancia, resultado)

    comprovado = possui_solucao and (
        (algoritmo == "exato" and resultado.situacao == "otimo")
        or resultado.makespan == limite
    )
    return {
        "algoritmo": algoritmo,
        "status": resultado.situacao,
        "n": instancia.n,
        "m": instancia.m,
        "q": q,
        "atribuicoes": resultado.atribuicoes,
        "cargas": resultado.cargas,
        "makespan": resultado.makespan,
        "limite_inferior": limite,
        "tempo_segundos": tempo,
        "otimo_comprovado": comprovado,
    }


def executar(argumentos=None):
    parser = criar_parser()
    opcoes = parser.parse_args(argumentos)
    if opcoes.help:
        parser.print_help()
        return 0
    if not opcoes.entrada or opcoes.algoritmo not in ("rr-ia", "exato"):
        parser.error("Informe --entrada e --algoritmo rr-ia|exato.")
    if opcoes.algoritmo == "rr-ia":
        if opcoes.quantum is None:
            parser.error("RR-IA exige --quantum.")
        if opcoes.limite_segundos is not None:
            parser.error("--limite-segundos e permitido somente no exato.")

    try:
        prazo = _ler_prazo(opcoes.limite_segundos)
        instancia = ler_instancia(opcoes.entrada)
        q = ler_quantum(opcoes.quantum if opcoes.quantum is not None else "1", instancia.n)
        limite = calcular_limite_inferior(instancia)
    except (ValueError, OSError) as erro:
        return _erro(str(erro), 2)
    except MemoryError:
        return _erro("Memoria insuficiente para preparar a entrada.", 4)
    except Exception as erro:
        return _erro(f"Falha inesperada na preparacao: {erro}", 1)

    try:
        inicio = _agora()
    except (OSError, MemoryError) as erro:
        return _erro(str(erro), 4)
    except Exception as erro:
        return _erro(f"Falha inesperada no relogio: {erro}", 1)

    try:
        if opcoes.algoritmo == "rr-ia":
            resultado = rr_adaptativo(instancia, q)
        else:
            resultado = branch_bound(instancia, q=q, limite_segundos=prazo)
    except MemoryError:
        resultado = Resultado(None, None, None, limite, "limite_recursos")
    except Exception as erro:
        return _erro(f"Falha inesperada no algoritmo: {erro}", 1)

    try:
        fim = _agora()
        if fim < inicio:
            raise OSError("O relogio nao produziu uma medicao monotona.")
    except (OSError, MemoryError) as erro:
        return _erro(str(erro), 4)
    except Exception as erro:
        return _erro(f"Falha inesperada no relogio: {erro}", 1)

    # Conferencia e serializacao ficam depois do fim da medicao.
    try:
        saida = _montar_saida(
            opcoes.algoritmo, instancia, q, resultado, limite, fim - inicio,
        )
        texto = json.dumps(saida, ensure_ascii=True, allow_nan=False)
    except MemoryError:
        return _erro("Memoria insuficiente para verificar ou publicar o resultado.", 4)
    except Exception as erro:
        return _erro(f"Resultado rejeitado: {erro}", 1)

    try:
        print(texto)
    except OSError as erro:
        return _erro(f"Falha ao escrever a saida: {erro}", 1)
    if resultado.situacao == "tempo_limite":
        return _erro("Tempo limite atingido; resultado disponivel no JSON.", 3)
    if resultado.situacao == "limite_recursos":
        return _erro("Limite de recursos; resultado disponivel no JSON.", 4)
    return 0


if __name__ == "__main__":
    sys.exit(executar())
