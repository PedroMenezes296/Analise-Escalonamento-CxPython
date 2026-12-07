#ifndef RELOGIO_CONTROLADO_H
#define RELOGIO_CONTROLADO_H

#include <stddef.h>

void teste_relogio_configurar(size_t expirar_na_chamada, size_t falhar_na_chamada);
size_t teste_relogio_chamadas(void);

#endif
