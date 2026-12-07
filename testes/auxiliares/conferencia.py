"""Verificacao independente do JSON publicado; reutilizada pela coleta.

Nao chama validar_solucao nem calcular_limite_inferior da producao.
"""

import json
from math import isfinite


CAMPOS = {
    "algoritmo", "status", "n", "m", "q", "atribuicoes", "cargas", "makespan",
    "limite_inferior", "tempo_segundos", "otimo_comprovado",
}
CODIGOS = {"concluido": 0, "otimo": 0, "tempo_limite": 3, "limite_recursos": 4}


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def ler_json(texto):
    def sem_repeticoes(pares):
        resultado = {}
        for chave, valor in pares:
            exigir(chave not in resultado, f"Campo JSON duplicado: {chave}")
            resultado[chave] = valor
        return resultado

    def rejeitar_constante(texto):
        raise ValueError(f"Numero JSON nao finito: {texto}")

    return json.loads(texto, object_pairs_hook=sem_repeticoes, parse_constant=rejeitar_constante)


def conferir_saida(dados, codigo, instancia, algoritmo, q):
    exigir(type(dados) is dict and set(dados) == CAMPOS, "Campos diferentes do JSON v1.")
    for nome, esperado in (("n", instancia.n), ("m", instancia.m), ("q", q)):
        exigir(type(dados[nome]) is int and dados[nome] == esperado, f"Metadado incorreto: {nome}")
    exigir(dados["algoritmo"] == algoritmo, "Algoritmo incorreto.")
    status = dados["status"]
    exigir(type(status) is str and status in CODIGOS, "Situacao desconhecida.")
    exigir(codigo == CODIGOS[status], "Codigo de saida incompativel com a situacao.")
    if status in ("concluido", "otimo"):
        exigir(status == ("concluido" if algoritmo == "rr-ia" else "otimo"), "Situacao normal incorreta.")
    exigir(not (algoritmo == "rr-ia" and status == "tempo_limite"), "RR-IA nao aceita prazo.")
    tempo = dados["tempo_segundos"]
    exigir(type(tempo) in (int, float) and isfinite(tempo) and tempo >= 0, "Tempo invalido.")
    exigir(type(dados["otimo_comprovado"]) is bool, "Prova deve ser booleana.")
    total = sum(instancia.duracoes)
    lb = max(max(instancia.duracoes), total // instancia.m + (total % instancia.m != 0))
    exigir(type(dados["limite_inferior"]) is int and dados["limite_inferior"] == lb, "LB incorreto.")
    campos_solucao = [dados[nome] for nome in ("atribuicoes", "cargas", "makespan")]
    if any(valor is None for valor in campos_solucao):
        exigir(all(valor is None for valor in campos_solucao), "Solucao parcialmente nula.")
        exigir(status in ("tempo_limite", "limite_recursos"), "Conclusao sem solucao.")
        exigir(not dados["otimo_comprovado"], "Prova sem solucao.")
        return dados
    atribuicoes, cargas, makespan = campos_solucao
    exigir(type(atribuicoes) is list and len(atribuicoes) == instancia.m, "Processadores ausentes.")
    exigir(type(cargas) is list and len(cargas) == instancia.m, "Cargas ausentes.")
    encontradas = set()
    recalculadas = []
    for tarefas, carga in zip(atribuicoes, cargas):
        exigir(type(tarefas) is list, "Lista de tarefas invalida.")
        soma = 0
        for identidade in tarefas:
            exigir(type(identidade) is int and 1 <= identidade <= instancia.n, "Identidade invalida.")
            exigir(identidade not in encontradas, "Tarefa repetida.")
            encontradas.add(identidade)
            soma += instancia.duracoes[identidade - 1]
        exigir(type(carga) is int and carga == soma, "Carga adulterada.")
        recalculadas.append(soma)
    exigir(len(encontradas) == instancia.n, "Tarefa ausente.")
    exigir(type(makespan) is int and makespan == max(recalculadas), "Makespan adulterado.")
    comprovado = status == "otimo" or makespan == lb
    exigir(dados["otimo_comprovado"] == comprovado, "Prova declarada incorreta.")
    return dados
