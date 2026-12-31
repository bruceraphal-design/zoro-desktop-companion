# Etapa 0 — Fundação e segurança do Zoro

**Status:** revisão complementar da Etapa 0 — PR permanece em rascunho e sem merge  
**Data da auditoria:** 31/12/2026  
**Branch de referência auditada:** `feature/agente-colaborador`  
**Commit de referência:** `8fbebe497bf6200a253ed905a3d70af74e3b5680`  
**Branch isolada desta etapa:** `stage0/fundacao-seguranca`

## 1. Objetivo e regra de saída

A Etapa 0 estabelece uma linha de base verificável do projeto, registra riscos e corrige riscos imediatos de segurança sem iniciar o aplicativo. Nenhuma etapa posterior pode começar enquanto os critérios de saída deste documento não forem comprovados.

Ciclo obrigatório de cada etapa:

1. Planejar e definir critérios verificáveis.
2. Inspecionar o estado inicial e proteger o trabalho existente.
3. Implementar apenas o escopo autorizado.
4. Executar testes automatizados e verificações estáticas.
5. Analisar resultados, regressões, segurança e efeitos colaterais.
6. Corrigir falhas e repetir o ciclo completo.
7. Revisar documentação, diffs e estado do Git.
8. Marcar como consolidada somente com evidências registradas.

Falha em qualquer critério mantém a etapa aberta. Não se deve mascarar falhas, reduzir testes para obter aprovação nem avançar por conveniência.

## 2. Limites de segurança e governança

- A branch `main` não é alvo de alterações nesta etapa.
- As PRs existentes permanecem abertas, em rascunho e sem merge.
- Nenhum arquivo local do usuário é movido, apagado ou sobrescrito.
- O Zoro não deve ser iniciado no notebook do usuário durante a auditoria.
- Nenhuma rotina de manutenção, organizador ou limpador deve ser executada sem análise e autorização específicas.
- O stash local `backup-local-zoro-antes-atualizar-organizador` deve permanecer intacto; não usar `pop`, `drop` ou `apply`.
- As alterações desta etapa ficam isoladas em `stage0/fundacao-seguranca`.
- Issues e comentários são públicos enquanto o repositório estiver público. Não publicar chaves, tokens, senhas, dados pessoais ou arquivos locais.

## 3. Estado do repositório observado

### Repositório e branches

- Repositório: `bruceraphal-design/zoro-desktop-companion`.
- Visibilidade observada: pública.
- Branch padrão: `main`.
- SHA observado de `main`: `53c953a4b7f0c934715310622136b45b147bea43`.
- Branch de referência: `feature/agente-colaborador`.
- SHA observado da branch de referência: `8fbebe497bf6200a253ed905a3d70af74e3b5680`.
- A PR #7 está aberta, em rascunho e não mesclada; sua base é `feature/organizacao-segura-pastas`.
- A PR #8 desta Etapa 0 está aberta, em rascunho e não mesclada; base `feature/agente-colaborador`, head `stage0/fundacao-seguranca`.
- PRs #1 a #7 estão abertas em rascunho no levantamento desta etapa. A PR #7 agrega uma cadeia de trabalho anterior; não deve ser tratada como se tudo já estivesse na `main`.

### CI observado no commit de referência

O workflow `.github/workflows/testes.yml` executou com sucesso no SHA `8fbebe497bf6200a253ed905a3d70af74e3b5680`:

- Python 3.10: sucesso.
- Python 3.11: sucesso.
- Python 3.12: sucesso.
- Windows / Python 3.12: sucesso.

O job Windows compila os arquivos e testa `runtime_guard.py`; não abre a interface Tkinter, não testa o fluxo visual completo, não testa inicialização do Windows e não substitui validação manual controlada. Os testes do Colaborador simulam o GitHub CLI; não fazem chamada real de rede.

## 4. Inventário estrutural

