#ifndef TESTES_ALOCACAO_H
#define TESTES_ALOCACAO_H

/* Incluido pelo compilador somente nos testes. Os cabecalhos do sistema
   sao processados antes dos macros para nao instrumentar a biblioteca C. */
#include <stdio.h>
#include <stdlib.h>

void *teste_malloc(size_t tamanho);
void *teste_calloc(size_t quantidade, size_t tamanho);
void teste_free(void *ponteiro);
void teste_falhar_apos(size_t quantidade);
void teste_restaurar_alocacao(void);
size_t teste_alocacoes_pendentes(void);

#define malloc(tamanho) teste_malloc(tamanho)
#define calloc(quantidade, tamanho) teste_calloc(quantidade, tamanho)
#define free(ponteiro) teste_free(ponteiro)

#endif
