#include "../../C/rr_adaptativo/rr_adaptativo.h"
#include "../auxiliares/relogio_controlado.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int executar_cli(int argc, char **argv);

static size_t parametro_teste(const char *nome) {
    const char *texto = getenv(nome);
    unsigned long long valor;
    if (texto == NULL) {
        return SIZE_MAX;
    }
    valor = strtoull(texto, NULL, 10);
    return valor > SIZE_MAX ? SIZE_MAX : (size_t)valor;
}

/* Estas substituicoes sao aplicadas somente ao objeto de teste de C/main.c. */
Erro teste_ler_instancia(const char *caminho, Instancia *saida) {
    Erro erro = ler_instancia(caminho, saida);
    if (getenv("TESTE_CLI_AVANCAR_LEITURA") != NULL) {
        teste_relogio_configurar(0, SIZE_MAX);
    }
    return erro;
}

Erro teste_validar_solucao(const Instancia *instancia, const Resultado *resultado) {
    Erro erro = validar_solucao(instancia, resultado);
    if (getenv("TESTE_CLI_AVANCAR_VERIFICACAO") != NULL) {
        teste_relogio_configurar(0, SIZE_MAX);
    }
    return erro;
}

Erro teste_rr_adaptativo(const Instancia *instancia, long long q, Resultado *saida) {
    Erro erro;
    if (getenv("TESTE_CLI_FALHA_ALGORITMO") != NULL) {
        return (Erro){SOLUCAO_INVALIDA, "Falha simulada do algoritmo."};
    }
    erro = rr_adaptativo(instancia, q, saida);
    if (erro.codigo == SUCESSO && getenv("TESTE_CLI_CORROMPER") != NULL) {
        saida->makespan++;
    }
    return erro;
}

int main(int argc, char **argv) {
    size_t alocacao = parametro_teste("TESTE_CLI_FALHA_ALOCACAO");
    int codigo;
    teste_relogio_configurar(parametro_teste("TESTE_CLI_CORTE"),
                             parametro_teste("TESTE_CLI_FALHA_RELOGIO"));
    if (alocacao != SIZE_MAX) {
        teste_falhar_apos(alocacao);
    }
    codigo = executar_cli(argc, argv);
    teste_restaurar_alocacao();
    if (teste_alocacoes_pendentes() != 0) {
        fprintf(stderr, "Teste detectou memoria pendente.\n");
        return 1;
    }
    return codigo;
}
