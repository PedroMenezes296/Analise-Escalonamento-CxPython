# Analise da rodada apresentacao_grandes

Foram medidas 108 amostras de 3 instancias: 96 concluidas, 0 interrompidas por prazo, 12 por recursos e 0 falhas. Ha otimo comprovado para 1 instancias. O conjunto e finito, com uma semente por combinacao; nao sustenta superioridade universal.

As tabelas estao em [resumo.csv](resumo.csv), [metricas.csv](metricas.csv) e [comparacao_linguagens.csv](comparacao_linguagens.csv). As medianas usam somente execucoes concluidas. O makespan da tabela e a melhor solucao viavel observada; as colunas de situacao identificam resultados incompletos.

O quantum altera a frequencia de adaptacao; compare valores somente dentro da mesma instancia. Como o RR-IA preserva a entrada, o efeito de permutar tarefas nao foi medido por esta matriz. No exato, tempo limite ou profundidade nao provam otimalidade. LB nao e necessariamente atingivel.

As comparacoes C/Python sao pareadas por arquivo, algoritmo e q e usam o mesmo computador. Compilacao C: -O2, C11 e avisos como erros. A partida do processo e leitura nao integram a medicao. Tempos muito pequenos estao sujeitos a ruido, resolucao do relogio, sistema e caches; razoes abaixo da resolucao registrada sao omitidas.

Os graficos de tempo nao apresentam timeouts como tempo de conclusao ou zero. A qualidade em relacao ao otimo aparece apenas para checksums com prova. Onde o otimo falta, o desvio ao LB e apenas uma referencia inferior.

Gráficos permitidos pelos dados desta rodada (cada link abre a explicação da figura):

- [apresentacao_grandes_tempo_por_n](../../../algoritmos_c/apresentacao_grandes_tempo_por_n.md)
- [apresentacao_grandes_desvio_otimo](../../../algoritmos_c/apresentacao_grandes_desvio_otimo.md)
- [apresentacao_grandes_conclusoes](../../../algoritmos_c/apresentacao_grandes_conclusoes.md)
- [apresentacao_grandes_tempo_por_n](../../../algoritmos_python/apresentacao_grandes_tempo_por_n.md)
- [apresentacao_grandes_desvio_otimo](../../../algoritmos_python/apresentacao_grandes_desvio_otimo.md)
- [apresentacao_grandes_conclusoes](../../../algoritmos_python/apresentacao_grandes_conclusoes.md)
- [apresentacao_grandes_tempo_linguagens](../../../rr_ia_c_python/apresentacao_grandes_tempo_linguagens.md)
- [apresentacao_grandes_tempo_linguagens](../../../branch_bound_c_python/apresentacao_grandes_tempo_linguagens.md)

Parâmetros e ambiente: [configuracao](../configuracao.json), [ambiente](../ambiente.json), [metodo](metodo.json). Dados brutos foram reconferidos, sem modificá-los. Para regenerar: `python -m scripts.analise.analisar_resultados --rodada output/rodadas/apresentacao_grandes`.
