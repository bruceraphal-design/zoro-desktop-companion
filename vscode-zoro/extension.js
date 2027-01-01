// Zoro dentro do VS Code: painel Webview à direita, sem janela extra.
// A extensão conversa com o processo Python do próprio projeto por pipe
// (JSON por linha). Sem rede, sem chave, sem internet.
const vscode = require('vscode');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

let painel = null;
let ponte = null;
let proximoId = 1;
const pendentes = new Map();
let buffer = '';

function raizProjeto() {
  const pastas = vscode.workspace.workspaceFolders;
  if (pastas && pastas.length) return pastas[0].uri.fsPath;
  return path.resolve(__dirname, '..');
}

function iniciarPonte() {
  if (ponte && !ponte.killed) return ponte;
  const python = vscode.workspace.getConfiguration('zoro').get('python') || 'python';
  ponte = spawn(python, ['-m', '01_sistema.ponte_vscode'], {
    cwd: raizProjeto(),
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  buffer = '';
  ponte.stdout.on('data', (trecho) => {
    buffer += trecho.toString('utf8');
    let corte;
    while ((corte = buffer.indexOf('\n')) >= 0) {
      const linha = buffer.slice(0, corte).trim();
      buffer = buffer.slice(corte + 1);
      if (!linha) continue;
      try {
        const resposta = JSON.parse(linha);
        const resolver = pendentes.get(resposta.id);
        if (resolver) { pendentes.delete(resposta.id); resolver(resposta); }
      } catch (_) { /* linha estranha do processo: ignora */ }
    }
  });
  ponte.stderr.on('data', (trecho) => {
    if (painel) painel.webview.postMessage({ tipo: 'aviso', texto: String(trecho) });
  });
  ponte.on('exit', () => {
    for (const resolver of pendentes.values()) {
      resolver({ ok: false, erro: 'A ponte do Zoro encerrou. Reabra o painel.' });
    }
    pendentes.clear();
    ponte = null;
  });
  return ponte;
}

function pedir(comando, dados) {
  return new Promise((resolve) => {
    const processo = iniciarPonte();
    const id = proximoId++;
    pendentes.set(id, resolve);
    processo.stdin.write(JSON.stringify({ id, comando, ...(dados || {}) }) + '\n');
  });
}

function htmlPainel(webview) {
  const arquivo = path.join(__dirname, 'painel.html');
  return fs.readFileSync(arquivo, 'utf8');
}

function abrirPainel(contexto) {
  if (painel) { painel.reveal(vscode.ViewColumn.Two); return; }
  painel = vscode.window.createWebviewPanel(
    'zoroPainel', 'Zoro — Jornada de aprendizagem',
    vscode.ViewColumn.Two, { enableScripts: true, retainContextWhenHidden: true });
  painel.webview.html = htmlPainel(painel.webview);
  painel.webview.onDidReceiveMessage(async (msg) => {
    if (!msg || !msg.comando) return;
    const resposta = await pedir(msg.comando, msg.dados);
    painel.webview.postMessage({ tipo: 'resposta', comando: msg.comando, ...resposta });
  }, null, contexto.subscriptions);
  painel.onDidDispose(() => { painel = null; }, null, contexto.subscriptions);
}

function activate(contexto) {
  contexto.subscriptions.push(
    vscode.commands.registerCommand('zoro.abrirPainel', () => abrirPainel(contexto)));

  // Atualização ao vivo: salvar arquivo ou git pull reflete no painel.
  let temporizador = null;
  const atualizar = () => {
    if (!painel) return;
    clearTimeout(temporizador);
    temporizador = setTimeout(() => {
      painel.webview.postMessage({ tipo: 'atualizar' });
    }, 600);
  };
  const vigia = vscode.workspace.createFileSystemWatcher('**/*.{py,json}');
  vigia.onDidChange(atualizar);
  vigia.onDidCreate(atualizar);
  vigia.onDidDelete(atualizar);
  contexto.subscriptions.push(vigia);
  contexto.subscriptions.push(vscode.workspace.onDidSaveTextDocument(atualizar));

  // Abre já com o painel quando a pasta aberta é o projeto do Zoro.
  if (fs.existsSync(path.join(raizProjeto(), 'robo.py'))) abrirPainel(contexto);
}

function deactivate() {
  if (ponte && !ponte.killed) ponte.kill();
  ponte = null;
}

module.exports = { activate, deactivate };
