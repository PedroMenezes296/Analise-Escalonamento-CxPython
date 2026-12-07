#include "utils.h"

#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

_Static_assert(LLONG_MAX >= LIMITE_INTEIRO, "long long precisa de pelo menos 64 bits");

typedef struct {
    FILE *arquivo;
    unsigned long long linha;
} Leitor;

static Erro criar_erro(CodigoErro codigo, const char *mensagem) {
    Erro erro;
    erro.codigo = codigo;
    snprintf(erro.mensagem, sizeof erro.mensagem, "%s", mensagem);
    return erro;
}

static int eh_espaco(int caractere) {
    return caractere == ' ' || caractere == '\t' || caractere == '\r'
        || caractere == '\n' || caractere == '\v' || caractere == '\f';
}

static Erro acumular_digito(int caractere, long long *valor) {
    int digito;
    if (caractere < '0' || caractere > '9') {
        return criar_erro(ENTRADA_INVALIDA, "Os tokens devem conter apenas digitos decimais.");
    }
    digito = caractere - '0';
    if (*valor > (LIMITE_INTEIRO - digito) / 10) {
        return criar_erro(ENTRADA_INVALIDA, "Valor acima do limite numerico.");
    }
    *valor = *valor * 10 + digito;
    return criar_erro(SUCESSO, "");
}

/* Le o token inteiro, sem aceitar prefixos numericos como "12abc". */
static Erro proximo_inteiro(Leitor *leitor, long long *valor,
                           unsigned long long *linha, int *encontrado) {
    int caractere;
    *encontrado = 0;
    *valor = 0;
    while ((caractere = fgetc(leitor->arquivo)) != EOF && eh_espaco(caractere)) {
        if (caractere == '\n') {
            leitor->linha++;
        }
    }
    if (caractere == EOF) {
        return criar_erro(ferror(leitor->arquivo) ? ERRO_ARQUIVO : SUCESSO,
                          ferror(leitor->arquivo) ? "Falha ao ler o arquivo." : "");
    }

    *linha = leitor->linha;
    *encontrado = 1;
    do {
        Erro erro = acumular_digito(caractere, valor);
        if (erro.codigo != SUCESSO) {
            return erro;
        }
        caractere = fgetc(leitor->arquivo);
    } while (caractere != EOF && !eh_espaco(caractere));

    if (caractere == '\n') {
        leitor->linha++;
    }
    if (ferror(leitor->arquivo)) {
        return criar_erro(ERRO_ARQUIVO, "Falha ao ler o arquivo.");
    }
    if (*valor == 0) {
        return criar_erro(ENTRADA_INVALIDA, "Os valores devem ser positivos.");
    }
    return criar_erro(SUCESSO, "");
}

/* A primeira passagem valida o conteudo antes de alocar o vetor de duracoes.
   A segunda preenche o vetor, repetindo as verificacoes. */
static Erro ler_conteudo(FILE *arquivo, Instancia *metadados,
                         long long *duracoes, size_t capacidade) {
    Leitor leitor = {arquivo, 1};
    unsigned long long linha_n = 0, linha_m = 0, linha_tarefa = 0;
    long long n, m, duracao, quantidade = 0, total = 0;
    int encontrado;
    Erro erro = proximo_inteiro(&leitor, &n, &linha_n, &encontrado);
    if (erro.codigo != SUCESSO) {
        return erro;
    }
    if (!encontrado) {
        return criar_erro(ENTRADA_INVALIDA, "O arquivo esta vazio.");
    }
    erro = proximo_inteiro(&leitor, &m, &linha_m, &encontrado);
    if (erro.codigo != SUCESSO) {
        return erro;
    }
    if (!encontrado || linha_n != linha_m) {
        return criar_erro(ENTRADA_INVALIDA, "O cabecalho deve conter n e m na mesma linha.");
    }
    if (duracoes != NULL && (unsigned long long)n != (unsigned long long)capacidade) {
        return criar_erro(ENTRADA_INVALIDA, "O arquivo foi alterado durante a leitura.");
    }

    for (;;) {
        erro = proximo_inteiro(&leitor, &duracao, &linha_tarefa, &encontrado);
        if (erro.codigo != SUCESSO) {
            return erro;
        }
        if (!encontrado) {
            break;
        }
        if (linha_tarefa == linha_m) {
            return criar_erro(ENTRADA_INVALIDA, "O cabecalho deve conter somente n e m.");
        }
        if (quantidade >= n) {
            return criar_erro(ENTRADA_INVALIDA, "O arquivo possui mais duracoes que n.");
        }
        if (duracao > LIMITE_INTEIRO - total) {
            return criar_erro(ENTRADA_INVALIDA, "A soma das duracoes excede o limite numerico.");
        }
        if (duracoes != NULL) {
            duracoes[(size_t)quantidade] = duracao;
        }
        total += duracao;
        quantidade++;
    }
    if (quantidade != n) {
        return criar_erro(ENTRADA_INVALIDA, "A quantidade de duracoes deve ser igual a n.");
    }
    metadados->n = n;
    metadados->m = m;
    return criar_erro(SUCESSO, "");
}

