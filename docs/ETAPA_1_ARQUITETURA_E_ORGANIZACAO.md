# Etapa 1 — Arquitetura e organização

**Estado:** implementação e revisão técnica da Etapa 1 concluídas na pilha de branches (PRs #8, #9 e #11), aguardando validação visual/de desempenho por Raphael no Windows 10 e decisão de integração da pilha. As PRs permanecem abertas, em rascunho e sem merge; `main` não foi alterada.

## 1. Objetivo

Reduzir o acoplamento do projeto sem alterar o comportamento funcional do Zoro. A arquitetura deve permitir importar, testar e reutilizar componentes sem iniciar a interface, adquirir mutex, ler configurações ou disparar tarefas automaticamente.

A separação será incremental, com limites explícitos entre:
- ponto de entrada e ciclo de vida do aplicativo;
- interface Tkinter e apresentação;
- lógica de domínio e comportamento do personagem;
- persistência e caminhos de arquivos;
- serviços externos e agentes.

## 2. Regras de execução

- Trabalhar somente nesta branch.
- Não alterar `main`, a branch da Etapa 0, a PR #8, arquivos locais ou stash.
- Não iniciar o aplicativo no notebook do usuário.
- Não executar organizador, limpador ou scripts de manutenção.
- Preservar a interface e o comportamento existentes, salvo correção aprovada e documentada.
- Fazer mudanças pequenas e reversíveis.
- Para cada subetapa: planejar, implementar, testar, analisar, corrigir, testar novamente, revisar diff e documentar.
- Não avançar para a subetapa seguinte se a atual tiver falhas.

## 3. Diagnóstico inicial

Na branch de origem, `robo.py` tinha aproximadamente 1.470 linhas e concentrava:
- imports e configuração;
- mutex e carregamento de chaves;
- caminhos e persistência;
- gerenciamento de dados;
- integração com provedores de IA;
- roteamento de comandos e agentes;
- classes de sprite, animação, movimento e comportamento;
- criação de janelas Tkinter, eventos, callbacks e loop principal.

A criação de `tk.Tk()`, a inicialização do personagem e a chamada de `mainloop()` ocorriam no escopo do módulo. Portanto, importar `robo` podia iniciar o aplicativo ou produzir efeitos colaterais. Não havia ponto de entrada explícito protegido por `if __name__ == "__main__"`.

Não foram encontrados imports diretos de `robo` nos arquivos pesquisados do repositório. A interface e os módulos auxiliares recebem callbacks definidos pelo arquivo principal.

## 4. Subetapas planejadas

### 1.1 — Ponto de entrada seguro
- [x] Criar a função explícita `main()` e proteger a execução por `if __name__ == "__main__"`.
- [x] Mover inicialização, imports de runtime e criação de interface para dentro de `main()`.
- [x] Converter referências mutáveis antes globais para escopo não local da função principal.
- [x] Criar teste de importação em subprocesso, sem carregar Tkinter, Pillow ou requests.
- [x] Incluir a branch `stage1/**` na CI e executar o teste de importação também no Windows.
- [x] Validar CI em todas as versões suportadas e revisar o diff final.

Esta subetapa é uma separação inicial do ciclo de vida. Ela não representa a divisão final de `robo.py` em módulos especializados.

### 1.2 — Mapa de dependências
- [x] Mapear imports, chamadas e dependências entre interface, domínio, persistência, agentes e serviços.
- [x] Identificar ciclos, duplicações, dependências de estado global e APIs internas usadas por outros módulos.
- [x] Definir interfaces de comunicação antes de mover código; fronteiras e contratos propostos registrados abaixo.

### 1.3 — Separação de configuração e caminhos
- [x] Centralizar caminhos de dados, configuração, chaves, sprites e manual em `01_sistema/caminhos.py`, sem leitura/escrita no import.
- [x] Usar a classe central no ponto de entrada, nos serviços dos agentes e no serviço do Colaborador; manter a busca de manual e imagem com a ordem legada.
- [x] Preservar os nomes, formatos e localizações dos arquivos JSON existentes.
- [x] Testar raiz injetada, caminhos padrão, ordem de busca, ausência de criação de pastas e importação sem efeitos colaterais.
- [x] Executar os testes de caminhos no Windows e na suíte Python.

### 1.4 — Persistência
- [x] Extrair primitivas JSON de leitura e gravação atômica para `01_sistema/persistencia.py`.
- [x] Preservar políticas específicas de fallback, validação e backup nos chamadores.
- [x] Testar gravação, JSON corrompido, backup com timestamp, cópia profunda do padrão e importação sem efeitos colaterais.
- [x] Executar os testes de persistência também no Windows.

### 1.5 — Separação de serviços externos
- [x] Extrair chamadas aos provedores de IA de `robo.py` para `01_sistema/servico_ia.py`; a colaboração GitHub já possui serviço separado.
- [x] Preservar ordem dos provedores, endpoints, modelos, timeouts, tratamento de falhas, autenticação e comportamento offline.
- [x] Manter interfaces visuais dependentes de contratos/callbacks, sem executar chamadas de rede diretamente nos widgets.

### 1.6 — Organização do núcleo e da interface
- [x] Extrair `AnimationPlayer` para `01_sistema/animacao.py`, com dependências de imagem injetadas.
- [x] Extrair `SpriteManager` para `01_sistema/sprites.py`, com diretório, estados, dimensões, imagem e preparador de sequência injetados.
- [x] Extrair `MovementController` para `01_sistema/movimento.py`, com dimensões, configuração e funções de física injetadas.
- [x] Extrair `DataManager` para `01_sistema/gerenciador_dados.py`, com persistência e logger injetados.
- [x] Extrair `BehaviorController` para `01_sistema/comportamento.py`, com personagem, estados, ações e callbacks injetados.
- [x] Extrair o modelo `Zoro` para `01_sistema/personagem.py`, com movimento, animação e transições injetados.
- [x] Substituir testes AST por testes diretos dos módulos e verificar importação sem Tkinter/Pillow.
- [x] Executar testes dos componentes extraídos também no Windows.
- [x] Separar a janela Tk e o coordenador de ciclo de vida em modulos proprios (subetapas 1.8 e 1.17).
- [ ] Extrair completamente os callbacks restantes e a composicao do runtime de `01_sistema/aplicacao.py` (divida registrada; fora do escopo da 1.17).
- [x] Evitar mover arquivos legados ou alterar pastas sem mapa de dependências e testes.

## 5. Fora do escopo desta etapa

- Reescrever os agentes ou criar um novo orquestrador.
- Alterar progressão pedagógica, correção de exercícios ou simulador.
- Reformular o design da interface.
- Fazer otimização de desempenho sem medições.
- Remover diretórios legados ou executar ferramentas de limpeza.
- Alterar a integração do Colaborador ou publicar dados sensíveis.

## 6. Critérios de conclusão da Etapa 1

1. Importar os módulos principais não cria janelas, não inicia loops, não adquire mutex e não altera arquivos.
2. O ponto de entrada do aplicativo é explícito e único.
3. As responsabilidades e dependências entre módulos estão documentadas.
4. Configuração, persistência, serviços, domínio e interface possuem fronteiras testáveis.
5. Não há regressões nos testes existentes.
6. CI passa em Python 3.10, 3.11, 3.12 e Windows.
7. O diff é limitado à Etapa 1 e a documentação registra riscos e limitações.
8. O aplicativo não é iniciado no notebook do usuário durante esta etapa.


## 7. Mapa de dependências — subetapa 1.2

### 1.7 — Ponto de entrada e runtime
- [x] Reduzir `robo.py` a um ponto de entrada mínimo.
- [x] Mover a composição do runtime para `01_sistema/aplicacao.py`, mantendo `main()` explícito.
- [x] Preservar referências ao arquivo de entrada real (`robo.py`) para abrir o código e montar comandos de inicialização.
- [x] Testar importação segura tanto do ponto de entrada quanto do módulo de aplicação.
- [ ] Concluir a separação dos eventos, menus e callbacks visuais restantes sem alterar o comportamento.

### 1.8 — Fronteira da interface Tk
- [x] Extrair criação da janela, canvas, fechamento e mainloop para `01_sistema/interface_tk.py`.
- [x] Centralizar criação de janelas auxiliares, bindings do canvas e protocolo de fechamento.
- [x] Injetar o toolkit Tk no serviço, sem importar tkinter durante a importação do módulo.
- [x] Testar a fronteira com toolkit falso, sem abrir janela real.
- [x] Executar os testes da interface também no Windows.
- [ ] Extrair menus, atalhos e callbacks visuais restantes sem mudar o comportamento da UI.

### 1.9 — Diálogo de entrada
- [x] Extrair a caixa de entrada e o visualizador de código para `01_sistema/dialogos_tk.py`.
- [x] Injetar criação de janela, dimensões, posição, fontes, renderização de imagem e callbacks.
- [x] Testar envio, Escape, fechamento, foco, duplicidade, limites de tela e temporizador de geração com widgets falsos.
- [x] Executar testes dos diálogos no Windows.
- [ ] Extrair menus e callbacks visuais restantes.

### 1.10 — Gestos do mouse
- [x] Extrair arrasto, movimento, clique e clique duplo para `01_sistema/interacoes_tk.py`.
- [x] Injetar personagem, dimensões, relógio e callbacks, sem importar Tkinter/Pillow no módulo.
- [x] Preservar limiar de arrasto, limites da tela, velocidade de soltura, transições FALL/LAND e abertura do painel por clique duplo.
- [x] Testar os gestos com personagem e relógio falsos.
- [x] Executar a suíte Python e os testes específicos no Windows.
- [ ] Extrair atalhos de teclado, monitoramento do atalho global e coordenação do painel de tarefas.

### 1.11 — Atalhos locais e globais
- [x] Extrair os atalhos locais e o monitoramento de Ctrl+Alt+Z para `01_sistema/atalhos_tk.py`.
- [x] Injetar janela, callbacks, sinal de encerramento, nome do sistema, consulta de teclas e logger.
- [x] Preservar os atalhos locais Ctrl+Shift+Q e Ctrl+Shift+P e a consulta global em intervalo de 80 ms no Windows.
- [x] Interromper o monitoramento ao encerrar ou desativar o controlador.
- [x] Testar combinações, transição de pressionamento, erro de consulta, encerramento e importação isolada sem API nativa.
- [x] Executar a suíte Python e os testes específicos no Windows.
- [ ] Extrair a coordenação de abertura do painel e o mapa de ações da aplicação.

### 1.12 — Coordenação do painel de tarefas
- [x] Extrair o mapa de ações e a coordenação de abertura/restauração para `01_sistema/painel_tarefas_controller.py`.
- [x] Injetar personagem, fila, callbacks, seletor aleatório e tipo de erro da interface.
- [x] Preservar as ações de conversa, aulas, notas, flashcards, movimento, pausa, ocultação e encerramento.
- [x] Manter a criação da interface do painel sob demanda, sem importar Tkinter ao carregar o controlador.
- [x] Testar ações, prevenção de janelas duplicadas, restauração, falha de criação e importação isolada.
- [x] Executar a suíte Python e os testes específicos no Windows.
- [ ] Separar a construção visual de `PainelTarefas` da dependência direta de Tkinter e adicionar testes com widgets falsos.

### 1.13 — Interface do painel de tarefas
- [x] Remover o import de Tkinter do escopo do módulo `painel_tarefas.py`.
- [x] Injetar toolkit, messagebox e callback do Colaborador na construção do painel.
- [x] Preservar layout, botões, atalhos Escape, rolagem, ações e tratamento de fechamento.
- [x] Testar construção da interface, ações, rolagem, temporizador, fechamento e importação sem Tkinter/Pillow com widgets falsos.
- [x] Executar os testes específicos no Windows.
- [ ] Revisar a experiência visual em ambiente apropriado, sem executar o aplicativo no notebook atual.

### 1.14 — Visibilidade da janela
- [x] Extrair ocultar, mostrar e alternar visibilidade para `01_sistema/visibilidade_tk.py`.
- [x] Injetar janela, tipo de erro Tk e logger, sem importar Tkinter no módulo.
- [x] Preservar withdraw, deiconify, topmost, lift, foco e tratamento de TclError.
- [x] Testar os caminhos de mostrar/ocultar, alternância e falhas com janela falsa.
- [x] Executar os testes específicos no Windows.
- [ ] Revisar o ciclo completo de vida e encerramento da janela sem iniciar o aplicativo.

### 1.15 — Fila de eventos da interface
- [x] Extrair o consumo da fila `fila_ui` para `01_sistema/eventos_ui.py`.
- [x] Injetar fila, estado visual, personagem, sinal de encerramento, agendamento e callbacks.
- [x] Preservar atualização de estado, proteção temporária, abertura de aulas, visualização de código e mapa de ações.
- [x] Testar fila vazia, mensagens, ações protegidas, personagem no ar/arrastando, falhas de visualização e encerramento.
- [x] Executar os testes específicos no Windows.
- [ ] Separar o desenho do personagem e os elementos do Canvas do ciclo principal da aplicação.

### 1.16 — Renderização do personagem
- [x] Extrair o ciclo de desenho do Canvas para `01_sistema/renderizador_tk.py`.
- [x] Injetar janela, Canvas, personagem, controlador de comportamento, configuração, itens gráficos e funções de agendamento.
- [x] Preservar atualização de física/animação, sprite, corte de espada, sombra, balão, Zzz, indicador de pensamento, geometria e FPS.
- [x] Testar desenho, pausa, encerramento, alteração de FPS e importação sem Tkinter/Pillow com objetos falsos.
- [x] Executar a suíte Python e os testes específicos no Windows.
- [ ] Fazer inspeção visual real em ambiente apropriado; não executar no notebook atual.

### Direção principal das dependências

```text
robo.py / main()  (composition root e ciclo de vida)
  ├── utilitários puros: animation_timing, canvas_cache, physics_math
  ├── sprites: sprite_utils + Pillow
  ├── agentes/base.py  (manual, nível e observações)
  ├── agente5_supervisor
  │     ├── agente1_corretor ─┐
  │     ├── agente2_professor ├── agentes/base.py
  │     └── agente4_memoria ──┘
  ├── conversacao.py e memoria_conversa.py
  ├── aulas.py  (recebe janela, caminhos e callback)
  └── painel_tarefas.py  (recebe janela e mapa de callbacks)
          └── colaborador/interface.py
                  └── colaborador/servico.py
                          └── GitHub CLI (gh)
```

O diagrama representa os caminhos ativos observados, não todas as referências possíveis do repositório. Parte das dependências é carregada dinamicamente por `importlib`.

### Responsabilidades e fronteiras observadas

| Módulo | Papel real | Contrato atual |
|---|---|---|
| `robo.py` | Composição do aplicativo, estado do personagem, interface, comandos e worker | `main()` inicia runtime; callbacks internos são passados aos painéis |
| `01_sistema/agentes/base.py` | Busca do manual, nível, observações e JSON | Funções de serviço com caminhos globais definidos no módulo |
| `agente5_supervisor/agente5.py` | Classificação e roteamento | Retorna agente/resposta; carrega outros agentes dinamicamente |
| `agente1_corretor`, `agente2_professor`, `agente4_memoria` | Serviços especializados | Importam funções de `base.py`; não precisam da janela Tk |
| `agente3_boneco` | Prepara texto de exemplo | Não é chamado pelo Supervisor atual; o Supervisor responde com texto fixo sobre animação |
| `conversacao.py` | Montagem/normalização de mensagens | Funções independentes da interface |
| `memoria_conversa.py` | Validação de confirmação e contagem de histórico | Funções puras |
| `aulas.py` | Interface de aula, simulador e progresso | Construtor recebe janela, caminhos, nível e callback |
| `painel_tarefas.py` | Interface de ações | Construtor recebe janela e dicionário de callbacks |
| `colaborador/interface.py` | Interface assíncrona da colaboração | Usa fila/thread e delega operações ao serviço |
| `colaborador/servico.py` | Validação de arquivos, Issues e relatórios | Chama `gh` somente quando funções são acionadas |
| `runtime_guard.py` | Mutex nativo Windows | Funções explícitas de adquirir/liberar |
| utilitários de animação/física/cache | Cálculos e cache sem interface | Funções independentes e já cobertas por testes específicos |

### Fluxos de chamada confirmados

1. Conversa: `executar_tarefa()` → `comando_local()` → `responder_agentes()` → `responder_python()` → provedor de IA, conforme a primeira resposta disponível.
2. O Supervisor só recebe pedidos de corretor, memória e boneco. O ensino do manual é resolvido separadamente por `responder_python()`; portanto, o Professor não é o roteador único.
3. A sala de aulas é carregada sob demanda e recebe a janela principal, caminhos do manual/progresso e callback de estado.
4. O painel recebe um dicionário de ações; a UI não importa `robo.py`. Essa injeção de callbacks é uma fronteira útil a preservar.
5. A interface do Colaborador delega à camada `servico.py`; o serviço não inicia modelos de IA e executa o CLI somente em chamadas explícitas.

### Persistência e duplicações

| Estado | Responsável atual | Arquivo |
|---|---|---|
| Notas, lembretes, flashcards e histórico | `DataManager` em `robo.py` | `robo_dados.json` |
| Preferências do personagem | `robo.py` | `config.json` |
| Nível do aluno | `agentes/base.py` | `02_estudo/manual_python/memoria.json` |
| Dificuldades/consultas | `agentes/base.py` | `02_estudo/manual_python/observador.json` |
| Aulas e tentativas | `aulas.py` | `02_estudo/manual_python/progresso_aulas.json` |
| Conteúdo do manual | `base.py` e `aulas.py` | `02_estudo/manual_python/comandos.json` |

Existem três implementações de leitura/escrita JSON (`carregar_json` em `robo.py`, `_ler_json`/`_salvar_json` em `base.py` e `ler_json`/`salvar_json` em `aulas.py`). Elas têm tratamento de erro e garantias diferentes. A próxima camada de persistência deve preservar contratos e caminhos existentes; não consolidar arquivos de dados sem migração explícita.

### Riscos e dívidas técnicas encontrados

- `robo.py` continua sendo um monólito: a subetapa 1.1 isolou o ciclo de vida, mas não reduziu as responsabilidades nem o tamanho do arquivo.
- `responder_python()` duplica busca do manual, nível e observador que também existem em `base.py`.
- `controle_agentes.py` altera `sys.path` durante importação; agentes 1–4 têm fallback semelhante quando importados fora do pacote.
- `observador.py` e a pasta/pacote `observador/` coexistem com o mesmo nome, criando ambiguidade de resolução e compatibilidade.
- Há diretórios legados `agente1/` a `agente5/` na raiz e agentes ativos em `01_sistema/agentes/`; não remover nem mover sem análise de referências.
- Não foi encontrado ciclo de importação estático entre os módulos ativos inspecionados. Como há imports dinâmicos, isso não prova ausência de todos os ciclos em runtime.
- Os módulos visuais importam Tkinter no topo, mas instanciam janelas somente quando seus construtores são chamados. A importação segura desses módulos ainda precisa de teste específico.
- A persistência é distribuída e alguns módulos mantêm caminhos globais, o que dificulta testes paralelos e injeção de dependências.

### Fronteiras propostas para as próximas subetapas

1. Criar um módulo de caminhos/configuração sem I/O no import; fornecer caminhos explicitamente aos serviços.
2. Criar uma camada de persistência com leitura validada e gravação atômica, preservando os arquivos e formatos atuais.
3. Extrair primeiro lógica pura (cálculo, estado e transformação) antes de mover widgets Tkinter.
4. Manter UI dependente de contratos/callbacks, nunca fazer módulos de domínio importarem a janela principal.
5. Só depois avaliar migração de agentes e diretórios legados, com testes de compatibilidade.

## 8. Registro de execução

### 2026-12-31 — Subetapa 1.1

- Branch criada a partir do commit `df676c8a531791a916f3fa175b3cad5669e5d4a2` da Etapa 0.
- `robo.py` foi encapsulado em `main()`; o arquivo só chama a função quando executado diretamente.
- Imports de runtime, mutex, leitura de configuração, criação de Tkinter e loop principal agora ficam dentro de `main()`.
- Referências antes declaradas como `global` foram convertidas para `nonlocal`, mantendo o estado no escopo de execução.
- Adicionado `tests/test_robo_import.py`, que importa o módulo em processo isolado e verifica que Tkinter, Pillow e requests não são carregados.
- CI atualizada para disparar em `stage1/**` e executar o teste de importação no Windows.
- Primeira CI identificou incompatibilidade no teste AST de `AnimationPlayer`, que esperava a classe no escopo do módulo. O teste foi corrigido para percorrer a árvore AST.
- CI final aprovada no commit `865ce9b47023aac6ee5b41f1cf1799b0a48c9cf8`: execução push [53022419806](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53022419806) e execução pull request [53022425356](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53022425356). Os quatro jobs passaram: Python 3.10, 3.11, 3.12 e Windows.
- No Windows passaram compilação, teste do mutex, política de Startup e importação segura.
- A suíte completa foi executada em três versões de Python; o teste novo confirmou importação sem carregar Tkinter, Pillow, requests, `runtime_guard` ou o pacote `01_sistema`.
- Diff revisado: cinco arquivos alterados nesta PR, branch quatro commits à frente da base no momento da revisão, sem divergência. `robo.py` permanece com aproximadamente 1.477 linhas; a mudança atual isola o ciclo de vida, não conclui a divisão em módulos.
- O aplicativo não foi iniciado.

### 2026-12-31 — Subetapa 1.2

- Inventariados os módulos ativos de interface, agentes, colaboração, conversa, memória, aulas e utilitários.
- Mapeados os fluxos de conversa, abertura da sala de aulas, painel de tarefas e execução do Colaborador.
- Confirmado que o painel e a sala de aulas recebem callbacks e dependências por parâmetro; essa fronteira deve ser preservada.
- Identificada duplicação de leitura/gravação JSON em `robo.py`, `agentes/base.py` e `aulas.py`.
- Identificados caminhos globais em `base.py`, mutações de `sys.path` em `controle_agentes.py` e fallbacks dos agentes 1–4, além da colisão de nomes entre `observador.py` e o pacote `observador/`.
- Não foi encontrado ciclo de importação estático nos módulos ativos inspecionados; imports dinâmicos ainda exigem atenção.
- Nenhum arquivo legado foi movido ou removido. Nenhum comportamento funcional foi alterado nesta subetapa.
- Próxima prioridade: definir caminhos/configuração explícitos e testáveis antes de consolidar persistência.

### 2026-12-31 — Subetapa 1.3

- Criado `01_sistema/caminhos.py` com `CaminhosProjeto`, raiz injetável e propriedades para arquivos/pastas de dados, configuração, chaves, sprites e manual.
- A resolução de caminhos padrão não lê nem grava arquivos durante importação. A busca de manual e imagem só consulta o sistema de arquivos quando os métodos explícitos são chamados.
- `robo.py` passou a usar o serviço central para raiz, sprites, dados, configuração, chaves, manual e imagem-base.
- `01_sistema/agentes/base.py` e `01_sistema/agentes/colaborador/servico.py` passaram a obter a raiz e seus caminhos pelo módulo central.
- A ordem de busca legada do manual e da imagem foi preservada. Nenhum arquivo JSON foi movido, renomeado ou migrado.
- `tests/test_caminhos.py` cobre raiz do projeto, caminhos padrão, prioridade de manual/imagem, ausência de criação de pastas e importação sem carregar runtime.
- CI aprovada no commit `1c4744f9872ae2766913f11cf100aa81af8b5234`: push [53023682031](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53023682031) e pull request [53023688737](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53023688737), com sucesso em Python 3.10, 3.11, 3.12 e Windows.
- O job Windows executou os testes de mutex, política de Startup, importação segura e resolução de caminhos.
- Exceção documentada: `02_estudo/manual_python/controle_agentes.py` ainda mantém o bootstrap de `sys.path` para execução direta; os fallbacks dos agentes 1–4 também permanecem. Eles serão tratados depois de confirmar a forma de execução compatível.
- O aplicativo não foi iniciado. Não houve alteração dos dados locais do usuário.

### 2026-12-31 — Subetapa 1.4

- Criado `01_sistema/persistencia.py` com leitura JSON de baixo nível e gravação atômica compartilhada.
- `robo.py` delega leitura, gravação e recuperação de JSON corrompido ao serviço. A política anterior foi preservada: somente objetos/dicionários são aceitos, o padrão é copiado profundamente e arquivos corrompidos recebem backup com timestamp.
- `agentes/base.py` e `aulas.py` usam as primitivas compartilhadas, mantendo seus fallbacks anteriores (cópia rasa de dicionário no serviço base e retorno de dicionário padrão na sala de aulas).
- A camada comum propaga erros de leitura; os chamadores decidem se retornam padrão, criam backup ou tratam a falha. Nenhum formato, nome ou localização de arquivo JSON foi alterado.
- Testes cobrem leitura de objetos/listas, propagação de erro, gravação atômica, ausência de efeitos colaterais no import, fallback de tipo, cópia profunda e backup do JSON corrompido.
- CI aprovada no commit `b1d9449bf341cfb5ae9b55d9ba1b00bf5de45c8b`: push [53024668878](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53024668878) e pull request [53024674840](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53024674840), sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 118 testes, com 2 skips esperados. O job Windows também passou nos testes específicos de persistência JSON.
- Não foi realizada migração de dados nem alterado qualquer arquivo de dados do usuário.
- O aplicativo não foi iniciado.

### 2026-12-31 — Subetapa 1.5

- Criado `01_sistema/servico_ia.py`; o controlador de IA saiu de `robo.py`.
- Chaves, serviço de conversa, leitura do histórico, cliente HTTP e logger são dependências injetadas. O serviço não conhece Tkinter nem importa a janela principal.
- `requests` só é importado quando há uma chave válida e a primeira chamada externa é solicitada; importar o serviço não carrega requests nem abre conexão.
- Preservada a ordem de fallback Groq → Gemini → NVIDIA → Cohere, com endpoints, modelos, payloads, cabeçalhos e timeouts existentes.
- O Colaborador mantém a fronteira anterior entre `interface.py` e `servico.py`; a UI continua delegando operações ao serviço.
- Adicionados testes com cliente HTTP falso para sucesso Groq, fallback Groq→Gemini, fallback NVIDIA→Cohere, chaves placeholder e importação sem rede/dependências visuais.
- CI push aprovada no commit `225ce3eed7ac7fbe5417c281f6ca7d8db7a3b7d0`: execução [53025265852](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53025265852), sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 124 testes, com 2 skips esperados. O job Windows também executou os testes simulados do serviço de IA.
- Nenhuma API externa foi chamada durante a validação; todos os testes usaram respostas simuladas.
- O aplicativo não foi iniciado.

### 2026-12-31 — Subetapa 1.6 (em andamento)

- Extraída a classe `AnimationPlayer` de `robo.py` para `01_sistema/animacao.py`, com imagem e fábrica de PhotoImage injetadas.
- Extraída `SpriteManager` para `01_sistema/sprites.py`; o módulo recebe diretório, estados, dimensões, módulo de imagem e preparador de sequência, sem importar Pillow/Tkinter.
- Extraída `MovementController` para `01_sistema/movimento.py`; dimensões de tela/janela, configuração e funções físicas são injetadas.
- Extraída `DataManager` para `01_sistema/gerenciador_dados.py`; caminho, leitura, gravação e logger são injetados. A normalização de listas e `foco_total` foi preservada.
- Extraído `BehaviorController` para `01_sistema/comportamento.py`; personagem, estado da UI, estados protegidos/temporários, ações, posição, fala e aleatoriedade são dependências injetadas.
- Extraído o modelo `Zoro` para `01_sistema/personagem.py`; movimento, animação, relógio, aleatoriedade e mapa de transições são injetados. O módulo não conhece Tkinter nem Pillow.
- `robo.py` instancia os componentes no runtime e mantém a composição com os callbacks da interface. Não restaram declarações de classes em `robo.py`.
- Os testes AST foram substituídos por testes diretos dos módulos; importação isolada verifica ausência de Tkinter/Pillow.
- Cobertos energia, tédio, sono, transições protegidas, proximidade do cursor, ações espontâneas, estado do personagem, pulo, animação, movimento e persistência.
- Duas falhas intermediárias foram corrigidas antes da validação final: indentação do bloco de imports e fixture de transições no teste do modelo Zoro.
- CI push [53028096029](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53028096029) e pull request [53028101709](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53028101709), sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 162 testes, com 2 skips esperados; o job Windows executou também os testes de comportamento e do modelo de personagem.
- `robo.py` está com 1.015 linhas e não contém declarações de classes. Ainda concentra a composição, callbacks e interface Tk; a separação do ciclo de vida não está concluída.
- O aplicativo não foi iniciado.

### 2026-12-31 — Subetapa 1.7

- `robo.py` foi reduzido a um ponto de entrada mínimo que importa `01_sistema.aplicacao` somente dentro de `main()`.
- O corpo anterior de `main()` foi movido para `01_sistema/aplicacao.py`; o módulo pode ser importado sem carregar Tkinter, Pillow, requests ou o runtime guard.
- A raiz do projeto é obtida por `CaminhosProjeto.do_projeto()`. Referências a `__file__` foram substituídas por `ARQUIVO_ENTRADA = CAMINHOS.raiz / "robo.py"` para manter ações de abrir/copiar o código e comandos de inicialização apontando ao arquivo correto.
- Testes verificam a guarda principal de `robo.py`, importação sem execução e importação isolada do módulo de aplicação.
- CI push [53028490842](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53028490842) e pull request [53028497025](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53028497025): sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 163 testes, com 2 skips esperados.
- O runtime ainda está concentrado em `01_sistema/aplicacao.py`; a separação da interface Tk, eventos e ciclo de vida permanece pendente.

### 2026-12-31 — Subetapa 1.8

- Criado `01_sistema/interface_tk.py` para criação/configuração da janela principal, canvas, janelas auxiliares, bindings do canvas, protocolo de fechamento e mainloop.
- O módulo recebe o toolkit Tk por injeção e não importa tkinter durante a importação.
- `aplicacao.py` delega criação/fechamento da janela, criação do canvas, criação de Toplevels, bindings do canvas e mainloop; mantém referências locais para preservar os callbacks existentes.
- Testes com toolkit falso validam transparência, topmost, dimensões, janelas auxiliares, bindings, fechamento e início explícito do loop.
- CI push [53029147449](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53029147449) e pull request [53029152096](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53029152096): sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 172 testes, com 2 skips esperados.
- Menus, diálogos e callbacks visuais ainda permanecem em `aplicacao.py`; não houve execução visual do aplicativo.

### 2026-12-31 — Subetapa 1.9

- Extraída a caixa de entrada e o visualizador de código para `01_sistema/dialogos_tk.py`.
- O diálogo de entrada recebe toolkit, fábrica de janela, dimensões, posição e callbacks; o visualizador recebe Pillow, fábrica de PhotoImage, fontes e formatação por injeção. O módulo não importa tkinter/Pillow durante a importação.
- `aplicacao.py` mantém apenas a coordenação do estado Zoro, fila e conteúdo; widgets, geometria, foco, Return/Escape, renderização da imagem, rolagem e fechamento ficam no serviço.
- O visualizador preserva o temporizador de fechamento de 45 segundos e usa um contador de geração para impedir que um timer antigo feche uma janela recém-aberta.
- Testes com widgets falsos cobrem entrada, prevenção de duplicidade, envio de texto limpo, Escape, fechamento, foco, limites de tela, renderização, fechamento temporizado e proteção entre gerações.
- Uma falha intermediária foi apenas no teste simulado: o callback Escape foi chamado sem o argumento de evento; o teste foi corrigido para simular o evento real.
- CI push [53030324145](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53030324145) e pull request [53030334277](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53030334277): sucesso em Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 184 testes, com 2 skips esperados.
- Menus, atalhos e callbacks visuais restantes continuam em `aplicacao.py`; a caixa de entrada e o visualizador de código já foram extraídos. Nenhuma janela real foi aberta.
### 2026-12-31 — Subetapa 1.10

- Extraído o controlador de gestos para `01_sistema/interacoes_tk.py`; `aplicacao.py` instancia o serviço e entrega os callbacks à interface.
- O módulo recebe personagem, largura da tela, largura da janela, relógio e callbacks por injeção; não importa Tkinter/Pillow.
- Preservados arrasto, limiar mínimo de movimento, limites de tela, velocidade horizontal ao soltar, transições FALL/LAND e abertura do painel por clique duplo.
- Testes simulam personagem, eventos e relógio; cobrem movimento abaixo do limiar, arrasto, limites, velocidade, queda, pouso, clique duplo e importação isolada.
- A primeira CI encontrou apenas uma comparação exata inadequada de ponto flutuante no teste; substituída por `assertAlmostEqual`.
- CI push [53046345481](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53046345481): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 192 testes, com 2 skips esperados. O Windows também executou os 8 testes específicos do controlador.
- Atalhos de teclado, atalho global e coordenação do painel de tarefas continuam pendentes. Nenhuma janela real foi aberta.
### 2026-12-31 — Subetapa 1.11

- Extraído o controlador de atalhos para `01_sistema/atalhos_tk.py`; `aplicacao.py` injeta janela, callbacks, sinal de encerramento e nome do sistema.
- Preservados Ctrl+Shift+Q para encerrar, Ctrl+Shift+P para pausar e Ctrl+Alt+Z para alternar a visibilidade no Windows.
- A consulta de teclas usa provedor injetável nos testes; a API nativa do Windows só é carregada quando o monitoramento global é acionado.
- O controlador para de consultar teclas quando o aplicativo encerra ou quando é desativado.
- Testes simulam janela, estado de encerramento e teclas; cobrem ativação, transição de pressionamento, liberação, repetição, falha de consulta e importação isolada.
- CI push [53046717901](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53046717901): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 200 testes, com 2 skips esperados. O Windows executou também os 8 testes específicos de atalhos.
- A coordenação do painel de tarefas e o mapa de ações ainda permanecem em `aplicacao.py`; nenhuma janela real foi aberta.
### 2026-12-31 — Subetapa 1.12

- Extraído o mapa de ações e a coordenação de abertura/restauração para `01_sistema/painel_tarefas_controller.py`.
- O controlador recebe personagem, fila, callbacks, seletor aleatório, tipo de erro da interface e fábrica opcional por injeção.
- Preservadas as ações do painel: conversa, aulas, notas, flashcards, caminhar, correr, pular, treinar, espada, descansar, pausar, ocultar e sair.
- A criação de `PainelTarefas` continua sob demanda; importar o controlador não carrega Tkinter/Pillow.
- Testes simulam painel, janela e callbacks; cobrem ações, restauração de janela existente, substituição de janela fechada, falhas e importação isolada.
- CI push [53047021388](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53047021388): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 209 testes, com 2 skips esperados. O Windows executou também os 9 testes específicos do controlador do painel.
- A construção visual de `PainelTarefas` ainda usa Tkinter diretamente e permanece como próxima separação; nenhuma janela real foi aberta.
### 2026-12-31 — Subetapa 1.13

- O módulo `01_sistema/painel_tarefas.py` deixou de importar Tkinter no escopo global.
- A classe `PainelTarefas` recebe toolkit, messagebox e callback do Colaborador por injeção; o import padrão do Tk acontece somente na construção real do painel.
- Preservados layout, botões, ações, rolagem, Escape, fechamento por protocolo, temporizador de ajuste e abertura do Colaborador.
- Criados widgets falsos para testar a construção do painel sem abrir janela real.
- Testes cobrem estrutura, botões, agendamento de ações, Colaborador, rolagem, fechamento, ajuste da área rolável e importação sem Tkinter/Pillow.
- CI push [53047381159](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53047381159): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 216 testes, com 2 skips esperados. O Windows executou também os 7 testes específicos da interface do painel.
- A revisão visual real permanece pendente; nenhuma janela foi aberta no notebook.
### 2026-12-31 — Subetapa 1.14

- Extraído o controle de visibilidade para `01_sistema/visibilidade_tk.py`.
- O controlador recebe janela, classe de erro Tk e logger por injeção; não importa Tkinter.
- Preservados ocultar por `withdraw`, restaurar por `deiconify`, `-topmost`, `lift` e foco, além da alternância baseada no estado `withdrawn`.
- Testes com janela falsa cobrem ocultar, mostrar, alternar e falhas de janela.
- CI push [53047671146](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53047671146): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 223 testes, com 2 skips esperados. O Windows executou os 7 testes específicos de visibilidade.
- O aplicativo não foi iniciado; a revisão visual e do ciclo de vida real permanece pendente.
### 2026-12-31 — Subetapa 1.15

- Extraído o consumo da fila de eventos para `01_sistema/eventos_ui.py`; `aplicacao.py` injeta fila, estado visual, personagem, sinal de encerramento, agendamento e callbacks.
- Preservados atualização do estado visual, tempo de proteção, abertura de aulas, exibição de código, mapa de emoções/ações e proteção de estados do personagem.
- Testes usam fila, personagem, relógio e agendador simulados; cobrem mensagens, ações, proteção, falhas, encerramento e importação sem Tkinter/Pillow.
- CI push [53048010838](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53048010838): sucesso nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- A suíte completa executou 231 testes, com 2 skips esperados. O Windows executou também os 8 testes específicos do consumidor de eventos.
- O desenho do personagem e os elementos do Canvas permanecem no ciclo principal; nenhuma janela real foi aberta.
### 2026-12-31 — Subetapa 1.16

- Extraído o ciclo de desenho para `01_sistema/renderizador_tk.py`; `aplicacao.py` agora monta o contexto e inicia o renderizador.
- Injetados janela, Canvas, personagem, controlador de comportamento, configuração, itens gráficos, caches e funções de agendamento.
- Preservados física, animação, troca de sprite, corte de espada de fallback, sombra, balão de fala, Zzz, indicador de pensamento, geometria e cálculo do próximo frame.
- O renderizador mantém internamente o tempo anterior, texto do balão, geometria, caches de estado/coordenadas, próximo frame e FPS agendado.
- Testes usam janela, Canvas e personagem falsos; cobrem desenho, pausa, encerramento, alteração de FPS e importação sem Tkinter/Pillow.
- A primeira CI do novo renderizador passou com 236 testes, 2 skips esperados; Windows executou os 5 testes específicos.
- Após remover imports agora exclusivos do renderizador de `aplicacao.py`, a CI push [53048547160](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53048547160) também passou nos quatro jobs, Python 3.10, 3.11, 3.12 e Windows.
- `01_sistema/aplicacao.py` estava com 872 linhas no levantamento de fechamento da Etapa 1. A inspeção visual real permanece pendente; nenhuma janela foi aberta no notebook.


### 1.17 — Ciclo de vida e encerramento
- [x] Criar um coordenador de ciclo de vida com sinalização única e limpezas registradas por prioridade.
- [x] Garantir limpeza também quando a inicialização falha antes do `mainloop`.
- [x] Tornar o fechamento da interface idempotente e fechar janelas auxiliares rastreadas.
- [x] Proteger callbacks locais pendentes contra execução após o início do encerramento.
- [x] Registrar falhas isoladas no processamento de eventos e na renderização, mantendo reagendamento somente enquanto a aplicação estiver ativa.
- [x] Testar coordenação, encerramento repetido, falha de limpeza, callbacks pendentes e falhas de reagendamento com objetos falsos.
- [x] Executar a suíte completa e CI em Python 3.10, 3.11, 3.12 e Windows.
- [ ] Fazer inspeção visual real em ambiente apropriado; não executar no notebook atual.

### 2026-12-31 — Implementação inicial da subetapa 1.17
- Criado `01_sistema/ciclo_vida.py` para sinalizar encerramento uma única vez e executar limpezas em ordem de prioridade.
- O ponto de entrada agora envolve toda a inicialização em `try/finally`; falhas antes do `mainloop` também acionam a limpeza registrada.
- O fechamento salva configuração, desativa atalhos, fecha diálogos/janelas auxiliares e aguarda brevemente o worker. Se ele continuar ativo, o mutex permanece retido até o encerramento do processo, evitando liberar a instância enquanto o worker ainda executa.
- Renderizador e consumidor da fila registram falhas e protegem o reagendamento; falha ao agendar encerra o ciclo para evitar chamadas sobre janela destruída.
- CI push [53052975458](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53052975458): sucesso em Python 3.10, 3.11, 3.12 e Windows; suíte Python: 252 testes, 2 skips esperados.
- A inspeção visual real permanece pendente e não foi executada no notebook.


### 2026-12-31 — Fechamento tecnico da subetapa 1.17 (rodada final)
- Revisao independente confirmou a correcao dos dois achados medios: limite de falhas consecutivas do renderizador e registro da limpeza antes da ativacao dos atalhos.
- O ciclo de vida agora impede ativacao apos o inicio do encerramento e faz chamadas concorrentes aguardarem a conclusao da rotina de limpeza.
- A persistencia usa temporarios exclusivos no mesmo diretorio, sincroniza os dados antes da substituicao atomica e cria backups de JSON corrompido com nomes exclusivos.
- A validacao de chaves foi centralizada em `01_sistema/validacao.py`; aplicacao e servico de IA usam a mesma regra.
- A busca do manual foi unificada: o runtime e os agentes consultam `CaminhosProjeto.localizar_manual()`, preservando a ordem legada.
- O workflow `.github/workflows/testes.yml` declara `permissions: contents: read`.
- Ajustes de robustez incluem protecao do logger de eventos, tratamento de `TclError` nos agendamentos dos atalhos e notificacao de fechamento do dialogo mesmo se a destruicao da janela falhar.
- O log final do renderizador inclui a ultima excecao; o teste de recuperacao captura o log para manter a saida da suite limpa.
- A composicao do runtime continua concentrada em `01_sistema/aplicacao.py` (872 linhas no levantamento): a separacao completa de callbacks, janela Tk e composicao **nao foi concluida**. Extrair o roteador/composicao permanece como divida registrada, fora desta rodada.
- A validacao visual real, medicao de CPU/RAM e verificacao de comportamento no Windows 10 permanecem pendentes e devem ser executadas por Raphael no notebook.
- CI pull_request [53057079339](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53057079339), no head `0b65c76dd64407fba36438394a12c6fb4ea95d03`: sucesso em Python 3.10, 3.11, 3.12 e Windows.
- Após o ajuste de descarte de janelas auxiliares, a suíte completa executou 267 testes, com 2 skips esperados. O job Windows também aprovou os testes específicos da plataforma.


### 2026-12-31 — Ajustes finais após revisão independente
- `InterfaceTk.criar_janela_auxiliar()` registra um evento `<Destroy>` e remove a própria janela da lista quando ela é destruída; eventos de destruição dos widgets filhos são ignorados.
- Adicionados dois testes: remoção após destruição da janela auxiliar e preservação da referência quando apenas um widget filho é destruído.
- Cabeçalho atualizado: implementação e revisão técnica concluídas, aguardando validação visual/de desempenho por Raphael e decisão de integração da pilha. A Etapa 1 não foi declarada concluída antes dessa validação.
- CI pull_request [53057079339](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53057079339): quatro jobs aprovados (Python 3.10, 3.11, 3.12 e Windows); suíte completa: 267 testes, 2 skips esperados.
