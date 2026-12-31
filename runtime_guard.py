"""Bloqueio de instancias com API injetavel para testes multiplataforma."""

ERROR_ALREADY_EXISTS = 183


def adquirir_mutex_unico(criar_mutex, obter_erro, fechar_handle, nome):
    """Retorna (handle, duplicada), fechando o handle de instancias repetidas."""
    handle = criar_mutex(nome)
    if not handle:
        return None, False

    if obter_erro() == ERROR_ALREADY_EXISTS:
        fechar_handle(handle)
        return None, True

    return handle, False
