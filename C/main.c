#include "branch_bound/branch_bound.h"
#include "relogio/relogio.h"
#include "rr_adaptativo/rr_adaptativo.h"
#include "utils/utils.h"

#include <locale.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *entrada;
    const char *algoritmo;
    const char *quantum;
    const char *prazo;
    int ajuda;
} Argumentos;

static int informar_erro(const char *mensagem, int codigo) {
    fprintf(stderr, "Erro: %s\n", mensagem);
    return codigo;
}

static void mostrar_ajuda(void) {
    puts("Escalonamento de tarefas em processadores identicos.\n"
         "Uso: escalonamento --entrada CAMINHO --algoritmo rr-ia|exato [opcoes]\n"
         "  --quantum Q          quantidade de tarefas por ciclo, sem preempcao; padrao 1 no exato\n"
         "  --limite-segundos T  prazo positivo e finito, somente no exato\n"
         "  --help               mostrar esta ajuda\n"
         "Exemplos:\n"
         "  build/escalonamento.exe --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2\n"
         "  build/escalonamento.exe --entrada testes/casos/exemplo.txt --algoritmo exato --limite-segundos 30");
}

static int corresponde(const char *argumento, size_t tamanho, const char *opcao) {
    return strlen(opcao) == tamanho && strncmp(argumento, opcao, tamanho) == 0;
}

static int ler_argumentos(int argc, char **argv, Argumentos *saida) {
    int i;
    *saida = (Argumentos){0};
    for (i = 1; i < argc; i++) {
        const char *separador = strchr(argv[i], '=');
        size_t tamanho = separador == NULL ? strlen(argv[i]) : (size_t)(separador - argv[i]);
        const char **destino;
        if (strcmp(argv[i], "--help") == 0) {
            saida->ajuda = 1;
            continue;
        }
        if (corresponde(argv[i], tamanho, "--entrada")) {
            destino = &saida->entrada;
        } else if (corresponde(argv[i], tamanho, "--algoritmo")) {
            destino = &saida->algoritmo;
        } else if (corresponde(argv[i], tamanho, "--quantum")) {
            destino = &saida->quantum;
        } else if (corresponde(argv[i], tamanho, "--limite-segundos")) {
            destino = &saida->prazo;
        } else {
            informar_erro("Opcao desconhecida; consulte --help.", 2);
            return 0;
        }
        if (separador != NULL) {
            *destino = separador + 1;
        } else {
            if (i + 1 >= argc || strncmp(argv[i + 1], "--", 2) == 0) {
                informar_erro("Uma opcao esta sem valor.", 2);
                return 0;
            }
            *destino = argv[++i];
        }
    }
    return 1;
}

static int ler_prazo(const char *texto, double *saida) {
    const char *caractere;
    char *fim;
    *saida = 0.0;
    if (texto == NULL) {
        return 1;
    }
    if (*texto == '\0') {
        return 0;
    }
    for (caractere = texto; *caractere != '\0'; caractere++) {
        if (strchr("0123456789+-.eE", *caractere) == NULL) {
            return 0;
        }
    }
    *saida = strtod(texto, &fim);
    return fim != texto && *fim == '\0' && isfinite(*saida) && *saida > 0.0;
}

static const char *nome_situacao(Situacao situacao) {
    switch (situacao) {
        case CONCLUIDO: return "concluido";
        case OTIMO: return "otimo";
        case TEMPO_LIMITE: return "tempo_limite";
        case RECURSOS_INSUFICIENTES: return "limite_recursos";
        default: return NULL;
    }
}

static int imprimir_json(const Argumentos *argumentos, const Instancia *instancia,
                         long long q, const Resultado *resultado, double tempo) {
    size_t j;
    int otimo = resultado->possui_solucao
        && ((strcmp(argumentos->algoritmo, "exato") == 0 && resultado->situacao == OTIMO)
            || resultado->makespan == resultado->limite_inferior);

    printf("{\"algoritmo\":\"%s\",\"status\":\"%s\",\"n\":%lld,\"m\":%lld,\"q\":%lld,",
           argumentos->algoritmo, nome_situacao(resultado->situacao), instancia->n, instancia->m, q);
    if (resultado->possui_solucao) {
        fputs("\"atribuicoes\":[", stdout);
        for (j = 0; j < resultado->quantidade_processadores; j++) {
            size_t i;
            if (j > 0) {
                putchar(',');
            }
            putchar('[');
            for (i = 0; i < resultado->atribuicoes[j].quantidade; i++) {
                printf("%s%lld", i == 0 ? "" : ",", resultado->atribuicoes[j].tarefas[i]);
            }
            putchar(']');
        }
        fputs("],\"cargas\":[", stdout);
        for (j = 0; j < resultado->quantidade_processadores; j++) {
            printf("%s%lld", j == 0 ? "" : ",", resultado->cargas[j]);
        }
        printf("],\"makespan\":%lld,", resultado->makespan);
    } else {
        fputs("\"atribuicoes\":null,\"cargas\":null,\"makespan\":null,", stdout);
    }
    printf("\"limite_inferior\":%lld,\"tempo_segundos\":%.17g,\"otimo_comprovado\":%s}\n",
           resultado->limite_inferior, tempo, otimo ? "true" : "false");
    return fflush(stdout) == 0 && !ferror(stdout);
}

