# Problema 3 — Multiprocessor Scheduling

**Pedro Menezes e Rodrigo Peraça Jr. · Problemas e Algoritmos**  
**Roteiro de apresentação baseado na implementação e nas medições disponíveis**

> **Fonte experimental:** entradas dispersas com `n=6, 10, 14, 20, 40, 80, 200, 500, 1000` e `m=2, 4, 8`. As medições de `m=2` vêm de três rodadas anteriores; `m=4` e `m=8` vêm da rodada [`apresentacao_m4_m8`](../output/rodadas/apresentacao_m4_m8/analise/discussao.md). Cada configuração foi executada três vezes com `q=1` e prazo de 1 segundo para a busca exata. As entradas de cada valor de `m` têm o mesmo `n` e a mesma família, mas são arquivos diferentes. As rodadas foram coletadas separadamente; diferenças de tempo podem refletir também mudanças de carga da máquina.

## Parte 1 — Comparação entre RR-IA e Branch and Bound

### 1. Problema e classificação

- **Entrada:** `n` tarefas independentes com durações inteiras positivas `p₁,…,pₙ` e `m` processadores idênticos. Todas estão disponíveis no início. Cada tarefa vai inteira para exatamente um processador; não há divisão, interrupção, migração nem dependências.
- **Atribuição:** `aᵢ ∈ {1,…,m}`. A carga de `j` é `Lⱼ = Σ(i:aᵢ=j) pᵢ`. O **makespan** é `Cmax = maxⱼ Lⱼ`, nas unidades abstratas das durações de entrada.
- **Otimização:** encontrar `a` que minimize `Cmax`. **Decisão:** dados também `K`, existe atribuição com `Cmax ≤ K`?
- **Limite inferior usado:** `LB = max(maxᵢ pᵢ, ⌈Σᵢpᵢ/m⌉)`. Uma solução viável com `Cmax=LB` é ótima; se `Cmax>LB`, ainda pode ser ótima.

Na versão geral, **a decisão é NP-completa**: uma atribuição candidata pode ser conferida em tempo polinomial (logo, está em NP), e PARTITION se reduz ao caso `m=2`. Com `m` variável, 3-PARTITION mostra NP-completude forte. A **otimização é NP-difícil**. P e NP classificam problemas de decisão; não são rótulos para o tempo de uma execução de C ou Python. A dificuldade da família de problemas não impede que algumas instâncias sejam resolvidas rapidamente. Ver [fundamentação e reduções](../fundamentacao.md).

**Fala sugerida:** “O makespan mede a duração da distribuição produzida. Os segundos dos gráficos medem o cálculo da distribuição. São grandezas diferentes.”

### 2. Como funcionam os algoritmos

**RR-IA — Round Robin com Início Adaptativo.** Percorre as tarefas na ordem original. Um ciclo distribui até `q` tarefas em processadores consecutivos, de modo circular. Só depois do ciclo escolhe como início do próximo o processador de menor carga; empates ficam com o menor índice. Aqui, **quantum é quantidade de tarefas por ciclo**, não fatia de tempo nem preempção. A heurística sempre entrega uma atribuição viável para entrada válida, mas não garante o ótimo.

**Branch and Bound.** Primeiro calcula o `LB` e uma solução completa com RR-IA, que vira a **incumbente** (melhor solução completa conhecida); na rodada medida, usa `q=1`. Se ela atinge `LB`, há prova imediata. Caso contrário, ordena uma cópia das tarefas por duração decrescente e identidade crescente. No **backtracking**, atribui a próxima tarefa a um processador, explora o ramo e desfaz essa escolha para tentar outro. Descarta ramos cujo limite parcial `max(maior carga atual, ⌈soma/m⌉, maior tarefa restante)` já é pelo menos o makespan incumbente. Também evita destinos simétricos com a mesma carga parcial. Só troca a incumbente por uma solução completa estritamente melhor. Prova o ótimo ao atingir `LB` ou ao esgotar todos os ramos que poderiam melhorar a incumbente. Prazo ou limite de profundidade podem deixar apenas uma incumbente viável, sem prova de ótimo.

