"""Agente 4: consulta e registra progresso de aprendizado."""
from pathlib import Path
import importlib
import sys

try:
    from ..base import carregar_comandos, nivel_atual, registrar_observacao, consultar_observacao, contexto_aprendizado
except ImportError:
    raiz = Path(__file__).resolve().parents[3]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    carregar_comandos = _base.carregar_comandos
    nivel_atual = _base.nivel_atual
    registrar_observacao = _base.registrar_observacao
    consultar_observacao = _base.consultar_observacao
    contexto_aprendizado = _base.contexto_aprendizado


def registrar_aprendizado(assunto, onde_travou=""):
    return registrar_observacao(assunto, onde_travou)


def consultar_aprendizado(assunto):
    return consultar_observacao(assunto)


def responder():
    contexto = contexto_aprendizado()
    resposta = (
        f"Seu nível demonstrado é {nivel_atual()} e o manual tem "
        f"{len(carregar_comandos())} tópicos. Na sala de estudos, o botão "
        f"“Meu progresso” mostra os detalhes."
    )
    return resposta + (f" {contexto}" if contexto else "")
