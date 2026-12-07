# Instruções do projeto

## Código simples e legível
- Priorizar código simples, limpo e fácil de entender por iniciantes.
- Usar nomes claros e consistentes para variáveis, funções e arquivos.
- Criar funções com responsabilidades bem definidas.
- Evitar abstrações, dependências e soluções complexas sem necessidade.
- Seguir os padrões existentes no projeto.
- Usar comentários para explicar decisões e trechos difíceis, evitando
  comentários que apenas repetem o código.

## Especificação e planejamento
- Usar uma única especificação ativa: [spec.md](spec.md), na raiz.
  Ela reúne problema, funcionamento, contratos, requisitos, critérios de
  aceitação, abordagem técnica, etapas, decisões e estado do projeto.
- Este `AGENTS.md` contém as instruções de trabalho do agente. A spec
  macro define o funcionamento do sistema; os dois documentos guiam o
  desenvolvimento em conjunto, respeitando os pedidos atuais do usuário.
- Ler estas instruções e a spec macro antes de implementar ou corrigir
  uma funcionalidade. Inspecionar também o código e os testes afetados.
- Não dividir o projeto em novas specs, não recriar a pasta `specs/` e
  não criar `plan.md` ou `tasks.md`. Manter planejamento e acompanhamento
  na própria spec macro, usando seus identificadores de requisitos e
  critérios de aceitação.
- Seguir os requisitos e o planejamento autorizados. Uma etapa descrita
  como proposta ou pendente não está implementada nem automaticamente
  autorizada só porque aparece na spec.
- Uma solicitação clara do usuário para executar uma etapa já descrita
  autoriza seu trabalho e validação, sem confirmação a cada subtarefa.
- Se a spec não existir, prepará-la e apresentar para validação antes de
  iniciar a implementação. Se houver contradições ou mudanças relevantes
  de escopo, esclarecer com o usuário e atualizar a spec antes de prosseguir.
- Executar as tarefas aprovadas sem pedir confirmação a cada etapa.
- Não implementar funcionalidades extras sem alinhamento.
- Atualizar a spec quando mudar funcionamento, contrato, planejamento ou
  estado. Distinguir proposta, implementação e validação efetiva.
- Registrar decisões, estado, validações e pendências na própria `spec.md`.
- Distinguir propostas e trabalho planejado de implementação concluída e
  validada. Nunca inventar alterações, testes ou resultados.

## README do projeto
- Após implementar ou alterar cada feature, atualizar o `README.md` da
  raiz com o contexto atual do projeto antes de concluir a entrega.
- Refletir as funcionalidades disponíveis, o estado da spec macro, a estrutura,
  os pré-requisitos, os comandos de uso e testes e as limitações atuais.
- Diferenciar funcionalidades implementadas de próximas etapas planejadas.
  Documentar comandos realmente disponíveis e indicar suas validações.
- Manter o texto em português claro e simples, com exemplos que ajudem
  iniciantes a entender e utilizar o que já foi implementado.
- Usar Mermaid quando um fluxo ajudar a explicar o funcionamento atual.
- Preservar o contexto útil existente e corrigir informações desatualizadas.
  Referenciar a spec macro e a documentação detalhada por links,
  evitando repetir todo o conteúdo no README.
- Conferir os exemplos, os comandos e os links afetados pela atualização.
  Se algum comando não puder ser verificado, registrar essa limitação.
- O README apresenta a visão geral atual; a spec macro define o
  funcionamento, o plano e o estado do trabalho.

## Validação e testes
- Validar e testar toda funcionalidade criada ou alterada.
- Conferir os critérios de aceitação definidos em spec.md.
- Escolher verificações proporcionais à mudança: testes automatizados,
  análise de tipos, lint, build ou testes manuais, conforme aplicável.
- Verificar o comportamento esperado, os erros relevantes e possíveis
  regressões nas partes afetadas.
- Corrigir problemas introduzidos pela alteração e repetir as
  verificações afetadas.
- Não afirmar que um teste passou sem executá-lo.
- Quando uma verificação não puder ser executada, informar o motivo
  e o que ainda precisa ser validado.
- Marcar tarefas como concluídas somente após implementação e validação.

## Cuidado com o projeto
- Inspecionar o código existente antes de propor alterações.
- Manter as mudanças focadas na tarefa em andamento.
- Preservar alterações do usuário e não sobrescrever trabalho alheio.
- Nunca colocar senhas, tokens ou outras credenciais no código.
- Atualizar a documentação quando mudar o funcionamento ou a
  configuração do projeto.

## Comunicação
- Comunicar-se em português, com explicações claras e diretas.
- Explicar decisões técnicas quando isso ajudar no aprendizado.
- Ao concluir uma tarefa, informar:
  - O que foi implementado.
  - Como foi validado e quais foram os resultados.
  - Quais pendências ou limitações permanecem.
