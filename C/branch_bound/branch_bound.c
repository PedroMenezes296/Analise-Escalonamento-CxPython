#include "branch_bound.h"
#include "../relogio/relogio.h"
#include "../rr_adaptativo/rr_adaptativo.h"

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    long long duracao;
    size_t identidade;
} Tarefa;

typedef struct {
    const Instancia *instancia;
    OpcoesBranchBound opcoes;
    Resultado *melhor;
    Tarefa *tarefas;
    long long *cargas;
    size_t *destinos;
    long long media_teto;
    double inicio;
    int interrompida;
    int prova_lb;
    Erro erro;
} Busca;

OpcoesBranchBound opcoes_branch_bound_padrao(void) {
    return (OpcoesBranchBound){1, 0.0, LIMITE_PROFUNDIDADE_PADRAO};
}

static void interromper_recursos(Busca *busca, const char *mensagem) {
    busca->interrompida = 1;
    busca->melhor->situacao = RECURSOS_INSUFICIENTES;
    busca->erro.codigo = LIMITE_RECURSOS;
    snprintf(busca->erro.mensagem, sizeof busca->erro.mensagem, "%s", mensagem);
}

static int verificar_prazo(Busca *busca) {
    if (!busca->interrompida && busca->opcoes.limite_segundos > 0.0) {
        double agora = agora_segundos();
        if (!isfinite(agora) || agora < 0.0) {
            interromper_recursos(busca, "Relogio monotono indisponivel.");
        } else if (agora - busca->inicio >= busca->opcoes.limite_segundos) {
            busca->interrompida = 1;
            busca->melhor->situacao = TEMPO_LIMITE;
        }
    }
    return busca->interrompida;
}

static int comparar_tarefas(const void *a, const void *b) {
    const Tarefa *primeira = a, *segunda = b;
    if (primeira->duracao != segunda->duracao) {
        return primeira->duracao > segunda->duracao ? -1 : 1;
    }
    return (primeira->identidade > segunda->identidade)
        - (primeira->identidade < segunda->identidade);
}

/* Construir uma substituta completa antes de liberar a incumbente antiga. */
static int copiar_solucao(Busca *busca, long long makespan) {
    Resultado nova = {0};
    size_t n = (size_t)busca->instancia->n;
    size_t m = (size_t)busca->instancia->m;
    size_t i, j;
    nova.quantidade_processadores = m;
    nova.atribuicoes = calloc(m, sizeof *nova.atribuicoes);
    if (nova.atribuicoes == NULL) {
        goto falha;
    }
    nova.cargas = malloc(m * sizeof *nova.cargas);
    if (nova.cargas == NULL) {
        goto falha;
    }
    memcpy(nova.cargas, busca->cargas, m * sizeof *nova.cargas);
    for (i = 0; i < n; i++) {
        nova.atribuicoes[busca->destinos[i]].quantidade++;
    }
    for (j = 0; j < m; j++) {
        Atribuicao *atribuicao = &nova.atribuicoes[j];
        if (atribuicao->quantidade > 0) {
            /* Quantidade <= n; o vetor de n long long ja foi validado. */
            atribuicao->tarefas = malloc(atribuicao->quantidade * sizeof *atribuicao->tarefas);
            if (atribuicao->tarefas == NULL) {
                goto falha;
            }
        }
        atribuicao->quantidade = 0;
    }
    for (i = 0; i < n; i++) {
        Atribuicao *atribuicao = &nova.atribuicoes[busca->destinos[i]];
        atribuicao->tarefas[atribuicao->quantidade++] = (long long)i + 1;
    }
    nova.makespan = makespan;
    nova.limite_inferior = busca->melhor->limite_inferior;
    nova.possui_solucao = 1;
    nova.situacao = CONCLUIDO;
    liberar_resultado(busca->melhor);
    *busca->melhor = nova;
    return 1;

falha:
    liberar_resultado(&nova);
    interromper_recursos(busca, "Memoria insuficiente para guardar a nova incumbente.");
    return 0;
}

static int carga_repetida(const Busca *busca, size_t processador) {
    size_t anterior;
    for (anterior = 0; anterior < processador; anterior++) {
        if (busca->cargas[anterior] == busca->cargas[processador]) {
            return 1;
        }
    }
    return 0;
}

