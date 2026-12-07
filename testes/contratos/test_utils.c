#include "../../C/utils/utils.h"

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

static void testar_arquivos(int imprimir) {
    FILE *manifesto = fopen("testes/casos/manifesto.csv", "rb");
    char linha[512];
    int casos = 0;
    VERIFICAR(manifesto != NULL);
    if (manifesto == NULL) {
        return;
    }
    VERIFICAR(fgets(linha, sizeof linha, manifesto) != NULL);
    while (fgets(linha, sizeof linha, manifesto) != NULL) {
        char *nome = strtok(linha, ";");
        char *situacao = strtok(NULL, ";");
        char *n_texto = strtok(NULL, ";");
        char *m_texto = strtok(NULL, ";");
        char *limite_texto = strtok(NULL, ";");
        char caminho[256];
        Instancia instancia = {0};
        long long limite = 0;
        CodigoErro esperado;
        Erro erro;
        VERIFICAR(nome != NULL && situacao != NULL && n_texto != NULL
                  && m_texto != NULL && limite_texto != NULL);
        if (limite_texto == NULL) {
            continue;
        }
        esperado = strcmp(situacao, "sucesso") == 0 ? SUCESSO
            : strcmp(situacao, "erro_arquivo") == 0 ? ERRO_ARQUIVO : ENTRADA_INVALIDA;
        snprintf(caminho, sizeof caminho, "testes/casos/%s", nome);
        erro = ler_instancia(caminho, &instancia);
        if (erro.codigo != esperado) {
            fprintf(stderr, "Caso %s: codigo %d, esperado %d: %s\n",
                    nome, erro.codigo, esperado, erro.mensagem);
        }
        VERIFICAR(erro.codigo == esperado);
        if (erro.codigo == SUCESSO) {
            VERIFICAR(instancia.n == strtoll(n_texto, NULL, 10));
            VERIFICAR(instancia.m == strtoll(m_texto, NULL, 10));
            VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == SUCESSO);
            VERIFICAR(limite == strtoll(limite_texto, NULL, 10));
        } else {
            VERIFICAR(erro.mensagem[0] != '\0');
            VERIFICAR(instancia.n == 0 && instancia.m == 0 && instancia.duracoes == NULL);
        }
        if (imprimir) {
            size_t i;
            printf("%s;%d;%lld;%lld;%lld;", nome, erro.codigo, instancia.n, instancia.m, limite);
            for (i = 0; i < (size_t)instancia.n; i++) {
                printf("%s%lld", i == 0 ? "" : ",", instancia.duracoes[i]);
            }
            putchar('\n');
        }
        liberar_instancia(&instancia);
        liberar_instancia(&instancia);
        VERIFICAR(instancia.duracoes == NULL && instancia.n == 0 && instancia.m == 0);
        VERIFICAR(teste_alocacoes_pendentes() == 0);
        casos++;
    }
    VERIFICAR(!ferror(manifesto));
    VERIFICAR(casos > 0);
    VERIFICAR(fclose(manifesto) == 0);
}

static void testar_quantum(void) {
    const char *invalidos[] = {"", "0", "-1", "1.5", "6", "2abc", "+1", "1 2",
                              "9223372036854775808"};
    size_t i;
    long long q = 0;
    VERIFICAR(validar_quantum(1, 5).codigo == SUCESSO);
    VERIFICAR(validar_quantum(5, 5).codigo == SUCESSO);
    VERIFICAR(validar_quantum(0, 5).codigo == ENTRADA_INVALIDA);
    VERIFICAR(validar_quantum(-1, 5).codigo == ENTRADA_INVALIDA);
    VERIFICAR(validar_quantum(6, 5).codigo == ENTRADA_INVALIDA);
    VERIFICAR(validar_quantum(1, 0).codigo == ENTRADA_INVALIDA);
    VERIFICAR(validar_quantum(LIMITE_INTEIRO, LIMITE_INTEIRO).codigo == SUCESSO);
    VERIFICAR(ler_quantum("0002", 5, &q).codigo == SUCESSO && q == 2);
    for (i = 0; i < sizeof invalidos / sizeof invalidos[0]; i++) {
        q = 99;
        VERIFICAR(ler_quantum(invalidos[i], 5, &q).codigo == ENTRADA_INVALIDA);
        VERIFICAR(q == 0);
    }
    VERIFICAR(ler_quantum(NULL, 5, &q).codigo == ENTRADA_INVALIDA);
    VERIFICAR(ler_quantum("1", 5, NULL).codigo == ENTRADA_INVALIDA);
}

