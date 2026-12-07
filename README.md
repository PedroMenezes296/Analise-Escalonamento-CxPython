# Escalonamento de tarefas em C e Python

Projeto de Problemas e Algoritmos de Pedro Menezes e Rodrigo Peraça Jr. Duas estratégias distribuem tarefas independentes entre processadores idênticos para reduzir o **makespan**, a maior carga de um processador:

- **RR-IA:** distribui tarefas em ciclos de `q` tarefas e adapta o processador inicial do ciclo seguinte.
- **Branch and Bound:** usa uma solução inicial do RR-IA e busca uma solução ótima com podas. Uma busca interrompida pode devolver uma solução viável sem comprovar que é ótima.

O objetivo experimental é comparar primeiro os algoritmos **dentro de C** e **dentro de Python**. Depois, comparar **C e Python para cada algoritmo**. As comparações usam as mesmas entradas e parâmetros equivalentes. Os contratos, critérios e o estado do projeto estão na [spec.md](spec.md).

## Estrutura

```text
C/
  main.c
  utils/                 leitura, contratos e conferência
  rr_adaptativo/         RR-IA
  branch_bound/          busca exata
  relogio/               medição monotônica
Python/
  main.py
  utils/                 contratos
  rr_adaptativo/         RR-IA
  branch_bound/          busca exata
data/                    instâncias e manifesto SHA-256
scripts/
  geracao/               geração das entradas
  coleta/                rodadas e dados brutos
  analise/               métricas, gráficos e Markdown explicativo
testes/
  contratos/ algoritmos/ cli/ integracao/ experimentos/ auxiliares/ casos/
output/
  algoritmos_c/          RR-IA × Branch and Bound em C
  algoritmos_python/     RR-IA × Branch and Bound em Python
  rr_ia_c_python/        RR-IA em C × Python
  branch_bound_c_python/ Branch and Bound em C × Python
  rodadas/               dados brutos, metadados e métricas por rodada
```

O [fluxo.md](fluxo.md) explica os caminhos do programa. A [fundamentacao.md](fundamentacao.md) reúne a base teórica. O [manifesto](data/manifesto.csv) identifica as 85 entradas e seus hashes; [data/README.md](data/README.md) explica a receita de geração.

## Pré-requisitos

- Python 3.13 e GCC com C11 para executar a suíte completa e o programa em C.
- Matplotlib para gerar os gráficos: `pip install -r requirements.txt`. Os algoritmos, testes e a coleta usam apenas a biblioteca padrão do Python.

Os comandos abaixo são executados na raiz do projeto. A validação desta reestruturação ocorreu em Windows com Python 3.13.5 e GCC MinGW.

## Executar uma entrada

A entrada [exemplo.txt](testes/casos/exemplo.txt) contém cinco tarefas, duas máquinas e durações `8 7 6 5 4`.

```powershell
python -m Python.main --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2
python -m Python.main --entrada testes/casos/exemplo.txt --algoritmo exato --limite-segundos 30
```

Compilar e executar C:

```powershell
New-Item -ItemType Directory -Path build -Force | Out-Null
gcc -std=c11 -Wall -Wextra -Wpedantic -Wconversion -Werror C/main.c C/utils/utils.c C/rr_adaptativo/rr_adaptativo.c C/branch_bound/branch_bound.c C/relogio/relogio.c -o build/escalonamento.exe
./build/escalonamento.exe --entrada testes/casos/exemplo.txt --algoritmo rr-ia --quantum 2
```

Ambas as CLIs devolvem um JSON com atribuições, cargas, makespan, limite inferior, situação da execução, tempo e indicação de ótimo comprovado. Com `q=2`, o RR-IA obtém makespan 17 nesse exemplo; o exato comprova 15. O quantum conta tarefas por ciclo; não interrompe uma tarefa em execução.

## Validar

```powershell
python -m testes.validar
python -m scripts.geracao.gerar_instancias --verificar
```

