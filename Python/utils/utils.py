"""Leitura e verificacao de dados, sem executar algoritmos ou imprimir resultados."""

from dataclasses import dataclass
from pathlib import Path
import re


LIMITE_INTEIRO = 2**63 - 1
SITUACOES = ("concluido", "otimo", "tempo_limite", "limite_recursos")
ESPACOS = " \t\r\n\v\f"


@dataclass
class Instancia:
    n: int
    m: int
    duracoes: list[int]


@dataclass
class Resultado:
    # Cada lista pertence a um processador; os numeros sao identidades de tarefas.
    atribuicoes: list[list[int]] | None
    cargas: list[int] | None
    makespan: int | None
    limite_inferior: int
    situacao: str = "concluido"


def _validar_inteiro_positivo(valor: int, nome: str) -> None:
    # bool e uma subclasse de int em Python, mas nao e um parametro numerico valido.
    if type(valor) is not int or not 1 <= valor <= LIMITE_INTEIRO:
        raise ValueError(f"{nome} deve ser um inteiro entre 1 e {LIMITE_INTEIRO}.")


def _converter_inteiro(token: str, nome: str) -> int:
    if not token or any(caractere < "0" or caractere > "9" for caractere in token):
        raise ValueError(f"{nome} deve conter apenas digitos decimais.")

    # Evita conversoes gigantes, sem rejeitar zeros a esquerda.
    normalizado = token.lstrip("0") or "0"
    if len(normalizado) > 19:
        raise ValueError(f"{nome} excede o limite numerico.")
    valor = int(normalizado)
    _validar_inteiro_positivo(valor, nome)
    return valor


def _validar_instancia(instancia: Instancia) -> None:
    if not isinstance(instancia, Instancia):
        raise ValueError("Instancia ausente ou invalida.")
    _validar_inteiro_positivo(instancia.n, "n")
    _validar_inteiro_positivo(instancia.m, "m")
    if not isinstance(instancia.duracoes, list) or len(instancia.duracoes) != instancia.n:
        raise ValueError("A quantidade de duracoes deve ser igual a n.")

    total = 0
    for duracao in instancia.duracoes:
        _validar_inteiro_positivo(duracao, "Duracao")
        if duracao > LIMITE_INTEIRO - total:
            raise ValueError("A soma das duracoes excede o limite numerico.")
        total += duracao


def ler_instancia(caminho: str | Path) -> Instancia:
    """Le um arquivo; erros de acesso preservam a excecao OSError."""
    n = m = None
    duracoes = []
    total = 0

    with open(caminho, encoding="utf-8", newline="\n") as arquivo:
        for linha in arquivo:
            conteudo = linha.strip(ESPACOS)
            if not conteudo:
                continue
            tokens = re.split(r"[ \t\r\n\v\f]+", conteudo)
            if n is None:
                if len(tokens) != 2:
                    raise ValueError("O cabecalho deve conter somente n e m na mesma linha.")
                n = _converter_inteiro(tokens[0], "n")
                m = _converter_inteiro(tokens[1], "m")
                continue

            for token in tokens:
                if len(duracoes) >= n:
                    raise ValueError("O arquivo possui mais duracoes que n.")
                duracao = _converter_inteiro(token, "Duracao")
                if duracao > LIMITE_INTEIRO - total:
                    raise ValueError("A soma das duracoes excede o limite numerico.")
                total += duracao
                duracoes.append(duracao)

    if n is None:
        raise ValueError("O arquivo esta vazio.")
    if len(duracoes) != n:
        raise ValueError("A quantidade de duracoes deve ser igual a n.")
    return Instancia(n, m, duracoes)


def validar_quantum(q: int, n: int) -> None:
    _validar_inteiro_positivo(n, "n")
    _validar_inteiro_positivo(q, "q")
    if q > n:
        raise ValueError("q nao pode ser maior que n.")


def ler_quantum(texto: str, n: int) -> int:
    if not isinstance(texto, str):
        raise ValueError("Quantum textual ausente ou invalido.")
    q = _converter_inteiro(texto, "q")
    validar_quantum(q, n)
    return q


def calcular_limite_inferior(instancia: Instancia) -> int:
    _validar_instancia(instancia)
    quociente, resto = divmod(sum(instancia.duracoes), instancia.m)
    teto_media = quociente + (resto != 0)
    return max(max(instancia.duracoes), teto_media)


def validar_solucao(instancia: Instancia, resultado: Resultado) -> None:
    """Confere viabilidade e metadados; nao comprova optimalidade de um algoritmo.

    Resultados sem incumbente podem existir, mas nao sao solucoes validaveis.
    Nenhuma lista recebida e alterada.
    """
    limite_inferior = calcular_limite_inferior(instancia)
    if not isinstance(resultado, Resultado):
        raise ValueError("Resultado ausente ou invalido.")
    if resultado.situacao not in SITUACOES:
        raise ValueError("Situacao de conclusao desconhecida.")
    if (type(resultado.limite_inferior) is not int
            or resultado.limite_inferior != limite_inferior):
        raise ValueError("Limite inferior incorreto.")
    if (resultado.atribuicoes is None or resultado.cargas is None
            or resultado.makespan is None):
        raise ValueError("O resultado nao possui uma solucao completa.")
    if (not isinstance(resultado.atribuicoes, list)
            or not isinstance(resultado.cargas, list)
            or len(resultado.atribuicoes) != instancia.m
            or len(resultado.cargas) != instancia.m):
        raise ValueError("O resultado deve conter todos os processadores.")

    encontradas = set()
    maior_carga = 0
    for tarefas, carga_informada in zip(resultado.atribuicoes, resultado.cargas):
        if not isinstance(tarefas, list):
            raise ValueError("As atribuicoes de cada processador devem ser uma lista.")
        carga = 0
        for identidade in tarefas:
            if type(identidade) is not int or not 1 <= identidade <= instancia.n:
                raise ValueError("Identidade de tarefa desconhecida.")
            if identidade in encontradas:
                raise ValueError("Uma tarefa foi atribuida mais de uma vez.")
            encontradas.add(identidade)
            carga += instancia.duracoes[identidade - 1]
        if type(carga_informada) is not int or carga_informada != carga:
            raise ValueError("Carga informada diferente da soma das tarefas.")
        maior_carga = max(maior_carga, carga)

    if len(encontradas) != instancia.n:
        raise ValueError("Existem tarefas sem atribuicao.")
    if type(resultado.makespan) is not int or resultado.makespan != maior_carga:
        raise ValueError("Makespan diferente da maior carga.")
