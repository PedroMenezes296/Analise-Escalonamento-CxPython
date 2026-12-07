#ifndef RR_ADAPTATIVO_H
#define RR_ADAPTATIVO_H

#include "../utils/utils.h"

/* Saida deve estar vazia; liberar com liberar_resultado apos o uso.
   Nao altera a instancia e nao executa leitura ou impressao. */
Erro rr_adaptativo(const Instancia *instancia, long long q, Resultado *saida);

#endif
