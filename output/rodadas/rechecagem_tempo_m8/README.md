# Rechecagem do prazo em m=8, n=40 e n=80

As três execuções originais por linguagem e tamanho usaram `q=1`, profundidade 256 e prazo de 1 segundo. Todas retornaram `tempo_limite`. Como `n` é menor que 256, ampliar a profundidade não ajuda nesses dois casos.

O [CSV](resultados.csv) registra novas tentativas isoladas com os mesmos arquivos e `q=1`. O prazo foi aumentado para 10, 30 ou 60 segundos, mantendo a profundidade 256. Em C, a API do Branch and Bound foi chamada pelo programa de apoio `build/ensaio_profundidade.c`, compilado com GCC C11 e `-O2`. Em Python, a API foi chamada por `build/ensaio_tempo_m8.py`. As soluções devolvidas foram conferidas por `validar_solucao` após a medição. Os programas de apoio estão em `build/` e podem não ser preservados pelo controle de versão.

| Entrada | Resultado observado |
| --- | --- |
| `m=8, n=40` | Em C, prazo em 10, 30 e 60 s; em Python, prazo em 10 s. Melhor makespan 306, LB 305. Ótimo ainda não comprovado. |
| `m=8, n=80` | Em C, prazo em 10 s e ótimo 513 em 27,445403 s com prazo de 30 s. Em Python, prazo em 10 s. A solução C atingiu LB 513 e provou o ótimo para a entrada. |

Cada linha é **uma tentativa**, não uma mediana de três execuções. Os tempos incluem a chamada ao algoritmo, sem leitura do arquivo, criação do processo, verificação final ou impressão. As tentativas originais permanecem nos CSVs da rodada `apresentacao_m4_m8`. A prova obtida em C para `n=80` informa o ótimo da mesma entrada usada por Python, mas não transforma a execução Python interrompida em uma conclusão.
