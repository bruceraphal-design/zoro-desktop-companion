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
import ctypes
import importlib.util
import json
import shutil
import subprocess
import threading
import unicodedata
import zipfile
from datetime import datetime
import webbrowser
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

RAIZ_PADRAO = Path(__file__).resolve().parent.parent
PASTA_AVATAR = "avatar_modelo"
SDK_ESPERADO = "sdk/live2dcubismcore.min.js"
PALCO = "palco/index.html"
PORTA_CASCA = 8765  # fixa: a casca Tauri sabe onde conectar
CASCA_TAURI = "casca/src-tauri/target/release/zoro-avatar-casca.exe"
CASCA_TAURI_SEM_EXT = "casca/src-tauri/target/release/zoro-avatar-casca"
LARGURA_JANELA = 420
ALTURA_JANELA = 560
MARGEM_JANELA = 16
TITULO_JANELA = "Avatar Live2D do Zoro"

# Lip-sync por vogal (metodo inspirado no echan, MIT): cada vogal tem uma
# forma de boca propria (abertura, forma); consoante fecha um pouco.
FORMAS_VOGAL = {
    "a": (1.0, 0.6), "e": (0.55, 1.0), "i": (0.35, 1.0),
    "o": (0.8, -0.6), "u": (0.45, -1.0),
}


def sequencia_vogais(texto):
    """Texto falado -> [(vogal, abertura, forma)] so com as vogais, em ordem.

    Acentos sao ignorados (a com acento conta como a). Sem vogal, lista
    vazia: o palco cai na abertura irregular de silabas.
    """
    sequencia = []
    for letra in unicodedata.normalize("NFKD", str(texto or "").lower()):
        if letra in FORMAS_VOGAL:
            abertura, forma = FORMAS_VOGAL[letra]
            sequencia.append((letra, abertura, forma))
    return sequencia


def posicao_janela(area=None, largura=LARGURA_JANELA, altura=ALTURA_JANELA,
                   margem=MARGEM_JANELA):
    """Canto inferior direito da area de trabalho (acima da barra de tarefas).

    ``area`` e (esquerda, topo, direita, baixo); sem area, assume uma tela
    comum de notebook. Puro e testavel sem tela.
    """
    esquerda, topo, direita, baixo = area or (0, 0, 1366, 768)
    x = max(esquerda, direita - largura - margem)
    y = max(topo, baixo - altura - margem)
    return x, y


def _area_trabalho_windows(user32=None):
    """Area util da tela no Windows (sem barra de tarefas) ou None."""
    try:
        user32 = user32 or ctypes.windll.user32

        class Retangulo(ctypes.Structure):
            _fields_ = [("esquerda", ctypes.c_long), ("topo", ctypes.c_long),
                        ("direita", ctypes.c_long), ("baixo", ctypes.c_long)]

        retangulo = Retangulo()
        SPI_GETWORKAREA = 0x0030
        if user32.SystemParametersInfoW(
                SPI_GETWORKAREA, 0, ctypes.byref(retangulo), 0):
            return (retangulo.esquerda, retangulo.topo,
                    retangulo.direita, retangulo.baixo)
        largura = user32.GetSystemMetrics(0)
        altura = user32.GetSystemMetrics(1)
        if largura > 0 and altura > 0:
            return (0, 0, largura, altura)
    except Exception:
        pass
    return None


def argumentos_navegador(exe, url, posicao):
    """Argumentos do navegador em modo aplicativo, ja no lugar certo."""
    x, y = posicao
    return [exe, "--app=" + url,
            "--window-size=%d,%d" % (LARGURA_JANELA, ALTURA_JANELA),
            "--window-position=%d,%d" % (x, y)]


def trazer_para_frente(titulo=TITULO_JANELA, posicao=None, user32=None):
    """Windows: poe a janela do avatar no canto, sempre no topo e na frente.

    Opcional e seguro: fora do Windows ou sem achar a janela, devolve False
    e o programa segue sem cair. Sem dependencia nova (ctypes/Win32).
    """
    try:
        user32 = user32 or ctypes.windll.user32
        hwnd = user32.FindWindowW(None, titulo)
        if not hwnd:
            return False
        x, y = posicao or posicao_janela(_area_trabalho_windows(user32))
        HWND_TOPMOST = -1
        SW_RESTORE = 9
        SWP_SHOWWINDOW = 0x0040
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y,
                            LARGURA_JANELA, ALTURA_JANELA, SWP_SHOWWINDOW)
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        return True
    except Exception:
        return False


def _agendar_trazer_para_frente(titulo=TITULO_JANELA, posicao=None):
    """A janela do navegador demora um pouco: tenta por alguns segundos."""
    def tentar():
        for _ in range(20):
            if trazer_para_frente(titulo, posicao):
                return
            threading.Event().wait(0.5)

    threading.Thread(target=tentar, daemon=True).start()


