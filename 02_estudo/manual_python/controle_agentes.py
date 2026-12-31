"""Controle de liberacao por nivel usando a memoria central do Zoro."""
from pathlib import Path
import importlib
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

servicos = importlib.import_module("01_sistema.agentes.base")


def nivel_atual():
    return servicos.nivel_atual()


def agente2_pode_mostrar(comando):
    return servicos.pode_mostrar(comando, nivel_atual())
