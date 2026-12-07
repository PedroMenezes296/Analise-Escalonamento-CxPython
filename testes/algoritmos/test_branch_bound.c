#include "../../C/branch_bound/branch_bound.h"
#include "../../C/relogio/relogio.h"
#ifdef RELOGIO_CONTROLADO
#include "../auxiliares/relogio_controlado.h"
#endif

#include <math.h>
#include <stdint.h>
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

static void conferir_otimo(Instancia instancia, const OpcoesBranchBound *opcoes,
                           long long esperado) {
    Resultado resultado = {0}, repetido = {0};
    size_t n = (size_t)instancia.n, j;
    long long *copia = malloc(n * sizeof *copia);
    VERIFICAR(copia != NULL);
    if (copia == NULL) {
        return;
    }
    memcpy(copia, instancia.duracoes, n * sizeof *copia);
    VERIFICAR(branch_bound(&instancia, opcoes, &resultado).codigo == SUCESSO);
    VERIFICAR(resultado.possui_solucao == 1);
    if (resultado.possui_solucao) {
        VERIFICAR(resultado.situacao == OTIMO);
        VERIFICAR(resultado.makespan == esperado);
        VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
        VERIFICAR(branch_bound(&instancia, opcoes, &repetido).codigo == SUCESSO);
        VERIFICAR(repetido.situacao == OTIMO && repetido.makespan == resultado.makespan);
        for (j = 0; j < resultado.quantidade_processadores; j++) {
            size_t quantidade = resultado.atribuicoes[j].quantidade;
            VERIFICAR(repetido.atribuicoes[j].quantidade == quantidade);
            VERIFICAR(repetido.cargas[j] == resultado.cargas[j]);
            if (quantidade > 0 && repetido.atribuicoes[j].quantidade == quantidade) {
                VERIFICAR(memcmp(resultado.atribuicoes[j].tarefas,
                                  repetido.atribuicoes[j].tarefas,
                                  quantidade * sizeof(long long)) == 0);
                VERIFICAR(resultado.atribuicoes[j].tarefas != repetido.atribuicoes[j].tarefas);
            }
        }
    }
    VERIFICAR(memcmp(copia, instancia.duracoes, n * sizeof *copia) == 0);
    liberar_resultado(&repetido);
    liberar_resultado(&resultado);
    liberar_resultado(&resultado);
    free(copia);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
}

static void testar_otimos(void) {
    long long exemplo[] = {8, 7, 6, 5, 4};
    long long repetidas[] = {3, 3, 3};
    long long identidades[] = {2, 8, 4};
    long long ordem_crescente[] = {4, 5, 6, 7, 8};
    long long grandes[] = {LIMITE_INTEIRO - 10, 5, 5};
    long long muitas[300];
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    size_t i;
    VERIFICAR(opcoes.q == 1 && opcoes.limite_segundos == 0.0
              && opcoes.limite_profundidade == 256);
    conferir_otimo((Instancia){5, 2, exemplo}, NULL, 15);
    conferir_otimo((Instancia){3, 2, repetidas}, NULL, 6);
    conferir_otimo((Instancia){3, 2, identidades}, NULL, 8);
    conferir_otimo((Instancia){5, 2, ordem_crescente}, NULL, 15);
    conferir_otimo((Instancia){5, 1, exemplo}, NULL, 30);
    conferir_otimo((Instancia){3, 5, identidades}, NULL, 8);
    for (opcoes.q = 1; opcoes.q <= 5; opcoes.q++) {
        conferir_otimo((Instancia){5, 2, exemplo}, &opcoes, 15);
    }
    opcoes.q = 3;
    conferir_otimo((Instancia){3, 2, grandes}, &opcoes, LIMITE_INTEIRO - 10);
    for (i = 0; i < 300; i++) {
        muitas[i] = 1;
    }
    opcoes.q = 1;
    opcoes.limite_profundidade = 1;
    conferir_otimo((Instancia){300, 1, muitas}, &opcoes, 300);
}

