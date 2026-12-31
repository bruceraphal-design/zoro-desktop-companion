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

    def executar(self):
        if self.janela is None:
            raise RuntimeError("Crie a janela antes de iniciar o loop.")
        self.janela.mainloop()

    def fechar(self):
        if self.janela is not None:
            self.janela.destroy()
