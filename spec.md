# Spec macro — Escalonamento de tarefas em múltiplos processadores

**Versão:** 1.8, rechecagem do prazo em `m=8` em 07/12/2026.  
**Projeto:** Problemas e Algoritmos — Pedro Menezes e Rodrigo Peraça Jr.  
**Situação:** módulos, dados, scripts, testes e saídas reorganizados. O roteiro usa quatro rodadas iniciais e rechecagens separadas de profundidade e prazo para comparar `m=2`, `4` e `8`; os dados brutos da antiga matriz principal e de sua antiga rechecagem não estão no projeto atual.

<a id="uso"></a>

## 1. Como usar esta especificação

Esta é a **única especificação ativa do projeto**. Reúne os contratos dos algoritmos, os critérios de aceitação, as decisões técnicas e o planejamento. As divisões abaixo são partes do mesmo sistema.

- [AGENTS.md](AGENTS.md) orienta **como o agente deve trabalhar**: simplicidade, comunicação, cuidado com os arquivos, validação e documentação.
- Este `spec.md` define **o que o projeto deve fazer**, como cada parte funciona, seus limites, critérios e estado.
- [README.md](README.md) apresenta a visão geral e os comandos disponíveis.
- [fluxo.md](fluxo.md) ilustra os fluxos implementados e os quatro grupos de comparação.

O planejamento e o acompanhamento ficam nesta spec. Não criar `plan.md`, `tasks.md` ou novas specs por funcionalidade. A remoção anterior dos arquivos de tarefas foi respeitada.

Para implementar uma alteração, ler as instruções e esta spec, localizar requisitos e critérios da parte afetada, inspecionar o código e executar apenas o escopo autorizado. Propostas pendentes continuam pendentes até o usuário autorizar sua execução. Uma solicitação clara para executar uma etapa já descrita permite realizá-la e validá-la sem pedir confirmação a cada tarefa. Mudanças relevantes de escopo precisam ser alinhadas antes da implementação.

Os identificadores têm prefixos estáveis: `ENT` (entrada e contratos), `RR` (heurística), `BB` (exato), `CLI` (terminal), `VAL` (validação integrada), `DAD` (dados experimentais), `EXP` (experimentos), `ANA` (análise) e `DOC` (documentação). Por exemplo, `RR-R02` é um requisito e `RR-CA01` é um critério de aceitação. Não renumerar requisitos existentes em alterações futuras; acrescentar novos identificadores quando necessário.

### Navegação

