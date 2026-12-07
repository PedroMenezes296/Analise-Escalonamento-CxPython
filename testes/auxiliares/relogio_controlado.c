#include "relogio_controlado.h"
#include "../../C/relogio/relogio.h"

#include <stdint.h>

static size_t chamadas = 0;
static size_t expirar = SIZE_MAX;
static size_t falhar = SIZE_MAX;

void teste_relogio_configurar(size_t expirar_na_chamada, size_t falhar_na_chamada) {
    chamadas = 0;
    expirar = expirar_na_chamada;
    falhar = falhar_na_chamada;
}

size_t teste_relogio_chamadas(void) {
    return chamadas;
}

double agora_segundos(void) {
    size_t chamada = chamadas++;
    if (chamada >= falhar) {
        return -1.0;
    }
    return chamada >= expirar ? 2.0 : 0.0;
}
