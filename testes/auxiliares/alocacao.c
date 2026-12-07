#include "alocacao.h"

/* Instrumentacao compartilhada pelos testes, ausente da compilacao de producao. */
static void *alocacoes[1024];
static size_t pendentes = 0;
static int falha_programada = 0;
static size_t antes_da_falha = 0;

void teste_falhar_apos(size_t quantidade) {
    falha_programada = 1;
    antes_da_falha = quantidade;
}

void teste_restaurar_alocacao(void) {
    falha_programada = 0;
}

size_t teste_alocacoes_pendentes(void) {
    return pendentes;
}

static int deve_falhar(void) {
    if (!falha_programada) {
        return 0;
    }
    if (antes_da_falha > 0) {
        antes_da_falha--;
        return 0;
    }
    falha_programada = 0;
    return 1;
}

static void registrar_alocacao(void *ponteiro) {
    if (ponteiro != NULL) {
        if (pendentes == sizeof alocacoes / sizeof alocacoes[0]) {
            fprintf(stderr, "Limite interno do rastreador de testes excedido.\n");
            abort();
        }
        alocacoes[pendentes++] = ponteiro;
    }
}

void *teste_malloc(size_t tamanho) {
    void *ponteiro;
    if (deve_falhar()) {
        return NULL;
    }
    ponteiro = (malloc)(tamanho);
    registrar_alocacao(ponteiro);
    return ponteiro;
}

void *teste_calloc(size_t quantidade, size_t tamanho) {
    void *ponteiro;
    if (deve_falhar()) {
        return NULL;
    }
    ponteiro = (calloc)(quantidade, tamanho);
    registrar_alocacao(ponteiro);
    return ponteiro;
}

void teste_free(void *ponteiro) {
    size_t i;
    for (i = 0; i < pendentes; i++) {
        if (alocacoes[i] == ponteiro) {
            alocacoes[i] = alocacoes[--pendentes];
            break;
        }
    }
    (free)(ponteiro);
}
