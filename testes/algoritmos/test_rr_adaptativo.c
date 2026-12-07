#include "../../C/rr_adaptativo/rr_adaptativo.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int verificacoes = 0;
static int falhas = 0;

#define VERIFICAR(condicao) do { \
    verificacoes++; \
    if (!(condicao)) { \
        fprintf(stderr, "Falha na linha %d: %s\n", __LINE__, #condicao); \
        falhas++; \
    } \
} while (0)

static void testar_caso(Instancia instancia, long long q,
                        const size_t *destinos, const long long *cargas,
                        long long limite) {
    Resultado resultado = {0}, repetido = {0};
    size_t n = (size_t)instancia.n, m = (size_t)instancia.m, j;
    size_t pendentes_antes = teste_alocacoes_pendentes();
    long long *copia = malloc(n * sizeof *copia);
    long long makespan = 0;
    Erro erro;
    VERIFICAR(copia != NULL);
    if (copia == NULL) {
        return;
    }
    memcpy(copia, instancia.duracoes, n * sizeof *copia);
    erro = rr_adaptativo(&instancia, q, &resultado);
    VERIFICAR(erro.codigo == SUCESSO);
    if (erro.codigo != SUCESSO) {
        fprintf(stderr, "%s\n", erro.mensagem);
        free(copia);
        return;
    }

    VERIFICAR(resultado.possui_solucao == 1 && resultado.situacao == CONCLUIDO);
    VERIFICAR(resultado.quantidade_processadores == m);
    VERIFICAR(resultado.limite_inferior == limite);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    for (j = 0; j < m; j++) {
        size_t i, quantidade = 0;
        for (i = 0; i < n; i++) {
            if (destinos[i] == j) {
                VERIFICAR(quantidade < resultado.atribuicoes[j].quantidade);
                if (quantidade < resultado.atribuicoes[j].quantidade) {
                    VERIFICAR(resultado.atribuicoes[j].tarefas[quantidade] == (long long)i + 1);
                }
                quantidade++;
            }
        }
        VERIFICAR(resultado.atribuicoes[j].quantidade == quantidade);
        VERIFICAR(resultado.cargas[j] == cargas[j]);
        if (cargas[j] > makespan) {
            makespan = cargas[j];
        }
    }
    VERIFICAR(resultado.makespan == makespan);
    VERIFICAR(memcmp(instancia.duracoes, copia, n * sizeof *copia) == 0);

    erro = rr_adaptativo(&instancia, q, &repetido);
    VERIFICAR(erro.codigo == SUCESSO);
    if (erro.codigo == SUCESSO) {
        VERIFICAR(validar_solucao(&instancia, &repetido).codigo == SUCESSO);
        VERIFICAR(resultado.atribuicoes != repetido.atribuicoes);
        VERIFICAR(resultado.cargas != repetido.cargas);
        VERIFICAR(resultado.makespan == repetido.makespan);
        VERIFICAR(resultado.limite_inferior == repetido.limite_inferior);
        for (j = 0; j < m; j++) {
            size_t quantidade = resultado.atribuicoes[j].quantidade;
            VERIFICAR(quantidade == repetido.atribuicoes[j].quantidade);
            VERIFICAR(resultado.cargas[j] == repetido.cargas[j]);
            if (quantidade > 0 && quantidade == repetido.atribuicoes[j].quantidade) {
                VERIFICAR(resultado.atribuicoes[j].tarefas != repetido.atribuicoes[j].tarefas);
                VERIFICAR(memcmp(resultado.atribuicoes[j].tarefas,
                                  repetido.atribuicoes[j].tarefas,
                                  quantidade * sizeof(long long)) == 0);
            }
        }
    }
    liberar_resultado(&repetido);
    liberar_resultado(&resultado);
    liberar_resultado(&resultado);
    free(copia);
    VERIFICAR(teste_alocacoes_pendentes() == pendentes_antes);
}

