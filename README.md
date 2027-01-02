# Zoro Desktop Companion

Companheiro de desktop desenvolvido em Python. O projeto combina uma interface Tkinter (Central de tarefas), integração opcional com provedores de IA e ferramentas de apoio ao estudo.

## Funcionalidades

- Central de tarefas direta: jornada de aprendizagem, conversa e revisão.
- Consulta a um manual local de Python, respeitando o nível de aprendizado.
- Agentes separados para correção, ensino, apresentação, memória e supervisão.
- Sala de aulas independente, com código destacado, diagramas, saída simulada e exercícios.
- Progresso de aprendizagem salvo localmente, sem enviar dados pessoais ao GitHub.
- Atalho global Ctrl + Alt + Z no Windows enquanto o Zoro estiver aberto.
- Registro local de assuntos estudados e dificuldades recorrentes.
- Notas, lembretes, sessões de foco e flashcards.

## Requisitos

- Windows 10 ou superior.
- Python 3.10 ou superior.
- Dependências listadas em `requirements.txt`.

## Instalação

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python robo.py
```

Também é possível iniciar sem abrir o VS Code executando `Iniciar_Zoro.bat` na pasta do projeto. Enquanto o Zoro estiver em execução, O programa abre direto na Central de Tarefas, onde ficam jornada de aprendizagem, conversa, sala de aulas, notas e flashcards. `Ctrl + Alt + Z` alterna entre mostrar e ocultar a Central. Pressione `Esc` para fechar a Central de Tarefas. A configuração de inicialização automática com o Windows ainda não está disponível nesta versão. O Zoro não cria atalhos na pasta Startup automaticamente.

Se o PowerShell bloquear a ativação do ambiente virtual, também é possível instalar as dependências com `python -m pip install -r requirements.txt` e iniciar com `python robo.py`.

## Acompanhar ao vivo no VS Code

Código de um lado, Zoro rodando do outro, reiniciando sozinho a cada mudança:

1. VS Code → **Arquivo → Abrir Pasta** → pasta do projeto.
2. No canto inferior esquerdo, confira a branch `stage2/sistema-aprendizagem`.
3. **Terminal → Novo Terminal** (Ctrl+`) e rode:

```powershell
python organizador.py acompanhar
```

O Zoro abre e o terminal fica vigiando. Ao salvar um arquivo `.py`/`.json` ou dar `git pull` em outro terminal, ele espera o salvamento terminar, mostra o que mudou e reinicia o Zoro com a versão nova. Se o código novo tiver erro de sintaxe, ele não reinicia: mostra o erro e espera a correção. Dados locais e progresso são ignorados (não disparam reinício). Para parar, **Ctrl+C** no terminal — isso também fecha o Zoro aberto pelo acompanhamento.

Para ver o que mudou linha por linha, use o ícone de **Controle de Código-Fonte** na lateral esquerda do VS Code.

## Zoro dentro do VS Code (painel, sem janela extra)

```powershell
python organizador.py vscode
```

Instala a extensão local de `vscode-zoro/` e abre o VS Code com o projeto: o painel do Zoro nasce do lado direito, dentro do VS Code — Central de tarefas, jornada, aula atual com exercício e feedback, e progresso, usando o mesmo núcleo e o mesmo progresso do programa. Salvar arquivo ou dar `git pull` atualiza o painel sozinho. Detalhes em `vscode-zoro/README.md`.

## Chaves de IA

As chaves são opcionais. Crie um arquivo local chamado `chaves_locais.json` na pasta do projeto:

```json
{
  "GROQ": "",
  "GEMINI": "",
  "NVIDIA": "",
  "COHERE": ""
}
```

Esse arquivo está no `.gitignore` e não deve ser enviado ao GitHub. Nunca coloque chaves diretamente no código-fonte.

## Estrutura principal

- `robo.py`: inicialização e interface desktop.
- `organizador.py`: verificações e preparação local do projeto.
- `01_sistema/agentes/base.py`: serviços compartilhados de manual, nível e observação.
- `01_sistema/conversacao.py`: contexto estruturado, histórico limitado e adaptação de mensagens para provedores de IA. Também normaliza etiquetas de emoção e aplica limites seguros ao contexto.
- `01_sistema/memoria_conversa.py`: conta interações e protege a limpeza do histórico com confirmação explícita e prazo de 30 segundos; notas e flashcards ficam preservados.
- `01_sistema/aulas.py`: janela de aulas, diagramas e progresso local.
- `01_sistema/agentes/`: agentes especializados.
- `02_estudo/manual_python/comandos.json`: conteúdo de referência do professor.
- `tests/`: testes automatizados.

### Sem avatar