def detectar_casca(raiz=None, tem_pywebview=None, navegador=None):
    """Melhor casca disponivel, sem baixar nem instalar nada.

    Ordem: casca Tauri compilada (transparente de verdade) > pywebview
    transparente/sem borda > navegador em modo aplicativo (sem
    transparencia real). Retorna dict com tipo e detalhe em pt-BR.
    """
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    base = raiz / PASTA_AVATAR
    for relativo in (CASCA_TAURI, CASCA_TAURI_SEM_EXT):
        exe = base / relativo
        if exe.is_file():
            return {"tipo": "tauri", "executavel": exe,
                    "detalhe": "casca Tauri compilada (transparente, click-through)"}
    if tem_pywebview is None:
        tem_pywebview = importlib.util.find_spec("webview") is not None
    if tem_pywebview:
        return {"tipo": "pywebview", "executavel": None,
                "detalhe": "pywebview transparente, sem borda, sempre no topo"}
    if navegador is None:
        navegador = next((n for n in ("msedge", "chrome", "chromium")
                          if shutil.which(n)), None)
    return {"tipo": "navegador", "executavel": navegador,
            "detalhe": "navegador em modo aplicativo no canto da tela "
                       "(sem transparencia real: o fundo do palco aparece)"}


def formatar_casca(casca):
    linhas = ["Casca: " + casca["detalhe"]]
    if casca["tipo"] != "tauri":
        linhas.append(
            "  Para a janela transparente de verdade, compile a casca "
            "opcional em avatar_modelo/casca/ (passo a passo no README "
            "dela; exige Rust+Node instalados por voce).")
    return "\n".join(linhas)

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

Ou deixe os ZIPs em Downloads e rode: python organizador.py avatar instalar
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


LINKS_OFICIAIS = """Baixe os ZIPs oficiais (gratuitos, aceitando os termos da Live2D):
1. Cubism SDK for Web: https://www.live2d.com/download/cubism-sdk/download-web/
2. Modelo de exemplo: https://www.live2d.com/en/learn/sample/momose-hiyori/
Deixe os ZIPs na pasta Downloads e rode: python organizador.py avatar instalar"""


def _membro_seguro(nome):
    partes = Path(nome.replace("\\", "/")).parts
    return not Path(nome).is_absolute() and ".." not in partes


def _extrair_seguro(zf, destino):
    destino = Path(destino).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    for info in zf.infolist():
        if not _membro_seguro(info.filename):
            raise ValueError("ZIP recusado: caminho fora do destino: " + info.filename)
        alvo = (destino / info.filename).resolve()
        if destino not in alvo.parents and alvo != destino:
            raise ValueError("ZIP recusado: caminho fora do destino: " + info.filename)
    zf.extractall(destino)


def _backup(pasta, rotulo):
    if not pasta.exists() or not any(pasta.iterdir()):
        return None
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = pasta.with_name(pasta.name + "-backup-" + carimbo)
    shutil.move(str(pasta), str(destino))
    print(f"Backup do {rotulo} anterior em: {destino}")
    return destino


def instalar_avatar(raiz=None, pastas_busca=None, confirmar=None, abrir=True):
    """Instala SDK/modelo a partir de ZIPs ja baixados; nao baixa nada."""
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    base = raiz / PASTA_AVATAR
    if pastas_busca is None:
        pastas_busca = [Path.home() / "Downloads", raiz]
    zips = []
    for pasta in pastas_busca:
        pasta = Path(pasta)
        if pasta.is_dir():
            zips.extend(sorted(pasta.glob("*.zip")))
    if not zips:
        print("Nenhum ZIP encontrado em Downloads nem na raiz do projeto.")
        print(LINKS_OFICIAIS)
        return 1
    instalou = False
    for zip_path in zips:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                nomes = zf.namelist()
                core = [n for n in nomes if n.replace("\\", "/").endswith("live2dcubismcore.min.js")]
                modelos = [n for n in nomes if n.endswith(".model3.json")]
                if not core and not modelos:
                    continue
                print(f"ZIP reconhecido: {zip_path.name}")
                if core:
                    destino_sdk = base / "sdk"
                    if (destino_sdk / "live2dcubismcore.min.js").exists():
                        _backup(destino_sdk, "SDK")
                    destino_sdk.mkdir(parents=True, exist_ok=True)
                    dados = zf.read(core[0])
                    (destino_sdk / "live2dcubismcore.min.js").write_bytes(dados)
                    print("SDK Core guardado em avatar_modelo/sdk/live2dcubismcore.min.js")
                    instalou = True
                if modelos:
                    destino_modelo = base / "modelo"
                    if destino_modelo.exists() and any(destino_modelo.rglob("*.model3.json")):
                        _backup(destino_modelo, "modelo")
                    temporario = base / ".instalando-modelo"
                    if temporario.exists():
                        shutil.rmtree(temporario)
                    _extrair_seguro(zf, temporario)
                    origem = next(temporario.rglob("*.model3.json")).parent
                    destino_modelo.mkdir(parents=True, exist_ok=True)
                    for item in origem.iterdir():
                        alvo = destino_modelo / item.name
                        if item.is_dir():
                            shutil.copytree(item, alvo, dirs_exist_ok=True)
                        else:
                            shutil.copy2(item, alvo)
                    shutil.rmtree(temporario)
                    print("Modelo guardado em avatar_modelo/modelo/")
                    instalou = True
        except (zipfile.BadZipFile, ValueError) as erro:
            print(f"ZIP ignorado ({zip_path.name}): {erro}")
    if not instalou:
        print("Nenhum ZIP de SDK/modelo Live2D reconhecido.")
        print(LINKS_OFICIAIS)
        return 1
    diag = detectar(raiz)
    print(formatar_diagnostico(diag))
    if diag.pronto and abrir:
        return abrir_palco(raiz)
    return 0 if diag.pronto else 1


