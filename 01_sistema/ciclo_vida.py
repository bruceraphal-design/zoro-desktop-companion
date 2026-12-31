"""Coordena o encerramento previsível dos recursos do aplicativo."""
import threading


class CicloVidaAplicacao:
    """Executa a limpeza uma única vez, mesmo após falha na inicialização."""

    def __init__(self, sinal_encerramento, registrar_log=print):
        if not hasattr(sinal_encerramento, "set") or not hasattr(sinal_encerramento, "is_set"):
            raise TypeError("O sinal de encerramento precisa oferecer set() e is_set().")
        self.sinal_encerramento = sinal_encerramento
        self.registrar_log = registrar_log
        self._lock = threading.RLock()
        self._limpezas = []
        self._encerrando = False

    @property
    def encerrando(self):
        with self._lock:
            return self._encerrando

    def registrar_limpeza(self, callback, prioridade=0):
        """Registra uma limpeza; prioridades maiores são executadas primeiro."""
        if not callable(callback):
            raise TypeError("A limpeza precisa ser chamável.")

        executar_agora = False
        with self._lock:
            if self._encerrando:
                executar_agora = True
            else:
                self._limpezas.append((int(prioridade), callback))

        if executar_agora:
            self._executar_limpeza(callback)

    def registrar_limpeza_antes_de_ativar(
        self, callback_limpeza, ativar, prioridade=0
    ):
        """Registra a limpeza antes de ativar um recurso que pode falhar."""
        if not callable(ativar):
            raise TypeError("A ativacao precisa ser chamavel.")
        self.registrar_limpeza(callback_limpeza, prioridade)
        ativar()

    def _executar_limpeza(self, callback):
        try:
            callback()
        except Exception as erro:
            try:
                self.registrar_log("Falha durante o encerramento:", erro)
            except Exception:
                pass

    def encerrar(self):
        """Sinaliza o encerramento e executa cada limpeza uma única vez."""
        with self._lock:
            if self._encerrando:
                return False

            self._encerrando = True
            self.sinal_encerramento.set()
            limpezas = sorted(
                self._limpezas,
                key=lambda item: item[0],
                reverse=True,
            )
            self._limpezas.clear()

        for _, callback in limpezas:
            self._executar_limpeza(callback)

        return True
