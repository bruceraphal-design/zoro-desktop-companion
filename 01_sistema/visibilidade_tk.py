"""Controla a visibilidade da janela sem importar Tkinter no módulo."""


class ControladorVisibilidadeTk:
    """Oculta, restaura e alterna a janela principal por interface injetada."""

    def __init__(self, janela, erro_interface, registrar_log=print):
        self.janela = janela
        self.erro_interface = erro_interface
        self.registrar_log = registrar_log

    def ocultar(self):
        try:
            self.janela.withdraw()
        except self.erro_interface:
            pass

    def mostrar(self):
        try:
            self.janela.deiconify()
            self.janela.attributes("-topmost", True)
            self.janela.lift()
            self.janela.focus_force()
        except self.erro_interface as erro:
            self.registrar_log("Não consegui mostrar o Zoro:", erro)

    def alternar(self):
        try:
            if self.janela.state() == "withdrawn":
                self.mostrar()
            else:
                self.ocultar()
        except self.erro_interface as erro:
            self.registrar_log("Falha ao alternar visibilidade do Zoro:", erro)
