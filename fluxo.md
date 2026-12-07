# Fluxo do projeto

Este guia mostra como uma entrada passa pelos algoritmos e como são feitas as comparações. Os contratos completos estão na [spec.md](spec.md), e os comandos estão no [README.md](README.md).

## Resolver uma entrada

```mermaid
flowchart LR
    A["Arquivo de tarefas"] --> B["CLI em C ou Python"]
    B --> C["Ler e validar"]
    C --> D{"Algoritmo"}
    D -->|RR-IA| E["Distribuir em ciclos de q tarefas"]
    D -->|Branch and Bound| F["Incumbente RR-IA e busca com podas"]
    E --> G["Conferir solução"]
    F --> G
    G --> H["JSON e estado da execução"]
```

As CLIs em [C/main.c](C/main.c) e [Python/main.py](Python/main.py) escolhem o algoritmo e medem seu tempo. Os módulos [RR-IA em C](C/rr_adaptativo/rr_adaptativo.c), [RR-IA em Python](Python/rr_adaptativo/rr_adaptativo.py), [Branch and Bound em C](C/branch_bound/branch_bound.c) e [Branch and Bound em Python](Python/branch_bound/branch_bound.py) trabalham sobre os mesmos contratos de entrada.

O RR-IA escolhe um processador inicial para cada ciclo de `q` tarefas. Depois do ciclo, o processador menos carregado inicia o próximo. O Branch and Bound começa com uma solução viável, explora outras atribuições e poda ramos que não podem melhorá-la. Se a busca terminar, pode comprovar o ótimo; se for interrompida, a incumbente continua sendo apenas uma solução viável, salvo prova independente pelo limite inferior.

## Produzir comparações

```mermaid
flowchart TD
    A["data/: entradas e manifesto"] --> B["Coleta sequencial: C e Python"]
    B --> C["output/rodadas/: CSVs e diagnósticos"]
    C --> D["Reconferir e calcular métricas"]
    D --> E["Algoritmos em C e em Python"]
    D --> F["RR-IA em C e Python"]
    D --> G["Branch and Bound em C e Python"]
    E --> H["Gráfico e Markdown correspondente"]
    F --> H
    G --> H
```

O [gerador](scripts/geracao/gerar_instancias.py) cria entradas determinísticas. O [coletor](scripts/coleta/executar_experimentos.py) confere o manifesto e executa as duas linguagens sobre o mesmo arquivo, com parâmetros equivalentes. O [analisador](scripts/analise/analisar_resultados.py) reconfere os dados brutos e calcula medianas apenas das conclusões. Os [gráficos](scripts/analise/graficos.py) ficam nas quatro pastas descritas em [output/README.md](output/README.md).

Em cada painel de algoritmos, a linguagem é fixa. Em cada painel de linguagens, o algoritmo é fixo. Número de tarefas, processadores, família e quantum identificam o cenário. Timeout, limite de recursos, falha externa e ótimo desconhecido não são convertidos em zero.

## Validar

O comando `python -m testes.validar` executa a suíte Python, compila os testes C e confere resultados equivalentes nas duas linguagens. Os testes estão organizados em [testes/](testes/), e os critérios de aceitação ficam na [spec.md](spec.md#validacao).