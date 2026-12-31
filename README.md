# Zoro Desktop Companion

Companheiro de desktop desenvolvido em Python. O projeto combina uma interface Tkinter, animações por sprites, integração opcional com provedores de IA e ferramentas de apoio ao estudo.

## Funcionalidades

- Personagem animado com estados e movimentação.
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

Também é possível iniciar sem abrir o VS Code executando `Iniciar_Zoro.bat` na pasta do projeto. Enquanto o Zoro estiver em execução, `Ctrl + Alt + Z` alterna entre mostrar e ocultar o personagem. Clique com o botão direito ou dê dois cliques no Zoro para abrir a Central de Tarefas, onde ficam conversa, sala de aulas, notas, flashcards e comandos de movimento. Pressione `Esc` para fechar a Central de Tarefas. Para iniciar automaticamente com o Windows, use a opção correspondente no menu do personagem.

Se o PowerShell bloquear a ativação do ambiente virtual, também é possível instalar as dependências com `python -m pip install -r requirements.txt` e iniciar com `python robo.py`.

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
- `01_sistema/conversacao.py`: contexto estruturado, histórico limitado e adaptação de mensagens para provedores de IA. Também normaliza etiquetas de emoção para estados conhecidos do personagem e aplica limites seguros ao contexto.
- `01_sistema/memoria_conversa.py`: conta interações e protege a limpeza do histórico com confirmação explícita e prazo de 30 segundos; notas e flashcards ficam preservados.
- `01_sistema/aulas.py`: janela de aulas, diagramas e progresso local.
- `01_sistema/agentes/`: agentes especializados.
- `02_estudo/manual_python/comandos.json`: conteúdo de referência do professor.
- `tests/`: testes automatizados.

### Pacote de animacoes corporais

A folha de animacoes tem 880 x 840 pixels e fundo transparente. Para instala-la sem procurar pastas manualmente, baixe o arquivo `zoro_animacoes.webp` e coloque-o em qualquer pasta dentro da pasta principal do projeto. Depois execute `python organizador.py`. O organizador cria `sprites/zoro` se necessario, valida o arquivo e copia-o para `sprites/zoro/animacoes.webp`, preservando o arquivo baixado. Ele tambem aceita o nome `animacoes.webp`. A folha contem quatro quadros por linha: caminhada, corrida e sequencia de espada. Se o pacote nao for encontrado ou nao passar na validacao, o Zoro continua usando os sprites das pastas existentes.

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

A aplicacao exige a confirmacao exata `ORGANIZAR PASTAS DO ZORO` e grava um manifesto em `backup/`. Para reverter, use `python organizador.py restaurar-pastas --manifesto backup/manifesto_organizacao_[data].json`. Os agentes antigos vao para `arquivo/legado/agentes/`; exercicios e projetos vao para `02_estudo/`. O manual da raiz, logs, codigos principais, imagens e sprites ativos permanecem nos caminhos atuais.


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


### Agente Colaborador (OpenAI + Claude)

A Central de Tarefas inclui o Agente Colaborador. Ele envia uma tarefa aos dois provedores de forma independente e, quando a revisao cruzada esta habilitada, envia a analise de cada um ao outro para critica. A integracao e sob demanda: abrir a janela nao chama APIs.

**Configuracao das credenciais**

1. Crie uma chave de API na plataforma da OpenAI e outra na Anthropic. O uso das APIs e cobrado separadamente das assinaturas ChatGPT ou Claude.
2. No Windows, abra Configuracoes -> Sistema -> Sobre -> Configuracoes avancadas do sistema -> Variaveis de Ambiente.
3. Em Variaveis de usuario, crie OPENAI_API_KEY e ANTHROPIC_API_KEY, com as respectivas chaves como valores.
4. Feche e abra novamente o Zoro para que ele receba as variaveis.
5. Copie config/colaborador.example.json para config/colaborador.json se quiser personalizar modelos, limite de saida e revisao cruzada. O arquivo privado e ignorado pelo Git.

Modelos padrao configurados: gpt-6.2-sol e claude-sonnet-5. Os nomes podem ser alterados no arquivo local de configuracao conforme os modelos habilitados nas contas.

**Uso**

1. Abra a Central de Tarefas.
2. Escolha Abrir Agente Colaborador.
3. Escreva a tarefa.
4. Opcionalmente, informe caminhos relativos de arquivos de texto, um por linha. Somente arquivos escolhidos explicitamente serao enviados.
5. Inicie a colaboracao e leia as analises e revisoes.

**Limites e seguranca**

- Revisao cruzada habilitada: ate quatro chamadas de API por tarefa (duas analises e duas revisoes). Desabilitada: duas chamadas.
- Saida limitada a 1.200 tokens por chamada por padrao; configuracao local permite no maximo 3.000.
- Tarefa limitada a 10.000 caracteres; cada arquivo a 50 KB e contexto total a 60 KB.
- Arquivos binarios, chaves, arquivos de ambiente, configuracoes privadas, dados, backups, logs e pastas de ambiente virtual sao bloqueados.
- Detectores de segredo sao uma barreira adicional, nao uma garantia; revise o conteudo antes de enviar.
- Historico local guarda ate 20 execucoes em dados/colaborador/, ignorado pelo Git. Ele registra as respostas, a tarefa, nomes e hashes dos arquivos, mas nao copia o conteudo dos arquivos.
- O Agente Colaborador nao executa codigo, comandos ou ferramentas, nao altera arquivos e nao cria commits, pushes ou merges.
- O Zoro continua independente quando as APIs ou a internet estao indisponiveis.

Os limites de tokens reduzem o volume, mas nao representam um teto monetario garantido. Configure limites de uso e alertas de gastos nos paineis dos dois provedores. Cada chamada pode gerar cobranca.

O nucleo usa apenas a biblioteca padrao do Python; nao adiciona dependencias ao requirements.txt.
