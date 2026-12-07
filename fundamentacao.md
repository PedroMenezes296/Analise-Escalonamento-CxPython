# Fundamentação e algoritmos

Este texto descreve o problema e a implementação real. Os resultados experimentais e suas explicações ficam em [output/](output/README.md). As demonstrações abaixo são uma exposição didática das reduções; as fontes de definição e classificação estão identificadas em cada trecho.

## Problema e modelo

Dados n tempos inteiros positivos e m processadores idênticos, atribuir cada tarefa inteira a um processador para minimizar o instante em que todos terminam. Todas as tarefas estão disponíveis no início, são independentes e não podem ser interrompidas. A carga de um processador é a soma das durações recebidas. O makespan é a maior carga.

Uma atribuição determina o valor objetivo sem precisar simular um computador ou gerar um relógio de execução das tarefas. O projeto calcula distribuições; o tempo de execução medido nos experimentos é o tempo do algoritmo que calcula a solução, diferente do makespan dessa solução.

As durações das instâncias e o makespan são expressos nas mesmas unidades abstratas da entrada. O tempo do algoritmo é medido em segundos. Uma duração de tarefa igual a 8 não significa que o programa executou essa tarefa por oito segundos.

## Decisão, otimização e pertencimento a NP

A versão de decisão recebe também um limite K e pergunta se existe uma distribuição com makespan menor ou igual a K. NP é uma classe de problemas de decisão cujas respostas positivas admitem um certificado verificável em tempo polinomial no tamanho da entrada. O certificado aqui é o destino de cada tarefa. Basta conferir seus índices e somar as cargas dos processadores usados, verificando se todas são no máximo K. Quando m é escrito em binário, podemos guardar somente processadores usados, no máximo n, sem percorrer todos os m índices. As somas também têm representação de tamanho polinomial.

A otimização pede o menor valor possível. Portanto, a terminologia apropriada é decisão NP-completa e otimização NP-difícil. NP-completo não significa que cada instância é demorada, nem demonstra que P é diferente de NP. Essa linguagem segue o quadro de reduções polinomiais de Karp [K72] e o tratamento de problemas numéricos de Garey e Johnson [GJ78].

## Redução de PARTITION

Considere uma instância de PARTITION com inteiros positivos a1 até an e soma S. O objetivo é separá-los em dois conjuntos de mesma soma. PARTITION figura entre os problemas completos apresentados por Karp [K72]. Construímos uma tarefa de duração ai para cada elemento, usamos m=2 e, se S for par, K=S/2. Essa transformação preserva os números e tem tamanho polinomial.

Se existe a partição, colocar cada conjunto em um processador produz cargas S/2. No sentido inverso, se ambas as cargas são no máximo S/2 e sua soma é S, ambas precisam ser exatamente S/2. Assim, uma distribuição dentro de K existe se, e somente se, a partição existe. Para S ímpar, a resposta de PARTITION é negativa; podemos devolver a instância fixa negativa com três tarefas de duração 1, dois processadores e K=1.

Essa construção demonstra NP-dificuldade da decisão mesmo para dois processadores. Com o pertencimento a NP, resulta NP-completude. A apresentação do problema MULTIPROCESSOR SCHEDULING em Garey e Johnson [GJ79, SS8] registra essa classificação e distingue o caso de m fixo do caso geral.

## Redução de 3-PARTITION e dificuldade forte

Em 3-PARTITION, há 3b inteiros positivos, soma bB, e cada ai satisfaz B/4 < ai < B/2. Pergunta-se se é possível separá-los em b trincas de soma B. Usamos uma tarefa por inteiro, m=b e K=B. A transformação apenas copia valores e quantidades.

Se existem as trincas, cada uma ocupa um processador com carga B. Se existe uma distribuição com todas as cargas no máximo B, a soma bB obriga todos os b processadores a atingir B. Duas tarefas somam menos de B, e quatro tarefas somam mais de B. Cada processador precisa, portanto, receber exatamente três tarefas, formando as trincas procuradas. Isso estabelece a equivalência.

