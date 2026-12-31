"""Agente 4: consulta e registra progresso de aprendizado."""
from pathlib import Path
import importlib
import sys

try:
    from ..base import carregar_comandos, nivel_atual, registrar_observacao, consultar_observacao
except ImportError:
    raiz = Path(__file__).resolve().parents[3]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    carregar_comandos = _base.carregar_comandos
    nivel_atual = _base.nivel_atual
    registrar_observacao = _base.registrar_observacao
    consultar_observacao = _base.consultar_observacao


def registrar_aprendizado(assunto, onde_travou=""):
    return registrar_observacao(assunto, onde_travou)


def consultar_aprendizado(assunto):
    return consultar_observacao(assunto)


def responder():
    return (
        f"Agente 4 Memoria: seu nivel e {nivel_atual()}, "
        f"manual tem {len(carregar_comandos())} comandos."
    )
