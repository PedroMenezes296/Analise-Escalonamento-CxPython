# Testes do projeto

Os testes ficam em pastas conforme a parte que verificam:

| Pasta | Conteúdo |
| --- | --- |
| [contratos/](contratos/) | Leitura de entradas e conferência de soluções |
| [algoritmos/](algoritmos/) | RR-IA e Branch and Bound em C e Python |
| [cli/](cli/) | Argumentos, JSON, códigos e medição |
| [integracao/](integracao/) | Equivalência entre as quatro implementações |
| [experimentos/](experimentos/) | Geração, coleta, métricas e análise |
| [auxiliares/](auxiliares/) | Compilação, relógio controlado, oráculo e falhas de alocação |
| [casos/](casos/) | Entradas válidas e inválidas; o manifesto identifica 31 casos |

Execute na raiz com Python e GCC disponíveis:

```powershell
python -m testes.validar
```

O comando exige que os testes C sejam compilados e executados, e falha se GCC não estiver disponível. A validação completa desta reestruturação deve ser registrada na [spec](../spec.md#plano). Os comandos focados são:

```powershell
python -m unittest testes.contratos.test_utils -v
python -m unittest testes.algoritmos.test_rr_adaptativo testes.algoritmos.test_branch_bound -v
python -m unittest testes.cli.test_cli -v
python -m unittest testes.integracao.test_validacao_integrada -v
python -m unittest testes.experimentos.test_experimentos -v
```

Para conferir as entradas experimentais:

```powershell
python -m scripts.geracao.gerar_instancias --verificar
```

Os testes de contratos incluem números no limite, arquivos inválidos, tarefas repetidas e processadores vazios. Os testes dos algoritmos conferem soluções contra um oráculo pequeno e usam um relógio controlado para testar interrupções sem esperar pelo tempo real. Os testes de experimentos conferem checksums, medianas, desvios ao ótimo e preservação dos dados brutos. Veja os requisitos e critérios nas [seções 4 a 11 da spec](../spec.md#contratos).