3-PARTITION é fortemente NP-completo [GJ79, SP15 e seção 4.2]. Como a transformação preserva os valores numéricos, a decisão de escalonamento também é fortemente NP-completa quando m integra a entrada, em concordância com SS8. O conceito de dificuldade forte diferencia dependência da magnitude numérica e do comprimento binário da entrada [GJ78]. Não se deve transferir essa conclusão para m=2 apenas pela redução anterior.

As classificações dizem respeito à família matemática geral com números em binário. O programa usa um domínio operacional comum de inteiros positivos até 2^63-1, com a soma limitada ao mesmo valor, para manter C e Python equivalentes e evitar estouros.

## Limite inferior e verificação

Toda solução tem makespan pelo menos igual à maior tarefa. Além disso, ao dividir a carga total entre m processadores, pelo menos um recebe o teto da média ou mais. Usamos LB = max(maior duração, teto(soma/m)). O teto é calculado por divisão inteira e resto, evitando somar m-1 ao total em C.

Uma solução viável que atinge LB é ótima. A recíproca não vale: com três durações 3 e dois processadores, LB=5, mas duas tarefas precisam ficar juntas e o ótimo é 6. O verificador independente recalcula cargas e makespan a partir das identidades originais, sem confiar nas somas publicadas. Viabilidade e prova de optimalidade são verificações diferentes.

## Round Robin com Início Adaptativo

RR-IA é uma heurística determinística que mantém a ordem original. O quantum q representa a quantidade de tarefas atribuídas em um ciclo, com 1 <= q <= n. O primeiro ciclo começa em M1. Dentro do ciclo, a distribuição é circular; o próximo início é o menor índice entre os processadores de menor carga, escolhido depois de terminar todo o ciclo.

```text
zerar cargas e listas de tarefas
inicio = 0; proxima = 0
enquanto proxima < n:
    quantidade = min(q, n - proxima)
    para k de 0 ate quantidade - 1:
        destino = (inicio + k) modulo m
        atribuir identidade proxima + 1 ao destino
        somar a duracao original; avancar proxima
    inicio = menor indice entre as menores cargas
retornar atribuicoes, cargas, maior carga e LB
```

Com [8,7,6,5,4], m=2 e q=2, os ciclos deixam as cargas [8,7], [13,13] e [17,13]. O resultado usa M1=[1,4,5] e M2=[2,3], makespan 17 e LB 15. Com q=n, as cargas são [18,12]. Com q=1, a menor carga é reconsiderada a cada tarefa. Esses exemplos demonstram que mudar q pode mudar a qualidade, sem garantia de melhoria monotônica.

O trabalho de distribuir tarefas é O(n). Há teto(n/q) ciclos e uma busca O(m) pela menor carga ao final de cada ciclo. O custo total é O(n + m*teto(n/q)) em tempo e O(n+m) em armazenamento, incluindo a solução. Em C, as listas recebem tamanhos exatos; não há matriz m por n.

## Backtracking com Branch and Bound

O exato começa com uma incumbente completa produzida pelo RR-IA sobre a entrada original, usando q=1 por padrão. Ordena uma cópia por duração decrescente e identidade crescente, e explora os processadores em índice crescente. Cada nível atribui uma tarefa; ao retornar, a carga e o destino temporário são restaurados.

O limite parcial é o máximo entre maior carga atual, teto da média global e maior tarefa restante. Se esse limite não for menor que a incumbente, o ramo não pode melhorar a solução e é descartado. Processadores de cargas iguais naquele estado são simétricos; basta testar o primeiro índice de cada carga. Uma nova incumbente substitui a anterior somente depois de ser copiada por completo e apenas em melhoria estrita.

