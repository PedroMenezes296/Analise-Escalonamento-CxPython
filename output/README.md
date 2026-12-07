# Saídas dos experimentos

As quatro pastas de comparação respondem a perguntas diferentes:

| Pasta | Pergunta |
| --- | --- |
| [algoritmos_c/](algoritmos_c/) | Como RR-IA e Branch and Bound diferem em C? |
| [algoritmos_python/](algoritmos_python/) | Como RR-IA e Branch and Bound diferem em Python? |
| [rr_ia_c_python/](rr_ia_c_python/) | Como a linguagem afeta o RR-IA? |
| [branch_bound_c_python/](branch_bound_c_python/) | Como a linguagem afeta o Branch and Bound? |

Cada imagem PNG tem um Markdown com o mesmo nome-base. Abra o Markdown para ver a pergunta, os parâmetros, as contagens e a explicação do gráfico. O nome começa pelo identificador da rodada, para distinguir resultados de experimentos diferentes. Gráficos de tempo exigem pelo menos três valores de `n` com a mesma família, `m` e `q=1`; na matriz principal, exigem cinco. O gráfico de desvio usa apenas ótimos comprovados. O gráfico de situação mostra o total de execuções acima de cada barra.

Em [rodadas/](rodadas/) ficam os CSVs brutos, configurações, ambiente, diagnósticos e tabelas derivadas. A análise preserva os CSVs originais. Uma barra ou ponto ausente significa falta de uma medição válida, nunca tempo ou makespan zero. Tempos medianos usam somente conclusões; as interrupções são contadas separadamente.

A rodada `validacao_reestruturacao` é um ensaio com três instâncias pequenas e uma repetição: quatro gráficos de desvio e situação, sem gráfico de tempo por tamanho. A rodada `comparacao_tamanhos` usa três tamanhos de entrada e três repetições: oito gráficos. As barras de situação desta rodada representam exatamente três execuções por `n`, família e `m` em cada linguagem. Os gráficos antigos de quantum e makespan foram removidos das saídas geradas. Os dados da matriz principal e da rechecagem não estão nesta pasta; seus resultados não foram misturados com os dois ensaios. O método e as limitações estão na [spec](../spec.md#analise).