| Caminho | Responsabilidade observada | Observação |
|---|---|---|
| `robo.py` | Inicialização, interface, personagem, estados, movimento, animação, comandos e integração | Arquivo monolítico; cerca de 1.474 linhas na auditoria anterior |
| `01_sistema/agentes/base.py` | Serviços compartilhados: manual, nível e observações | Também centraliza caminhos de persistência |
| `01_sistema/agentes/agente1_corretor/` | Verificação de sintaxe e erros documentados | Não é ainda um revisor geral de lógica |
| `01_sistema/agentes/agente2_professor/` | Consulta o manual e respeita nível | Parte do fluxo de ensino também está em `robo.py` |
| `01_sistema/agentes/agente3_boneco/` | Prepara texto de exemplo | Não controla o motor real de animação |
| `01_sistema/agentes/agente4_memoria/` | Consulta nível e registra observações | Não controla a progressão pedagógica ponta a ponta |
| `01_sistema/agentes/agente5_supervisor/` | Roteia solicitações por palavras-chave | Roteamento simples; Professor tem caminho paralelo |
| `01_sistema/agentes/observador/` | Consulta e registra frequência e dificuldade declarada | Depende de receber contexto útil de quem chama |
| `01_sistema/agentes/observador.py` | Compatibilidade com import antigo | Wrapper de compatibilidade |
| `01_sistema/agentes/colaborador/` | Interface e serviço GitHub Issues/GitHub CLI | Modelos são acionados manualmente pelo usuário |
| `01_sistema/aulas.py` | Interface de aulas, exemplos, simulador, exercícios e progresso | Correção e simulador têm limitações identificadas |
| `02_estudo/manual_python/comandos.json` | Conteúdo de referência de Python | 53 tópicos e cinco níveis, conforme auditoria anterior |
| `02_estudo/manual_python/controle_agentes.py` | Controle auxiliar do conteúdo/agentes | Requer rastreamento de uso e dependências na etapa de arquitetura |
| `01_sistema/conversacao.py` | Contexto e adaptação de mensagens para provedores | Integração de IA externa opcional |
| `01_sistema/memoria_conversa.py` | Contagem e limpeza controlada de histórico | Diferente da memória de aprendizagem |
| `01_sistema/painel_tarefas.py` | Central visual de tarefas e ações | Interface principal de interação |
| `animation_timing.py`, `canvas_cache.py`, `physics_math.py`, `sprite_utils.py`, `runtime_guard.py` | Utilitários especializados | Existem, mas parte da lógica visual ainda permanece em `robo.py` |
| `organizador.py` | Organização, recuperação e pacote de revisão | Possui operações com efeitos no sistema de arquivos; não executar por padrão |
| `limpador.py` | Auditoria e quarentena reversível | Análise estática não prova ausência de uso |
| `manutencao.ps1` | Atualização, testes e preparação de pacote | Pode fazer fetch/pull e aplicar stash quando solicitado; requer cautela |
| `tests/` | Testes automatizados | Cobertura não equivale a validação visual ou ponta a ponta |
| `agente1/` a `agente5/` | Protótipos antigos | Não confundir com os agentes ativos em `01_sistema/agentes/` |
| `manual/`, `exercicios/`, `projetos/` | Conteúdo e materiais legados/auxiliares | Destino e duplicações devem ser decididos após mapa de dependências |

## 5. Problemas confirmados e riscos

### P0 — Inicialização automática sem consentimento

Na versão de referência, `robo.py` agenda `iniciar_windows()` com `janela.after(900, iniciar_windows)`. A função cria a pasta Startup se necessário e grava `Zoro.bat`. Isso ocorre no fluxo de inicialização do programa e contradiz o README, que afirma existir uma opção correspondente no menu.

**Ação nesta branch:** remover o agendamento automático, manter a configuração automática indisponível até existir uma ação explícita de habilitar/desabilitar, atualizar o README e adicionar teste estático que impeça regressão. Não executar o aplicativo para validar.

### P1 — Arquitetura e responsabilidades

- `robo.py` acumula responsabilidades de interface, física, comportamento, animação, integração e ciclo de vida.
- `robo.py` executa efeitos colaterais durante a importação: adquire o mutex, lê configuração/chaves, cria a raiz Tkinter, inicia `mainloop()` no escopo do módulo e, na versão auditada nesta revisão, também criava `requirements.txt` caso ele não existisse. Não há uma função `main()` protegida por `if __name__ == "__main__"`. Por isso, importar esse módulo em testes pode iniciar o aplicativo ou encerrar o processo; os testes atuais evitam importá-lo diretamente. A criação automática de `requirements.txt` foi removida nesta revisão. A Etapa 1 deve separar inicialização e lógica importável.