static void testar_verificador(void) {
    long long duracoes[] = {8, 7, 6, 5, 4};
    long long tarefas_1[] = {1, 4, 5}, tarefas_2[] = {2, 3};
    long long cargas[] = {17, 13};
    const long long copia_duracoes[] = {8, 7, 6, 5, 4};
    const long long copia_tarefas[] = {1, 4, 5};
    Atribuicao atribuicoes[] = {{3, tarefas_1}, {2, tarefas_2}};
    Instancia instancia = {5, 2, duracoes};
    Resultado resultado = {2, atribuicoes, cargas, 17, 15, CONCLUIDO, 1};
    int situacao;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    VERIFICAR(memcmp(duracoes, copia_duracoes, sizeof duracoes) == 0);
    VERIFICAR(memcmp(tarefas_1, copia_tarefas, sizeof tarefas_1) == 0);

    cargas[0] = 18;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    VERIFICAR(cargas[0] == 18);
    cargas[0] = 17;
    resultado.makespan = 16;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    resultado.makespan = 17;
    resultado.limite_inferior = 14;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    resultado.limite_inferior = 15;

    tarefas_1[0] = 6;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    tarefas_1[0] = 0;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    tarefas_1[0] = 1;
    tarefas_1[2] = 1;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    tarefas_1[2] = 5;

    atribuicoes[0].quantidade = 2;
    cargas[0] = 13;
    resultado.makespan = 13;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    atribuicoes[0].quantidade = 3;
    cargas[0] = resultado.makespan = 17;
    atribuicoes[0].tarefas = NULL;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    atribuicoes[0].tarefas = tarefas_1;
    atribuicoes[0].quantidade = SIZE_MAX;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    atribuicoes[0].quantidade = 3;
    resultado.quantidade_processadores = 1;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    resultado.quantidade_processadores = 2;

    for (situacao = CONCLUIDO; situacao <= RECURSOS_INSUFICIENTES; situacao++) {
        resultado.situacao = (Situacao)situacao;
        VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    }
    resultado.situacao = (Situacao)99;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    resultado.situacao = TEMPO_LIMITE;
    resultado.possui_solucao = 0;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    resultado.possui_solucao = 1;

    teste_falhar_apos(0);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == LIMITE_RECURSOS);
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    VERIFICAR(validar_solucao(&instancia, NULL).codigo == SOLUCAO_INVALIDA);
    VERIFICAR(memcmp(duracoes, copia_duracoes, sizeof duracoes) == 0);
    VERIFICAR(memcmp(tarefas_1, copia_tarefas, sizeof tarefas_1) == 0);
    VERIFICAR(cargas[0] == 17 && cargas[1] == 13);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
}

static void testar_solucao_no_limite_numerico(void) {
    long long duracoes[] = {LIMITE_INTEIRO / 2, LIMITE_INTEIRO / 2 + 1};
    long long tarefas[] = {1, 2};
    long long cargas[] = {LIMITE_INTEIRO};
    Atribuicao atribuicoes[] = {{2, tarefas}};
    Instancia instancia = {2, 1, duracoes};
    Resultado resultado = {1, atribuicoes, cargas, LIMITE_INTEIRO,
                           LIMITE_INTEIRO, CONCLUIDO, 1};
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    VERIFICAR(cargas[0] == LIMITE_INTEIRO);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
}