static void buscar(Busca *busca, size_t indice) {
    size_t m = (size_t)busca->instancia->m, processador;
    long long maior = 0, limite;
    Tarefa tarefa;
    if (busca->interrompida || busca->prova_lb || verificar_prazo(busca)) {
        return;
    }
    for (processador = 0; processador < m; processador++) {
        if (busca->cargas[processador] > maior) {
            maior = busca->cargas[processador];
        }
    }
    if (indice == (size_t)busca->instancia->n) {
        if (maior < busca->melhor->makespan && copiar_solucao(busca, maior)) {
            if (!verificar_prazo(busca)) {
                busca->prova_lb = maior == busca->melhor->limite_inferior;
            }
        }
        return;
    }
    tarefa = busca->tarefas[indice];
    limite = maior > busca->media_teto ? maior : busca->media_teto;
    if (tarefa.duracao > limite) {
        limite = tarefa.duracao;
    }
    if (limite >= busca->melhor->makespan) {
        return;
    }
    if ((unsigned long long)indice >= (unsigned long long)busca->opcoes.limite_profundidade) {
        interromper_recursos(busca, "Limite de profundidade atingido.");
        return;
    }
    for (processador = 0; processador < m; processador++) {
        long long carga_anterior;
        if (carga_repetida(busca, processador)) {
            continue;
        }
        carga_anterior = busca->cargas[processador];
        /* Tarefas distintas garantem soma parcial <= soma original validada. */
        busca->cargas[processador] += tarefa.duracao;
        busca->destinos[tarefa.identidade] = processador;
        buscar(busca, indice + 1);
        busca->cargas[processador] = carga_anterior;
        busca->destinos[tarefa.identidade] = SIZE_MAX;
        if (busca->interrompida || busca->prova_lb) {
            return;
        }
    }
}

Erro branch_bound(const Instancia *instancia, const OpcoesBranchBound *opcoes, Resultado *saida) {
    Busca busca = {0};
    Resultado inicial = {0};
    long long limite, total = 0;
    size_t i, n, m;
    if (saida == NULL) {
        return (Erro){ENTRADA_INVALIDA, "Saida do algoritmo exato ausente."};
    }
    *saida = (Resultado){0};
    busca.instancia = instancia;
    busca.melhor = saida;
    busca.opcoes = opcoes == NULL ? opcoes_branch_bound_padrao() : *opcoes;
    if (busca.opcoes.q <= 0 || busca.opcoes.q > LIMITE_INTEIRO
            || busca.opcoes.limite_profundidade <= 0
            || busca.opcoes.limite_profundidade > LIMITE_INTEIRO
            || !isfinite(busca.opcoes.limite_segundos) || busca.opcoes.limite_segundos < 0.0) {
        return (Erro){ENTRADA_INVALIDA, "Quantum, prazo ou profundidade invalido."};
    }
    if (busca.opcoes.limite_segundos > 0.0) {
        busca.inicio = agora_segundos();
        if (!isfinite(busca.inicio) || busca.inicio < 0.0) {
            interromper_recursos(&busca, "Relogio monotono indisponivel.");
            goto concluir;
        }
    }
    busca.erro = calcular_limite_inferior(instancia, &limite);
    if (busca.erro.codigo != SUCESSO) {
        if (busca.erro.codigo == LIMITE_RECURSOS) {
            saida->situacao = RECURSOS_INSUFICIENTES;
        }
        goto concluir;
    }
    busca.erro = validar_quantum(busca.opcoes.q, instancia->n);
    if (busca.erro.codigo != SUCESSO) {
        goto concluir;
    }
    saida->limite_inferior = limite;
    if (verificar_prazo(&busca)) {
        goto concluir;
    }
    busca.erro = rr_adaptativo(instancia, busca.opcoes.q, &inicial);
    if (busca.erro.codigo != SUCESSO) {
        saida->situacao = RECURSOS_INSUFICIENTES;
        goto concluir;
    }
    *saida = inicial;
    if (verificar_prazo(&busca)) {
        goto concluir;
    }
    if (saida->makespan == limite) {
        saida->situacao = OTIMO;
        goto concluir;
    }

    n = (size_t)instancia->n;
    m = (size_t)instancia->m;
    if ((unsigned long long)instancia->n > SIZE_MAX / sizeof *busca.tarefas) {
        interromper_recursos(&busca, "Vetor de tarefas excede o tamanho suportado.");
        goto concluir;
    }
    busca.tarefas = malloc(n * sizeof *busca.tarefas);
    if (busca.tarefas == NULL) {
        interromper_recursos(&busca, "Memoria insuficiente para ordenar as tarefas.");
        goto concluir;
    }
    for (i = 0; i < n; i++) {
        busca.tarefas[i] = (Tarefa){instancia->duracoes[i], i};
        total += instancia->duracoes[i];
    }
    qsort(busca.tarefas, n, sizeof *busca.tarefas, comparar_tarefas);
    if (verificar_prazo(&busca)) {
        goto concluir;
    }
    busca.cargas = calloc(m, sizeof *busca.cargas);
    busca.destinos = malloc(n * sizeof *busca.destinos);
    if (busca.cargas == NULL || busca.destinos == NULL) {
        interromper_recursos(&busca, "Memoria insuficiente para o estado da busca.");
        goto concluir;
    }
    for (i = 0; i < n; i++) {
        busca.destinos[i] = SIZE_MAX;
    }
    busca.media_teto = total / instancia->m + (total % instancia->m != 0);
    buscar(&busca, 0);
    if (!busca.interrompida && !verificar_prazo(&busca)) {
        saida->situacao = OTIMO;
    }

concluir:
    free(busca.tarefas);
    free(busca.cargas);
    free(busca.destinos);
    return busca.erro;
}
