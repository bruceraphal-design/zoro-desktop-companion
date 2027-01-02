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
