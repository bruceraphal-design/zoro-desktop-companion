"""Observador oficial do Zoro: registra perguntas e dificuldades."""
from ..base import consultar_observacao, registrar_observacao


def verificar(pergunta):
    chave = str(pergunta).strip().casefold()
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