Por decisão do Raphael, o Zoro não inclui personagem visual, animações de personagem nem integração Live2D. A aplicação mantém a Central de tarefas, aprendizagem, conversa, aulas, progresso e atalhos sem iniciar processos, servidores ou janelas de avatar.

Arquivos pessoais locais, modelos e SDKs que não fazem parte dos arquivos rastreados do projeto não foram tocados. Não existe substituição 3D aprovada ou em andamento; qualquer recurso visual futuro depende de uma nova decisão explícita. Veja `docs/REMOCAO_AVATAR.md`.

## Documentos

- `docs/ETAPA_0_FUNDACAO_E_SEGURANCA.md`, `docs/ETAPA_1_ARQUITETURA_E_ORGANIZACAO.md`,
  `docs/ETAPA_2_SISTEMA_APRENDIZAGEM.md`: registro de cada etapa.
- `docs/AUDITORIA_ETAPA2.md`: auditoria profunda da Etapa 2, item a item.
- `docs/REVISAO_GERAL_ETAPA2.md` e `docs/INVENTARIO_FUNCOES_ETAPA_2.md`:
  revisão de comandos/funções e inventário.
- `docs/RECICLAGEM_REFERENCIAS_2_10.md`: referências recicladas na 2.10.
- `docs/REMOCAO_AVATAR.md`: remoção do avatar/boneco e ponto de partida limpo.
- `docs/ORGANIZACAO_GERAL.md`: relatório da geral de organização.
- `colaboracao/PROTOCOLO.md` e `colaboracao/ESTEIRA_ETAPA2.md`: como a
  equipe trabalha e a esteira da Etapa 2.
- `validacao_visual/etapas_1_2/ROTEIRO.md`: roteiro de validação visual.

## Testes

Execute na raiz do projeto:

```powershell
python -m compileall -q .
python -m unittest discover -s tests -v
```

O GitHub Actions executa essas verificações em Python 3.10, 3.11 e 3.12.

## Dados e privacidade

Arquivos de memória, configuração, observação e dados pessoais são locais e ignorados pelo Git. O observador atual registra assuntos consultados e contagem de repetição; ele não captura a tela nem envia imagens.


### Agente Limpador (com aprovacao obrigatoria)

O arquivo `limpador.py` audita arquivos e aponta candidatos a revisao, como imagens sem referencia textual, duplicatas exatas, caches e codigos sem referencia aparente. A analise estatica nao prova que um arquivo esta sem uso: carregamentos dinamicos e caminhos montados em tempo de execucao podem nao aparecer no codigo.

- `python limpador.py analisar`: gera um relatorio JSON; nao move nem apaga arquivos.
- `python limpador.py quarentena --relatorio <relatorio.json> --ids <id1,id2>`: mostra os arquivos selecionados e exige digitacao de uma frase de confirmacao exata. Os arquivos sao movidos para quarentena, nunca apagados definitivamente.
- `python limpador.py restaurar --manifesto <manifesto.json>`: restaura os arquivos, sem sobrescrever arquivos que ja existam.

O agente protege arquivos essenciais, chaves, configuracoes sensiveis, ambientes virtuais, backups e a propria quarentena. Cada arquivo e conferido pelo SHA-256 antes de ser movido. Nenhuma limpeza acontece durante a analise.


### Organizacao segura das pastas

O organizador pode propor uma reorganizacao reversivel sem apagar arquivos:

```powershell
python organizador.py organizar-pastas
```

Esse comando apenas simula os movimentos. Para aplicar, depois de revisar o plano, execute:

```powershell
python organizador.py organizar-pastas --aplicar
```

A aplicacao exige a confirmacao exata `ORGANIZAR PASTAS DO ZORO` e grava um manifesto em `backup/`. Para reverter, use `python organizador.py restaurar-pastas --manifesto backup/manifesto_organizacao_[data].json`. Os agentes antigos vao para `arquivo/legado/agentes/`; exercicios e projetos vao para `02_estudo/`. O manual da raiz, logs e codigos principais permanecem nos caminhos atuais.


### Manutencao automatica

No Windows, execute um unico comando no PowerShell, dentro da pasta do projeto:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\manutencao.ps1
```

A rotina verifica se a pasta e um repositorio Git, exige uma arvore de trabalho limpa, bloqueia atualizacoes diretas da branch `main`, busca atualizacoes da branch remota atual usando somente fast-forward, executa os testes com `unittest`, verifica a sintaxe Python, mostra o plano de organizacao sem mover pastas e prepara o pacote local de revisao. Ela nao instala dependencias, nao inicia o Zoro, nao apaga arquivos, nao troca de branch e nao restaura nem descarta stashes.

Para executar as verificacoes sem gerar o ZIP:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\manutencao.ps1 -SkipPackage
```

