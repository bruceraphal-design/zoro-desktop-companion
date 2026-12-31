# Etapa 1 — Arquitetura e organização

**Estado:** em andamento. Branch isolada `stage1/arquitetura-organizacao`, criada a partir de `stage0/fundacao-seguranca`. A PR #8 da Etapa 0 permanece aberta, em rascunho e sem merge.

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
- [ ] Mapear imports, chamadas e dependências entre interface, domínio, persistência, agentes e serviços.
- [ ] Identificar ciclos, duplicações, dependências de estado global e APIs internas usadas por outros módulos.
- [ ] Definir interfaces de comunicação antes de mover código.

### 1.3 — Separação de configuração e caminhos
- [ ] Centralizar resolução de caminhos e configuração sem leitura/escrita automática durante importação.
- [ ] Injetar caminhos e configurações nos componentes que precisam deles.
- [ ] Preservar compatibilidade dos arquivos JSON existentes.

### 1.4 — Separação de persistência e serviços
- [ ] Isolar leitura, validação e gravação de dados.
- [ ] Separar comunicação externa dos componentes visuais.
- [ ] Preservar timeouts, tratamento de falhas e comportamento offline.

### 1.5 — Organização do núcleo e da interface
- [ ] Extrair componentes puros e independentes de Tkinter primeiro.
- [ ] Separar controladores de interface e ciclo de vida do aplicativo.
- [ ] Evitar mover arquivos legados ou alterar pastas sem mapa de dependências e testes.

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

## 7. Registro de execução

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
- O aplicativo não foi iniciado.
