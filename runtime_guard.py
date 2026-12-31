"""Bloqueio de instancias com API injetavel e suporte nativo ao Windows."""
import os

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


def adquirir_mutex_windows(nome):
    """Cria mutex nomeado no Windows e retorna (handle, duplicada, kernel32)."""
    if os.name != "nt":
        return None, False, None

    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    criar_mutex = kernel32.CreateMutexW
    criar_mutex.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    criar_mutex.restype = wintypes.HANDLE

    fechar_handle = kernel32.CloseHandle
    fechar_handle.argtypes = (wintypes.HANDLE,)
    fechar_handle.restype = wintypes.BOOL

    liberar_mutex = kernel32.ReleaseMutex
    liberar_mutex.argtypes = (wintypes.HANDLE,)
    liberar_mutex.restype = wintypes.BOOL

    ctypes.set_last_error(0)
    handle, duplicada = adquirir_mutex_unico(
        lambda identificador: criar_mutex(None, True, identificador),
        ctypes.get_last_error,
        fechar_handle,
        nome,
    )
    return handle, duplicada, kernel32


def liberar_mutex_windows(handle, kernel32):
    """Libera a propriedade do mutex e fecha o handle da instancia atual."""
    if not handle or kernel32 is None:
        return False

    liberado = bool(kernel32.ReleaseMutex(handle))
    fechado = bool(kernel32.CloseHandle(handle))
    return liberado and fechado
