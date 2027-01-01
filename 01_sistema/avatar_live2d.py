"""Palco Live2D real do Zoro: deteccao, ponte e lancador isolados.

O design de verdade vem de um modelo Live2D rigado (Cubism), nao de desenho
em codigo. Como o Cubism SDK Core e os modelos tem licenca propria, nada de
terceiros entra no repositorio: o Raphael baixa o SDK e um modelo de exemplo
oficial aceitando os termos e coloca em ``avatar_modelo/sdk/`` e
``avatar_modelo/modelo/`` (passo a passo em ``avatar_modelo/README.md``).

Este modulo nao toca na Etapa 2. Sem modelo/SDK, ele apenas diagnostica em
pt-BR o que falta e o programa segue sem personagem quebrado. Com os dois
presentes, abre o palco web (``avatar_modelo/palco/``) numa janela: pywebview
se estiver instalado, senao o navegador em modo aplicativo quando possivel.

Ponte com o programa: ``PonteAvatar`` guarda estado/fala/visibilidade; o
palco le ``/estado.json`` do servidor local e tambem aceita ``postMessage``
(``{tipo: "estado"|"falar"|"mostrar"|"ocultar", ...}``). A fachada e a mesma
do avatar procedural: ``definir_estado``, ``falar``, ``mostrar``, ``ocultar``.
"""
import json
import threading
import webbrowser
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

RAIZ_PADRAO = Path(__file__).resolve().parent.parent
PASTA_AVATAR = "avatar_modelo"
SDK_ESPERADO = "sdk/live2dcubismcore.min.js"
PALCO = "palco/index.html"

INSTRUCOES = """\
Para o avatar Live2D de verdade faltam arquivos que so voce pode baixar
(licenca propria da Live2D; nao podem ir para o GitHub):

1. Cubism SDK for Web (gratuito, aceitando os termos):
   https://www.live2d.com/sdk/download/web/
   Do ZIP baixado, copie Core/live2dcubismcore.min.js para:
   avatar_modelo/sdk/live2dcubismcore.min.js

2. Modelo de exemplo oficial (gratuito para usuario geral, aceitando os
   termos de uso dos dados de exemplo):
   https://www.live2d.com/en/learn/sample/
   Baixe um modelo Cubism 4 (ex.: Hiyori ou Haru), descompacte e copie a
   pasta inteira do modelo para dentro de avatar_modelo/modelo/
   (precisa ter um arquivo *.model3.json com moc3 e texturas).

Depois rode de novo: python organizador.py avatar
Passo a passo completo: avatar_modelo/README.md"""


@dataclass
class Diagnostico:
    """O que o palco tem e o que falta; ``pronto`` libera a abertura."""

    raiz: Path
    modelo: Path = None          # *.model3.json encontrado
    sdk: Path = None             # live2dcubismcore.min.js
    palco: Path = None           # palco/index.html
    faltando: list = field(default_factory=list)

    @property
    def pronto(self):
        return not self.faltando

    def url_modelo(self):
        """Caminho do modelo relativo a avatar_modelo/, para o palco web."""
        if not self.modelo:
            return None
        return self.modelo.relative_to(self.raiz / PASTA_AVATAR).as_posix()


def detectar(raiz=None):
    """Procura modelo, SDK e palco sem baixar nem alterar nada."""
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    base = raiz / PASTA_AVATAR
    diag = Diagnostico(raiz=raiz)

    modelos = sorted((base / "modelo").rglob("*.model3.json")) \
        if (base / "modelo").is_dir() else []
    diag.modelo = modelos[0] if modelos else None
    if not diag.modelo:
        diag.faltando.append(
            "modelo Live2D: nenhum *.model3.json em avatar_modelo/modelo/")

    sdk = base / SDK_ESPERADO
    diag.sdk = sdk if sdk.is_file() and sdk.stat().st_size > 0 else None
    if not diag.sdk:
        diag.faltando.append(
            "Cubism SDK Core: falta avatar_modelo/" + SDK_ESPERADO)

    palco = base / PALCO
    diag.palco = palco if palco.is_file() else None
    if not diag.palco:
        diag.faltando.append("palco web: falta avatar_modelo/" + PALCO)

    return diag


def formatar_diagnostico(diag):
    linhas = ["== AVATAR LIVE2D =="]
    linhas.append("Modelo: " + (str(diag.modelo) if diag.modelo else "NAO encontrado"))
    linhas.append("SDK Core: " + (str(diag.sdk) if diag.sdk else "NAO encontrado"))
    linhas.append("Palco: " + (str(diag.palco) if diag.palco else "NAO encontrado"))
    if diag.pronto:
        linhas.append("Pronto: modelo, SDK e palco presentes.")
    else:
        linhas.append("Falta:")
        linhas.extend("  - " + item for item in diag.faltando)
        linhas.append("")
        linhas.append(INSTRUCOES)
    return "\n".join(linhas)


