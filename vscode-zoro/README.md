# Zoro dentro do VS Code

Painel do Zoro dentro do VS Code, do lado direito, sem janela extra —
como a prévia de extensão: código à esquerda, programa à direita.

## Como usar (um comando)

No terminal, dentro da pasta do projeto:

```powershell
python organizador.py vscode
```

Ele instala a extensão local (copia esta pasta para
`~/.vscode/extensions/`) e abre o VS Code com o projeto. O painel nasce
do lado direito sozinho. Se o VS Code já estiver aberto, feche e abra de
novo uma vez para ele carregar a extensão.

Para só instalar, sem abrir: `python organizador.py vscode --so-preparar`

Dentro do VS Code, o comando **Zoro: Abrir painel de aprendizagem**
(Ctrl+Shift+P) reabre o painel quando quiser.

## Como funciona

- A extensão (`extension.js`) abre um painel Webview (`painel.html`) com
  Central de tarefas, jornada, aula atual (conceito, exemplo, exercício
  com feedback imediato) e progresso.
- Ela conversa com o processo Python do próprio projeto
  (`01_sistema/ponte_vscode.py`) por pipe, JSON por linha. Sem rede,
  sem chave, sem internet.
- A lógica não é duplicada: a ponte usa o mesmo `ServicoAprendizado` e o
  mesmo progresso do programa principal. Estudar no painel e no programa
  é o mesmo progresso.
- Salvar arquivo ou dar `git pull` atualiza o painel sozinho.