| Exemplo didático | Cargas / atribuição | Makespan |
| --- | --- | ---: |
| Entrada `p=[8,7,6,5,4]`, `m=2` | Soma 30; `LB=max(8,⌈30/2⌉)=15` | — |
| RR-IA, `q=2`, após os ciclos | `[8,7] → [13,13] → [17,13]`; M1 recebe tarefas 1, 4, 5; M2 recebe 2, 3 | 17 |
| Incumbente do exato, RR-IA com `q=1` | Também chega a 17 nesta entrada | 17 |
| Busca exata | M1 recebe 1, 2 (`8+7`); M2 recebe 3, 4, 5 (`6+5+4`) | **15 = LB** |

O exemplo mostra tanto a melhoria quanto a prova: nenhuma distribuição pode ter makespan inferior a 15. Com `[3,3,3]` e dois processadores, por outro lado, `LB=5` e ótimo 6; nesse caso é preciso encerrar os ramos relevantes para provar o ótimo. As duas implementações mantêm a identidade original das tarefas mesmo quando o exato ordena uma cópia.

### 3. Por que escolher cada estratégia e como conferir a resposta

RR-IA foi escolhido por ser simples, determinístico e barato: permite obter rapidamente uma solução inicial e comparar o efeito de `q`. Branch and Bound foi escolhido para medir o custo de obter **prova de ótimo**, usando a solução do RR-IA como teto inicial para as podas. O projeto não executa tarefas em processadores reais; calcula sua distribuição.

