"""Agente 3: prepara a apresentacao do exemplo com exemplos."""
from pathlib import Path
import importlib
import sys

try:
    from ..base import carregar_comandos, buscar_comando, nivel_atual, pode_mostrar
except ImportError:
    raiz = Path(__file__).resolve().parents[3]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    carregar_comandos = _base.carregar_comandos
    buscar_comando = _base.buscar_comando
    nivel_atual = _base.nivel_atual
    pode_mostrar = _base.pode_mostrar

def buscar(termo):
    return buscar_comando(termo)


def responder(pergunta, nivel=None):
    nome, comando = buscar(pergunta)
    nivel_usuario = nivel_atual() if nivel is None else nivel
    if not comando or not pode_mostrar(comando, nivel_usuario):
        return "Agente 3 Exemplos: nao posso mostrar esse exemplo neste nivel."
    return f"Agente 3 Exemplos mostra: {comando.get('exemplo', '')}"