static void testar_recursos_e_opcoes(void) {
    long long duracoes[] = {8, 7, 6, 5, 4};
    const long long copia[] = {8, 7, 6, 5, 4};
    Instancia instancia = {5, 2, duracoes};
    Resultado resultado = {0};
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    size_t posicao;
    int concluiu = 0, falhou_com_incumbente = 0, falhou_sem_incumbente = 0;
    opcoes.limite_profundidade = 1;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == LIMITE_RECURSOS);
    VERIFICAR(resultado.situacao == RECURSOS_INSUFICIENTES && resultado.makespan == 17);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    liberar_resultado(&resultado);

    for (posicao = 0; posicao < 100; posicao++) {
        Erro erro;
        teste_falhar_apos(posicao);
        erro = branch_bound(&instancia, NULL, &resultado);
        teste_restaurar_alocacao();
        if (erro.codigo == SUCESSO) {
            VERIFICAR(resultado.situacao == OTIMO && resultado.makespan == 15);
            concluiu = 1;
        } else {
            VERIFICAR(erro.codigo == LIMITE_RECURSOS);
            VERIFICAR(resultado.situacao == RECURSOS_INSUFICIENTES);
            VERIFICAR(erro.mensagem[0] != '\0');
            if (resultado.possui_solucao) {
                falhou_com_incumbente = 1;
                VERIFICAR(resultado.makespan == 17);
            } else {
                falhou_sem_incumbente = 1;
                VERIFICAR(resultado.atribuicoes == NULL && resultado.cargas == NULL);
            }
        }
        if (resultado.possui_solucao) {
            VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
        }
        VERIFICAR(memcmp(copia, duracoes, sizeof duracoes) == 0);
        liberar_resultado(&resultado);
        VERIFICAR(teste_alocacoes_pendentes() == 0);
        if (concluiu) {
            break;
        }
    }
    VERIFICAR(concluiu && falhou_com_incumbente && falhou_sem_incumbente);
    VERIFICAR(branch_bound(NULL, NULL, &resultado).codigo == ENTRADA_INVALIDA);
    VERIFICAR(branch_bound(&instancia, NULL, NULL).codigo == ENTRADA_INVALIDA);
    opcoes = opcoes_branch_bound_padrao();
    opcoes.q = 0;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    opcoes.q = 6;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    opcoes.q = 1;
    opcoes.limite_profundidade = 0;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    opcoes.limite_profundidade = 256;
    opcoes.limite_segundos = -1.0;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    opcoes.limite_segundos = NAN;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    opcoes.limite_segundos = INFINITY;
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == ENTRADA_INVALIDA);
    VERIFICAR(resultado.possui_solucao == 0 && resultado.atribuicoes == NULL);
}

#ifdef RELOGIO_CONTROLADO
static void testar_prazo(void) {
    long long duracoes[] = {8, 7, 6, 5, 4};
    Instancia instancia = {5, 2, duracoes};
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    size_t cortes[] = {1, 2, 3, 4, 6}, i;
    size_t chamadas;
    Resultado resultado = {0};
    opcoes.limite_segundos = 1.0;
    for (i = 0; i < sizeof cortes / sizeof cortes[0]; i++) {
        teste_relogio_configurar(cortes[i], SIZE_MAX);
        VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == SUCESSO);
        VERIFICAR(resultado.situacao == TEMPO_LIMITE);
        VERIFICAR(resultado.limite_inferior == 15);
        if (cortes[i] == 1) {
            VERIFICAR(!resultado.possui_solucao);
        } else {
            VERIFICAR(resultado.possui_solucao && resultado.makespan == 17);
            VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
        }
        liberar_resultado(&resultado);
        VERIFICAR(teste_alocacoes_pendentes() == 0);
    }
    teste_relogio_configurar(SIZE_MAX, SIZE_MAX);
    conferir_otimo(instancia, &opcoes, 15);
    teste_relogio_configurar(SIZE_MAX, SIZE_MAX);
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == SUCESSO);
    chamadas = teste_relogio_chamadas();
    liberar_resultado(&resultado);
    VERIFICAR(chamadas >= 2);
    /* Expirar na verificacao apos copiar a melhoria, antes da prova final. */
    teste_relogio_configurar(chamadas - 2, SIZE_MAX);
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == SUCESSO);
    VERIFICAR(resultado.situacao == TEMPO_LIMITE && resultado.makespan == 15);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    liberar_resultado(&resultado);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
    teste_relogio_configurar(SIZE_MAX, 2);
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == LIMITE_RECURSOS);
    VERIFICAR(resultado.situacao == RECURSOS_INSUFICIENTES && resultado.possui_solucao);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    liberar_resultado(&resultado);
    teste_relogio_configurar(SIZE_MAX, 0);
    VERIFICAR(branch_bound(&instancia, &opcoes, &resultado).codigo == LIMITE_RECURSOS);
    VERIFICAR(!resultado.possui_solucao && resultado.situacao == RECURSOS_INSUFICIENTES);
    liberar_resultado(&resultado);
    teste_relogio_configurar(SIZE_MAX, SIZE_MAX);
}
#endif