static int cabe_na_alocacao(long long quantidade, size_t tamanho_elemento) {
    return quantidade > 0 && (unsigned long long)quantidade
        <= (unsigned long long)(SIZE_MAX / tamanho_elemento);
}

Erro ler_instancia(const char *caminho, Instancia *saida) {
    FILE *arquivo;
    Instancia metadados = {0}, conferidos = {0};
    long long *duracoes = NULL;
    Erro erro;
    if (saida == NULL) {
        return criar_erro(ENTRADA_INVALIDA, "Saida da instancia ausente.");
    }
    *saida = (Instancia){0};
    if (caminho == NULL) {
        return criar_erro(ERRO_ARQUIVO, "Caminho do arquivo ausente.");
    }
    arquivo = fopen(caminho, "rb");
    if (arquivo == NULL) {
        return criar_erro(ERRO_ARQUIVO, "Nao foi possivel abrir o arquivo.");
    }

    erro = ler_conteudo(arquivo, &metadados, NULL, 0);
    if (erro.codigo == SUCESSO && !cabe_na_alocacao(metadados.n, sizeof *duracoes)) {
        erro = criar_erro(LIMITE_RECURSOS, "O vetor de duracoes excede o tamanho suportado.");
    }
    if (erro.codigo == SUCESSO) {
        duracoes = malloc((size_t)metadados.n * sizeof *duracoes);
        if (duracoes == NULL) {
            erro = criar_erro(LIMITE_RECURSOS, "Memoria insuficiente para as duracoes.");
        }
    }
    if (erro.codigo == SUCESSO && fseek(arquivo, 0, SEEK_SET) != 0) {
        erro = criar_erro(ERRO_ARQUIVO, "Nao foi possivel reler o arquivo.");
    }
    if (erro.codigo == SUCESSO) {
        erro = ler_conteudo(arquivo, &conferidos, duracoes, (size_t)metadados.n);
        if (erro.codigo == SUCESSO && conferidos.m != metadados.m) {
            erro = criar_erro(ENTRADA_INVALIDA, "O arquivo foi alterado durante a leitura.");
        }
    }
    if (fclose(arquivo) != 0 && erro.codigo == SUCESSO) {
        erro = criar_erro(ERRO_ARQUIVO, "Falha ao fechar o arquivo.");
    }
    if (erro.codigo != SUCESSO) {
        free(duracoes);
        return erro;
    }
    metadados.duracoes = duracoes;
    *saida = metadados;
    return criar_erro(SUCESSO, "");
}

Erro validar_quantum(long long q, long long n) {
    if (n <= 0 || n > LIMITE_INTEIRO || q <= 0 || q > n || q > LIMITE_INTEIRO) {
        return criar_erro(ENTRADA_INVALIDA, "q deve ser inteiro e pertencer ao intervalo 1..n.");
    }
    return criar_erro(SUCESSO, "");
}

Erro ler_quantum(const char *texto, long long n, long long *saida) {
    long long valor = 0;
    Erro erro;
    if (saida == NULL) {
        return criar_erro(ENTRADA_INVALIDA, "Saida do quantum ausente.");
    }
    *saida = 0;
    if (texto == NULL || *texto == '\0') {
        return criar_erro(ENTRADA_INVALIDA, "Quantum ausente.");
    }
    while (*texto != '\0') {
        erro = acumular_digito((unsigned char)*texto, &valor);
        if (erro.codigo != SUCESSO) {
            return erro;
        }
        texto++;
    }
    erro = validar_quantum(valor, n);
    if (erro.codigo == SUCESSO) {
        *saida = valor;
    }
    return erro;
}