static void testar_repetidas_e_vazios(void) {
    long long duracoes[] = {3, 3};
    long long tarefa_1[] = {1}, tarefa_2[] = {2};
    long long cargas[] = {3, 3, 0, 0};
    Atribuicao atribuicoes[] = {{1, tarefa_1}, {1, tarefa_2}, {0, NULL}, {0, NULL}};
    Instancia instancia = {2, 4, duracoes};
    Resultado resultado = {4, atribuicoes, cargas, 3, 3, CONCLUIDO, 1};
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
    tarefa_2[0] = 1; /* Cargas iguais nao escondem a identidade repetida. */
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    tarefa_2[0] = 2;
    cargas[3] = 1;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SOLUCAO_INVALIDA);
    cargas[3] = 0;
    VERIFICAR(validar_solucao(&instancia, &resultado).codigo == SUCESSO);
}

static void testar_instancias_invalidas(void) {
    long long duracoes[] = {LIMITE_INTEIRO, 1};
    long long limite = 99;
    Instancia instancia = {2, 1, duracoes};
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == ENTRADA_INVALIDA);
    VERIFICAR(limite == 0);
    instancia.n = 1;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == SUCESSO);
    VERIFICAR(limite == LIMITE_INTEIRO);
    duracoes[0] = 0;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == ENTRADA_INVALIDA);
    duracoes[0] = -1;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == ENTRADA_INVALIDA);
    duracoes[0] = 1;
    instancia.m = 0;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == ENTRADA_INVALIDA);
    instancia.m = 1;
    instancia.n = 0;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == ENTRADA_INVALIDA);
    instancia.n = LIMITE_INTEIRO;
    VERIFICAR(calcular_limite_inferior(&instancia, &limite).codigo == LIMITE_RECURSOS);
    VERIFICAR(calcular_limite_inferior(NULL, &limite).codigo == ENTRADA_INVALIDA);
    VERIFICAR(calcular_limite_inferior(&instancia, NULL).codigo == ENTRADA_INVALIDA);
    VERIFICAR(ler_instancia("testes/casos/exemplo.txt", NULL).codigo == ENTRADA_INVALIDA);
}

static void testar_memoria(void) {
    Instancia instancia = {0};
    Resultado resultado = {0};
    teste_falhar_apos(0);
    VERIFICAR(ler_instancia("testes/casos/exemplo.txt", &instancia).codigo == LIMITE_RECURSOS);
    VERIFICAR(instancia.duracoes == NULL && instancia.n == 0);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
    VERIFICAR(ler_instancia(NULL, &instancia).codigo == ERRO_ARQUIVO);

    resultado.quantidade_processadores = 3;
    resultado.atribuicoes = calloc(3, sizeof *resultado.atribuicoes);
    resultado.cargas = calloc(3, sizeof *resultado.cargas);
    VERIFICAR(resultado.atribuicoes != NULL && resultado.cargas != NULL);
    if (resultado.atribuicoes != NULL) {
        resultado.atribuicoes[0].tarefas = malloc(sizeof(long long));
        resultado.atribuicoes[0].quantidade = 1;
        VERIFICAR(resultado.atribuicoes[0].tarefas != NULL);
    }
    liberar_resultado(&resultado);
    liberar_resultado(&resultado);
    liberar_instancia(NULL);
    liberar_resultado(NULL);
    VERIFICAR(resultado.atribuicoes == NULL && resultado.cargas == NULL
              && resultado.quantidade_processadores == 0);
    VERIFICAR(teste_alocacoes_pendentes() == 0);
}

int main(int argc, char **argv) {
    int somente_casos = argc == 2 && strcmp(argv[1], "--casos") == 0;
    testar_arquivos(somente_casos);
    if (!somente_casos) {
        testar_quantum();
        testar_verificador();
        testar_solucao_no_limite_numerico();
        testar_repetidas_e_vazios();
        testar_instancias_invalidas();
        testar_memoria();
        printf("C: %d verificacoes, %d falhas.\n", verificacoes, falhas);
    }
    return falhas == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
