"""Fronteira minima para criar e encerrar a janela Tk do Zoro.

O modulo recebe o proprio toolkit por injecao e nao importa tkinter no carregamento.
"""


class InterfaceTk:
    def __init__(self, tk_module):
        self.tk = tk_module
        self.janela = None
        self.canvas = None

    def criar_janela(self, cor_transparente):
        janela = self.tk.Tk()
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)
        janela.attributes("-transparentcolor", cor_transparente)
        janela.configure(bg=cor_transparente)
        self.janela = janela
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
        if self.janela is None:
            raise RuntimeError("Crie a janela principal antes de uma janela auxiliar.")
        return self.tk.Toplevel(self.janela)

    def registrar_eventos_canvas(self, pressionar, mover, soltar, menu):
        if self.canvas is None:
            raise RuntimeError("Crie o canvas antes de registrar eventos.")
        self.canvas.bind("<Button-1>", pressionar)
        self.canvas.bind("<B1-Motion>", mover)
        self.canvas.bind("<ButtonRelease-1>", soltar)
        self.canvas.bind("<Button-3>", menu)

    def registrar_fechamento(self, callback):
        if self.janela is None:
            raise RuntimeError("Crie a janela antes de registrar o fechamento.")
        self.janela.protocol("WM_DELETE_WINDOW", callback)

    def executar(self):
        if self.janela is None:
            raise RuntimeError("Crie a janela antes de iniciar o loop.")
        self.janela.mainloop()

    def fechar(self):
        if self.janela is not None:
            self.janela.destroy()