Erro calcular_limite_inferior(const Instancia *instancia, long long *saida) {
    long long total = 0, maior = 0, teto_media;
    size_t i;
    if (saida == NULL) {
        return criar_erro(ENTRADA_INVALIDA, "Saida do limite inferior ausente.");
    }
    *saida = 0;
    if (instancia == NULL || instancia->n <= 0 || instancia->m <= 0
            || instancia->n > LIMITE_INTEIRO || instancia->m > LIMITE_INTEIRO
            || instancia->duracoes == NULL) {
        return criar_erro(ENTRADA_INVALIDA, "Instancia incompleta ou invalida.");
    }
    if (!cabe_na_alocacao(instancia->n, sizeof *instancia->duracoes)) {
        return criar_erro(LIMITE_RECURSOS, "Quantidade de tarefas nao suportada na memoria.");
    }
    for (i = 0; i < (size_t)instancia->n; i++) {
        long long duracao = instancia->duracoes[i];
        if (duracao <= 0 || duracao > LIMITE_INTEIRO - total) {
            return criar_erro(ENTRADA_INVALIDA, "Duracao ou soma fora do dominio numerico.");
        }
        total += duracao;
        if (duracao > maior) {
            maior = duracao;
        }
    }
    teto_media = total / instancia->m + (total % instancia->m != 0);
    *saida = maior > teto_media ? maior : teto_media;
    return criar_erro(SUCESSO, "");
}

Erro validar_solucao(const Instancia *instancia, const Resultado *resultado) {
    long long limite, maior_carga = 0;
    size_t processador, encontradas = 0;
    unsigned char *vistas;
    Erro erro = calcular_limite_inferior(instancia, &limite);
    if (erro.codigo != SUCESSO) {
        return erro;
    }
    if (resultado == NULL || resultado->situacao < CONCLUIDO
            || resultado->situacao > RECURSOS_INSUFICIENTES
            || resultado->limite_inferior != limite) {
        return criar_erro(SOLUCAO_INVALIDA, "Resultado ou limite inferior incorreto.");
    }
    if (resultado->possui_solucao != 1 || resultado->atribuicoes == NULL
            || resultado->cargas == NULL
            || (unsigned long long)resultado->quantidade_processadores
                != (unsigned long long)instancia->m) {
        return criar_erro(SOLUCAO_INVALIDA, "O resultado nao possui uma solucao completa.");
    }
    if (!cabe_na_alocacao(instancia->m, sizeof *resultado->atribuicoes)
            || !cabe_na_alocacao(instancia->m, sizeof *resultado->cargas)) {
        return criar_erro(LIMITE_RECURSOS, "Quantidade de processadores nao suportada na memoria.");
    }
    vistas = calloc((size_t)instancia->n, sizeof *vistas);
    if (vistas == NULL) {
        return criar_erro(LIMITE_RECURSOS, "Memoria insuficiente para verificar as identidades.");
    }
    for (processador = 0; processador < resultado->quantidade_processadores; processador++) {
        const Atribuicao *atribuicao = &resultado->atribuicoes[processador];
        long long carga = 0;
        size_t i;
        if (atribuicao->quantidade > (size_t)instancia->n
                || (atribuicao->quantidade > 0 && atribuicao->tarefas == NULL)) {
            erro = criar_erro(SOLUCAO_INVALIDA, "Lista de tarefas invalida.");
            break;
        }
        for (i = 0; i < atribuicao->quantidade; i++) {
            long long identidade = atribuicao->tarefas[i];
            size_t indice;
            if (identidade < 1 || identidade > instancia->n) {
                erro = criar_erro(SOLUCAO_INVALIDA, "Identidade de tarefa desconhecida.");
                break;
            }
            indice = (size_t)(identidade - 1);
            if (vistas[indice]) {
                erro = criar_erro(SOLUCAO_INVALIDA, "Uma tarefa foi atribuida mais de uma vez.");
                break;
            }
            vistas[indice] = 1;
            encontradas++;
            /* Identidades unicas garantem que a soma nao exceda o total validado. */
            carga += instancia->duracoes[indice];
        }
        if (erro.codigo != SUCESSO) {
            break;
        }
        if (carga != resultado->cargas[processador]) {
            erro = criar_erro(SOLUCAO_INVALIDA, "Carga informada diferente da soma das tarefas.");
            break;
        }
        if (carga > maior_carga) {
            maior_carga = carga;
        }
    }
    if (erro.codigo == SUCESSO && encontradas != (size_t)instancia->n) {
        erro = criar_erro(SOLUCAO_INVALIDA, "Existem tarefas sem atribuicao.");
    }
    if (erro.codigo == SUCESSO && resultado->makespan != maior_carga) {
        erro = criar_erro(SOLUCAO_INVALIDA, "Makespan diferente da maior carga.");
    }
    free(vistas);
    return erro;
}

void liberar_instancia(Instancia *instancia) {
    if (instancia != NULL) {
        free(instancia->duracoes);
        *instancia = (Instancia){0};
    }
}

void liberar_resultado(Resultado *resultado) {
    if (resultado != NULL) {
        size_t i;
        if (resultado->atribuicoes != NULL) {
            for (i = 0; i < resultado->quantidade_processadores; i++) {
                free(resultado->atribuicoes[i].tarefas);
            }
        }
        free(resultado->atribuicoes);
        free(resultado->cargas);
        *resultado = (Resultado){0};
    }
}
