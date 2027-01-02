"""Instala a extensao local do Zoro no VS Code e abre o painel.

A extensao mora no repo (vscode-zoro/) e e copiada para a pasta de
extensoes do VS Code do usuario. Sem loja, sem internet, sem chave.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA_EXTENSAO = RAIZ / "vscode-zoro"
ARQUIVOS = ("package.json", "extension.js", "painel.html")


def destino_extensao(home=None):
    pacote = json.loads((PASTA_EXTENSAO / "package.json").read_text(encoding="utf-8"))
    nome = f"{pacote['publisher']}.{pacote['name']}-{pacote['version']}"
    return Path(home or Path.home()) / ".vscode" / "extensions" / nome


def instalar_extensao(home=None, imprimir=print):
    destino = destino_extensao(home)
    destino.mkdir(parents=True, exist_ok=True)
    for nome in ARQUIVOS:
        shutil.copy2(PASTA_EXTENSAO / nome, destino / nome)
    imprimir(f"Extensao do Zoro instalada em {destino}")
    return destino


def comando_code():
    return shutil.which("code") or shutil.which("code.cmd")


def preparar_vscode(abrir=True, home=None, imprimir=print, executar=subprocess.Popen):
    instalar_extensao(home=home, imprimir=imprimir)
    imprimir("Abra a pasta do projeto no VS Code: o painel do Zoro nasce "
             "do lado direito, sem janela extra.")
    imprimir("Se o VS Code ja estiver aberto, feche e abra de novo uma vez "
             "para ele carregar a extensao.")
    if not abrir:
        return 0
    code = comando_code()
    if not code:
        imprimir("Nao achei o comando 'code' no PATH. Abra o VS Code e a "
                 "pasta do projeto manualmente; o painel abre sozinho.")
        return 1
    executar([code, str(RAIZ)])
    imprimir("VS Code aberto com o projeto. Painel do Zoro do lado direito.")
    return 0