O verificador independente reconstrói cargas a partir dos IDs originais e confere que cada tarefa aparece exatamente uma vez, que as cargas e o makespan publicados estão corretos e que a entrada foi preservada. Isso comprova **viabilidade**, não optimalidade. A prova de ótimo exige `Cmax=LB` ou busca completa sem ramo capaz de melhorar. Os testes e a validação integrada já registrados na [spec](../spec.md#validacao) cobrem as quatro implementações; **nenhum teste do programa foi executado para produzir este roteiro**.

### 4. Pior caso das implementações

| Implementação | Operações fundamentais | Função de custo e ordem |
| --- | --- | --- |
| RR-IA em C e Python | Inicializar `m` cargas/listas; atribuir cada uma das `n` tarefas uma vez; ao fim de cada um dos `⌈n/q⌉` ciclos, percorrer `m` cargas para escolher o próximo início; montar e conferir o maior valor. | `T(n,m,q)=Θ(n+m+m⌈n/q⌉)` para a rotina, com custo dominante **`O(n+m⌈n/q⌉)`**. C usa uma passagem adicional de `n` para montar listas de tamanho exato; a ordem não muda. Memória `O(n+m)`. |
| Branch and Bound em C e Python | Criar incumbente RR-IA; ordenar `n` tarefas; em cada estado percorrer `m` cargas para achar o máximo; antes de expandir, comparar cargas iguais dos processadores, até `O(m²)` no estado; copiar uma melhoria completa em `O(n+m)`. | Sem podas, até `mⁿ` atribuições completas e `Σ(k=0…n)mᵏ` estados. Um **limite superior conservador** é `O(n log n + n + m⌈n/q⌉ + (m²+n+m)Σ(k=0…n)mᵏ)`. Para `m≥2`, pode ser escrito `O((m²+n)mⁿ)`; é exponencial em `n` no pior caso. Memória para dados e solução `O(n+m)`, mais pilha até a profundidade explorada. |

Essas expressões incluem o trabalho por estado; `mⁿ` isolado conta possibilidades, não todo o custo da implementação. Podas e prova pelo `LB` podem reduzir drasticamente o trabalho observado. O teto padrão de profundidade é 256 tarefas; a execução com prazo não altera a classificação assintótica do algoritmo sem interrupções.

### 5. Resultados principais em **C**

Cada tabela reúne todos os tamanhos para um número fixo de processadores. Os tempos são medianas em milissegundos **somente das execuções concluídas**. O exato inclui a construção da incumbente. `—` significa ausência de mediana de conclusão, ótimo comprovado ou desvio calculável; não significa zero. O desvio compara o makespan do RR-IA com o ótimo comprovado na mesma entrada. Ambos os gráficos de cada bloco abrangem os nove valores de `n`.

#### 2 processadores (`m=2`)

| `n` | RR-IA (ms) | Exato (ms) | RR-IA `Cmax` | Ótimo comprovado | Desvio RR-IA | Busca exata (3 tentativas) |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0207 | 0,0629 | 174 | 155 | 12,26% | 3 concluídas |
| 10 | 0,0218 | 0,0698 | 206 | 204 | 0,98% | 3 concluídas |
| 14 | 0,0206 | 0,0941 | 330 | 310 | 6,45% | 3 concluídas |
| 20 | 0,0213 | 0,0768 | 561 | 541 | 3,70% | 3 concluídas |
| 40 | 0,0231 | 0,2279 | 1108 | 1067 | 3,84% | 3 concluídas |
| 80 | 0,0230 | 0,4558 | 1841 | 1801 | 2,22% | 3 concluídas |
| 200 | 0,0292 | 0,3593 | 4638 | 4632 | 0,13% | 3 concluídas |
| 500 | 0,0386 | — | 12639 | — | — | 3 recursos |
| 1000 | 0,0619 | — | 25500 | — | — | 3 recursos |

![Tempo dos algoritmos em C para m=2](../output/algoritmos_c/apresentacao_consolidada_m02_tempo_por_n.png)

![Desvio do RR-IA ao ótimo para m=2](../output/algoritmos_c/apresentacao_consolidada_m02_desvio_otimo.png)

#### 4 processadores (`m=4`)

| `n` | RR-IA (ms) | Exato (ms) | RR-IA `Cmax` | Ótimo comprovado | Desvio RR-IA | Busca exata (3 tentativas) |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0290 | 0,0496 | 82 | 76 | 7,89% | 3 concluídas |
| 10 | 0,0224 | 0,1328 | 122 | 96 | 27,08% | 3 concluídas |
| 14 | 0,0268 | 0,2556 | 228 | 202 | 12,87% | 3 concluídas |
| 20 | 0,0225 | 10,5618 | 247 | 224 | 10,27% | 3 concluídas |
| 40 | 0,0241 | 0,5006 | 490 | 464 | 5,60% | 3 concluídas |
| 80 | 0,0257 | 0,8906 | 1167 | 1126 | 3,64% | 3 concluídas |
| 200 | 0,0319 | 1,1401 | 2592 | 2574 | 0,70% | 3 concluídas |
| 500 | 0,0440 | — | 6375 | — | — | 3 recursos |
| 1000 | 0,0749 | — | 12689 | — | — | 3 recursos |

![Tempo dos algoritmos em C para m=4](../output/algoritmos_c/apresentacao_consolidada_m04_tempo_por_n.png)

![Desvio do RR-IA ao ótimo para m=4](../output/algoritmos_c/apresentacao_consolidada_m04_desvio_otimo.png)

#### 8 processadores (`m=8`)

| `n` | RR-IA (ms) | Exato (ms) | RR-IA `Cmax` | Ótimo comprovado | Desvio RR-IA | Busca exata (3 tentativas) |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0218 | 0,0378 | 97 | 97 | 0,00% | 3 concluídas |
| 10 | 0,0223 | 0,0387 | 95 | 95 | 0,00% | 3 concluídas |
| 14 | 0,0264 | 0,4787 | 143 | 107 | 33,64% | 3 concluídas |
| 20 | 0,0249 | 123,5211 | 147 | 111 | 32,43% | 3 concluídas |
| 40 | 0,0265 | — | 353 | — | — | 3 prazo |
| 80 | 0,0313 | — | 541 | — | — | 3 prazo |
| 200 | 0,0433 | 4,3199 | 1400 | 1365 | 2,56% | 3 concluídas |
| 500 | 0,0599 | — | 3276 | — | — | 3 recursos |
| 1000 | 0,1011 | — | 6246 | — | — | 3 recursos |

![Tempo dos algoritmos em C para m=8](../output/algoritmos_c/apresentacao_consolidada_m08_tempo_por_n.png)

![Desvio do RR-IA ao ótimo para m=8](../output/algoritmos_c/apresentacao_consolidada_m08_desvio_otimo.png)

### 6. Quando usar cada algoritmo

RR-IA entrega uma distribuição viável com custo previsível, mas pode superar o ótimo. Branch and Bound busca a prova de ótimo e pode parar por prazo ou recursos. Mesmo quando interrompido, pode preservar uma incumbente viável; nesse caso a tabela não atribui a ela um ótimo nem um tempo de conclusão. Uma entrada por combinação de `n` e `m` não estabelece uma regra geral de desempenho.

---

## Parte 2 — Comparação entre C e Python

Aqui a comparação mantém **o mesmo arquivo, algoritmo, `m`, `q=1` e prazo** e muda apenas a linguagem. O tempo em cada célula é a mediana de três tentativas concluídas. A razão Python/C só aparece quando as duas linguagens têm mediana de conclusão. Os tempos medem o cálculo, sem partida do processo ou leitura do arquivo, e são sensíveis à carga da máquina. `—` indica ausência de conclusão ou de prova, conforme a coluna.

### 7. RR-IA em C × RR-IA em Python

#### 2 processadores (`m=2`)

| `n` | C (ms) | Python (ms) | Python/C | RR-IA `Cmax` em ambas |
| ---: | ---: | ---: | ---: | ---: |
| 6 | 0,0207 | 0,0483 | 2,33× | 174 |
| 10 | 0,0218 | 0,0569 | 2,61× | 206 |
| 14 | 0,0206 | 0,0654 | 3,17× | 330 |
| 20 | 0,0213 | 0,0767 | 3,60× | 561 |
| 40 | 0,0231 | 0,1143 | 4,95× | 1108 |
| 80 | 0,0230 | 0,1897 | 8,25× | 1841 |
| 200 | 0,0292 | 0,4145 | 14,20× | 4638 |
| 500 | 0,0386 | 0,9905 | 25,66× | 12639 |
| 1000 | 0,0619 | 1,9686 | 31,80× | 25500 |

![RR-IA em C e Python para m=2](../output/rr_ia_c_python/apresentacao_consolidada_m02_tempo_linguagens.png)

#### 4 processadores (`m=4`)

| `n` | C (ms) | Python (ms) | Python/C | RR-IA `Cmax` em ambas |
| ---: | ---: | ---: | ---: | ---: |
| 6 | 0,0290 | 0,0501 | 1,73× | 82 |
| 10 | 0,0224 | 0,0641 | 2,86× | 122 |
| 14 | 0,0268 | 0,0674 | 2,51× | 228 |
| 20 | 0,0225 | 0,0874 | 3,88× | 247 |
| 40 | 0,0241 | 0,1253 | 5,20× | 490 |
| 80 | 0,0257 | 0,2070 | 8,05× | 1167 |
| 200 | 0,0319 | 0,4512 | 14,14× | 2592 |
| 500 | 0,0440 | 1,0819 | 24,59× | 6375 |
| 1000 | 0,0749 | 2,1630 | 28,88× | 12689 |

![RR-IA em C e Python para m=4](../output/rr_ia_c_python/apresentacao_consolidada_m04_tempo_linguagens.png)

#### 8 processadores (`m=8`)

| `n` | C (ms) | Python (ms) | Python/C | RR-IA `Cmax` em ambas |
| ---: | ---: | ---: | ---: | ---: |
| 6 | 0,0218 | 0,0518 | 2,38× | 97 |
| 10 | 0,0223 | 0,0607 | 2,72× | 95 |
| 14 | 0,0264 | 0,0718 | 2,72× | 143 |
| 20 | 0,0249 | 0,0858 | 3,45× | 147 |
| 40 | 0,0265 | 0,1345 | 5,08× | 353 |
| 80 | 0,0313 | 0,2376 | 7,59× | 541 |
| 200 | 0,0433 | 0,5586 | 12,90× | 1400 |
| 500 | 0,0599 | 1,2836 | 21,43× | 3276 |
| 1000 | 0,1011 | 2,5157 | 24,88× | 6246 |

![RR-IA em C e Python para m=8](../output/rr_ia_c_python/apresentacao_consolidada_m08_tempo_linguagens.png)

### 8. Branch and Bound em C × Branch and Bound em Python

#### 2 processadores (`m=2`)

| `n` | C (ms) | Python (ms) | Python/C | Ótimo comprovado | Busca exata C / Python |
| ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0629 | 0,2573 | 4,09× | 155 | 3 concluídas / 3 concluídas |
| 10 | 0,0698 | 0,4772 | 6,84× | 204 | 3 concluídas / 3 concluídas |
| 14 | 0,0941 | 0,6058 | 6,44× | 310 | 3 concluídas / 3 concluídas |
| 20 | 0,0768 | 0,4789 | 6,24× | 541 | 3 concluídas / 3 concluídas |
| 40 | 0,2279 | 2,5785 | 11,31× | 1067 | 3 concluídas / 3 concluídas |
| 80 | 0,4558 | 7,7891 | 17,09× | 1801 | 3 concluídas / 3 concluídas |
| 200 | 0,3593 | 4,6762 | 13,01× | 4632 | 3 concluídas / 3 concluídas |
| 500 | — | — | — | — | 3 recursos / 3 recursos |
| 1000 | — | — | — | — | 3 recursos / 3 recursos |

![Branch and Bound em C e Python para m=2](../output/branch_bound_c_python/apresentacao_consolidada_m02_tempo_linguagens.png)

#### 4 processadores (`m=4`)

| `n` | C (ms) | Python (ms) | Python/C | Ótimo comprovado | Busca exata C / Python |
| ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0496 | 0,2137 | 4,31× | 76 | 3 concluídas / 3 concluídas |
| 10 | 0,1328 | 0,9222 | 6,94× | 96 | 3 concluídas / 3 concluídas |
| 14 | 0,2556 | 3,2648 | 12,77× | 202 | 3 concluídas / 3 concluídas |
| 20 | 10,5618 | 189,3429 | 17,93× | 224 | 3 concluídas / 3 concluídas |
| 40 | 0,5006 | 8,2149 | 16,41× | 464 | 3 concluídas / 3 concluídas |
| 80 | 0,8906 | 27,3301 | 30,69× | 1126 | 3 concluídas / 3 concluídas |
| 200 | 1,1401 | 21,8850 | 19,20× | 2574 | 3 concluídas / 3 concluídas |
| 500 | — | — | — | — | 3 recursos / 3 recursos |
| 1000 | — | — | — | — | 3 recursos / 3 recursos |

![Branch and Bound em C e Python para m=4](../output/branch_bound_c_python/apresentacao_consolidada_m04_tempo_linguagens.png)

#### 8 processadores (`m=8`)

| `n` | C (ms) | Python (ms) | Python/C | Ótimo comprovado | Busca exata C / Python |
| ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 0,0378 | 0,0769 | 2,03× | 97 | 3 concluídas / 3 concluídas |
| 10 | 0,0387 | 0,0922 | 2,38× | 95 | 3 concluídas / 3 concluídas |
| 14 | 0,4787 | 4,9631 | 10,37× | 107 | 3 concluídas / 3 concluídas |
| 20 | 123,5211 | — | — | 111 | 3 concluídas / 3 prazo |
| 40 | — | — | — | — | 3 prazo / 3 prazo |
| 80 | — | — | — | — | 3 prazo / 3 prazo |
| 200 | 4,3199 | 94,1928 | 21,80× | 1365 | 3 concluídas / 3 concluídas |
| 500 | — | — | — | — | 3 recursos / 3 recursos |
| 1000 | — | — | — | — | 3 recursos / 3 recursos |

![Branch and Bound em C e Python para m=8](../output/branch_bound_c_python/apresentacao_consolidada_m08_tempo_linguagens.png)

### 9. Encerramento e fontes

As tabelas mostram uma entrada dispersa por tamanho e número de processadores, com três repetições. O RR-IA concluiu as execuções apresentadas. A busca exata teve conclusões, interrupções por prazo e interrupções por recursos; as tabelas registram cada caso. C e Python produziram o mesmo makespan para o RR-IA nas entradas pareadas. Tempos e razões descrevem estas implementações e este ambiente, sem estabelecer superioridade universal.

**Fontes:** [spec](../spec.md), [fundamentação](../fundamentacao.md), [código RR-IA em C](../C/rr_adaptativo/rr_adaptativo.c), [código RR-IA em Python](../Python/rr_adaptativo/rr_adaptativo.py), [código exato em C](../C/branch_bound/branch_bound.c), [código exato em Python](../Python/branch_bound/branch_bound.py) e resumos das rodadas [`comparacao_tamanhos`](../output/rodadas/comparacao_tamanhos/analise/resumo.csv), [`apresentacao_medias`](../output/rodadas/apresentacao_medias/analise/resumo.csv), [`apresentacao_grandes`](../output/rodadas/apresentacao_grandes/analise/resumo.csv) e [`apresentacao_m4_m8`](../output/rodadas/apresentacao_m4_m8/analise/resumo.csv).
