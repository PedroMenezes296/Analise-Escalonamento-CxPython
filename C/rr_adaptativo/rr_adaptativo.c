#include "rr_adaptativo.h"

#include <stdint.h>
#include <stdlib.h>

Erro rr_adaptativo(const Instancia *instancia, long long q, Resultado *saida) {
    Resultado resultado = {0};
    size_t *destinos = NULL;
    size_t n, m, indice_tarefa = 0, inicio = 0, processador;
    long long limite_inferior;
    Erro erro;

    if (saida == NULL) {
        return (Erro){ENTRADA_INVALIDA, "Saida do RR-IA ausente."};
    }
    *saida = (Resultado){0};
    erro = calcular_limite_inferior(instancia, &limite_inferior);
    if (erro.codigo != SUCESSO) {
        return erro;
    }
    erro = validar_quantum(q, instancia->n);
    if (erro.codigo != SUCESSO) {
        return erro;
    }
    if ((unsigned long long)instancia->m > SIZE_MAX / sizeof *resultado.atribuicoes
            || (unsigned long long)instancia->m > SIZE_MAX / sizeof *resultado.cargas
            || (unsigned long long)instancia->n > SIZE_MAX / sizeof *destinos) {
        return (Erro){LIMITE_RECURSOS, "Os vetores do RR-IA excedem o tamanho suportado."};
    }

    n = (size_t)instancia->n;
    m = (size_t)instancia->m;
    resultado.quantidade_processadores = m;
    resultado.atribuicoes = calloc(m, sizeof *resultado.atribuicoes);
    if (resultado.atribuicoes == NULL) {
        goto falha_memoria;
    }
    resultado.cargas = calloc(m, sizeof *resultado.cargas);
    if (resultado.cargas == NULL) {
        goto falha_memoria;
    }
    destinos = malloc(n * sizeof *destinos);
    if (destinos == NULL) {
        goto falha_memoria;
    }

    while (indice_tarefa < n) {
        size_t restantes = n - indice_tarefa;
        size_t quantidade = (size_t)q < restantes ? (size_t)q : restantes;
        size_t k;
        for (k = 0; k < quantidade; k++) {
            processador = (inicio + k) % m;
            destinos[indice_tarefa] = processador;
            resultado.atribuicoes[processador].quantidade++;
            /* Cada tarefa entra uma vez; a soma total ja foi validada. */
            resultado.cargas[processador] += instancia->duracoes[indice_tarefa];
            indice_tarefa++;
        }
        inicio = 0;
        for (processador = 1; processador < m; processador++) {
            if (resultado.cargas[processador] < resultado.cargas[inicio]) {
                inicio = processador;
            }
        }
    }

    /* Contar primeiro permite alocar somente as tarefas de cada processador.
       Reutilizamos quantidade como posicao de preenchimento, sem outro vetor. */
    for (processador = 0; processador < m; processador++) {
        Atribuicao *atribuicao = &resultado.atribuicoes[processador];
        if (atribuicao->quantidade > 0) {
            atribuicao->tarefas = malloc(atribuicao->quantidade * sizeof *atribuicao->tarefas);
            if (atribuicao->tarefas == NULL) {
                goto falha_memoria;
            }
        }
        atribuicao->quantidade = 0;
        if (resultado.cargas[processador] > resultado.makespan) {
            resultado.makespan = resultado.cargas[processador];
        }
    }
    for (indice_tarefa = 0; indice_tarefa < n; indice_tarefa++) {
        Atribuicao *atribuicao = &resultado.atribuicoes[destinos[indice_tarefa]];
        atribuicao->tarefas[atribuicao->quantidade++] = (long long)indice_tarefa + 1;
    }

    resultado.limite_inferior = limite_inferior;
    resultado.situacao = CONCLUIDO;
    resultado.possui_solucao = 1;
    free(destinos);
    *saida = resultado;
    return (Erro){SUCESSO, ""};

falha_memoria:
    free(destinos);
    liberar_resultado(&resultado);
    return (Erro){LIMITE_RECURSOS, "Memoria insuficiente para executar RR-IA."};
}
