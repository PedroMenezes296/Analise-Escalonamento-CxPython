# Branch and Bound em C e Python, m=8

![Branch and Bound em C e Python, m=8](apresentacao_consolidada_m08_tempo_linguagens.png)

Cada par de barras compara o mesmo algoritmo e a mesma entrada. A escala vertical é logarítmica. Barra ausente significa nenhuma conclusão nas três tentativas daquela linguagem.

Fonte: resumos das rodadas `comparacao_tamanhos`, `apresentacao_medias`, `apresentacao_grandes` e `apresentacao_m4_m8`, mais a rechecagem `rechecagem_profundidade` para o exato com n=500 e 1000 e a prova isolada em `rechecagem_tempo_m8` para m=8, n=80. Cada ponto de tempo usa três repetições da mesma entrada dispersa; medianas incluem apenas conclusões. A rechecagem do exato usou profundidade n+1 e prazo de 10 s; as medições anteriores usaram profundidade 256 e prazo de 1 s. A prova isolada de m=8, n=80 informa o ótimo e o desvio, mas deixa ausente a mediana de tempo da busca interrompida na rodada original. As rodadas foram coletadas separadamente.
