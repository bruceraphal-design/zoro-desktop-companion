"""Coordena o encerramento previsivel dos recursos do aplicativo."""
import threading


class CicloVidaAplicacao:
    """Executa a limpeza uma vez e sincroniza chamadas concorrentes."""

    def __init__(self, sinal_encerramento, registrar_log=print):
        if not hasattr(sinal_encerramento, "set") or not hasattr(sinal_encerramento, "is_set"):
            raise TypeError("O sinal de encerramento precisa oferecer set() e is_set().")
        self.sinal_encerramento = sinal_encerramento
        self.registrar_log = registrar_log
        self._lock = threading.RLock()
        self._limpezas = []
        self._encerrando = False
        self._encerramento_concluido = threading.Event()
        self._thread_encerramento = None

    @property
    def encerrando(self):
        with self._lock:
            return self._encerrando

    def registrar_limpeza(self, callback, prioridade=0):
        """Registra limpeza; se o ciclo ja terminou, executa imediatamente."""
        if not callable(callback):
            raise TypeError("A limpeza precisa ser chamavel.")

        with self._lock:
            executar_agora = self._encerrando
            if not executar_agora:
                self._limpezas.append((int(prioridade), callback))

        if executar_agora:
            self._executar_limpeza(callback)

    def registrar_limpeza_antes_de_ativar(
        self, callback_limpeza, ativar, prioridade=0
    ):
        """Registra a limpeza e impede ativacao se o encerramento ja comecou.

        A ativacao ocorre sob o mesmo lock usado por encerrar(): uma chamada
        concorrente de encerramento aguarda a ativacao terminar. Se a ativacao
        falhar, a limpeza permanece registrada para a rotina de encerramento.
        """
        if not callable(callback_limpeza):
            raise TypeError("A limpeza precisa ser chamavel.")
        if not callable(ativar):
            raise TypeError("A ativacao precisa ser chamavel.")

        with self._lock:
            if self._encerrando:
                executar_limpeza = True
            else:
                self._limpezas.append((int(prioridade), callback_limpeza))
                ativar()
                return True

        if executar_limpeza:
            self._executar_limpeza(callback_limpeza)
        return False

    def _executar_limpeza(self, callback):
        try:
            callback()
        except Exception as erro:
            try:
                self.registrar_log("Falha durante o encerramento:", erro)
            except Exception:
                pass

    def encerrar(self):
        """A primeira chamada executa a limpeza; concorrentes aguardam sua conclusao."""
        thread_atual = threading.get_ident()
        with self._lock:
            if self._encerrando:
                if self._thread_encerramento == thread_atual:
                    return False
                aguardar = True
                limpezas = []
            else:
                self._encerrando = True
                self._thread_encerramento = thread_atual
                self.sinal_encerramento.set()
                limpezas = sorted(
                    self._limpezas,
                    key=lambda item: item[0],
                    reverse=True,
                )
                self._limpezas.clear()
                aguardar = False

        if aguardar:
            self._encerramento_concluido.wait()
            return False

        try:
            for _, callback in limpezas:
                self._executar_limpeza(callback)
        finally:
            with self._lock:
                self._thread_encerramento = None
            self._encerramento_concluido.set()

        return True