class PonteAvatar:
    """Estado compartilhado programa -> palco (thread-safe, sem tela)."""

    def __init__(self):
        self._trava = threading.Lock()
        self._estado = "IDLE"
        self._falar = 0.0
        self._texto = ""
        self._visivel = True
        self._versao = 0

    def definir_estado(self, estado):
        with self._trava:
            self._estado = str(estado).upper()
            self._versao += 1

    def falar(self, duracao=None, texto=""):
        with self._trava:
            self._texto = str(texto or "")
            if not duracao and self._texto:
                # ~12 vogais por segundo de fala confortavel.
                duracao = max(0.6, len(sequencia_vogais(self._texto)) / 12.0)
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
                "texto": self._texto,
                "visivel": self._visivel,
            }
            self._falar = 0.0
            self._texto = ""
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
                ponte.falar(cmd.get("duracao"), cmd.get("texto", ""))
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


def _abrir_janela(url, titulo="Avatar Live2D do Zoro", casca=None, raiz=None):
    """Abre a melhor casca disponivel; devolve janela/processo ou None.

    Tauri compilada: processo proprio, transparente com click-through.
    pywebview: transparente, sem borda, sempre no topo (bloqueia ate fechar).
    Navegador: modo aplicativo posicionado no canto; sem transparencia real.
    """
    casca = casca or detectar_casca(raiz)
    if casca["tipo"] == "tauri":
        return subprocess.Popen([str(casca["executavel"])])
    if casca["tipo"] == "pywebview":
        import webview  # opcional; nao e dependencia do projeto
        x, y = posicao_janela(_area_trabalho_windows())
        janela = webview.create_window(
            titulo, url, width=LARGURA_JANELA, height=ALTURA_JANELA,
            x=x, y=y, frameless=True,
            on_top=True, transparent=True, background_color="#00000000",
            easy_drag=True)
        webview.start()
        return janela
    exe = shutil.which(casca["executavel"]) if casca["executavel"] else None
    if exe:
        posicao = posicao_janela(_area_trabalho_windows())
        processo = subprocess.Popen(argumentos_navegador(exe, url, posicao))
        _agendar_trazer_para_frente(titulo, posicao)
        return processo
    webbrowser.open(url)
    return None


def _palco_ja_aberto(porta=PORTA_CASCA, timeout=0.3):
    """True se ja ha um palco nosso servindo na porta fixa (sem duplicar)."""
    import urllib.request
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:%d/config.json" % porta,
                timeout=timeout) as resposta:
            dados = json.loads(resposta.read())
        return isinstance(dados, dict) and "modelo" in dados
    except Exception:
        return False


def abrir_palco(raiz=None, ponte=None, abrir_janela=None, aguardar=True):
    """Diagnostica e, se pronto, abre o palco na melhor casca disponivel.

    Sem modelo/SDK: imprime o que baixar e onde colocar, sem quebrar nada.
    ``abrir_janela`` injetavel para teste sem tela. Retorna 0 ok, 1 se falta.
    """
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    diag = detectar(raiz)
    casca = detectar_casca(raiz)
    print(formatar_diagnostico(diag))
    print(formatar_casca(casca))
    if not diag.pronto:
        return 1

    # Porta fixa para a casca Tauri saber onde conectar; se ocupada, livre.
    try:
        servidor, ponte = criar_servidor(raiz, ponte, diag, porta=PORTA_CASCA)
    except OSError:
        servidor, ponte = criar_servidor(raiz, ponte, diag)
    porta = servidor.server_address[1]
    url = "http://127.0.0.1:%d/palco/index.html" % porta
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    print("Palco Live2D aberto em " + url)
    print("Feche a janela do avatar (ou Ctrl+C aqui) para encerrar.")
    try:
        if abrir_janela is not None:
            janela = abrir_janela(url)
        else:
            janela = _abrir_janela(url, casca=casca, raiz=raiz)
        if aguardar:
            espera = getattr(janela, "wait", None)
            if callable(espera):
                espera()  # casca/navegador: espera o processo terminar
            elif janela is None:
                fio.join()
    except KeyboardInterrupt:
        print("\nPalco encerrado.")
    finally:
        servidor.shutdown()
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(abrir_palco())