| Parte | Conteúdo |
| --- | --- |
| [2. Problema e objetivo](#problema) | Modelo matemático, terminologia e limites gerais |
| [3. Estado e arquitetura](#estado) | O que existe, dependências e fluxo de execução |
| [4. Entrada e contratos](#contratos) | Formato, domínio, identidades, resultados e verificação |
| [5. RR-IA](#rr-ia) | Ciclos, adaptação, desempate, exemplos e custos |
| [6. Branch and Bound](#exato) | Incumbente, busca, podas, prova e interrupções |
| [7. Linha de comando](#cli) | Argumentos, JSON, códigos e medição |
| [8. Validação integrada](#validacao) | Verificação independente e matriz validada |
| [9. Dados experimentais](#dados) | Instâncias, geração e integridade |
| [10. Experimentos](#experimentos) | Coleta e métricas comparáveis |
| [11. Análise](#analise) | Quatro comparações e gráficos |
| [12. Documentação](#documentacao) | Markdown e guias de uso |
| [13. Plano](#plano) | Reestruturação, validação e pendências |

<a id="problema"></a>

## 2. Problema, objetivo e escopo geral

O projeto distribui `n` tarefas independentes entre `m` processadores idênticos. Todas estão disponíveis no início, têm duração inteira positiva e são executadas inteiras em um único processador. Não há interrupção, divisão, migração, dependências ou diferenças de velocidade entre processadores.

A tarefa `i`, identificada por sua posição original de 1 a `n`, tem duração `p[i]`. Uma solução define um destino `a[i]` entre 1 e `m` para cada tarefa. A carga de um processador é a soma das durações atribuídas a ele; como as tarefas são independentes, a representação por atribuição e carga é suficiente para o objetivo deste trabalho.

```text
carga[j] = soma de p[i] para todas as tarefas cujo destino é j
makespan = max(carga[1], ..., carga[m])
objetivo = minimizar o makespan
LB = max(max(p), soma(p) // m + (soma(p) % m != 0))
```

**Makespan** é o instante em que o último processador termina. **Solução viável** atribui todas as tarefas exatamente uma vez e respeita os contratos. **Ótimo** é o menor makespan possível. **Incumbente** é a melhor solução completa já guardada pela busca. **LB** é um limite inferior: nenhuma solução pode ter makespan menor que ele.

O LB considera dois fatos: uma tarefa não pode terminar antes de sua própria duração e algum processador precisa receber pelo menos o teto da carga média. Atingir o LB comprova o ótimo. Ficar acima dele não decide se uma solução é ótima: para `[3,3,3]` em dois processadores, LB=5 e ótimo=6.

O objetivo principal é comparar **RR-IA e Branch and Bound dentro da mesma linguagem**: primeiro em C e depois em Python. Em seguida, comparar C e Python **dentro de cada algoritmo** para observar o efeito da linguagem sobre tempo e conclusão da busca. As quatro implementações usam regras, instâncias e parâmetros equivalentes. Tempos podem variar; resultados determinísticos concluídos devem concordar.

### Limites do escopo

O projeto é uma aplicação de terminal para calcular distribuições e comparar algoritmos; não executa tarefas reais em hardware. Não inclui interface web, menu interativo, API de serviço, processadores heterogêneos, preempção, dependências, durações fracionárias ou zero, algoritmo LPT, solver externo, programação inteira, paralelização da busca ou ajuste automático de quantum. A ordem da entrada é preservada pelo RR-IA; o exato ordena somente uma cópia.

A versão de decisão pergunta se existe atribuição com makespan no máximo `K`. Essa distinção ajuda a explicar a busca exata, mas o foco do desenvolvimento e da documentação é implementar, testar e comparar os dois algoritmos.

<a id="estado"></a>

## 3. Estado atual, arquitetura e fluxo

### Situação em 06/12/2026

| Parte | Situação real | Evidência ou próximo resultado esperado |
| --- | --- | --- |
| Entrada e contratos | Implementados; validação registrada em 02/12/2026 | `utils` em C/Python; 31 casos compartilhados |
| RR-IA | Implementado; validação registrada em 02/12/2026 | Mesmas distribuições em 202 configurações C/Python |
| Branch and Bound | Implementado; validação registrada em 02/12/2026 | 106 configurações comparadas entre linguagens e com ótimo do oráculo |
| Linha de comando | Implementada; validação registrada em 02/12/2026 | JSON v1, códigos e 31 testes específicos |
| Validação integrada adicional | Implementada e validada | 103 configurações, 412 chamadas e erros/interrupções conferidos |
| Conjunto experimental | Implementado e validado | 81 arquivos de desempenho, quatro manuais, manifesto e reprodução |
| Experimentos e métricas | Implementados; rodada completa finalizada | 4.860 amostras; duas falhas externas preservadas e rechecagem separada |
| Análise e gráficos | Revisados nas rodadas disponíveis; roteiro consolidado para m=2, 4 e 8 | Quatro grupos de análise e 12 figuras adicionais para a apresentação, atualizadas com as duas rechecagens |
| Nova organização do projeto | Implementada | Etapas e limites de validação na seção 13 |

As contagens anteriores são registros históricos. A seção 13 distingue as verificações executadas nesta reestruturação da matriz ampla ainda pendente.

### Responsabilidades dos arquivos existentes

| Caminhos | Responsabilidade |
| --- | --- |
| `Python/utils/utils.py`, `C/utils/utils.c/.h` | Dados, leitura, quantum, LB, verificador e liberação em C |
| `Python/rr_adaptativo/rr_adaptativo.py`, `C/rr_adaptativo/rr_adaptativo.c/.h` | Heurística RR-IA reutilizável |
| `Python/branch_bound/branch_bound.py`, `C/branch_bound/branch_bound.c/.h` | Busca exata e opções |
| `C/relogio/relogio.c/.h` | Relógio monotônico Windows, substituível nos testes |
| `Python/main.py`, `C/main.c` | Argumentos, medição, chamada do algoritmo, conferência e publicação |
| `testes/contratos/`, `testes/algoritmos/`, `testes/cli/` | Contratos, algoritmos e CLIs |
| `testes/integracao/`, `testes/experimentos/`, `testes/auxiliares/` | Equivalência, dados e controles de teste |
| `testes/casos/`, `testes/casos/manifesto.csv` | Entradas manuais válidas e inválidas; não são o conjunto experimental |
| `build/` | Objetos, executáveis e arquivos temporários gerados; ignorados no versionamento |

As entradas estão em `data/`, os programas em pastas por módulo dentro de `C/` e `Python/`, os scripts e testes estão agrupados por função, e as saídas ficam em `output/`. Os artefatos antigos foram retirados.

```mermaid
flowchart TD
    A["Ler argumentos e arquivo"] --> B["Validar entrada, quantum e calcular LB"]
    B --> C["Iniciar medição"]
    C --> D{"Algoritmo escolhido"}
    D -->|RR-IA| E["Distribuir por ciclos adaptativos"]
    D -->|Exato| F["Criar incumbente e buscar com podas"]
    E --> G["Encerrar medição"]
    F --> G
    G --> H["Conferir resultado ou ausência válida de solução"]
    H --> I["Publicar JSON e código de saída"]
```

O fluxo representa a execução já disponível. Ajuda encerra antes do cálculo; erros são diagnosticados e podem encerrar qualquer etapa. A coleta experimental e a análise consomem essas saídas, reconferindo os arquivos e as distribuições.

<a id="contratos"></a>

## 4. Contratos, entrada e validação de soluções

**Estado:** Implementado; validações anteriores registradas em 02/12/2026.

### Problema e objetivo

C e Python precisam interpretar a mesma instância e representar as mesmas tarefas, sem perder sua identidade ao ordenar ou ao repetir durações. Definir contratos simples compartilhados pelos algoritmos, pela interface e pelos testes.

### Requisitos

- ENT-R01: ler um arquivo de texto cuja primeira linha não vazia contenha somente dois inteiros positivos `n m`; os demais tokens são exatamente `n` durações inteiras positivas. Aceitar espaços ASCII, tabulações e quebras de linha extras. Tokens contêm apenas dígitos ASCII, permitindo zeros à esquerda; comentários, sinais, BOM e tokens adicionais são rejeitados.
- ENT-R02: rejeitar arquivo ausente, vazio, token inválido, quantidade incorreta e valores não positivos. `n`, `m`, durações e `q` pertencem ao domínio de inteiros positivos até `9223372036854775807`; a soma das durações também não pode ultrapassar esse limite. Aplicar o mesmo domínio numérico em C e Python, distinguindo falhas de recurso.
- ENT-R03: identificar tarefas por sua posição original de 1 a `n`; processadores são apresentados como M1 até Mm. Durações iguais continuam sendo tarefas diferentes.
- ENT-R04: validar `q` inteiro com `1 <= q <= n` quando utilizado. Permitir `m > n`, mantendo processadores sem tarefas com carga zero.
- ENT-R05: representar resultado com atribuições por processador, cargas, makespan, limite inferior e situação de conclusão.
- ENT-R06: validar uma solução independentemente do algoritmo: nenhuma identidade ausente, repetida ou desconhecida; cargas iguais às somas; makespan igual ao máximo.
- ENT-R07: calcular `LB = max(maior_duracao, soma / m + (soma % m != 0))`, com divisão inteira. Não usar `soma + m - 1`, que pode estourar em C.
- ENT-R08: em C, verificar conversões, multiplicações para alocação, alocações e somas antes de utilizá-las; liberar recursos também em erros. Falhas de recurso devem ser explícitas.
- ENT-R09: preservar a instância original durante qualquer execução.

### Contratos implementados

- `Python/utils/utils.py`: dataclasses simples `Instancia` e `Resultado`. A identidade de uma tarefa é sua posição em `duracoes` mais 1; as atribuições guardam essas identidades, não as durações.
- `C/utils/utils.h` e `C/utils/utils.c`: structs equivalentes. `Atribuicao` contém uma quantidade e um vetor de identidades; `Resultado` registra a quantidade de processadores e se possui solução. Os vetores representam apenas os elementos efetivamente armazenados, sem matriz m × n.
- Operações: `ler_instancia`, `validar_quantum`, `ler_quantum`, `calcular_limite_inferior` e `validar_solucao`. `ler_quantum` converte um parâmetro textual, rejeitando frações e conversões parciais antes de validar o intervalo.
- Situações: `concluido`, `otimo`, `tempo_limite` e `limite_recursos`; em C correspondem a `CONCLUIDO`, `OTIMO`, `TEMPO_LIMITE` e `RECURSOS_INSUFICIENTES`.
- Sem incumbente, Python usa `None` em atribuições, cargas e makespan; C usa `possui_solucao = 0`. `validar_solucao` rejeita a ausência de uma solução completa e confere viabilidade, sem comprovar a optimalidade alegada por um algoritmo.
- Python informa entrada ou solução inválida por `ValueError`, acesso a arquivo por `OSError` e falta de memória por `MemoryError`. C retorna `Erro`, com código e mensagem, distinguindo entrada, arquivo, recurso e solução inválida.
- Em C, o chamador entrega saídas vazias e usa `liberar_instancia` e `liberar_resultado` para estruturas dinâmicas pertencentes a elas. Ponteiros fornecidos manualmente devem corresponder às quantidades e aos buffers alocados. A liberação aceita estrutura zerada e pode ser repetida.

### Funcionamento e exemplos do contrato

O cabeçalho e as durações ocupam linhas diferentes. `5 2 8 7 6 5 4` em uma única linha é inválido, embora contenha os mesmos números do exemplo válido abaixo. Depois do cabeçalho, as durações podem ser distribuídas em várias linhas.

```text
5 2
8 7 6 5 4
```

Nesse arquivo, as identidades 1 a 5 correspondem às durações 8, 7, 6, 5 e 4. Os separadores aceitos são os espaços ASCII ` `, `\t`, `\r`, `\n`, `\v` e `\f`. Dígitos Unicode e espaços Unicode não são equivalentes aos ASCII para o contrato. São inválidos, por exemplo, `+2`, `-2`, `2.0`, `12abc`, comentários e BOM. Zeros à esquerda são aceitos em valores positivos; `0000` continua sendo zero e é rejeitado.

Python valida estritamente os tipos discretos: booleanos não servem como inteiros de entrada ou identidades. C confere o domínio de `long long` e a capacidade de `size_t` antes de reservar memória. Um valor numericamente válido ainda pode não caber nos recursos disponíveis; essa condição é falha de recurso, não alteração do domínio do problema.

O leitor C valida o conteúdo antes de alocar o vetor de durações e faz uma segunda passagem para preenchê-lo, repetindo verificações de capacidade. Isso evita uma alocação enorme quando um cabeçalho declara muitas tarefas mas o arquivo está incompleto. Toda saída dinâmica C deve começar vazia e ser liberada por quem a recebe.

O verificador recalcula o LB, marca cada identidade encontrada e soma suas durações. Exige exatamente `m` listas e cargas; listas vazias têm carga zero. Em `[3,3]`, atribuir a identidade 1 duas vezes é inválido, mesmo que a soma coincida com a duração das duas tarefas.

Para uma solução completa, atribuições, cargas e makespan devem existir juntos. Ausência de incumbente é um estado de execução possível, mas não uma solução viável. O verificador não comprova a afirmação de ótimo de um algoritmo; apenas confere distribuição e metadados.

### Fora do escopo

Durações fracionárias, tarefas de duração zero, processadores diferentes, dependências e execução física das tarefas.

### Critérios de aceitação

- ENT-CA01: `5 2\n8 7 6 5 4\n` é lido igualmente nas duas linguagens e possui LB 15.
- ENT-CA02: com `n=2, m=4, p=[8,7]`, as soluções podem ter duas cargas zero e LB 8.
- ENT-CA03: durações repetidas são verificadas por identidade, detectando repetição de uma tarefa mesmo que o total de duração coincida.
- ENT-CA04: arquivos inválidos de ENT-R02 e quantuns 0, negativos, fracionários ou maiores que n são rejeitados claramente.
- ENT-CA05: somas no limite numérico são aceitas; soma acima do limite é rejeitada sem estouro ou truncamento.
- ENT-CA06: uma atribuição com cargas ou makespan adulterados falha na validação, sem modificar os dados recebidos.

<a id="rr-ia"></a>

## 5. Round Robin com Início Adaptativo em Python e C

**Estado:** Implementado; validações anteriores registradas em 02/12/2026.

### Problema e objetivo

Produzir rapidamente uma atribuição viável por distribuição circular em ciclos de q tarefas, com as mesmas regras e resultados em Python e C.

### Requisitos

- RR-R01: receber instância válida e quantum; preservar a ordem original das tarefas.
- RR-R02: começar o primeiro ciclo em M1 e distribuir `min(q, restantes)` tarefas, usando `(inicio + k) % m` para cada posição k do ciclo.
- RR-R03: concluir o ciclo inteiro antes de escolher o processador menos carregado para o próximo; em empate, escolher o menor índice.
- RR-R04: manter identidade de cada tarefa, atribuições e cargas; retornar makespan e LB junto ao resultado.
- RR-R05: aceitar último ciclo incompleto, q maior que m, m=1 e m>n, respeitando `q <= n`.
- RR-R06: implementar primeiro Python e depois C, sem ordenar tarefas nem introduzir preempção.
- RR-R07: obter atribuições, cargas e makespan idênticos em C e Python.
- RR-R08: manter custo compatível com `O(n + m * ceil(n/q))` em tempo e `O(n+m)` em espaço para armazenar a solução. Não prometer optimalidade.

### Interfaces implementadas

- Python: `rr_adaptativo(instancia, q) -> Resultado`, em `Python/rr_adaptativo/rr_adaptativo.py`. A validação segue os contratos da seção 4; erros de entrada usam `ValueError` e falta de memória permanece explícita por `MemoryError`.
- C: `Erro rr_adaptativo(const Instancia *instancia, long long q, Resultado *saida)`, em `C/rr_adaptativo/rr_adaptativo.c/.h`. O chamador entrega uma saída vazia e libera o resultado com `liberar_resultado`. Em caso de erro, a saída fica zerada, sem solução e sem memória pertencente ao algoritmo.
- As duas versões retornam situação `concluido` / `CONCLUIDO`, atribuições por identidade, cargas, makespan e LB. O algoritmo não afirma optimalidade, inclusive quando encontra uma solução que atinge o LB.
- Não há leitura, impressão ou verificação final de solução dentro do algoritmo. Os testes e os chamadores usam o verificador independente da seção 4 fora da função do RR-IA.

### Funcionamento por ciclos

O índice interno dos processadores começa em zero; a apresentação começa em M1. Em cada ciclo, o início fica fixo e a posição `k` vai para `(inicio + k) % m`. Somente depois de distribuir o bloco inteiro é que as cargas são comparadas para escolher o início seguinte.

```text
validar instância e q; calcular LB
zerar cargas; criar uma lista de identidades por processador
inicio = 0; proxima_tarefa = 0
enquanto houver tarefas:
    quantidade = min(q, n - proxima_tarefa)
    para k de 0 até quantidade - 1:
        destino = (inicio + k) % m
        atribuir a tarefa original proxima_tarefa + 1 ao destino
        somar sua duração à carga do destino
        avançar proxima_tarefa
    inicio = menor índice entre os processadores de menor carga
retornar atribuições, cargas, maior carga, LB e situação concluido
```

Exemplo com durações `[8,7,6,5,4]`, `m=2`, `q=2`:

| Ciclo | Início | Identidades distribuídas | Cargas finais | Próximo início |
| --- | --- | --- | --- | --- |
| 1 | M1 | 1 → M1; 2 → M2 | [8,7] | M2 |
| 2 | M2 | 3 → M2; 4 → M1 | [13,13] | M1, pelo desempate |
| 3 | M1 | 5 → M1; ciclo incompleto | [17,13] | Não há novo ciclo |

O resultado é `[[1,4,5],[2,3]]`, makespan 17 e LB 15. Para `q=n`, o único ciclo produz `[[1,3,5],[2,4]]` e cargas `[18,12]`. Para `q=1`, cada tarefa vai para a menor carga atual, com desempate pelo índice; não se reordena a entrada.

Há `ceil(n/q)` ciclos. Distribuir tarefas custa O(n); percorrer as `m` cargas ao final de cada ciclo custa O(m) por ciclo. O armazenamento de atribuições e cargas é O(n+m). Em C, o destino de cada tarefa e as contagens permitem reservar apenas a quantidade necessária em cada lista, sem matriz m × n.

### Fora do escopo

LPT, ordenação prévia, mudança de quantum durante uma execução, fatias de CPU e ajuste automático de q.

### Critérios de aceitação

- RR-CA01: `p=[8,7,6,5,4], m=2, q=2` resulta em M1 com identidades [1,4,5], carga 17; M2 com [2,3], carga 13; makespan 17 e LB 15.
- RR-CA02: para a mesma instância, q=n resulta em cargas [18,12], preservando a distribuição circular iniciada em M1.
- RR-CA03: q=1 equivale, a cada tarefa, à escolha do processador menos carregado, com desempate pelo menor índice.
- RR-CA04: no exemplo de RR-CA01, o terceiro ciclo contém uma tarefa e o empate anterior faz esse ciclo começar em M1.
- RR-CA05: com m=1, makespan é a soma; com m>n, processadores vazios permanecem no resultado.
- RR-CA06: q>m e n não múltiplo de q funcionam; repetições da execução e versões C/Python retornam a mesma atribuição, sem alterar a entrada.

<a id="exato"></a>

## 6. Backtracking com Branch and Bound em Python e C

**Estado:** Implementado; validações anteriores registradas em 02/12/2026.

### Problema e objetivo

Encontrar e comprovar uma atribuição de makespan mínimo, usando uma incumbente viável e podas seguras, mantendo equivalência entre C e Python.

### Requisitos

- BB-R01: construir e guardar uma incumbente completa pelo RR-IA sobre a entrada original; usar q=1 por padrão, permitindo informar outro q válido.
- BB-R02: ordenar uma cópia das tarefas por duração decrescente, com desempate pela identidade crescente, preservando o vínculo com a entrada.
- BB-R03: explorar recursivamente a próxima tarefa em processadores por índice crescente; desfazer corretamente carga e atribuição ao retornar.
- BB-R04: no estado parcial, usar `LB_parcial = max(max(cargas), ceil((sum(cargas)+R)/m), maior_restante)`; no estado completo, maior_restante vale zero.
- BB-R05: podar quando LB_parcial for maior ou igual ao makespan incumbente. Evitar alternativas simétricas com cargas iguais no início da mesma decisão, testando apenas o primeiro índice de cada carga.
- BB-R06: guardar cópia independente da melhor solução apenas em melhoria estrita; nunca perder a incumbente por mutação da recursão.
- BB-R07: retornar `otimo` após busca completa ou quando uma solução atingir o LB global. Uma prova pelo LB pode encerrar a busca antecipadamente.
- BB-R08: aceitar limite de tempo opcional positivo. Contabilizar preparação e busca; checar o prazo cooperativamente na preparação quando possível e durante a recursão. O limite não é garantia de interrupção em um instante exato.
- BB-R09: se o prazo terminar sem prova, retornar `tempo_limite` e a melhor solução viável disponível; nunca marcar como ótima. Se ainda não houver solução, informar ausência de incumbente.
- BB-R10: tratar limite de recursão ou recursos como execução incompleta, sem alegar optimalidade. A profundidade é configurável, positiva e tem padrão 256 tarefas atribuídas; a proteção é aplicada quando for necessário expandir além desse teto. Não elevar automaticamente o limite de recursão do Python. Valores maiores em C exigem avaliar a pilha disponível.
- BB-R11: C e Python devem seguir a mesma política determinística; para a mesma entrada e q, execuções concluídas devem produzir a mesma atribuição e makespan. Execuções interrompidas podem diferir.
- BB-R12: documentar o crescimento exponencial no pior caso, distinguindo número de atribuições de custos adicionais de cada estado.

### Interfaces implementadas

- Python: `branch_bound(instancia, q=1, limite_segundos=None, limite_profundidade=256) -> Resultado`, em `Python/branch_bound/branch_bound.py`.
- C: `Erro branch_bound(const Instancia *instancia, const OpcoesBranchBound *opcoes, Resultado *saida)`, em `C/branch_bound/branch_bound.c/.h`. `opcoes_branch_bound_padrao()` fornece q=1, prazo 0 e profundidade 256; opções nulas também usam os padrões.
- O prazo em Python usa `None` para ausência de limite; em C usa zero. Prazos informados são finitos e positivos. O tempo inclui preparação e busca, com checagens entre etapas, nos estados da busca, após melhorias e antes de registrar a prova final. O RR-IA e a ordenação não são interrompidos internamente.
- O prazo vencido no ponto de controle prevalece sobre o registro da prova. Uma solução melhor já copiada permanece disponível, mesmo se o retorno for `tempo_limite`.
- C retorna `SUCESSO` tanto para ótimo quanto para timeout, diferenciados pela situação. Recursos insuficientes retornam `LIMITE_RECURSOS`, podendo preservar uma incumbente. Conferir código, situação e `possui_solucao`; liberar o resultado mesmo quando houver retorno parcial.
- Python mantém erros de entrada como `ValueError` e converte falhas tratadas de memória, recursão ou relógio em resultado `limite_recursos`. Sem incumbente, atribuições, cargas e makespan são `None`; em C, `possui_solucao` é zero.
- As atribuições retornadas mantêm identidades crescentes dentro de cada processador. O relógio C atual usa `QueryPerformanceCounter`, disponível no Windows; nos testes, um módulo substituto simula o tempo sem esperas reais.

### Funcionamento da busca e preservação da solução

O exato recebe a instância original e constrói a incumbente com o RR-IA. `q` altera essa solução inicial; não altera a regra da busca e não divide tarefas. Se a incumbente atingir o LB e o prazo permitir registrar a prova, a execução pode terminar antes de ordenar ou expandir estados.

Quando necessário, a cópia ordenada guarda duração e identidade original. O estado da recursão contém a próxima tarefa, cargas parciais e destinos temporários. A busca testa processadores em ordem crescente. Depois de explorar uma escolha, restaura a carga anterior e desfaz o destino antes de testar a próxima.

Como `sum(cargas) + R` é a soma original, a parcela da média do limite parcial pode ser calculada uma vez. A cópia ordenada permite obter a maior tarefa restante. Se `LB_parcial >= makespan_incumbente`, nenhuma melhoria estrita é possível naquele ramo. Processadores com cargas iguais no início da decisão são simétricos; somente o primeiro índice de cada carga precisa ser testado.

Ao completar uma distribuição melhor, construir primeiro uma cópia independente e só depois substituir a incumbente. Se faltar memória durante essa cópia, conservar a solução anterior. As identidades retornadas ficam crescentes dentro de cada processador; não são posições na lista ordenada.

```mermaid
flowchart TD
    A["Calcular LB e obter incumbente RR-IA"] --> B{"Prazo venceu no controle?"}
    B -->|Sim| T["Preservar solução disponível e retornar tempo_limite"]
    B -->|Não| C{"Incumbente atinge LB?"}
    C -->|Sim| O["Retornar otimo"]
    C -->|Não| D["Ordenar cópia e buscar melhorias com podas"]
    D --> E{"Houve interrupção?"}
    E -->|Sim| I["Retornar situação incompleta e eventual incumbente"]
    E -->|Não| F{"Prazo venceu no controle final?"}
    F -->|Sim| T
    F -->|Não| O
```

Na entrada `[8,7,6,5,4]`, a incumbente de q=1 tem makespan 17. A busca encontra `[[1,2],[3,4,5]]`, cargas `[15,15]` e ótimo 15. Já `[3,3,3]`, `m=2`, exige comprovação por esgotamento dos ramos relevantes: o ótimo é 6, superior ao LB 5.

### Prazo, recursos e custo

Checar o prazo entre etapas, nos estados, após copiar melhorias e antes da prova final. Um prazo vencido no ponto de controle prevalece sobre registrar `otimo`, inclusive quando a solução copiada já atinge o LB. A CLI pode reconhecer essa igualdade como prova matemática mantendo `status=tempo_limite` e código 3.

A profundidade conta tarefas atribuídas, não estados visitados. O teto é aplicado quando for necessário expandir além dele; atingir LB antes da expansão pode concluir mesmo com `n` maior que o teto. Python não aumenta seu limite global de recursão. Uma falha tratada de relógio, memória ou recursão leva a `limite_recursos` com eventual incumbente preservada. Se uma falha impedir até calcular LB na API, o campo interno pode permanecer zero; esse zero não é um limite matemático válido. A CLI recalcula o LB antes do algoritmo e exige um valor válido ao publicar JSON.

Sem podas, há até `m^n` atribuições e estados intermediários adicionais. Cada estado tem custos próprios: máximo das cargas, comparação de simetria de até O(m²) por expansão na implementação simples e cópia O(n+m) em melhorias. Há ainda preparação, incumbente e ordenação. As estruturas ocupam O(n+m), com pilha proporcional à profundidade explorada. Não apresentar `m^n` como se todos esses custos fossem constantes.

### Fora do escopo

Paralelização, solver externo, programação inteira e garantia de resolver instâncias grandes em tempo limitado.

### Critérios de aceitação

- BB-CA01: `p=[8,7,6,5,4], m=2` retorna makespan ótimo 15 com solução válida.
- BB-CA02: `p=[3,3,3], m=2` retorna ótimo 6, embora LB seja 5, confirmando que LB não é sempre atingível.
- BB-CA03: m=1 retorna a soma; m>=n retorna a maior duração, com cada tarefa atribuída uma vez.
- BB-CA04: pequenos casos são comparados a enumeração exaustiva independente, concordando no ótimo mesmo com durações repetidas.
- BB-CA05: `p=[2,8,4], m=2` retorna ótimo 8, mantendo a identidade original da tarefa de duração 8 e sem alterar a entrada.
- BB-CA06: limite interrompido preserva situação incompleta e eventual incumbente válida; prova obtida antes do prazo retorna ótimo.
- BB-CA07: C/Python concordam nas execuções concluídas; podas por limite e simetria não eliminam soluções melhores.

<a id="cli"></a>

## 7. Execução pela linha de comando

**Estado:** Implementado; validações anteriores registradas em 02/12/2026.

### Problema e objetivo

Permitir executar cada algoritmo nas duas linguagens com a mesma instância e configuração, separando entrada, cálculo e apresentação. A interface proposta também serve à automação dos experimentos.

### Requisitos

- CLI-R01: disponibilizar `Python/main.py` e um executável compilado de `C/main.c`.
- CLI-R02: aceitar `--entrada CAMINHO`, `--algoritmo rr-ia|exato`, `--quantum Q`, `--limite-segundos T` e `--help`.
- CLI-R03: exigir entrada e algoritmo; exigir quantum para RR-IA. No exato, quantum é opcional, com padrão 1 para a incumbente.
- CLI-R04: aceitar limite positivo somente no exato; rejeitar opções desconhecidas, valores ausentes, quantuns inválidos e limite no RR-IA com mensagem clara.
- CLI-R05: produzir em stdout um único objeto JSON por execução válida, sem mensagens de progresso misturadas. Apresentar ajuda em texto e diagnósticos em stderr.
- CLI-R06: o JSON deve conter `algoritmo`, `status`, `n`, `m`, `q`, `atribuicoes`, `cargas`, `makespan`, `limite_inferior`, `tempo_segundos` e `otimo_comprovado`.
- CLI-R07: atribuições são listas de identidades por processador em ordem M1...Mm. Se não houver solução viável por interrupção, usar null em atribuições, cargas e makespan; nunca inventar uma solução.
- CLI-R08: usar situações da seção 4. Saídas: código 0 para conclusão normal; 2 para uso ou entrada inválidos; 3 para tempo limite; 4 para recursos insuficientes; 1 para falha inesperada. Interrupções após entrada válida podem retornar JSON mesmo com código não zero.
- CLI-R09: medir somente algoritmo e preparação interna, incluindo RR-IA inicial e ordenação no exato. Excluir leitura, validação da entrada, impressão, inicialização do processo e validação final do resultado.
- CLI-R10: RR-IA pode informar `otimo_comprovado=true` se atingir o LB, mantendo status `concluido`. Fora dessa prova, não presumir optimalidade.
- CLI-R11: documentar compilação em C11, compilador testado e comandos compatíveis com o ambiente do projeto; tratar caminhos com espaços.

### Contrato público implementado — JSON v1

- Entradas: `python Python/main.py`, `python -m Python.main` e `build/escalonamento.exe`. Para executar a partir de outro diretório, informar caminhos absolutos para o programa e para o arquivo de entrada.
- Opções aceitam `--opcao valor` ou `--opcao=valor`, em qualquer ordem, sem abreviações. A última ocorrência de uma opção com valor prevalece. A ajuda dispensa os argumentos de execução, mas opções desconhecidas ou sem valor continuam sendo erros sintáticos.
- O prazo aceita notação decimal e científica, com ponto como separador, sendo positivo e finito. O exato usa a profundidade padrão 256 da seção 6; esta interface expõe os argumentos de CLI-R02.
- JSON v1 contém exatamente os 11 campos de CLI-R06. A versão é documentada aqui, sem campo adicional no objeto. `tempo_segundos` é um número finito não negativo; resultados sem incumbente têm `atribuicoes`, `cargas` e `makespan` nulos.
- `otimo_comprovado` é verdadeiro quando o exato retorna `otimo` ou quando uma solução viável atinge o LB. A igualdade ao LB é uma prova independente da situação de execução; um timeout pode manter sua situação e ainda ter essa prova matemática.
- Leitura, validação inicial, conferência final e serialização ficam fora do cronômetro. Verificações defensivas internas dos algoritmos integram o custo da chamada pública e sua preparação.
- Erros de entrada saem com código 2 e sem JSON. Timeout ou recurso durante o cálculo podem sair com JSON e códigos 3 ou 4. Falhas que impeçam medir, conferir ou publicar o resultado produzem diagnóstico e não publicam um resultado não verificado.
- A saída de ajuda é texto em stdout. Diagnósticos são escritos em stderr. As medições podem variar entre linguagens e execuções, sem alterar os demais campos equivalentes.

### Esquema de saída e exemplos de uso

O contrato JSON v1 tem exatamente os campos abaixo, sem campo extra de versão:

| Campo | Tipo e significado |
| --- | --- |
| `algoritmo` | Texto `rr-ia` ou `exato` |
| `status` | Texto `concluido`, `otimo`, `tempo_limite` ou `limite_recursos` |
| `n`, `m`, `q` | Inteiros positivos da configuração executada |
| `atribuicoes` | Lista de `m` listas de identidades; `null` sem incumbente |
| `cargas` | Lista de `m` inteiros não negativos; `null` sem incumbente |
| `makespan` | Inteiro positivo de uma solução completa; `null` sem incumbente |
| `limite_inferior` | Inteiro positivo recalculado para a entrada |
| `tempo_segundos` | Número finito não negativo, em segundos |
| `otimo_comprovado` | Booleano: exato com status ótimo ou solução viável igual ao LB |

Exemplo estrutural para RR-IA q=2; o tempo zero abaixo é apenas ilustrativo, não uma medição:

```json
{"algoritmo":"rr-ia","status":"concluido","n":5,"m":2,"q":2,"atribuicoes":[[1,4,5],[2,3]],"cargas":[17,13],"makespan":17,"limite_inferior":15,"tempo_segundos":0.0,"otimo_comprovado":false}
```

| Código da aplicação | Significado |
| --- | --- |
| 0 | Conclusão normal ou ajuda |
| 1 | Falha inesperada ou resultado rejeitado |
| 2 | Uso, argumento, arquivo ou entrada inválidos |
| 3 | Tempo limite; pode haver JSON com solução ou sem incumbente |
| 4 | Recursos insuficientes; pode haver JSON com solução ou sem incumbente |

Campos de solução são todos preenchidos ou todos nulos. O consumidor deve conferir código, status e presença de solução; código não zero por interrupção não torna automaticamente o JSON inválido. Se a falha impedir medição, conferência ou publicação, a aplicação pode emitir apenas diagnóstico, sem resultado não verificado.

Comandos já disponíveis, a partir da raiz:

```powershell
python Python/main.py --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2
python -m Python.main --entrada testes/casos/exemplo.txt --algoritmo exato --limite-segundos 30
python -m Python.main --help
New-Item -ItemType Directory -Path build -Force | Out-Null
gcc -std=c11 -Wall -Wextra -Wpedantic -Wconversion -Werror C/main.c C/utils/utils.c C/rr_adaptativo/rr_adaptativo.c C/branch_bound/branch_bound.c C/relogio/relogio.c -o build/escalonamento.exe
./build/escalonamento.exe --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2
./build/escalonamento.exe --entrada testes/casos/exemplo.txt --algoritmo exato --limite-segundos 30
```

Só executar o binário depois de uma compilação bem-sucedida. Caminhos com espaços devem ser colocados entre aspas. Python requer versão 3.10 ou superior; C requer GCC com C11 e o backend atual Windows. Os módulos e testes existentes usam apenas bibliotecas padrão; não é necessário instalar pacotes com `pip`.

O cronômetro envolve somente a chamada pública ao algoritmo, incluindo suas validações defensivas e preparação interna. No exato, inclui RR-IA e ordenação. Leitura, validação inicial da CLI, conferência final, serialização, impressão e criação do processo ficam fora. O prazo interno do exato e a duração publicada pela CLI têm esse propósito relacionado, mas são controles distintos; não comparar tempos como se fossem idênticos entre execuções.

### Fora do escopo

Menu interativo, API, interface web, instalação global e execução dos dois algoritmos em uma única chamada.

### Critérios de aceitação

- CLI-CA01: comandos equivalentes C/Python retornam JSON parseável, com os mesmos campos e resultados para RR-IA.
- CLI-CA02: exato sem quantum usa q=1; RR-IA sem quantum falha com código 2.
- CLI-CA03: ajuda explica quantum como quantidade de tarefas e apresenta exemplos de ambos os algoritmos.
- CLI-CA04: entrada inválida não produz falso resultado; opções inválidas e arquivo ausente retornam erro claro.
- CLI-CA05: tempo limite retorna código 3 e situação correspondente; uma execução exata comprovada retorna código 0, status ótimo e prova verdadeira.
- CLI-CA06: ao executar com caminho contendo espaços, a instância correta é lida; logs não contaminam o JSON.

<a id="validacao"></a>

## 8. Validação integrada e equivalência entre linguagens

**Estado:** Implementado e validado: comando único, matriz e testes de erros e interrupções.

### Problema e objetivo

Resultados aparentemente próximos podem esconder diferenças de desempate, identidade ou poda. Criar uma rotina reproduzível que confira a correção e equivalência das quatro implementações, complementando os testes de cada funcionalidade.

### Requisitos

- VAL-R01: executar os mesmos arquivos e configurações contra C e Python, comparando dados estruturados.
- VAL-R02: recalcular cargas e makespan a partir das identidades e durações originais, independentemente do resultado informado.
- VAL-R03: no RR-IA, exigir identidade de atribuições, cargas e makespan; no exato concluído, exigir o mesmo com as políticas determinísticas aprovadas.
- VAL-R04: comparar o exato com enumeração exaustiva independente em casos pequenos, usando makespan como critério do oráculo.
- VAL-R05: não exigir que RR-IA encontre o ótimo. Exigir solução válida e makespan maior ou igual ao ótimo conhecido.
- VAL-R06: cobrir q=1, q=n, q>m, ciclo incompleto, empates, durações repetidas, m=1 e m>n.
- VAL-R07: cobrir entradas inválidas, fronteira numérica, preservação da entrada nos módulos e situações de interrupção.
- VAL-R08: incluir casos pequenos gerados com semente fixa; informar instância, q, linguagem e divergência quando houver falha.
- VAL-R09: retornar falha no comando de validação se qualquer verificação obrigatória falhar ou não puder ser executada. Distinguir falha de teste de compilador indisponível.
- VAL-R10: comparar interrupções pela correção do contrato e viabilidade, sem exigir a mesma incumbente ou instante de parada nas duas linguagens.

### Fora do escopo

Benchmark de desempenho, grande volume de testes aleatórios e prova matemática automática do algoritmo.

### Critérios de aceitação

- VAL-CA01: uma execução documentada compila C e testa as quatro implementações, encerrando com sucesso apenas quando todas as verificações obrigatórias passam.
- VAL-CA02: um resultado adulterado com tarefa repetida, carga falsa ou makespan falso é rejeitado.
- VAL-CA03: o exato coincide com o oráculo em todos os casos pequenos selecionados.
- VAL-CA04: RR-IA retorna 17 no exemplo de q=2, sem ser reprovado por não retornar o ótimo 15.
- VAL-CA05: casos com durações iguais e entrada fora de ordem detectam perda de identidade ou divergência de desempate.
- VAL-CA06: erros de entrada e limites são reportados corretamente, com diagnóstico suficiente para repetir a falha.

### Plano técnico detalhado da validação integrada

#### Objetivo e ponto de partida

Consolidar a verificação de RR-IA e Branch and Bound em C e Python, usando as CLIs da seção 7 e as mesmas instâncias em cada comparação.

A base existente possui 102 testes nos registros anteriores à consolidação. Já existem oráculo exaustivo, exemplos esperados, comparação entre linguagens e controles de falha. A nova funcionalidade deve aproveitar essa base e acrescentar uma validação independente dos resultados publicados pelas quatro implementações.

A aprovação do algoritmo exato será pelo ótimo do oráculo e pela validade da atribuição. O RR-IA será tratado como heurística: pode ter makespan superior ao ótimo sem reprovar a validação.

#### Estrutura prevista

Usar apenas a biblioteca padrão e manter o suporte em `testes/`:

| Arquivo | Trabalho previsto |
| --- | --- |
| `testes/validar.py` | Entrada única, verificação do GCC, execução da suíte e resumo final. |
| `testes/auxiliares/compilacao.py` | Reaproveitar a compilação das CLIs C de produção e controlada hoje existente em test_cli.py. |
| `testes/oraculo.py` | Extrair a enumeração exaustiva e o gerador pequeno já existentes em test_branch_bound.py. |
| `testes/controle_cli_python.py` | Compartilhar o relógio Python de testes e executar a CLI real com relógio controlado, em processo separado. |
| `testes/integracao/test_validacao_integrada.py` | Conferência independente, matriz das quatro implementações, adulterações e testes do comando de validação. |

Atualizar os testes existentes apenas para importar o suporte extraído, preservando seu comportamento e a execução isolada por módulo. Não criar um framework de compilação ou alterar os algoritmos.

A classe de integração compilará suas dependências no próprio setup, sem depender da ordem de descoberta dos testes ou de executáveis deixados por uma execução anterior.

#### Comando previsto e resultado

Após a implementação, executar na raiz:

```powershell
python -m testes.validar
```

**Esse comando está implementado e validado.** A opção `--saida-json CAMINHO` registra as contagens realmente obtidas.

A entrada deve localizar o GCC, verificar que ele pode ser executado, descobrir os testes e executar a suíte completa, incluindo os testes antigos e os novos. A compilação usará `-std=c11 -Wall -Wextra -Wpedantic -Wconversion -Werror`.

| Código do validador | Significado |
| --- | --- |
| 0 | Todos os testes obrigatórios executados e aprovados. |
| 1 | Falha de teste, erro, falha de compilação ou falha esperada registrada como tal. |
| 2 | GCC ausente ou impossível de executar. |
| 3 | Validação incompleta: nenhum teste executado ou teste obrigatório ignorado, sem outra falha já registrada. |

Falhas e erros prevalecem sobre a situação de incompletude. Um executável antigo nunca substitui uma compilação obrigatória que falhou.

Esses códigos pertencem ao validador. Os códigos 2, 3 e 4 retornados pelas CLIs em casos de erro ou interrupção previstos podem representar um teste aprovado quando o contrato esperado for respeitado.

O resumo deve informar testes executados, falhas, erros e verificações ignoradas, com diagnóstico distinto para falta de compilador. O sucesso depende de haver testes executados, sem falhas, erros, falhas esperadas ou testes obrigatórios ignorados.

#### Conferência independente dos resultados

Para cada execução, conferir o código de saída, stdout, stderr e JSON v1. O verificador de integração não chamará `validar_solucao` ou `calcular_limite_inferior` da produção para decidir se o resultado está correto.

Ele deve:

1. Conferir os 11 campos do esquema, seus tipos e a correspondência de algoritmo, n, m e q com a entrada original.
2. Exigir inteiros nos dados discretos, rejeitando booleanos ou valores fracionários usados como identidades, cargas ou quantidades.
3. Recalcular o LB com aritmética inteira a partir das durações originais.
4. Conferir o número de processadores e a presença de cada identidade uma única vez.
5. Recalcular cargas e makespan, sem confiar nos valores publicados.
6. Conferir situação, código de saída e a regra de `otimo_comprovado` da seção 7, incluindo prova independente por igualdade ao LB.
7. Aceitar campos de solução nulos somente nos contextos de interrupção que permitam ausência de incumbente.
8. Exigir tempo finito e não negativo, sem compará-lo entre linguagens.

Nas execuções normais, comparar todos os campos semânticos entre C e Python, excluindo somente `tempo_segundos`. RR-IA deve retornar `concluido`; o exato deve retornar `otimo` nas instâncias pequenas concluídas.

Cada instância será gravada uma vez para os quatro programas. Conferir seu conteúdo antes e depois das execuções. Os testes de preservação dos objetos de entrada nos módulos continuarão na regressão existente.

#### Matriz de casos

##### Casos gerados

Reutilizar a geração atual com semente 42: uma instância por combinação de n de 1 a 7 e m de 1 a 3, com durações de 1 a 9.

Testar todos os quantuns de 1 até n. São **21 instâncias e 84 configurações** de instância/quantum. Calcular o ótimo uma vez por instância, reutilizando-o entre quantuns e linguagens.

##### Casos manuais

| Durações | m | Quantuns | Finalidade |
| --- | --- | --- | --- |
| [8,7,6,5,4] | 2 | 1, 2, 5 | Exemplo principal, q=n e ciclo incompleto. |
| [8,7,6,5,4,3,2] | 2 | 3 | q>m com vários ciclos e último bloco incompleto. |
| [3,3,3] | 2 | 1, 2, 3 | Durações repetidas e LB não atingível. |
| [4,5,6,7,8] | 2 | 1, 2, 5 | Identidades após ordenação interna do exato. |
| [3,3,3,3,3] | 3 | 2 | Empate entre mínimos que não são M1. |
| [8,7,6,5,4] | 1 | 1, 2, 5 | Um processador e makespan igual à soma. |
| [8,7] | 4 | 1, 2 | Processadores vazios e m>n. |
| [7] | 1 | 1 | Uma tarefa. |
| [2^63-11,5,5] | 2 | 1, 3 | Soma no limite de 64 bits e preparação do exato. |

São **19 configurações manuais**. A matriz normal terá **103 configurações**, cada uma executada nas quatro implementações: **412 chamadas às CLIs**, além dos testes de erro e interrupção.

O oráculo enumera todas as atribuições sem ordenar tarefas e sem usar as podas da produção. Comparar seu makespan com o do exato; não exigir a mesma distribuição escolhida pelo oráculo.

Para o RR-IA, exigir solução viável e makespan maior ou igual ao ótimo. Confirmar explicitamente que o exemplo com q=2 é aceito com makespan 17, embora o ótimo seja 15.

#### Erros, adulterações e interrupções

- Usar os casos inválidos do manifesto existente, incluindo arquivo ausente, para verificar as quatro combinações de linguagem e algoritmo.
- Reaproveitar os controles C da seção 7. Para Python, compartilhar um relógio simulado entre a interface e o Branch and Bound no processo de teste, executando as funções reais.
- Testar timeout com e sem incumbente, recursos, fronteira numérica e falhas já cobertas pelas partes já implementadas.
- Julgar interrupções pelo contrato e pela viabilidade de cada solução disponível, sem exigir o mesmo tempo, distribuição ou incumbente em C e Python.
- Aceitar duas soluções interrompidas diferentes quando ambas forem válidas. Respeitar a possibilidade de prova por LB mesmo com situação de timeout.
- Adulterar identidades, cargas, makespan, LB, metadados e prova declarada. Incluir identidades repetidas com durações iguais, para que a soma não esconda o erro.
- Confirmar que uma divergência ou um resultado inválido faz a validação falhar.
- Testar o comando com minissuítes locais de sucesso, falha, erro e teste ignorado; simular falta do compilador. Evitar chamar a suíte completa recursivamente dentro desses testes.

Falhas devem informar identificador da instância, linguagem, algoritmo, n, m, q, código de saída e diferença encontrada, incluindo stdout/stderr relevantes.

Preservar uma cópia da instância que falhou em `build/validacao/falhas/` e fornecer comando de reprodução compatível com PowerShell. Executar subprocessos por lista de argumentos, sem montar texto para execução por shell.

#### Ordem de execução das tarefas

| Etapa | Tarefas | Resultado esperado |
| --- | --- | --- |
| 1. Consolidar suporte e casos | VAL-T01 | Inventário atual e extração de oráculo, relógio e compilação sem alterar a lógica dos testes existentes. |
| 2. Criar entrada e compilação | VAL-T02 | Comando único, detecção do GCC e compilação obrigatória. |
| 3. Executar e conferir as quatro implementações | VAL-T03–VAL-T05 | JSON validado independentemente e comparação determinística. |
| 4. Aplicar matriz e oráculo | VAL-T06–VAL-T07 | 103 configurações normais, exato ótimo e RR-IA tratado como heurística. |
| 5. Exercitar falhas e interrupções | VAL-T08–VAL-T09 | Adulterações rejeitadas, entradas preservadas e interrupções corretamente classificadas. |
| 6. Testar o próprio validador | VAL-T10 | Códigos e resumo corretos, inclusive com GCC indisponível ou testes ignorados. |
| 7. Executar e documentar | VAL-T11 | Suíte completa aprovada e evidências reais registradas. |

#### Aceitação e documentação

- **VAL-CA01:** o comando compila C, executa as quatro implementações e não informa sucesso com falhas ou verificações omitidas.
- **VAL-CA02:** identidades repetidas e valores adulterados são detectados pelo verificador independente.
- **VAL-CA03:** todos os exatos selecionados coincidem com o ótimo do oráculo.
- **VAL-CA04:** RR-IA de makespan 17 no exemplo é aceito como heurística válida.
- **VAL-CA05:** durações repetidas, ordem original e desempates têm cobertura.
- **VAL-CA06:** erros e limites possuem classificação e diagnóstico reproduzível.

Ao implementar, registrar resultados efetivos nesta spec, atualizar o README e o guia de testes e concluir as tarefas apenas após a execução. Registrar nesta spec as extrações que afetarem testes de outras partes do projeto.

Permanecem fora do escopo benchmarks, instâncias experimentais grandes, ajustes dos algoritmos e novas opções da CLI de produção. O ambiente C continua sendo o Windows com o backend de relógio atual.

<a id="dados"></a>

## 9. Instâncias experimentais reproduzíveis

**Estado:** o gerador, 81 instâncias de desempenho e quatro casos manuais estão em `data/`. A geração e a conferência do manifesto foram revalidadas nesta reestruturação.

### Requisitos

- DAD-R01: usar exatamente as mesmas entradas nas quatro implementações; cada instância deve ter identificador, família, número de tarefas `n`, número de processadores `m` e conteúdo verificável.
- DAD-R02: manter as famílias `proximas`, `dispersas` e `dominante`, casos de correção separados e geração determinística com semente registrada.
- DAD-R03: guardar os arquivos de entrada em `data/`, preservando o formato compartilhado descrito na seção 4.
- DAD-R04: manter `manifesto.csv`: o coletor e o analisador usam seus identificadores, metadados e SHA-256 para conferir integridade e parear comparações. O manifesto dos casos de teste tem outra função e também permanece.
- DAD-R05: registrar versão, semente e regra de geração no código, manifesto ou documentação, sem arquivo `geracao.json`. Registrar versão do Python e hash do gerador em cada rodada, preservando a capacidade de reproduzir e conferir os arquivos.

### Conjunto atual

Há 81 combinações de `n` em {6, 10, 14, 20, 40, 80, 200, 500, 1000}, `m` em {2, 4, 8} e três famílias. Os quatro casos manuais ficam separados. As classes de tamanho apenas organizam os dados; não predizem a dificuldade do exato.

### Critérios de aceitação

- DAD-CA01: todas as entradas são válidas e têm checksum igual ao manifesto.
- DAD-CA02: a regeneração com a mesma configuração reproduz os arquivos.
- DAD-CA03: C e Python recebem o mesmo arquivo e os mesmos parâmetros.
- DAD-CA04: alteração de entrada é detectada antes da coleta.

<a id="experimentos"></a>

## 10. Experimentos e coleta

**Estado:** coletor adaptado à nova estrutura; duas rodadas foram concluídas e analisadas, com 36 e 108 amostras válidas. A matriz ampla não foi repetida.

### Requisitos

- EXP-R01: executar sequencialmente os quatro programas sobre os mesmos arquivos e registrar ambiente, versões, compilação, parâmetros, ordem e repetição.
- EXP-R02: testar RR-IA com quantuns válidos distintos de `{1, 2, floor(n/2), n-1, n}`; o exato usa incumbente RR-IA com `q=1` e inclui esse custo no tempo medido.
- EXP-R03: permitir configurar repetições e prazo por busca; os valores de referência são cinco repetições e 30 segundos, sem executar instâncias grandes sem limite por padrão.
- EXP-R04: guardar dados brutos e diagnósticos por rodada em `output/`, sem sobrescrever rodadas nem transformar falhas em resultados válidos.
- EXP-R05: registrar por amostra identificador e checksum, `n`, `m`, família, algoritmo, linguagem, quantum, repetição, tempo, estado, makespan, LB, prova de ótimo e eventual falha.
- EXP-R06: verificar a solução antes de aceitá-la. O ótimo só é conhecido quando há prova pela busca concluída ou igualdade válida ao LB. Sem ótimo provado, o desvio ao ótimo fica ausente.
- EXP-R07: calcular mediana de tempo **somente das execuções concluídas** para a mesma configuração. Contar separadamente conclusão, tempo limite, limite de recursos e falha externa. Se não houver conclusão, a mediana fica ausente.
- EXP-R08: preservar valores ausentes como ausentes, inclusive makespan sem solução e tempo sem conclusão. Uma incumbente de busca interrompida pode ser exibida como solução viável, identificada como não comprovadamente ótima.

### Métricas

`desvio_lb = makespan - LB`. Com ótimo comprovado para a mesma entrada, `desvio_otimo_percentual = 100 × (makespan - otimo) / otimo`. LB pode ser inalcançável; não usá-lo como sinônimo de ótimo. As métricas são calculadas apenas quando os valores necessários existem.

### Critérios de aceitação

- EXP-CA01: a rodada pequena gera dados brutos, configuração, ambiente e diagnósticos conferíveis.
- EXP-CA02: os pares comparados têm mesma entrada e parâmetros equivalentes.
- EXP-CA03: `[1, 3, 2, 5, 4]` entre conclusões produz mediana 3; interrupções são contadas à parte.
- EXP-CA04: ótimo desconhecido, timeout e falha não aparecem como zero ou como prova de ótimo.
- EXP-CA05: uma amostra inválida ou com checksum divergente é rejeitada.

<a id="analise"></a>

## 11. Gráficos e interpretação

**Estado:** os quatro grupos abaixo foram revistos nas duas rodadas disponíveis. O ensaio com apenas `n=6` tem quatro figuras; a rodada com `n=6, 10, 14` tem oito. Painéis representativos foram inspecionados visualmente.

### Perguntas e saída

Apresentar primeiro a comparação entre algoritmos, com a linguagem fixa, e depois a comparação entre linguagens, com o algoritmo fixo. Usar exatamente quatro pastas de comparação dentro de `output/`:

```text
output/
  algoritmos_c/
  algoritmos_python/
  rr_ia_c_python/
  branch_bound_c_python/
```

Cada pasta conterá os gráficos da sua pergunta e **um Markdown simples para cada gráfico**, com o mesmo nome-base. Esse texto explica a pergunta, as entradas e parâmetros, o significado de eixos e séries, o resultado observado e suas limitações. Dados brutos, configuração e metadados de rodada também ficarão em `output/`, organizados por rodada, sem criar uma quinta pasta de comparação. Uma figura só é gerada quando houver dados válidos; ausências devem ser explicadas no Markdown.

### Requisitos

- ANA-R01: validar dados brutos e configurações antes de agregar, sem modificar os brutos.
- ANA-R02: identificar em cada painel ou em seu Markdown correspondente `n`, `m`, família, `q` quando aplicável, filtros, unidade de tempo, contagem de conclusões e interrupções.
- ANA-R03: em `algoritmos_c/` e `algoritmos_python/`, comparar RR-IA e Branch and Bound da **mesma linguagem**. Para tempo, usar linhas por quantidade de tarefas com tempo mediano, em escala logarítmica quando ajudar. Exigir pelo menos três tamanhos distintos por painel de família e `m`; na matriz principal, pelo menos cinco. Sinalizar buscas interrompidas e deixar ausente o tempo sem conclusão.
- ANA-R04: mostrar desvio percentual do RR-IA apenas para instâncias com ótimo comprovado. O gráfico de quantum é opcional. Não gerar os dois gráficos antigos de makespan nem gráficos duplicados de quantum. Mostrar a situação do Branch and Bound por `n` em barras empilhadas, separando conclusão, tempo limite, limite de recursos e falha externa; identificar o total real de execuções de cada barra.
- ANA-R05: em `rr_ia_c_python/` e `branch_bound_c_python/`, usar barras agrupadas C/Python com o algoritmo fixo, família, `m` e `q` iguais, tempo mediano no Y e pelo menos três tamanhos distintos por painel (cinco na matriz principal). Registrar contagens de conclusão e interrupção; não inferir efeito da linguagem de pares com estados ou parâmetros distintos.
- ANA-R06: não reunir as quatro implementações no mesmo gráfico ou painel. Cada painel responde uma pergunta e contém apenas as séries necessárias.
- ANA-R07: calcular desvio ao ótimo apenas com prova; mostrar valores ausentes como ausentes. As contagens de interrupção acompanham toda comparação de medianas.
- ANA-R08: registrar método, filtros, rodada e versões para regenerar as séries. Inspecionar legibilidade, escala, unidades, rótulos e correspondência dos Markdown com os gráficos.
- ANA-R09: inspecionar a seleção e a quantidade de instâncias de cada rodada antes de gerar; não unir rodadas nem modificar dados brutos ou registros originais. Uma rodada pequena pode gerar menos gráficos.

### Critérios de aceitação

- ANA-CA01: existem quatro pastas de comparação, cada gráfico tem Markdown correspondente e nenhum painel mistura as quatro implementações.
- ANA-CA02: cada par usa a mesma entrada e parâmetros equivalentes, com `m`, família e `q` identificados.
- ANA-CA03: as medianas e contagens conferem com os dados brutos; interrupções não entram na mediana.
- ANA-CA04: ótimo desconhecido e resultado interrompido são identificados; valores ausentes não viram zero.
- ANA-CA05: os gráficos são inspecionados visualmente e as séries são reproduzíveis a partir da rodada indicada.

<a id="documentacao"></a>

## 12. Documentação de desenvolvimento

**Estado:** README, fluxo, guia de testes e explicações dos gráficos atualizados. O gerador de materiais finais foi retirado. O roteiro Markdown em `Apresentacao/` reúne as quatro rodadas dispersas disponíveis para `m=2`, `4` e `8`.

- DOC-R01: manter `README.md` como guia de uso, estrutura, comandos disponíveis e limitações.
- DOC-R02: manter esta spec como referência única para algoritmo, contratos, testes, experimentos, plano e estado.
- DOC-R03: explicar cada gráfico no Markdown correspondente em `output/`, de modo direto e compreensível para iniciantes.
- DOC-R04: atualizar `fluxo.md` e demais explicações Markdown úteis quando caminhos ou funcionamento mudarem.
- DOC-R05: não gerar automaticamente relatório, PDF, slides ou apresentação como parte do fluxo de desenvolvimento. Os geradores e dependências exclusivas foram retirados. Um pedido explícito pode produzir um material Markdown pontual, baseado em dados disponíveis e identificado como tal.

**Critério de aceitação DOC-CA01:** os comandos e links documentados existem e funcionam; a documentação distingue claramente o que está implementado do que está planejado.

<a id="plano"></a>

## 13. Plano de reestruturação e acompanhamento

**Pedido em 06/12/2026:** reorganizar código, dados, scripts, testes e saídas para comparar algoritmos dentro da mesma linguagem e depois comparar linguagens dentro do mesmo algoritmo. A migração, duas rodadas curtas e a validação final foram executadas.

| Etapa | Trabalho e cuidados | Validação para concluir | Estado |
| --- | --- | --- | --- |
| R01 | Retirar a obrigação do relato, excluir o arquivo e atualizar a documentação. | Links e estado conferidos. | Concluída |
| R02 | Mover `dados/` para `data/`, manter o manifesto e retirar `geracao.json` preservando a receita. | Regeneração e testes de integridade aprovados. | Concluída |
| R03 | Organizar C e Python por módulo, com `main` na raiz de cada linguagem. | Compilação, imports e equivalência cobertos pela suíte completa. | Concluída |
| R04 | Organizar scripts e testes por função e atualizar caminhos e comandos. | Suíte completa: 117 testes aprovados, sem falhas ou testes ignorados. | Concluída |
| R05 | Retirar geradores de PDF e slides, dependência exclusiva e pastas antigas de relatório, histórico e resultados. | Arquivos antigos removidos; documentação Markdown útil preservada. | Concluída |
| R06 | Adaptar coleta e análise para `output/` e quatro pastas de comparação, com um Markdown por gráfico. | Duas rodadas: 144 amostras, 12 figuras e 12 Markdown após revisão; painéis representativos inspecionados. | Concluída |
| R07 | Executar rodada com diferentes valores de `n`, revisar interpretações e revalidar comandos e documentação. | Rodada de 108 amostras com `n=6, 10, 14`; revisão atual com 12 figuras nas duas rodadas. | Concluída para as rodadas curtas |
| R08 | Aplicar a revisão à matriz principal, rechecagem e materiais de apresentação quando os dados originais estiverem disponíveis. | Conferir configuração, CSVs e diagnósticos de cada rodada antes de regenerar; revisar referências sem misturar rodadas. | Pendente: esses dados não estão no projeto atual |

### Ordem e decisões

R02 a R04 foram executadas antes da análise em R06. O `manifesto.csv` experimental permanece porque garante identificação, pareamento e integridade. O arquivo `geracao.json` foi retirado após documentar a receita no guia de dados e registrar versão e hash do gerador na configuração da rodada. O manifesto dos casos de teste também permanece.

Os nomes das pastas de comparação usam ASCII para evitar diferenças de acentuação entre sistemas. Os títulos visíveis nos gráficos e Markdown podem usar português completo. Não há requisito de produzir todos os formatos de gráfico sugeridos se os dados não sustentarem a comparação; as perguntas e regras de interpretação da seção 11 são obrigatórias.

### Limitações atuais

O primeiro ensaio mede apenas `n=6`, `m=2`, três famílias e uma repetição. A segunda rodada mede `n=6, 10, 14`, `m=2`, apenas a família dispersa, três repetições e prazo de um segundo. Houve 144 conclusões nas duas rodadas, sem interrupção observada; as categorias de interrupção foram exercitadas nos testes, mas ainda precisam de observações reais em uma matriz maior. Essas rodadas não sustentam conclusões gerais de desempenho. A matriz completa de 81 instâncias e cinco repetições não foi repetida. Seus CSVs e os da rechecagem já não estão disponíveis no projeto atual; há apenas materiais antigos em `build/`, inclusive PDFs sem fontes de edição atuais. Esses materiais permanecem arquivados, sem receber gráficos de outras rodadas. A compatibilidade com outros sistemas além de Windows não foi validada nesta etapa.

### Validações executadas nesta reestruturação

- `python -m testes.validar --saida-json output/validacao.json`: 117 testes, zero falhas, zero erros e zero ignorados. Incluiu compilação C com avisos tratados como erros e conferência das CLIs.
- `python -m unittest testes.experimentos.test_experimentos -v`: oito testes aprovados após migrar dados, scripts e caminhos.
- `python -m scripts.coleta.executar_experimentos` com três entradas pequenas e uma repetição: 36 amostras válidas, sem falhas. Nova rodada com três tamanhos e três repetições: 108 amostras válidas, sem falhas.
- `python -m scripts.analise.analisar_resultados` nas duas rodadas: quatro figuras no ensaio de um tamanho e oito na rodada de três tamanhos, com 12 Markdown correspondentes. O painel de situação da segunda rodada mostra três execuções por tamanho e filtro, em cada linguagem. Os brutos foram reconferidos pelos hashes registrados.
- `python -m scripts.geracao.gerar_instancias --verificar`: 85 entradas conferidas. Compilação C do comando do README concluída sem avisos; exemplo executado em C e Python com makespan 17 no RR-IA e 15 no exato.
- Conferência dos links da documentação principal: nenhum destino local ausente. Conferência de pares PNG/Markdown: 24 imagens e nenhum Markdown ausente. Painéis representativos de tempo, makespan, quantum, conclusão e comparação entre linguagens foram abertos e inspecionados.
- Na revisão dos gráficos, `python -m testes.validar`: 119 testes aprovados, sem falhas, erros ou ignorados. As duas rodadas foram reanalisadas; 12 PNG têm Markdown correspondente, sem quantum, makespan ou tempo com um único `n`. Os quatro CSVs brutos conferem com os hashes de suas conclusões. O arquivo `output/validacao.json` continua sendo o registro da validação anterior de 117 testes.

### Revisão pontual da apresentação em 06/12/2026

Por solicitação do usuário, o roteiro do Problema 3 passou a mostrar somente os dois primeiros gráficos (tempo e desvio ao ótimo) em cada um dos seis recortes por linguagem e tamanho. Os painéis de situação continuam disponíveis em `output/` e as contagens permanecem descritas no texto do roteiro. Esta é uma escolha de apresentação; a regra de análise `ANA-R04` e os dados das rodadas não foram alterados.

Para esclarecer os valores ausentes nas tabelas das entradas grandes, foram executadas diretamente as CLIs do exato, uma vez por linguagem para cada arquivo disperso com `n=500` e `n=1000`, `m=2`, `q=1` e prazo de 1 segundo. C foi recompilado com GCC C11, `-O2`, avisos tratados como erros. As quatro chamadas retornaram código 4 e `limite_recursos`, com 500 ou 1000 tarefas atribuídas. Em C, os tempos observados foram 0,3651 ms e 0,5894 ms; em Python, 3,7879 ms e 5,0682 ms. Os makespans foram 12639 e 25500 nas duas linguagens, com limites inferiores 12636 e 25498. Nenhuma chamada comprovou o ótimo. A profundidade padrão de 256 tarefas explica a interrupção antes da prova; esses tempos pontuais não substituem as medianas de execuções concluídas definidas em `EXP-R07` e `ANA-CA03`.

### Consolidação do roteiro em 07/12/2026

Por pedido do usuário, a Parte 1 de `Apresentacao/apresentacao_problema3.md` passou a mostrar uma tabela com os nove tamanhos para cada `m=2`, `4` e `8`, seguida somente dos gráficos de tempo e desvio ao ótimo em C. A antiga seção de resultados principais em Python foi retirada. A Parte 2 compara C e Python dentro de cada algoritmo, com os nove tamanhos e os três valores de `m`. O script `scripts/analise/graficos.py` gera 12 PNGs consolidados e um Markdown explicativo por figura com `python -m scripts.analise.graficos --apresentacao output`. Os gráficos usam os resumos das quatro rodadas sem modificar os dados brutos; `q=1` e a família dispersa ficam fixos. Medianas usam só conclusões, ótimo e desvio exigem prova, e resultados ausentes permanecem ausentes. Cada valor de `m` utiliza arquivos de entrada próprios e as rodadas não foram coletadas simultaneamente.

A rodada `apresentacao_m4_m8` mediu os mesmos `n=6, 10, 14, 20, 40, 80, 200, 500, 1000` usados para `m=2`, agora com `m=4` e `m=8`: 18 instâncias, três repetições por configuração, `q` conforme o coletor e prazo de 1 segundo para o exato. Foram gravadas 648 amostras: 609 conclusões, 15 interrupções por prazo, 24 por limite de recursos e zero falhas externas. A análise registrou ótimo comprovado para 12 instâncias. O exato em Python com `m=8, n=20` atingiu o prazo nas três tentativas, enquanto C comprovou o ótimo nas três; em `m=8, n=40` e `80`, ambas as linguagens atingiram o prazo. Para `n=500` e `1000`, ambas atingiram o limite de recursos em `m=4` e `8`. Os resumos e gráficos foram gerados; por pedido explícito, nenhuma suíte de testes ou validação adicional foi executada nesta alteração. A inspeção dos artefatos continua sendo uma limitação desta entrega.

### Rechecagem dos limites em 07/12/2026

O usuário pediu investigar por que a busca exata não comprovava o ótimo em `n=500` e `1000`, aumentar os limites somente nesses casos e atualizar a apresentação se houvesse prova. O teto padrão da busca é 256 tarefas atribuídas (`BB-R10`). As 18 tentativas originais do exato nessas seis entradas, em C e Python, retornaram `limite_recursos` antes de completar a busca; os resultados tinham incumbentes viáveis, sem prova. O prazo original era de 1 segundo. Em outras configurações de `m=8`, `n=20`, `40` e `80`, houve `tempo_limite`, que é um tipo distinto de interrupção.

Foi feita uma rodada isolada `output/rodadas/rechecagem_profundidade/` para as seis entradas dispersas com `m=2`, `4`, `8` e `n=500`, `1000`: três repetições por linguagem e entrada, `q=1`, profundidade `n+1` e prazo de 10 segundos. Em Python, somente o processo experimental elevou explicitamente o limite de recursão do interpretador para comportar a profundidade solicitada; o padrão da API e das CLIs permanece em 256. Em C, uma chamada direta da API usou a mesma configuração. Foram obtidas **36 conclusões ótimas em 36 tentativas**, com `Cmax=LB` e solução conferida pelo verificador do projeto. Os ótimos, por `(m,n)`, são `(2,500)=12636`, `(2,1000)=25498`, `(4,500)=6336`, `(4,1000)=12654`, `(8,500)=3220` e `(8,1000)=6193`. O CSV individual registra entrada, checksum, parâmetros, status, makespan, LB e tempo. Os dados brutos originais não foram modificados.

O roteiro `Apresentacao/apresentacao_problema3.md` e os 12 gráficos consolidados passaram a mostrar as medianas da rechecagem para o exato somente em `n=500` e `1000`; as medianas do RR-IA e dos demais tamanhos continuam nas rodadas iniciais. Assim, a série da apresentação reúne protocolos coletados em momentos diferentes e com limites diferentes. Esta ressalva está registrada no roteiro e nos Markdown dos gráficos. O gerador `scripts/analise/graficos.py` lê as quatro rodadas iniciais e o CSV da rechecagem, exige três provas consistentes por configuração e não altera os CSVs originais. Por pedido explícito, a suíte de testes não foi executada nesta etapa; a validação efetiva consistiu nas 36 execuções com conferência das soluções e na geração dos gráficos. A inspeção visual das imagens segue pendente.

### Rechecagem do prazo para `m=8`, `n=40` e `80` em 07/12/2026

O usuário pediu verificar os dois tamanhos médios com `m=8` que não haviam obtido prova. A profundidade padrão de 256 tarefas é maior que ambos os tamanhos, portanto o limite original de 1 segundo foi a interrupção efetiva: as três tentativas por linguagem e tamanho retornaram `tempo_limite`, sem `limite_recursos`. As incumbentes originais foram 306 para `n=40`, com LB 305, e 514 para `n=80`, com LB 513.

A rodada isolada `output/rodadas/rechecagem_tempo_m8/` manteve `q=1` e profundidade 256 e aumentou o prazo. Em C, `n=40` retornou `tempo_limite` após tentativas de 10, 30 e 60 segundos, preservando makespan 306; o ótimo continua desconhecido. Em `n=80`, C retornou `tempo_limite` com prazo de 10 segundos e comprovou **ótimo 513 = LB** em 27,445403 segundos numa tentativa com prazo de 30 segundos. Em Python, uma tentativa por tamanho com prazo de 10 segundos também retornou `tempo_limite`, com makespans 306 e 514. As soluções devolvidas foram conferidas por `validar_solucao`. São tentativas pontuais, sem mediana de três conclusões. Os dados originais não foram alterados.

O roteiro e os gráficos consolidados foram atualizados para indicar o ótimo e o desvio de `m=8, n=80`, sem inventar um tempo mediano de conclusão nas execuções originais de C ou Python. O gráfico de tempo continua sem ponto do exato em `n=40` e `80`; o gráfico de desvio em C passa a incluir `n=80`. O gerador lê a prova isolada e confere o checksum da entrada. A suíte de testes não foi executada, conforme o pedido anterior do usuário; esta etapa foi validada pelas execuções pontuais, pela conferência das soluções e pela geração dos gráficos. Os gráficos consolidados de tempo e desvio em C para `m=8` foram inspecionados visualmente; os demais gráficos não foram reabertos nesta etapa.