A suíte compila e testa C, testa Python e confere a equivalência das implementações. Ela falha se GCC estiver ausente ou se testes obrigatórios não forem executados. Comandos focados e os casos de teste estão em [testes/README.md](testes/README.md).

Nesta revisão dos gráficos, a suíte completa aprovou **119 testes**, sem falhas ou testes ignorados. O registro anterior de 117 testes e hashes dos fontes permanece em [output/validacao.json](output/validacao.json); ele não representa a revisão atual.

## Coletar e analisar

Uma rodada curta e reproduzível:

```powershell
python -m scripts.coleta.executar_experimentos --ids pequenas_n0006_m02_proximas pequenas_n0006_m02_dispersas pequenas_n0006_m02_dominante --repeticoes 1 --limite-segundos 1 --rodada meu_ensaio
python -m scripts.analise.analisar_resultados --rodada output/rodadas/meu_ensaio
```

O coletor grava CSVs e diagnósticos em `output/rodadas/<rodada>/`. A análise reconfere entradas e saídas antes de gerar tabelas e gráficos. Cada PNG em uma das quatro pastas de comparação tem um arquivo Markdown de mesmo nome-base explicando a pergunta, os eixos e os limites da leitura. Gráficos de tempo por `n` exigem três tamanhos no mesmo filtro de família, `m` e `q=1` (cinco na matriz principal). O desvio usa apenas ótimos comprovados. Leia [output/README.md](output/README.md) para localizar os arquivos.

O tempo exibido é a **mediana das execuções concluídas**. Tempo limite, limite de recursos e falha externa são contados separadamente. Ótimo desconhecido e valor ausente não viram zero. Uma repetição, como no ensaio acima, serve para conferir o fluxo; não permite concluir qual implementação é mais rápida de forma geral.

## Apresentação

O [roteiro do Problema 3](Apresentacao/apresentacao_problema3.md) reúne nove tamanhos (`n=6` a `1000`) em uma tabela por `m=2`, `4` e `8`. Na Parte 1, apresenta apenas os resultados de C, com dois gráficos por valor de `m`: tempo dos algoritmos e desvio do RR-IA ao ótimo comprovado. Na Parte 2, compara C e Python para cada algoritmo separadamente, também com tabelas e gráficos dos nove tamanhos. As entradas são da família dispersa, `q=1`, com três repetições e prazo de 1 segundo para o exato. A [nova rodada de m4 e m8](output/rodadas/apresentacao_m4_m8/analise/discussao.md) registrou 648 amostras: 609 conclusões, 15 interrupções por prazo, 24 por recursos e nenhuma falha externa. `—` representa ausência de mediana de conclusão ou de ótimo comprovado, nunca zero. Para recriar somente os 12 gráficos consolidados a partir dos resumos existentes:

```powershell
python -m scripts.analise.graficos --apresentacao output
```

O comando foi executado nesta atualização e gerou PNGs com Markdown explicativo. As rodadas de `m=2` e de `m=4/8` ocorreram separadamente, portanto os tempos entre valores diferentes de `m` também podem refletir a carga da máquina. O roteiro é Markdown, não slides.

## Estado e limites

A reorganização foi implementada. A rodada [comparacao_tamanhos](output/rodadas/comparacao_tamanhos/analise/discussao.md) reuniu 108 amostras válidas: `n=6, 10, 14`, `m=2`, família dispersa, três repetições, prazo de um segundo e oito figuras com Markdown explicativo. O [ensaio inicial](output/rodadas/validacao_reestruturacao/analise/discussao.md) de 36 amostras tem quatro figuras, pois mede apenas `n=6`. Não há gráficos ativos de quantum ou makespan. Essas rodadas são pequenas e não sustentam vantagem geral de um algoritmo ou linguagem. Os dados brutos da matriz principal e da rechecagem não estão disponíveis no projeto atual; os antigos materiais de relatório e apresentação em `build/` não foram atualizados com resultados de outras rodadas. Resultados de tempo dependem do ambiente e da carga da máquina. A [spec.md](spec.md#plano) registra as validações e pendências efetivas.
