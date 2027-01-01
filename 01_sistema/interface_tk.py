"""Fronteira minima para criar e encerrar a janela Tk do Zoro.

O modulo recebe o proprio toolkit por injecao e nao importa tkinter no carregamento.
"""


class InterfaceTk:
    def __init__(self, tk_module):
        self.tk = tk_module
        self.janela = None
        self.canvas = None
        self.janelas_auxiliares = []
        self.fechada = False

    def criar_janela(self, cor_transparente):
        if self.fechada:
            raise RuntimeError("A interface já foi encerrada.")
        janela = self.tk.Tk()
        self.janela = janela
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)
        janela.attributes("-transparentcolor", cor_transparente)
        janela.configure(bg=cor_transparente)
        return janela

    def criar_canvas(self, largura, altura, cor_transparente):
        if self.janela is None:
            raise RuntimeError("Crie a janela antes do canvas.")
        canvas = self.tk.Canvas(
            self.janela,
            width=largura,
            height=altura,
            bg=cor_transparente,
            highlightthickness=0,
        )
        canvas.pack()
        self.canvas = canvas
        return canvas

    def criar_janela_auxiliar(self):
        if self.janela is None or self.fechada:
            raise RuntimeError("A janela principal não está disponível.")
        auxiliar = self.tk.Toplevel(self.janela)
        self.janelas_auxiliares.append(auxiliar)
        auxiliar.bind(
            "<Destroy>",
            lambda evento, janela=auxiliar: self._remover_janela_auxiliar(
                janela, evento
            ),
            add="+",
        )
        return auxiliar

    def _remover_janela_auxiliar(self, auxiliar, evento):
        """Libera a referencia quando a propria janela auxiliar e destruida."""
        if getattr(evento, "widget", auxiliar) is not auxiliar:
            return
        try:
            self.janelas_auxiliares.remove(auxiliar)
        except ValueError:
            pass

    def registrar_eventos_canvas(self, pressionar, mover, soltar, menu):
        if self.canvas is None:
            raise RuntimeError("Crie o canvas antes de registrar eventos.")
        self.canvas.bind("<Button-1>", pressionar)
        self.canvas.bind("<B1-Motion>", mover)
        self.canvas.bind("<ButtonRelease-1>", soltar)
        self.canvas.bind("<Button-3>", menu)
        self.canvas.bind("<Button-2>", menu)

    def registrar_fechamento(self, callback):
        if self.janela is None:
            raise RuntimeError("Crie a janela antes de registrar o fechamento.")
        self.janela.protocol("WM_DELETE_WINDOW", callback)

    def executar(self):
        if self.janela is None or self.fechada:
            raise RuntimeError("A janela não está disponível para iniciar o loop.")
        self.janela.mainloop()

    def fechar(self):
        """Fecha janelas auxiliares e a principal sem repetir destroy()."""
        if self.fechada:
            return False

        self.fechada = True
        auxiliares, self.janelas_auxiliares = self.janelas_auxiliares, []
        for auxiliar in reversed(auxiliares):
            try:
                auxiliar.destroy()
            except self.tk.TclError:
                pass

        janela, self.janela = self.janela, None
        if janela is not None:
            try:
                janela.destroy()
            except self.tk.TclError:
                pass
        self.canvas = None
        return True
