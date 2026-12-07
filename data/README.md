# Instâncias reproduzíveis

O conjunto contém **81 instâncias de desempenho** e quatro casos manuais de correção. Pequeno, médio e grande são classes de quantidade de tarefas, sem garantia de dificuldade para o algoritmo exato.

| Classe | Quantidades de tarefas n |
| --- | --- |
| pequenas | 6, 10, 14 |
| medias | 20, 40, 80 |
| grandes | 200, 500, 1000 |

Cada n é combinado com m em 2, 4 e 8 e três famílias: `proximas` (8 a 12), `dispersas` (1 a 100) e `dominante` (primeira tarefa 1000, demais de 1 a 10). Os sorteios são inteiros uniformes inclusivos com `random.Random(semente)`.

O [manifesto.csv](manifesto.csv) registra identificador, caminho, classe, família, n, m, semente, regra, SHA-256 e ótimo manual quando conhecido. A receita está em [gerar_instancias.py](../scripts/geracao/gerar_instancias.py), versão 1.0: a semente da combinação de índice k, começando em zero, é `42 + k`; a ordem é classe pequenas/medias/grandes, n crescente, m 2/4/8 e família proximas/dispersas/dominante. Os arquivos usam ASCII e LF. A versão do Python e o hash do gerador são registrados em cada rodada de coleta.

Conferir o conjunto existente, a partir da raiz:

```powershell
python -m scripts.geracao.gerar_instancias --verificar
```

Regenerar em outra pasta, preservando o conjunto já utilizado:

```powershell
python -m scripts.geracao.gerar_instancias --destino build/data-reproduzidos --semente 42
```

O gerador recusa destino existente. Para comparar a reprodução, usar os SHA-256 do manifesto. A reprodução byte a byte de arquivos e manifesto é testada na suíte; registrar a versão do Python porque a receita de geração depende do ambiente documentado.

Não editar os arquivos durante uma rodada nem regenerar entradas separadamente para cada linguagem. O coletor valida todos os arquivos e o manifesto antes de começar e confere o checksum antes e depois de cada execução. Arquivo alterado é detectado antes de ser aceito como amostra válida.

`correcao/` contém o exemplo de ótimo 15, o caso LB 5/ótimo 6, processadores extras e um processador. Não entram na matriz padrão de desempenho. Entradas inválidas intencionais continuam em [testes/casos](../testes/casos/).

Requisitos: [seção de dados da spec macro](../spec.md#dados).