```text
obter incumbente com RR-IA e calcular LB
se a incumbente atinge LB dentro do prazo: devolver otimo
ordenar copia das tarefas e iniciar cargas parciais zeradas
buscar(indice):
    conferir prazo e interrupcoes
    se todas as tarefas foram atribuidas:
        copiar solucao se houver melhoria estrita
        conferir prazo e prova por LB; retornar
    calcular limite parcial
    se limite parcial >= makespan incumbente: retornar
    se for necessario expandir alem da profundidade: interromper por recursos
    para cada processador, ignorando cargas simetricas:
        atribuir tarefa; buscar(indice + 1); desfazer escolha
se busca terminou e o prazo permite registrar a prova: devolver otimo
senao: devolver situacao incompleta com a incumbente disponivel
```

Com o exemplo de cinco tarefas, a busca melhora 17 para 15, com M1=[1,2] e M2=[3,4,5]. Se o LB não for atingível, a conclusão de todos os ramos relevantes ainda comprova o ótimo. A preservação de identidades permite ordenar internamente sem transformar a tarefa 5 em tarefa 1.

Sem podas, há m^n atribuições completas, além de estados intermediários. O processamento de cada expansão inclui busca da maior carga e comparações de simetria que podem custar O(m²). Copiar uma melhoria custa O(n+m); preparação, ordenação e incumbente também contam. As estruturas ocupam O(n+m), além da pilha proporcional à profundidade explorada. As podas não eliminam o crescimento exponencial no pior caso.

## Interrupções e equivalência entre linguagens

O prazo do exato é cooperativo e inclui preparação e busca. RR-IA e ordenação não são interrompidos no meio; a próxima checagem detecta um prazo vencido. A profundidade padrão é 256 tarefas atribuídas e contém o consumo de pilha; Python não aumenta automaticamente seu limite de recursão. Prazo ou recursos encerram a busca como incompleta e preservam a melhor solução completa disponível.

Uma execução interrompida pode ainda ter prova matemática por igualdade ao LB; a situação de interrupção permanece registrada. Não usar apenas o código zero ou apenas uma incumbente como indicação de ótimo. C e Python seguem as mesmas políticas determinísticas e devem produzir as mesmas distribuições nas execuções concluídas. Interrupções podem guardar incumbentes diferentes conforme a velocidade e o ponto de parada.

## Referências conferidas

- [K72] Karp, R. M. Reducibility Among Combinatorial Problems. In: Complexity of Computer Computations, 1972, p. 85-103. DOI: https://doi.org/10.1007/978-1-4684-2001-2_9. Reprodução do texto primário: https://www.cs.umd.edu/~gasarch/BLOGPAPERS/Karp.pdf. Usado para reduções polinomiais e PARTITION. A reprodução inclui uma introdução retrospectiva; a referência bibliográfica identifica o trabalho original.
- [GJ78] Garey, M. R.; Johnson, D. S. “Strong” NP-Completeness Results: Motivation, Examples, and Implications. Journal of the ACM, 25(3), 1978, p. 499-508. DOI: https://doi.org/10.1145/322077.322090. O registro e resumo foram conferidos; não foi possível obter o texto integral pelo serviço de consulta. Não se atribui a esse artigo uma prova textual específica que não foi lida.
- [GJ79] Garey, M. R.; Johnson, D. S. Computers and Intractability: A Guide to the Theory of NP-Completeness. W. H. Freeman, 1979. Seção 3.2.1, seção 4.2, SS8 e SP15. Texto primário digitalizado e trechos indexados: https://perso.limos.fr/~palafour/PAPERS/PDF/Garey-Johnson79.pdf. Foram conferidos os trechos indexados de SS8, SP15 e da seção 4.2; o download integral não esteve disponível na ferramenta. As reduções acima explicitam as hipóteses para que o argumento possa ser conferido diretamente.

Consulta em 05/12/2026. Este texto não reproduz figuras ou trechos extensos dessas obras. As receitas de geração, tabelas e medidas do projeto são resultados locais, identificados pela rodada utilizada.