static void testar_exemplos(void) {
    long long duracoes[] = {8, 7, 6, 5, 4};
    size_t destinos_q2[] = {0, 1, 1, 0, 0};
    size_t destinos_qn[] = {0, 1, 0, 1, 0};
    size_t destinos_unico[] = {0, 0, 0, 0, 0};
    long long cargas_q2[] = {17, 13}, cargas_qn[] = {18, 12}, carga_unica[] = {30};
    testar_caso((Instancia){5, 2, duracoes}, 2, destinos_q2, cargas_q2, 15);
    testar_caso((Instancia){5, 2, duracoes}, 1, destinos_q2, cargas_q2, 15);
    testar_caso((Instancia){5, 2, duracoes}, 5, destinos_qn, cargas_qn, 15);
    testar_caso((Instancia){5, 1, duracoes}, 2, destinos_unico, carga_unica, 30);
}

static void testar_empates_e_ciclos(void) {
    long long duracoes[] = {8, 7, 6, 5, 4, 3, 2};
    size_t destinos[] = {0, 1, 0, 1, 0, 1, 1};
    long long cargas[] = {18, 17};
    long long iguais[] = {3, 3, 3, 3, 3};
    size_t destinos_iguais[] = {0, 1, 2, 0, 1};
    long long cargas_iguais[] = {6, 6, 3};
    long long fora_de_ordem[] = {2, 8, 4, 2};
    size_t destinos_originais[] = {0, 1, 0, 1};
    long long cargas_originais[] = {6, 10};
    testar_caso((Instancia){7, 2, duracoes}, 3, destinos, cargas, 18);
    testar_caso((Instancia){5, 3, iguais}, 2, destinos_iguais, cargas_iguais, 5);
    testar_caso((Instancia){4, 2, fora_de_ordem}, 2, destinos_originais, cargas_originais, 8);
}

static void testar_extremos(void) {
    long long duracoes[] = {8, 7};
    size_t destinos[] = {0, 1};
    long long cargas[] = {8, 7, 0, 0};
    long long uma_tarefa[] = {7};
    size_t destino_unico[] = {0};
    long long cargas_uma[] = {7, 0, 0};
    long long grandes[] = {LIMITE_INTEIRO / 2, LIMITE_INTEIRO / 2 + 1};
    size_t destinos_grandes[] = {0, 0};
    long long carga_grande[] = {LIMITE_INTEIRO};
    long long *muitos_vazios = calloc(10000, sizeof *muitos_vazios);
    testar_caso((Instancia){2, 4, duracoes}, 1, destinos, cargas, 8);
    testar_caso((Instancia){2, 4, duracoes}, 2, destinos, cargas, 8);
    testar_caso((Instancia){1, 3, uma_tarefa}, 1, destino_unico, cargas_uma, 7);
    testar_caso((Instancia){2, 1, grandes}, 2, destinos_grandes, carga_grande, LIMITE_INTEIRO);
    VERIFICAR(muitos_vazios != NULL);
    if (muitos_vazios != NULL) {
        muitos_vazios[0] = 8;
        muitos_vazios[1] = 7;
        testar_caso((Instancia){2, 10000, duracoes}, 1, destinos, muitos_vazios, 8);
    }
    free(muitos_vazios);
}