/* Interface exclusiva de testes; nao antecipa a CLI da spec 04. */
static int resolver_arquivo(const char *caminho, const char *quantum, const char *profundidade) {
    Instancia instancia = {0};
    Resultado resultado = {0};
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    Erro erro = ler_instancia(caminho, &instancia);
    if (erro.codigo == SUCESSO) {
        erro = ler_quantum(quantum, instancia.n, &opcoes.q);
    }
    if (erro.codigo == SUCESSO) {
        erro = ler_quantum(profundidade, LIMITE_INTEIRO, &opcoes.limite_profundidade);
    }
    if (erro.codigo == SUCESSO) {
        erro = branch_bound(&instancia, &opcoes, &resultado);
    }
    if ((erro.codigo == SUCESSO || erro.codigo == LIMITE_RECURSOS) && resultado.possui_solucao) {
        Erro verificacao = validar_solucao(&instancia, &resultado);
        if (verificacao.codigo != SUCESSO) {
            erro = verificacao;
        }
    }
    if (erro.codigo == SUCESSO || erro.codigo == LIMITE_RECURSOS) {
        size_t j;
        printf("%d;%d;%lld;%lld;", resultado.situacao, resultado.possui_solucao,
               resultado.makespan, resultado.limite_inferior);
        if (resultado.possui_solucao) {
            for (j = 0; j < resultado.quantidade_processadores; j++) {
                printf("%s%lld", j == 0 ? "" : ",", resultado.cargas[j]);
            }
        }
        putchar(';');
        if (resultado.possui_solucao) {
            for (j = 0; j < resultado.quantidade_processadores; j++) {
                size_t i;
                if (j > 0) {
                    putchar('|');
                }
                for (i = 0; i < resultado.atribuicoes[j].quantidade; i++) {
                    printf("%s%lld", i == 0 ? "" : ",", resultado.atribuicoes[j].tarefas[i]);
                }
            }
        }
        putchar('\n');
    } else {
        fprintf(stderr, "%s\n", erro.mensagem);
    }
    liberar_resultado(&resultado);
    liberar_instancia(&instancia);
    return (erro.codigo == SUCESSO || erro.codigo == LIMITE_RECURSOS)
        && teste_alocacoes_pendentes() == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}

int main(int argc, char **argv) {
    double primeiro, segundo;
    long long duracoes[] = {3, 3, 3};
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    if (argc == 5 && strcmp(argv[1], "--resolver") == 0) {
        return resolver_arquivo(argv[2], argv[3], argv[4]);
    }
    testar_otimos();
    testar_recursos_e_opcoes();
#ifdef RELOGIO_CONTROLADO
    testar_prazo();
#endif
    opcoes.limite_segundos = 60.0;
    conferir_otimo((Instancia){3, 2, duracoes}, &opcoes, 6);
    primeiro = agora_segundos();
    segundo = agora_segundos();
    VERIFICAR(isfinite(primeiro) && primeiro >= 0.0 && segundo >= primeiro);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
    printf("Branch and Bound C: %d verificacoes, %d falhas.\n", verificacoes, falhas);
    return falhas == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
