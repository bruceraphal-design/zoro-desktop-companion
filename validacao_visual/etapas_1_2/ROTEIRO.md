# Roteiro de validação visual — Etapas 1 + 2

**Responsável pela execução:** Raphael  
**Ambiente-alvo conhecido:** Windows 10, 4 GB de RAM, HD  
**Versão a validar:** head final da PR #15 sobre o checkpoint da Etapa 1 `5de96d2c9bac0a62cb95a000d82bbddacefd4170`; registrar o SHA exato no resultado  
**Estado:** pendente; este documento é um roteiro, não um relatório de teste executado.

## 1. Proteção antes de começar

- [ ] Fazer a validação em **uma cópia de trabalho separada** do projeto. Não usar a pasta atual que contém trabalho local.
- [ ] Não executar organizador, limpador, manutenção automática, atualização Git, restauração de stash ou qualquer comando com efeito sobre arquivos existentes.
- [ ] Não usar `git stash apply`, `pop` ou `drop`. O stash `backup-local-zoro-antes-atualizar-organizador` deve permanecer intacto.
- [ ] Não copiar para a cópia de teste arquivos locais como `chaves_locais.json`, memórias, configurações pessoais, progresso ou histórico. Começar com dados de teste novos.
- [ ] Não publicar chaves, tokens, dados pessoais, capturas com informações privadas ou o conteúdo dos JSON locais.
- [ ] Confirmar que a cópia está na branch/head que contém a PR #15 empilhada sobre a base congelada da Etapa 1. Não validar apenas a branch antiga da Etapa 1.
- [ ] Registrar data, resolução da tela, versão do Python e espaço livre em disco antes do teste.

Se a cópia não puder ser preparada sem tocar na pasta original ou no stash protegido, **parar** e pedir ajuda antes de continuar.

## 2. Inicialização e personagem — Etapa 1

- [ ] Iniciar o Zoro uma única vez pelo procedimento documentado no README.
- [ ] Confirmar que a janela aparece sem erro, congelamento ou janela duplicada.
- [ ] Observar transparência, recorte do sprite, escala e posição.
- [ ] Observar caminhada, corrida, repouso e transições de animação disponíveis.
- [ ] Mover o personagem e verificar se ele permanece visível e responde sem saltos anormais.
- [ ] Alternar mostrar/ocultar pelo atalho documentado e verificar restauração de foco/visibilidade.
- [ ] Abrir a Central de Tarefas e confirmar que não fica atrás do personagem nem fora da área visível.
- [ ] Fechar a Central com Escape e reabri-la.
- [ ] Fechar o aplicativo pelo fluxo normal e confirmar que janelas auxiliares também fecham.

**Esperado:** uma instância, personagem visível e estável, controles responsivos e encerramento limpo.

## 3. Sala de estudos e exercícios — Etapa 2

- [ ] Abrir a sala de estudos a partir do fluxo normal do Professor.
- [ ] Abrir o Mapa da Trilha e conferir níveis, estados, pré-requisitos e motivos de bloqueio.
- [ ] Conferir que HTML, CSS e JavaScript aparecem somente como nós futuros, sem conteúdo ou botão de abertura.
- [ ] Em um tópico liberado no mapa, abrir tanto o recurso quanto a Referência contextual.
- [ ] Abrir a Busca local; testar uma palavra correta, uma palavra com erro de digitação e acentos.
- [ ] Filtrar por tipo de conteúdo e por assunto; confirmar que resultados de Oficina abrem o desafio selecionado.
- [ ] Testar Enter e Ctrl+F; verificar que a busca atualiza durante a digitação.
- [ ] Favoritar um tópico e abrir um item do histórico; fechar/reabrir a busca e conferir a persistência local.
- [ ] Selecionar um tópico liberado e confirmar que o conteúdo, exemplo e exercício correspondem ao tópico.
- [ ] Abrir um tópico bloqueado e confirmar que a interface não permite avançar ignorando pré-requisitos.
- [ ] Abrir uma aula e sair sem responder: o painel não deve mostrar o tópico como dominado.
- [ ] Concluir apenas a leitura: o estado deve ser estudado, não dominado.
- [ ] Responder uma questão independente corretamente e conferir o registro da tentativa.
- [ ] Conferir o rótulo Conceito/Prática e verificar se a sessão mista seleciona o tipo esperado.
- [ ] Abrir um exercício de código e conferir que o stub aparece no editor multilinha.
- [ ] Após acertar um exercício de código, conferir que sugestões do analisador são opcionais e não alteram o resultado correto.
- [ ] Abrir o tópico de expressões regulares; testar exemplos de telefone/e-mail e conferir que o material não afirma validar existência/entrega do endereço.
- [ ] Responder uma questão incorretamente e conferir feedback sem perda do histórico.
- [ ] Abrir um exercício guiado ou revelar a resposta: confirmar que a atividade é marcada como assistida e não concede domínio.
- [ ] Fechar e reabrir a sala de estudos para conferir se o estado persistiu.

**Esperado:** leitura, tentativa, acerto, erro e atividade assistida aparecem como situações diferentes. Nenhuma abertura/leitura concede domínio.

## 4. Painel de progresso e recomendações

