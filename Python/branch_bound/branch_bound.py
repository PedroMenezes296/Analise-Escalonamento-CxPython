"""Busca exata com podas seguras, prazo cooperativo e profundidade configuravel."""

from dataclasses import dataclass
from math import isfinite
from time import perf_counter

from ..rr_adaptativo.rr_adaptativo import rr_adaptativo
from ..utils.utils import Instancia, LIMITE_INTEIRO, Resultado, calcular_limite_inferior, validar_quantum


LIMITE_PROFUNDIDADE_PADRAO = 256


@dataclass
class _Busca:
    instancia: Instancia
    melhor: Resultado
    tarefas: list[tuple[int, int]]
    cargas: list[int]
    destinos: list[int]
    media_teto: int
    inicio: float
    limite_segundos: float | None
    limite_profundidade: int
    interrompida: bool = False
    prova_lb: bool = False


def _agora() -> float:
    instante = perf_counter()
    if not isfinite(instante):
        raise OSError("Relogio monotono indisponivel.")
    return instante


def _prazo_vencido(inicio: float, limite: float | None) -> bool:
    return limite is not None and _agora() - inicio >= limite


def _verificar_prazo(busca: _Busca) -> bool:
    if _prazo_vencido(busca.inicio, busca.limite_segundos):
        busca.interrompida = True
        busca.melhor.situacao = "tempo_limite"
    return busca.interrompida


def _copiar_solucao(busca: _Busca, makespan: int) -> Resultado:
    atribuicoes = [[] for _ in range(busca.instancia.m)]
    for identidade, processador in enumerate(busca.destinos, start=1):
        atribuicoes[processador].append(identidade)
    return Resultado(
        atribuicoes, busca.cargas.copy(), makespan, busca.melhor.limite_inferior,
    )


def _buscar(busca: _Busca, indice: int) -> None:
    if busca.interrompida or busca.prova_lb or _verificar_prazo(busca):
        return
    maior_carga = max(busca.cargas)
    if indice == busca.instancia.n:
        if maior_carga < busca.melhor.makespan:
            # So substituir depois de construir uma solucao completa independente.
            nova = _copiar_solucao(busca, maior_carga)
            busca.melhor = nova
            if not _verificar_prazo(busca):
                busca.prova_lb = maior_carga == nova.limite_inferior
        return

    identidade, duracao = busca.tarefas[indice]
    limite_parcial = max(maior_carga, busca.media_teto, duracao)
    if limite_parcial >= busca.melhor.makespan:
        return
    if indice >= busca.limite_profundidade:
        busca.interrompida = True
        busca.melhor.situacao = "limite_recursos"
        return

    for processador in range(busca.instancia.m):
        # As cargas dos ramos anteriores ja foram restauradas.
        if any(busca.cargas[anterior] == busca.cargas[processador]
               for anterior in range(processador)):
            continue
        carga_anterior = busca.cargas[processador]
        busca.cargas[processador] += duracao
        busca.destinos[identidade] = processador
        try:
            _buscar(busca, indice + 1)
        finally:
            busca.cargas[processador] = carga_anterior
            busca.destinos[identidade] = -1
        if busca.interrompida or busca.prova_lb:
            return


def _validar_opcoes(limite_segundos, limite_profundidade):
    if (type(limite_profundidade) is not int
            or not 1 <= limite_profundidade <= LIMITE_INTEIRO):
        raise ValueError("A profundidade deve ser um inteiro positivo ate 2^63 - 1.")
    if limite_segundos is None:
        return None
    if type(limite_segundos) not in (int, float):
        raise ValueError("O prazo deve ser numerico, positivo e finito.")
    try:
        limite = float(limite_segundos)
    except OverflowError as erro:
        raise ValueError("O prazo deve ser finito.") from erro
    if not isfinite(limite) or limite <= 0:
        raise ValueError("O prazo deve ser positivo e finito.")
    return limite


def branch_bound(
    instancia: Instancia,
    q: int = 1,
    limite_segundos: float | None = None,
    limite_profundidade: int = LIMITE_PROFUNDIDADE_PADRAO,
) -> Resultado:
    """Retorna otimo comprovado ou a incumbente preservada com situacao incompleta.

    O prazo inclui preparacao, mas nao interrompe o RR-IA ou a ordenacao no meio.
    A profundidade e contada em tarefas atribuidas, nao em estados visitados.
    """
    limite = _validar_opcoes(limite_segundos, limite_profundidade)
    melhor = Resultado(None, None, None, 0, "limite_recursos")
    busca = None
    try:
        inicio = _agora() if limite is not None else 0.0
        melhor.limite_inferior = calcular_limite_inferior(instancia)
        validar_quantum(q, instancia.n)
        if _prazo_vencido(inicio, limite):
            melhor.situacao = "tempo_limite"
            return melhor

        melhor = rr_adaptativo(instancia, q)
        if _prazo_vencido(inicio, limite):
            melhor.situacao = "tempo_limite"
            return melhor
        if melhor.makespan == melhor.limite_inferior:
            melhor.situacao = "otimo"
            return melhor

        tarefas = sorted(enumerate(instancia.duracoes), key=lambda tarefa: (-tarefa[1], tarefa[0]))
        if _prazo_vencido(inicio, limite):
            melhor.situacao = "tempo_limite"
            return melhor
        quociente, resto = divmod(sum(instancia.duracoes), instancia.m)
        busca = _Busca(
            instancia, melhor, tarefas, [0] * instancia.m, [-1] * instancia.n,
            quociente + (resto != 0), inicio, limite, limite_profundidade,
        )
        _buscar(busca, 0)
        if not busca.interrompida and not _verificar_prazo(busca):
            busca.melhor.situacao = "otimo"
        return busca.melhor
    except (MemoryError, RecursionError, OSError):
        if busca is not None:
            melhor = busca.melhor
        melhor.situacao = "limite_recursos"
        return melhor
