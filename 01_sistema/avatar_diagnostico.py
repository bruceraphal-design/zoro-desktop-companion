"""Diagnostico do avatar Live2D: log de erro e navegador de verdade."""
import os
import shutil
from datetime import datetime
from pathlib import Path

RAIZ_PADRAO = Path(__file__).resolve().parent.parent


def caminho_log_avatar(raiz=None):
    raiz = Path(raiz) if raiz else RAIZ_PADRAO
    return raiz / "logs" / "avatar.log"


def registrar_erro_avatar(mensagem, raiz=None):
    """Grava o erro do palco em logs/avatar.log (nunca falha o programa)."""
    try:
        caminho = caminho_log_avatar(raiz)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        carimbo = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write("[%s] %s\n" % (carimbo, mensagem))
    except Exception:
        pass


def ultimo_erro_avatar(raiz=None):
    """Ultima linha de logs/avatar.log, ou '' se nunca houve erro."""
    try:
        linhas = caminho_log_avatar(raiz).read_text(
            encoding="utf-8").strip().splitlines()
        return linhas[-1] if linhas else ""
    except Exception:
        return ""

def localizar_navegador():
    """Chrome/Edge de verdade: PATH e pastas padrao do Windows.

    No Windows, Chrome e Edge quase nunca estao no PATH; sem procurar nas
    pastas de instalacao, o programa caia para webbrowser.open e o palco
    virava uma aba comum em tela cheia (o erro da foto do Raphael).
    """
    for nome in ("msedge", "chrome", "chromium"):
        achado = shutil.which(nome)
        if achado:
            return achado
    candidatos = []
    for variavel in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(variavel)
        if base:
            candidatos += [
                Path(base) / "Microsoft/Edge/Application/msedge.exe",
                Path(base) / "Google/Chrome/Application/chrome.exe",
            ]
    for candidato in candidatos:
        if candidato.is_file():
            return str(candidato)
    return None



import json
import time


def _palco_ja_aberto(porta=8765, timeout=0.3):
    """True se ha palco (novo ou antigo) servindo na porta fixa."""
    import urllib.request
    for rota in ("/identidade.json", "/config.json"):
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d%s" % (porta, rota),
                    timeout=timeout) as resposta:
                dados = json.loads(resposta.read())
            if isinstance(dados, dict) and (
                    dados.get("palco") == "zoro-live2d" or "modelo" in dados):
                return True
        except Exception:
            continue
    return False


def encerrar_palco_antigo(porta=8765, timeout=2.0):
    """Pede ao palco antigo na porta para encerrar; True se a porta liberou.

    Fechar aba/janela antiga nao e trabalho do Raphael: ao abrir, o
    programa assume a porta. Palco velho demais (sem a rota) nao responde:
    devolve False e quem chama usa porta livre com janela nova.
    """
    import urllib.request
    if not _palco_ja_aberto(porta):
        return True
    try:
        pedido = urllib.request.Request(
            "http://127.0.0.1:%d/encerrar-palco" % porta,
            data=b"{}", headers={"Content-Type": "application/json"})
        urllib.request.urlopen(pedido, timeout=timeout).read()
    except Exception:
        return False
    limite = time.time() + timeout
    while time.time() < limite:
        if not _palco_ja_aberto(porta):
            return True
        time.sleep(0.1)
    return False


