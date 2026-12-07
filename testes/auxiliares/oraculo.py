"""Referencia exaustiva independente: nao importa os algoritmos de producao."""

from itertools import product
import random

from Python.utils.utils import Instancia


def oraculo_exaustivo(instancia):
    """Enumera todas as atribuicoes, sem ordenar tarefas ou usar podas."""
    melhor = sum(instancia.duracoes)
    for destinos in product(range(instancia.m), repeat=instancia.n):
        cargas = [0] * instancia.m
        for duracao, processador in zip(instancia.duracoes, destinos):
            cargas[processador] += duracao
        melhor = min(melhor, max(cargas))
    return melhor


def casos_pequenos():
    gerador = random.Random(42)
    for n in range(1, 8):
        for m in range(1, 4):
            yield Instancia(n, m, [gerador.randint(1, 9) for _ in range(n)])