class PonteAvatar:
    """Estado compartilhado programa -> palco (thread-safe, sem tela)."""

    def __init__(self):
        self._trava = threading.Lock()
        self._estado = "IDLE"
        self._falar = 0.0
        self._visivel = True
        self._versao = 0

    def definir_estado(self, estado):
        with self._trava:
            self._estado = str(estado).upper()
            self._versao += 1

    def falar(self, duracao=1.6):
        with self._trava:
            self._falar = float(duracao) if duracao else 1.6
            self._versao += 1

    def mostrar(self):
        with self._trava:
            self._visivel = True
            self._versao += 1

    def ocultar(self):
        with self._trava:
            self._visivel = False
            self._versao += 1

    def foto(self):
        """Foto JSON-serializavel para /estado.json; consome o pedido de fala."""
        with self._trava:
            dados = {
                "versao": self._versao,
                "estado": self._estado,
                "falar": self._falar,
                "visivel": self._visivel,
            }
            self._falar = 0.0
            return dados


def _criar_handler(raiz, ponte, diag):
    base = (Path(raiz) / PASTA_AVATAR).resolve()
    tipos = {
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # silencioso: palco nao polui o terminal

        def _responder(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            if isinstance(corpo, (dict, list)):
                corpo = json.dumps(corpo).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def do_GET(self):
            caminho = unquote(urlparse(self.path).path)
            if caminho in ("/", "/palco", "/palco/"):
                caminho = "/palco/index.html"
            if caminho == "/estado.json":
                return self._responder(200, ponte.foto())
            if caminho == "/config.json":
                return self._responder(200, {"modelo": "../" + diag.url_modelo()})
            arquivo = (base / caminho.lstrip("/")).resolve()
            if base not in arquivo.parents and arquivo != base:
                return self._responder(403, {"erro": "fora do palco"})
            if not arquivo.is_file():
                return self._responder(404, {"erro": "nao encontrado", "caminho": caminho})
            tipo = tipos.get(arquivo.suffix.lower(), "application/octet-stream")
            return self._responder(200, arquivo.read_bytes(), tipo)

        def do_POST(self):
            caminho = unquote(urlparse(self.path).path)
            if caminho != "/comando":
                return self._responder(404, {"erro": "rota desconhecida"})
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                cmd = json.loads(self.rfile.read(tamanho) or b"{}")
            except (ValueError, OSError):
                return self._responder(400, {"erro": "JSON invalido"})
            tipo = cmd.get("tipo")
            if tipo == "estado":
                ponte.definir_estado(cmd.get("estado", "IDLE"))
            elif tipo == "falar":
                ponte.falar(cmd.get("duracao", 1.6))
            elif tipo == "mostrar":
                ponte.mostrar()
            elif tipo == "ocultar":
                ponte.ocultar()
            else:
                return self._responder(400, {"erro": "tipo desconhecido"})
            return self._responder(200, {"ok": True})

    return Handler


def criar_servidor(raiz=None, ponte=None, diag=None, porta=0):
    """Servidor local do palco (127.0.0.1, porta livre). Nao bloqueia."""
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    ponte = ponte or PonteAvatar()
    diag = diag or detectar(raiz)
    servidor = ThreadingHTTPServer(
        ("127.0.0.1", porta), _criar_handler(raiz, ponte, diag))
    return servidor, ponte


def _abrir_janela(url, titulo="Avatar Live2D do Zoro"):
    """pywebview se disponivel; senao navegador (modo app quando possivel)."""
    try:
        import webview  # opcional; nao e dependencia do projeto
    except ImportError:
        webview = None
    if webview is not None:
        janela = webview.create_window(
            titulo, url, width=420, height=560, frameless=False,
            on_top=True, transparent=True, background_color="#00000000")
        webview.start()
        return janela
    for navegador in ("msedge", "chrome", "chromium"):
        try:
            controlador = webbrowser.get(navegador)
        except webbrowser.Error:
            continue
        controlador.open(url)
        return None
    webbrowser.open(url)
    return None


def abrir_palco(raiz=None, ponte=None, abrir_janela=None, aguardar=True):
    """Diagnostica e, se pronto, abre o palco. Retorna 0 ok, 1 se falta algo.

    Sem modelo/SDK: imprime o que baixar e onde colocar, sem quebrar nada.
    ``abrir_janela`` injetavel para teste sem tela.
    """
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    diag = detectar(raiz)
    print(formatar_diagnostico(diag))
    if not diag.pronto:
        return 1

    servidor, ponte = criar_servidor(raiz, ponte, diag)
    porta = servidor.server_address[1]
    url = "http://127.0.0.1:%d/palco/index.html" % porta
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    print("Palco Live2D aberto em " + url)
    print("Feche a janela do avatar (ou Ctrl+C aqui) para encerrar.")
    try:
        janela = (abrir_janela or _abrir_janela)(url)
        # pywebview bloqueia ate fechar e devolve a janela; navegador devolve
        # None e o servidor fica de pe ate Ctrl+C.
        if aguardar and janela is None:
            fio.join()
    except KeyboardInterrupt:
        print("\nPalco encerrado.")
    finally:
        servidor.shutdown()
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(abrir_palco())
