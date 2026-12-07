# Rechecagem da profundidade nas entradas grandes

Esta rodada preserva as medições originais e registra tentativas separadas do Branch and Bound para as seis entradas dispersas com `n=500` ou `1000` e `m=2`, `4` ou `8`. Cada entrada foi executada três vezes em C e três em Python, com `q=1`, prazo de 10 segundos e profundidade `n+1` (501 ou 1001). Todas as 36 execuções retornaram `otimo`, com makespan igual ao limite inferior. Os dados individuais e os checksums estão em [resultados.csv](resultados.csv).

O programa original usa profundidade padrão 256 e não expõe esse parâmetro na linha de comando. Esta rechecagem chamou a API existente com o teto ampliado. Em Python, o processo experimental elevou explicitamente o limite de recursão do interpretador para `max(limite_atual, n+200)`; isso não altera o padrão do programa. Em C, foi usado um pequeno programa de chamada da API compilado com GCC C11, `-O2` e os mesmos fontes do algoritmo. A solução de cada execução foi conferida com `validar_solucao` depois da medição. O código da rechecagem está em `build/ensaio_profundidade.c` e `build/rechecagem_profundidade.py`, que são arquivos locais de apoio e podem não ser preservados pelo controle de versão.

Os tempos em [resultados.csv](resultados.csv) medem a chamada ao algoritmo, sem leitura da entrada, criação do processo, conferência final ou impressão. A medição em C foi registrada com seis casas decimais em segundos. Os arquivos de entrada e seus hashes permanecem nos dados originais. As medianas deste CSV foram usadas apenas para os pontos do exato com `n=500` ou `1000` na apresentação; não foram inseridas nos CSVs das rodadas anteriores.

| `m` | `n` | Ótimo = LB | Mediana C (ms) | Mediana Python (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 500 | 12636 | 0,5640 | 6,4745 |
| 2 | 1000 | 25498 | 0,9850 | 16,9970 |
| 4 | 500 | 6336 | 7,0940 | 129,8580 |
| 4 | 1000 | 12654 | 10,8350 | 221,6993 |
| 8 | 500 | 3220 | 18,6520 | 443,7159 |
| 8 | 1000 | 6193 | 34,5480 | 880,4026 |

As rodadas originais usaram prazo de 1 segundo e profundidade 256. Assim, os tempos desta rechecagem pertencem a outro protocolo e não formam uma série temporal homogênea com as medições anteriores.