Para atualizar, aplicar o stash local identificado como `backup-local-zoro-antes-atualizar-organizador` sem remove-lo e depois executar as verificacoes e gerar o pacote com seus arquivos locais:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\\manutencao.ps1 -RestoreLocalBackup
```

A restauracao usa `git stash apply`, nunca `pop` ou `drop`. Se houver conflito, a rotina para e o stash original continua guardado. Se houver outras alteracoes locais, a rotina para antes de atualizar.

### Pacote completo para revisao do projeto

Para preparar automaticamente um pacote com o codigo, testes, documentacao e imagens do projeto, execute:

```powershell
python organizador.py preparar-pacote-revisao
```

O Organizador cria um ZIP em `entregas_revisao/` e inclui um inventario JSON com tamanho e SHA-256 dos arquivos. O pacote e preparado localmente: nenhum arquivo e enviado pela rede. Chaves, arquivos de ambiente, configuracoes locais sensiveis, bancos de dados, logs, caches, backups e quarentena sao excluidos. Os originais nao sao movidos nem alterados. Depois, anexe o ZIP gerado nesta conversa para a revisao.


### Agente Colaborador (GitHub + ChatGPT + Claude)

O Agente Colaborador usa o GitHub como caixa compartilhada de tarefas. O Zoro cria e consulta GitHub Issues; ChatGPT e Claude, acionados separadamente pelo usuario, leem a mesma Issue e publicam suas analises e revisoes como comentarios. **Nao sao usadas APIs da OpenAI ou da Anthropic, nem chaves pagas dessas plataformas.**

**Configuracao**

1. Instale o GitHub CLI pelo site https://cli.github.com/.
2. Abra o PowerShell e execute `gh auth login`.
3. Escolha GitHub.com e autentique com a conta que tem acesso ao repositorio.
4. Confirme a autenticacao com `gh auth status`.
5. Abra o Zoro e selecione **Abrir Agente Colaborador**.

O Zoro usa o GitHub CLI autenticado pelo usuario para criar e ler Issues. Nao instala programas, nao usa shell, nao executa codigo do projeto e nao faz commits, pushes ou merges.

**Como usar**

1. Escreva a tarefa na janela do Agente Colaborador.
2. Opcionalmente, indique caminhos relativos de arquivos do repositorio, um por linha. O Zoro publica somente os caminhos; nao envia o conteudo dos arquivos.
3. Clique em **Criar tarefa no GitHub**. O Zoro cria uma Issue com o prefixo `[Zoro Colaboracao]`.
4. Abra a mesma Issue no ChatGPT e no Claude. Peça a cada um que leia a tarefa e os arquivos indicados e publique sua analise como comentario.
5. Depois das duas analises, peça a cada modelo que revise a resposta do outro e publique uma revisao independente.
6. Clique em **Atualizar tarefas**, selecione a Issue e leia o relatorio.

**Marcadores dos comentarios**

Cada comentario precisa iniciar com o marcador correspondente, conforme `colaboracao/PROTOCOLO.md`:

- ChatGPT: `<!-- ZORO:CHATGPT -->`
- Claude: `<!-- ZORO:CLAUDE -->`
- Revisao do ChatGPT: `<!-- ZORO:REVISAO_CHATGPT -->`
- Revisao do Claude: `<!-- ZORO:REVISAO_CLAUDE -->`

**Limites e seguranca**

- O Zoro nao inicia conversas com os modelos. O usuario precisa acionar ChatGPT e Claude nos seus proprios ambientes.
- Os dois modelos precisam ter acesso ao mesmo repositorio pelo GitHub.
- O Zoro nao envia o conteudo dos arquivos selecionados; os modelos consultam os arquivos diretamente pelo acesso ao repositorio.
- Tarefas limitadas a 10.000 caracteres e a 30 caminhos de arquivos.
- Caminhos fora do projeto, arquivos sensiveis, pastas de backup, logs, ambientes virtuais e extensoes nao permitidas sao bloqueados.
- Padroes comuns de chaves e tokens sao bloqueados no texto da tarefa. O detector nao e garantia; nao inclua segredos.
- O Zoro nao executa codigo, comandos do projeto, commits, pushes ou merges.
- A visibilidade das Issues e comentarios segue a visibilidade do repositorio. Se o repositorio for publico, as tarefas e respostas tambem poderao ser publicas.
- A integracao usa o GitHub CLI e a autenticacao do GitHub; nao requer chaves de API da OpenAI ou Anthropic.
- ChatGPT e Claude podem responder em momentos diferentes; o Zoro apenas consulta os comentarios existentes.

O protocolo completo para os dois modelos esta em `colaboracao/PROTOCOLO.md`.
