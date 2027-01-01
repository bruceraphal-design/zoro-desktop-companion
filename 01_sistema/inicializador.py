"""Inicializa o Zoro e apresenta diagnostico automatico em falhas de importacao.

O modulo nao altera arquivos nem tenta corrigir o projeto automaticamente.
"""
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ROBO = RAIZ / "robo.py"


def diagnosticar_falha(stderr, raiz=RAIZ):
    """Converte ModuleNotFoundError em diagnostico do Assistente de Caminhos."""
    texto = str(stderr or "")
    erro = re.search(r"""ModuleNotFoundError:.*No module named ['"]([^'"]+)['"]""", texto)
    if not erro:
        return None

    arquivos = re.findall(r"""File ["']([^"']+\.py)["']""", texto)
    origem = None
    raiz = Path(raiz).resolve()
    for arquivo in reversed(arquivos):
        caminho = Path(arquivo)
        if not caminho.is_absolute():
            caminho = raiz / caminho
        try:
            origem = caminho.resolve().relative_to(raiz).as_posix()
            break
        except (OSError, ValueError):
            continue

    from importlib import import_module
    assistente = import_module("01_sistema.assistente_caminhos")
    resultado = assistente.classificar_erro_importacao(
        erro.group(0),
        raiz,
        origem=origem,
    )
    return assistente.formatar_importacao(resultado)


def mostrar_erro(titulo, mensagem):
    """Mostra falhas mesmo quando o inicializador foi aberto via pythonw."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        janela = tk.Tk()
        janela.withdraw()
        messagebox.showerror(titulo, mensagem, parent=janela)
        janela.destroy()
    except Exception:
        print(f"{titulo}\n\n{mensagem}", file=sys.stderr)


def main():
    if not ROBO.is_file():
        mostrar_erro("Zoro - inicializacao", f"Arquivo principal nao encontrado: {ROBO}")
        return 1

    try:
        processo = subprocess.run(
            [sys.executable, str(ROBO)],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as erro:
        mostrar_erro("Zoro - inicializacao", f"Nao foi possivel iniciar o Python.\n\n{erro}")
        return 1

    if processo.returncode == 0:
        return 0

    diagnostico = diagnosticar_falha(processo.stderr)
    if diagnostico:
        mensagem = (
            "O Zoro encontrou um erro ao importar um modulo.\n\n"
            f"{diagnostico}\n\n"
            "Nenhum arquivo foi alterado. Revise a sugestao antes de modificar o codigo."
        )
    else:
        linhas = (processo.stderr or processo.stdout or "O processo terminou sem detalhes.").strip().splitlines()
        mensagem = "Falha ao iniciar o Zoro:\n\n" + "\n".join(linhas[-16:])

    mostrar_erro("Zoro - falha ao iniciar", mensagem)
    return processo.returncode or 1


if __name__ == "__main__":
    raise SystemExit(main())
