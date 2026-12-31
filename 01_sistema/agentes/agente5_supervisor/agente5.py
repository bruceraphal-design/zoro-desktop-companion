"""Agente 5: verifica se o assunto existe e coordena o encaminhamento."""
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

from importlib import import_module


def responder(pergunta):
    nome, comando = buscar_comando(pergunta)
    if not comando:
        return "Agente 5 Supervisor: assunto nao encontrado no manual."

    nivel = nivel_atual()
    if not pode_mostrar(comando, nivel):
        return (
            f"Agente 5 Supervisor: {nome} existe, mas esta no nivel "
            f"{comando.get('nivel', 1)}. Nivel atual: {nivel}."
        )

    professor = import_module("01_sistema.agentes.agente2_professor.agente2")
    return professor.responder(pergunta, nivel)
