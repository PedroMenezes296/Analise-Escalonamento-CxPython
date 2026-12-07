"""Round Robin com Inicio Adaptativo, sem preempcao ou ordenacao."""

from ..utils.utils import Instancia, Resultado, calcular_limite_inferior, validar_quantum


def rr_adaptativo(instancia: Instancia, q: int) -> Resultado:
    """Distribui q tarefas por ciclo e adapta o inicio do ciclo seguinte."""
    limite_inferior = calcular_limite_inferior(instancia)
    validar_quantum(q, instancia.n)
    cargas = [0] * instancia.m
    atribuicoes = [[] for _ in range(instancia.m)]
    indice_tarefa = 0
    inicio = 0

    while indice_tarefa < instancia.n:
        quantidade = min(q, instancia.n - indice_tarefa)
        for k in range(quantidade):
            processador = (inicio + k) % instancia.m
            atribuicoes[processador].append(indice_tarefa + 1)
            cargas[processador] += instancia.duracoes[indice_tarefa]
            indice_tarefa += 1

        # Comparar apenas por < preserva o menor indice em caso de empate.
        inicio = 0
        for processador in range(1, instancia.m):
            if cargas[processador] < cargas[inicio]:
                inicio = processador

    return Resultado(atribuicoes, cargas, max(cargas), limite_inferior)