- [ ] Abrir o painel de progresso.
- [ ] Conferir contagens por estado e nível demonstrado.
- [ ] Conferir próximo tópico recomendado e bloqueio por pré-requisito.
- [ ] Conferir os estados vazios de aluno novo, sem revisão vencida e sem dificuldade recorrente.
- [ ] Verificar se o painel continua legível na resolução usada, sem controles cortados ou rolagem inacessível.
- [ ] Conferir navegação por teclado nos controles novos.
- [ ] Fechar e reabrir o painel; confirmar que não surgem janelas duplicadas.
- [ ] Se houver dados de revisão/dificuldade gerados por uso normal, conferir datas e indicadores. Não editar JSON manualmente para fabricar resultados.

**Esperado:** painel coerente com o serviço central, estados vazios honestos e navegação utilizável.

## 5. Revisão, sessão mista e Oficina de Consertos

- [ ] Se houver revisão vencida em dados de teste, abrir a sessão mista e conferir que revisões aparecem antes de conteúdo novo.
- [ ] Conferir se o limite diário de revisões é respeitado.
- [ ] Abrir a Oficina de Consertos em um tópico estudado.
- [ ] Usar Explicar linhas em um exemplo e em um desafio, sob demanda; conferir explicações para `re.fullmatch`, `re.search`, `\\d` e `\\w`.
- [ ] Fazer a previsão antes de executar o desafio.
- [ ] Apontar linha suspeita e registrar uma hipótese.
- [ ] Alterar uma coisa por vez e executar os testes.
- [ ] Conferir tradução do erro e rastreio textual de variáveis.
- [ ] Pedir uma dica e confirmar que as tentativas seguintes do desafio naquela sessão ficam assistidas.
- [ ] Conferir que a Oficina não oferece execução de código arbitrário ou leitura de arquivos do aluno.
- [ ] Confirmar que a evidência de depuração aparece no progresso do tópico, sem transformar tentativa assistida em domínio.

**Esperado:** fluxo guiado de depuração funcional, com execução restrita e evidências consistentes.

## 6. Persistência e ciclo de vida

- [ ] Registrar um progresso de teste e encerrar o aplicativo normalmente.
- [ ] Iniciar novamente e conferir se o progresso de teste continua presente.
- [ ] Confirmar que não foram criados ou sobrescritos arquivos pessoais inesperados.
- [ ] Conferir que agentes não mostram tópicos bloqueados e usam o serviço central; não editar diretamente `comandos.json` ou progresso.
- [ ] Com o aplicativo fechado, iniciar uma segunda instância e conferir a proteção contra instância duplicada.
- [ ] Fechar a segunda tentativa e confirmar que a instância original (se ainda aberta) não foi encerrada indevidamente.
- [ ] Repetir abertura/fechamento de janelas auxiliares algumas vezes e observar travamentos, callbacks atrasados ou janelas órfãs.

**Esperado:** persistência local, prevenção de duplicidade e encerramento idempotente.

## 7. Observação de desempenho no notebook

Use o Gerenciador de Tarefas do Windows. Registre valores observados, sem estimar:

| Situação | CPU | Memória | Disco | Responsividade / FPS observado |
|---|---:|---:|---:|---|
| Aplicativo aberto, em repouso | | | | |
| Personagem animando | | | | |
| Central de Tarefas aberta | | | | |
| Sala de estudos aberta | | | | |
| Painel de progresso aberto | | | | |
| Oficina executando um desafio | | | | |
| Após 10 minutos de uso | | | | |

- [ ] Registrar se há pausas, engasgos, demora de abertura ou congelamentos.
- [ ] Observar se o HD fica em uso contínuo ou se a interface deixa de responder.
- [ ] Se houver contador de FPS disponível, registrar o valor; não afirmar 30 FPS sem medição.
- [ ] Repetir os pontos mais pesados e comparar.
- [ ] Observar o custo da Busca local ao digitar e abrir o Mapa com todos os tópicos.
- [ ] Registrar temperatura apenas se já houver ferramenta confiável disponível; não instalar utilitário desconhecido para este teste.

## 8. Critérios de parada imediata

Interromper o teste, fechar o aplicativo pelo fluxo seguro quando possível e registrar o problema se ocorrer:

- janela duplicada ou processo que não encerra;
- congelamento persistente, tela preta ou personagem invisível;
- corrupção, desaparecimento ou sobrescrita de dados;
- acesso inesperado a arquivos fora da cópia de teste;
- execução de código fora dos desafios restritos;
- uso de CPU/memória/disco que torne o Windows inutilizável;
- comportamento que pareça ameaçar o stash ou a pasta original.

Não tentar corrigir arquivos ou executar scripts de manutenção durante a validação.

## 9. Registro do resultado

Preencher ao terminar:

- **Data e horário:**
- **Windows / Python:**
- **Resolução:**
- **Head validado:**
- **Etapas concluídas:**
- **Falhas reproduzíveis (passos exatos):**
- **Capturas locais (sem dados privados):**
- **CPU/RAM/disco observados:**
- **FPS, se medido:**
- **Resultado:** Aprovado / Aprovado com ressalvas / Reprovado / Não foi possível concluir
- **Decisão de Raphael:** manter bloqueada / autorizar correções / aprovar integração

## 10. Regra de integração

Mesmo com CI e revisão técnica aprovadas, **não fazer merge automaticamente**. Primeiro registrar o resultado visual/de desempenho e a decisão explícita de Raphael. A PR #15 permanece Draft e sem merge até essa decisão separada.
