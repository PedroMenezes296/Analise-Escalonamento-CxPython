#ifndef UTILS_H
#define UTILS_H

#include <stddef.h>

#define LIMITE_INTEIRO 9223372036854775807LL
#define TAMANHO_MENSAGEM 256

typedef enum {
    SUCESSO,
    ENTRADA_INVALIDA,
    ERRO_ARQUIVO,
    LIMITE_RECURSOS,
    SOLUCAO_INVALIDA
} CodigoErro;

typedef struct {
    CodigoErro codigo;
    char mensagem[TAMANHO_MENSAGEM];
} Erro;

typedef struct {
    long long n;
    long long m;
    long long *duracoes;
} Instancia;

typedef enum {
    CONCLUIDO,
    OTIMO,
    TEMPO_LIMITE,
    RECURSOS_INSUFICIENTES
} Situacao;

typedef struct {
    size_t quantidade;
    long long *tarefas; /* Identidades originais, comecando em 1. */
} Atribuicao;

typedef struct {
    size_t quantidade_processadores;
    Atribuicao *atribuicoes;
    long long *cargas;
    long long makespan;
    long long limite_inferior;
    Situacao situacao;
    int possui_solucao; /* Zero: makespan e vetores nao representam uma solucao. */
} Resultado;

/* Saidas devem estar vazias. O chamador libera estruturas alocadas pelo modulo. */
Erro ler_instancia(const char *caminho, Instancia *saida);
Erro validar_quantum(long long q, long long n);
/* Para parametros textuais: rejeita fracoes e conversoes parciais. */
Erro ler_quantum(const char *texto, long long n, long long *saida);
Erro calcular_limite_inferior(const Instancia *instancia, long long *saida);

/* Confere viabilidade; nao verifica a prova de optimalidade do algoritmo.
   Ponteiros e quantidades devem descrever buffers realmente alocados.
   Resultados sem incumbente nao sao solucoes validaveis. */
Erro validar_solucao(const Instancia *instancia, const Resultado *resultado);

void liberar_instancia(Instancia *instancia);
/* Usar somente com vetores alocados dinamicamente e pertencentes ao resultado. */
void liberar_resultado(Resultado *resultado);

#endif