int executar_cli(int argc, char **argv) {
    Argumentos argumentos;
    Instancia instancia = {0};
    Resultado resultado = {0};
    OpcoesBranchBound opcoes = opcoes_branch_bound_padrao();
    Erro erro;
    long long q = 1, limite = 0;
    double prazo, inicio, fim;
    int codigo = 0;

    setlocale(LC_NUMERIC, "C");
    if (!ler_argumentos(argc, argv, &argumentos)) {
        return 2;
    }
    if (argumentos.ajuda) {
        mostrar_ajuda();
        return 0;
    }
    if (argumentos.entrada == NULL || *argumentos.entrada == '\0'
            || argumentos.algoritmo == NULL
            || (strcmp(argumentos.algoritmo, "rr-ia") != 0
                && strcmp(argumentos.algoritmo, "exato") != 0)) {
        return informar_erro("Informe --entrada e --algoritmo rr-ia|exato.", 2);
    }
    if (strcmp(argumentos.algoritmo, "rr-ia") == 0) {
        if (argumentos.quantum == NULL) {
            return informar_erro("RR-IA exige --quantum.", 2);
        }
        if (argumentos.prazo != NULL) {
            return informar_erro("--limite-segundos e permitido somente no exato.", 2);
        }
    }
    if (!ler_prazo(argumentos.prazo, &prazo)) {
        return informar_erro("O prazo deve ser decimal, positivo e finito.", 2);
    }
    erro = ler_instancia(argumentos.entrada, &instancia);
    if (erro.codigo != SUCESSO) {
        codigo = informar_erro(erro.mensagem, erro.codigo == LIMITE_RECURSOS ? 4 : 2);
        goto concluir;
    }
    erro = ler_quantum(argumentos.quantum == NULL ? "1" : argumentos.quantum, instancia.n, &q);
    if (erro.codigo != SUCESSO) {
        codigo = informar_erro(erro.mensagem, 2);
        goto concluir;
    }
    erro = calcular_limite_inferior(&instancia, &limite);
    if (erro.codigo != SUCESSO) {
        codigo = informar_erro(erro.mensagem, erro.codigo == LIMITE_RECURSOS ? 4 : 2);
        goto concluir;
    }

    inicio = agora_segundos();
    if (!isfinite(inicio) || inicio < 0.0) {
        codigo = informar_erro("Relogio monotono indisponivel.", 4);
        goto concluir;
    }
    if (strcmp(argumentos.algoritmo, "rr-ia") == 0) {
        erro = rr_adaptativo(&instancia, q, &resultado);
    } else {
        opcoes.q = q;
        opcoes.limite_segundos = prazo;
        erro = branch_bound(&instancia, &opcoes, &resultado);
    }
    fim = agora_segundos();

    if (!isfinite(fim) || fim < inicio) {
        codigo = informar_erro("O relogio nao produziu uma medicao monotona.", 4);
        goto concluir;
    }
    if (erro.codigo == LIMITE_RECURSOS) {
        resultado.situacao = RECURSOS_INSUFICIENTES;
    } else if (erro.codigo != SUCESSO) {
        codigo = informar_erro("Falha inesperada no algoritmo.", 1);
        goto concluir;
    }
    /* Verificacao e impressao estao fora da regiao medida. */
    if (nome_situacao(resultado.situacao) == NULL
            || (resultado.possui_solucao != 0 && resultado.possui_solucao != 1)) {
        codigo = informar_erro("O algoritmo devolveu metadados invalidos.", 1);
        goto concluir;
    }
    if (!resultado.possui_solucao) {
        if ((resultado.situacao != TEMPO_LIMITE && resultado.situacao != RECURSOS_INSUFICIENTES)
                || resultado.atribuicoes != NULL || resultado.cargas != NULL
                || resultado.quantidade_processadores != 0 || resultado.makespan != 0) {
            codigo = informar_erro("O resultado nao contem uma solucao completa valida.", 1);
            goto concluir;
        }
        if (resultado.limite_inferior == 0 && resultado.situacao == RECURSOS_INSUFICIENTES) {
            resultado.limite_inferior = limite;
        }
    }
    if (resultado.limite_inferior != limite) {
        codigo = informar_erro("Limite inferior diferente da instancia.", 1);
        goto concluir;
    }
    if (resultado.possui_solucao) {
        erro = validar_solucao(&instancia, &resultado);
        if (erro.codigo != SUCESSO) {
            codigo = informar_erro(erro.mensagem, erro.codigo == LIMITE_RECURSOS ? 4 : 1);
            goto concluir;
        }
    }
    if (!imprimir_json(&argumentos, &instancia, q, &resultado, fim - inicio)) {
        codigo = informar_erro("Falha ao escrever a saida.", 1);
        goto concluir;
    }
    if (resultado.situacao == TEMPO_LIMITE) {
        codigo = informar_erro("Tempo limite atingido; resultado disponivel no JSON.", 3);
    } else if (resultado.situacao == RECURSOS_INSUFICIENTES) {
        codigo = informar_erro("Limite de recursos; resultado disponivel no JSON.", 4);
    }

concluir:
    liberar_resultado(&resultado);
    liberar_instancia(&instancia);
    return codigo;
}

#ifndef TESTE_CLI
int main(int argc, char **argv) {
    return executar_cli(argc, argv);
}
#endif
