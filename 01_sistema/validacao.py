"""Validacoes pequenas compartilhadas pelo runtime e pelos servicos."""


def chave_valida(chave):
    """Retorna True apenas para uma chave preenchida que nao seja placeholder."""
    return bool(chave) and not str(chave).startswith("COLA_")
