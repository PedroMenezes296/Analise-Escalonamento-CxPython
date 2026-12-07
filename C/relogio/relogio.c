#include "relogio.h"

#include <windows.h>

double agora_segundos(void) {
    LARGE_INTEGER frequencia, instante;
    if (!QueryPerformanceFrequency(&frequencia) || !QueryPerformanceCounter(&instante)
            || frequencia.QuadPart <= 0 || instante.QuadPart < 0) {
        return -1.0;
    }
    return (double)instante.QuadPart / (double)frequencia.QuadPart;
}