static void testar_erros_e_recursos(void) {
    long long duracoes[] = {8, 7, 6, 5, 4};
    const long long copia[] = {8, 7, 6, 5, 4};
    Instancia instancia = {5, 2, duracoes};
    Resultado resultado = {0};
    size_t i;
    const long long invalidos[] = {0, -1, 6, LIMITE_INTEIRO};
    for (i = 0; i < sizeof invalidos / sizeof invalidos[0]; i++) {
        VERIFICAR(rr_adaptativo(&instancia, invalidos[i], &resultado).codigo == ENTRADA_INVALIDA);
        VERIFICAR(resultado.atribuicoes == NULL && resultado.cargas == NULL
                  && resultado.possui_solucao == 0);
    }
    VERIFICAR(rr_adaptativo(NULL, 1, &resultado).codigo == ENTRADA_INVALIDA);
    VERIFICAR(rr_adaptativo(&instancia, 1, NULL).codigo == ENTRADA_INVALIDA);
    instancia.m = 0;
    VERIFICAR(rr_adaptativo(&instancia, 1, &resultado).codigo == ENTRADA_INVALIDA);
    instancia.m = LIMITE_INTEIRO;
    VERIFICAR(rr_adaptativo(&instancia, 1, &resultado).codigo == LIMITE_RECURSOS);
    instancia.m = 2;

    /* Tres vetores iniciais e duas listas de tarefas: falhar em cada alocacao. */
    for (i = 0; i < 5; i++) {
        Erro erro;
        teste_falhar_apos(i);
        erro = rr_adaptativo(&instancia, 2, &resultado);
        teste_restaurar_alocacao();
        VERIFICAR(erro.codigo == LIMITE_RECURSOS);
        VERIFICAR(erro.mensagem[0] != '\0');
        VERIFICAR(resultado.atribuicoes == NULL && resultado.cargas == NULL
                  && resultado.quantidade_processadores == 0 && resultado.possui_solucao == 0);
        VERIFICAR(memcmp(duracoes, copia, sizeof duracoes) == 0);
        liberar_resultado(&resultado);
        VERIFICAR(teste_alocacoes_pendentes() == 0);
    }
    VERIFICAR(rr_adaptativo(&instancia, 2, &resultado).codigo == SUCESSO);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    liberar_resultado(&resultado);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
}

/* Protocolo exclusivo de testes, para comparar os mesmos arquivos com Python. */
static int resolver_arquivo(const char *caminho, const char *quantum) {
    Instancia instancia = {0};
    Resultado resultado = {0};
    long long q = 0;
    Erro erro = ler_instancia(caminho, &instancia);
    if (erro.codigo == SUCESSO) {
        erro = ler_quantum(quantum, instancia.n, &q);
    }
    if (erro.codigo == SUCESSO) {
        erro = rr_adaptativo(&instancia, q, &resultado);
    }
    if (erro.codigo == SUCESSO) {
        erro = validar_solucao(&instancia, &resultado);
    }
    if (erro.codigo == SUCESSO) {
        size_t j;
        printf("%lld;%lld;%d;", resultado.makespan, resultado.limite_inferior,
               resultado.situacao);
        for (j = 0; j < resultado.quantidade_processadores; j++) {
            printf("%s%lld", j == 0 ? "" : ",", resultado.cargas[j]);
        }
        putchar(';');
        for (j = 0; j < resultado.quantidade_processadores; j++) {
            size_t i;
            if (j > 0) {
                putchar('|');
            }
            for (i = 0; i < resultado.atribuicoes[j].quantidade; i++) {
                printf("%s%lld", i == 0 ? "" : ",", resultado.atribuicoes[j].tarefas[i]);
            }
        }
        putchar('\n');
    } else {
        fprintf(stderr, "%s\n", erro.mensagem);
    }
    liberar_resultado(&resultado);
    liberar_instancia(&instancia);
    return erro.codigo == SUCESSO && teste_alocacoes_pendentes() == 0
        ? EXIT_SUCCESS : EXIT_FAILURE;
}

int main(int argc, char **argv) {
    if (argc == 4 && strcmp(argv[1], "--resolver") == 0) {
        return resolver_arquivo(argv[2], argv[3]);
    }
    testar_exemplos();
    testar_empates_e_ciclos();
    testar_extremos();
    testar_erros_e_recursos();
    VERIFICAR(teste_alocacoes_pendentes() == 0);
    printf("RR-IA C: %d verificacoes, %d falhas.\n", verificacoes, falhas);
    return falhas == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