- Supervisor roteia por palavras-chave e pode classificar ambiguamente mensagens.
- Professor tem lógica paralela em `responder_python`, fora do fluxo principal do Supervisor.
- Boneco é uma fachada textual; animações reais são controladas em `robo.py`.
- Observador e wrapper antigo precisam de política clara de compatibilidade.
- Agentes atuais e diretórios antigos `agente1` a `agente5` podem confundir manutenção.

### P1 — Aprendizagem e progressão

- O nível atual é lido de `02_estudo/manual_python/memoria.json`.
- O progresso da sala de aulas é salvo separadamente em `progresso_aulas.json`.
- Não foi identificado fluxo confiável que converta evidências de aprendizagem em avanço de nível.
- Aula aberta/concluída não prova domínio.
- Faltam critérios explícitos de domínio, revisão espaçada, retenção e transferência para problemas novos.

### P1 — Avaliação de exercícios

Em `01_sistema/aulas.py`, a correção aceita igualdade, substring e coincidência numérica por regex. Isso permite falsos positivos, como aceitar uma resposta digitada que contém o número esperado em outro número. A correção deve ser redesenhada por tipo de exercício, com normalização explícita e critérios objetivos.

O fallback genérico de exercícios usa o campo `como` do manual como resposta esperada, embora esse campo seja uma explicação, não necessariamente uma resposta única e verificável.

### P1 — Simulador

O simulador usa AST e uma lista restrita de operações, o que é uma boa base para evitar execução livre de código. Porém, não suporta `while`, `range()`, `break` e `continue` na versão auditada. A execução de `for` depende de uma sequência já suportada pelo avaliador de expressões. Os limites de passos e operações devem ser preservados e ampliados com testes específicos.

### P1 — Integração do Colaborador

- O serviço usa GitHub CLI com argumentos, timeout e sem shell; isso reduz riscos de injeção por shell.
- Os testes simulam subprocessos e validam regras locais, não rede real.
- O filtro de segredos usa padrões conhecidos e não garante detecção de todo segredo.
- Issues/comentários ficam públicos porque o repositório está público.
- Caminhos enviados são referências, não conteúdo; modelos conectados ao GitHub podem ler os arquivos da branch indicada.
- O agente não inicia modelos nem executa código, commits, pushes ou merges.

### P2 — Interface, desempenho e validação real

- O desenho da sala de estudos possui uma largura mínima de janela elevada para um notebook de baixa resolução.
- Ainda falta uma avaliação de acessibilidade, contraste, navegação por teclado, escalonamento e mensagens de erro.
- O notebook de referência tem 4 GB de RAM e HD; otimizações devem priorizar baixo consumo e carregamento sob demanda.
- As alegações de 30 FPS e economia de memória precisam de medição no equipamento; estimativas/simulações não são medições reais.
- Não executar o Zoro no notebook durante esta etapa devido ao incidente anterior de desligamento/múltiplas janelas, cuja causa não foi determinada.

## 5.1 Fluxo real de atendimento e persistência

O fluxo observado em `robo.py` é:

```text
Entrada do usuário
  → executar_tarefa()
    → comando_local()
    → responder_agentes()
      → Supervisor (somente rotas corretor/memória/boneco e gatilho "corrigir codigo:")
    → responder_python()
      → busca manual e nível
      → abre a sala de aulas por enviar_ui(aulas=...)
      → registra consulta no observador
    → provedor de IA (se nenhuma etapa anterior respondeu)
    → histórico da conversa
```

O Professor não é encaminhado pelo Supervisor nesse fluxo: o ensino de tópicos do manual é resolvido diretamente por `responder_python()`, que consulta `base.py` e abre `01_sistema/aulas.py`. Isso confirma a duplicação de caminhos e explica por que o Supervisor ainda não é o único ponto de entrada dos agentes.

