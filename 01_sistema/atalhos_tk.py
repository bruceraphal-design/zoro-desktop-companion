"""Atalhos locais e globais do Zoro, com dependencias injetadas."""


class ControladorAtalhosTk:
    """Registra atalhos locais e monitora Ctrl+Alt+Z no Windows."""

    def __init__(
        self,
        janela,
        fechar_programa,
        alternar_pausa,
        alternar_visibilidade,
        encerrar,
        falar,
        nome_sistema,
        consultar_tecla=None,
        registrar_log=print,
    ):
        self.janela = janela
        self.fechar_programa = fechar_programa
        self.alternar_pausa = alternar_pausa
        self.alternar_visibilidade = alternar_visibilidade
        self.encerrar = encerrar
        self.falar = falar
        self.nome_sistema = nome_sistema
        self.consultar_tecla = consultar_tecla
        self.registrar_log = registrar_log
        self.registrado = False
        self.tecla_estava_pressionada = False
        self.ativo = False

    def _registrar_log(self, *mensagem):
        try:
            self.registrar_log(*mensagem)
        except Exception:
            pass

    def _agendar(self, atraso, callback):
        try:
            self.janela.after(atraso, callback)
            return True
        except Exception as erro:
            if erro.__class__.__name__ != "TclError":
                raise
            self.desativar()
            self._registrar_log("Janela Tk encerrada; agendamento de atalho cancelado.")
            return False

    def registrar(self):
        if self.ativo:
            return
        self.ativo = True
        # Com Shift o keysym chega maiúsculo: registrar as duas formas,
        # senão Ctrl+Shift+Q/P nunca disparam no Windows.
        for sequencia in ("<Control-Shift-q>", "<Control-Shift-Q>"):
            self.janela.bind_all(
                sequencia,
                lambda _evento: self._executar_se_ativo(self.fechar_programa),
            )
        for sequencia in ("<Control-Shift-p>", "<Control-Shift-P>"):
            self.janela.bind_all(
                sequencia,
                lambda _evento: self._executar_se_ativo(self.alternar_pausa),
            )
        self._agendar(300, self._registrar_atalho_global)

    def _executar_se_ativo(self, callback):
        if self.ativo and not self.encerrar.is_set():
            callback()

    def desativar(self):
        self.ativo = False
        self.registrado = False
        self.tecla_estava_pressionada = False

    def _estado_tecla(self, codigo):
        if self.consultar_tecla is not None:
            return self.consultar_tecla(codigo)
        import ctypes

        return ctypes.windll.user32.GetAsyncKeyState(codigo)

    def _verificar_atalho_global(self):
        if not self.registrado or self.encerrar.is_set():
            return
        try:
            ctrl = bool(self._estado_tecla(0x11) & 0x8000)
            alt = bool(self._estado_tecla(0x12) & 0x8000)
            tecla_z = bool(self._estado_tecla(0x5A) & 0x8000)
            pressionado = ctrl and alt and tecla_z
            if pressionado and not self.tecla_estava_pressionada:
                self.alternar_visibilidade()
            self.tecla_estava_pressionada = pressionado
        except (AttributeError, OSError) as erro:
            self._registrar_log("Falha ao consultar atalho global:", erro)
        if not self.encerrar.is_set():
            self._agendar(80, self._verificar_atalho_global)

    def _registrar_atalho_global(self):
        if self.encerrar.is_set():
            return
        if self.nome_sistema != "nt":
            self._registrar_log("Atalho global disponível apenas no Windows.")
            return
        try:
            self.registrado = True
            if not self._agendar(80, self._verificar_atalho_global):
                return
            self.falar("Mostrar/ocultar: Ctrl + Alt + Z", "feliz", 5)
            self._registrar_log("Atalho global mostrar/ocultar ativo: Ctrl + Alt + Z")
        except (AttributeError, OSError) as erro:
            self.falar("Não consegui ativar o atalho global.", "bravo", 7)
            self._registrar_log("Nao foi possivel ativar atalho global:", erro)
