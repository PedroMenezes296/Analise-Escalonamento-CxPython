#ifndef BRANCH_BOUND_H
#define BRANCH_BOUND_H

#include "../utils/utils.h"

#define LIMITE_PROFUNDIDADE_PADRAO 256

typedef struct {
    long long q;
    double limite_segundos; /* Zero significa sem prazo. */
    long long limite_profundidade;
} OpcoesBranchBound;

OpcoesBranchBound opcoes_branch_bound_padrao(void);

/* Opcoes NULL usam os padroes. Saida deve estar vazia; liberar com liberar_resultado.
   Timeout: SUCESSO com situacao TEMPO_LIMITE.
   Recurso insuficiente: LIMITE_RECURSOS, podendo preservar uma solucao em saida.
   Conferir sempre codigo, situacao e possui_solucao. Nao altera a instancia. */
Erro branch_bound(const Instancia *instancia, const OpcoesBranchBound *opcoes, Resultado *saida);

#endif