A Central de Tarefas (`01_sistema/painel_tarefas.py`) aciona diretamente callbacks definidos em `robo.py`. O Colaborador abre sua própria interface e serviço; não é iniciado pelo Supervisor.

Persistência identificada:

| Arquivo local | Conteúdo |
|---|---|
| `robo_dados.json` | Dados operacionais, histórico, notas, lembretes e flashcards |
| `config.json` | Configurações do personagem |
| `02_estudo/manual_python/memoria.json` | Campo de nível consultado pelos agentes |
| `02_estudo/manual_python/observador.json` | Frequência de consultas e dificuldade declarada |
| `02_estudo/manual_python/progresso_aulas.json` | Aulas abertas/concluídas, tentativas, acertos e última aula |

O estado do aluno está dividido em mais de um arquivo. A existência de contadores de tentativas/acertos não equivale a um modelo de domínio: a aula pode ser marcada como concluída pelo botão `Marcar como estudada`, sem exigir acerto do exercício. Isso é um problema confirmado de semântica do progresso.

## 5.2 Dependências externas e limites de execução

- `Pillow` fornece leitura, transformação e exibição de imagens.
- `requests` é usado pelo `robo.py` para comunicação com provedores de IA opcionais.
- `requirements.txt` contém uma dependência por linha; nesta revisão foram corrigidos separadores literais que deixavam as duas dependências na mesma linha.
- Tkinter e AST vêm da biblioteca padrão do Python (a disponibilidade de Tkinter depende da distribuição do Python instalada).
- GitHub CLI (`gh`) é dependência externa do Agente Colaborador e deve estar instalado/autenticado pelo usuário.
- O Agente Colaborador não usa APIs de modelos; isso não significa que o restante do Zoro esteja livre de APIs: o fluxo principal ainda possui integrações opcionais com provedores via `requests`.
- Não foi identificado arquivo de lock de dependências; `requirements.txt` usa faixas de versão, não versões reproduzíveis exatas.

## 6. Dependências e automação

Dependências declaradas em `requirements.txt`:

- Pillow: `>=10.0,<13.0`.
- requests: `>=2.31,<3.0`.

O arquivo foi corrigido para conter as duas dependências em linhas separadas. O teste de regressão verifica o conteúdo exato e impede que `robo.py` volte a referenciar `requirements.txt` no escopo de inicialização.

O projeto também usa módulos da biblioteca padrão, incluindo Tkinter, AST, threading, subprocess e pathlib. O Agente Colaborador depende do GitHub CLI instalado e autenticado, mas essa dependência externa não aparece em `requirements.txt`.

O workflow instala Pillow e executa `compileall` e `unittest` em Ubuntu para Python 3.10–3.12. No Windows, executa compilação e `test_runtime_guard.py`. Não há, neste workflow, teste de UI automatizado, teste ponta a ponta do fluxo de aprendizagem nem verificação real do GitHub CLI.

## 7. Matriz inicial de validação

| Área | Evidência atual | Lacuna |
|---|---|---|
| Sintaxe Python | CI em 3 versões | Não garante comportamento |
| Testes unitários | CI aprovado no commit de referência | Cobertura de regras e integração ainda incompleta |
| Windows | Teste do mutex e compilação | UI, Startup, atalhos e ciclo de vida não testados |
| Sala de aulas | Testes básicos do simulador e exercícios | Sem matriz ampla de construções e falsos positivos |
| Agentes | Testes de rotas e respostas básicas | Fluxo integrado ponta a ponta ausente |
| Memória | Testes de persistência/nível isolado | Progressão pedagógica não integrada |
| Colaborador | CLI simulado | Sem teste de rede real e sem garantia absoluta de filtro de segredos |
| Desempenho | Simulações e cache limitado | Sem perfil no notebook real |
| Usabilidade | Interface Tkinter existente | Sem avaliação formal de UX/acessibilidade |

## 8. Entregas da Etapa 0

