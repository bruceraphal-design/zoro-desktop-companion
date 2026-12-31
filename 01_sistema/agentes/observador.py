"""Observador: registra repeticoes e dificuldades sem capturar a tela."""
from pathlib import Path
import importlib
import sys

try:
    from .base import consultar_observacao, registrar_observacao
except ImportError:
    raiz = Path(__file__).resolve().parents[2]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    consultar_observacao = _base.consultar_observacao
    registrar_observacao = _base.registrar_observacao


def verificar(pergunta):
    chave = pergunta.strip().casefold()
    item = consultar_observacao(chave)
    if not item:
        return "OBSERVADOR: primeira vez que voce pergunta isso."
    return (
        f"OBSERVADOR: voce ja perguntou {chave} {item.get('vezes', 1)}x. "
        f"Ultima vez: {item.get('ultima_vez', 'desconhecida')}. "
        f"Onde travou: {item.get('onde_travou', 'ainda nao sei')}."
    )


def registrar(pergunta, onde_travou=""):
    item = registrar_observacao(pergunta, onde_travou)
    if not item:
        return "OBSERVADOR: pergunta vazia, nada foi registrado."
    return f"OBSERVADOR: guardado. '{pergunta.strip()}' ja foi {item['vezes']}x."
