"""Limites nativos do executor da Oficina no Windows."""
import subprocess


def executar_com_limite_windows(comando, entrada, timeout, cwd, env):
    """Executa um filho em Job Object com limite de 160 MiB.

    O processo só recebe o código do desafio depois de entrar no Job Object.
    Se a política do Windows impedir o isolamento, a execução falha fechada.
    """
    import ctypes
    from ctypes import wintypes

    class _IoCounters(ctypes.Structure):
        _fields_ = [(nome, ctypes.c_ulonglong) for nome in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
        )]

    class _BasicLimitInformation(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _ExtendedLimitInformation(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _BasicLimitInformation),
            ("IoInfo", _IoCounters),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = (
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    )
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle.restype = wintypes.BOOL

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())

    processo = None
    try:
        limites = _ExtendedLimitInformation()
        limites.BasicLimitInformation.LimitFlags = 0x00000100 | 0x00002000
        limites.ProcessMemoryLimit = 160 * 1024 * 1024
        if not kernel32.SetInformationJobObject(
            job, 9, ctypes.byref(limites), ctypes.sizeof(limites)
        ):
            raise ctypes.WinError(ctypes.get_last_error())

        # O runner inicia bloqueado lendo stdin; o código do aluno só chega
        # depois que AssignProcessToJobObject aplica o limite de memória.
        processo = subprocess.Popen(
            comando,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
            env=env,
        )
        if not kernel32.AssignProcessToJobObject(job, processo._handle):
            raise ctypes.WinError(ctypes.get_last_error())

        try:
            stdout, stderr = processo.communicate(input=entrada, timeout=timeout)
        except subprocess.TimeoutExpired:
            processo.kill()
            stdout, stderr = processo.communicate()
            raise subprocess.TimeoutExpired(
                comando, timeout, output=stdout, stderr=stderr
            )
        return subprocess.CompletedProcess(comando, processo.returncode, stdout, stderr)
    finally:
        if processo is not None and processo.poll() is None:
            processo.kill()
            processo.wait()
        kernel32.CloseHandle(job)