- [x] Identificar repositório, branch de referência, SHA e estado das PRs.
- [x] Inventariar a estrutura principal e os componentes críticos.
- [x] Consultar o resultado de CI do commit de referência.
- [x] Registrar limitações e riscos técnicos observados.
- [x] Criar branch isolada para o trabalho da Etapa 0.
- [x] Remover inicialização automática sem consentimento e atualizar documentação.
- [x] Adicionar teste de regressão da política de Startup (execução confirmada em Ubuntu na CI).
- [x] Executar CI após a correção: Python 3.10, 3.11, 3.12 e Windows passaram; o job Windows executou também o teste de Startup. Run `53019227891`, commit `fb3480da72a6323746d4d074004648bad5528e07`.
- [x] Revisar diff, árvore, histórico e estado da branch. A auditoria complementar corrigiu o registro anterior: no estado consultado antes desta revisão, a branch estava seis commits à frente da base, sem divergência, com cinco arquivos alterados.
- [x] Documentar fluxo de atendimento, persistência e dependências externas sem executar o Zoro.
- [x] Revalidar o arquivo `requirements.txt`, remover escrita automática durante a inicialização e ampliar testes de regressão.
- [x] Executar CI após as correções complementares: Python 3.10, 3.11, 3.12 e Windows passaram. Run `53021073530`.
- [x] Revisar o diff final; a PR continua em rascunho e sem merge.

## 9. Critérios para consolidar a Etapa 0

A Etapa 0 só poderá ser marcada como consolidada quando:

1. O inventário de módulos, responsabilidades e dependências estiver completo o suficiente para orientar a Etapa 1.
2. O fluxo de inicialização não criar atalhos no Startup sem ação explícita do usuário.
3. Houver teste de regressão para essa política e todos os testes/CI passarem no commit final.
4. O README refletir exatamente o comportamento real.
5. O diff estiver limitado ao escopo da Etapa 0 e não tocar `main`, stash ou arquivos locais.
6. Os riscos conhecidos, não testados e limitações estiverem documentados sem afirmar validações inexistentes.
7. O estado final da branch, os SHAs e os resultados de CI estiverem registrados.

**Decisão anterior revogada:** a revisão complementar encontrou problemas adicionais no arquivo de dependências e na inicialização. As correções complementares foram aprovadas pela CI e o diff foi revisado. A decisão de merge da PR continua dependendo do usuário.

## 10. Registro da revisão complementar

- Branch: `stage0/fundacao-seguranca`.
- Estado anterior à revisão complementar: seis commits à frente da base `feature/agente-colaborador`, sem divergência, cinco arquivos alterados. No commit `20fe6afda0acc8172819a3e3ca5d3d0dbc189c37`, a comparação mostrava treze commits à frente da base, sem divergência, e seis arquivos alterados.
- CI do estado anterior: execução [53019710703](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53019710703), commit `6aebe4bf21d4fdb228dde66daefeed6b6b10ff9b`; Python 3.10, 3.11, 3.12 e Windows passaram.
- Problemas adicionais encontrados: criação de `requirements.txt` durante a inicialização e arquivo de dependências com separadores `\\n` literais em uma única linha.
- Correções nesta revisão: removida a escrita automática de dependências de `robo.py`; arquivo `requirements.txt` corrigido para duas linhas reais; testes estáticos ampliados para impedir a referência/criação automática do arquivo no escopo de inicialização e validar as dependências.
- Commit que contém as correções de código e testes: `9edeae5a10944d07c38b0a8bb0780aa716356290`.
- CI da revisão complementar: execução [53021306689](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53021306689), concluída com sucesso no commit `20fe6afda0acc8172819a3e3ca5d3d0dbc189c37` em Python 3.10, 3.11, 3.12 e Windows.
- O job Windows aprovou os testes de mutex e a política de inicialização; as três versões de Python aprovaram a suíte completa.
- O aplicativo não foi iniciado; nenhuma validação visual ou medição de desempenho no notebook foi realizada.
- PR #8 permanece aberta, em rascunho e sem merge.

**Decisão:** as correções complementares da Etapa 0 foram testadas e aprovadas na CI. O aplicativo não foi iniciado. A PR permanece em rascunho e sem merge; a Etapa 1 aguarda a decisão do usuário sobre a PR.
