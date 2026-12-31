"""Dialogo de entrada de texto isolado da composicao do aplicativo."""
 

class CaixaEntradaTk:
    """Janela de entrada curta com callbacks para abrir, fechar e enviar."""

    def __init__(
        self,
        tk_module,
        parent,
        criar_janela,
        dimensoes_tela,
        posicao,
        ao_abrir,
        ao_fechar,
        ao_enviar,
    ):
        self.tk = tk_module
        self.parent = parent
        self.criar_janela = criar_janela
        self.dimensoes_tela = dimensoes_tela
        self.posicao = posicao
        self.ao_abrir = ao_abrir
        self.ao_fechar = ao_fechar
        self.ao_enviar = ao_enviar
        self.janela = None
        self.entrada = None

    def abrir(self):
        if self.janela is not None:
            try:
                if self.janela.winfo_exists():
                    self.janela.lift()
                    return
            except self.tk.TclError:
                pass
            self.janela = None

        self.ao_abrir()
        janela = self.criar_janela()
        self.janela = janela
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)

        largura_tela, altura_tela = self.dimensoes_tela()
        posicao_x, posicao_y = self.posicao()
        cx = max(0, min(int(posicao_x), largura_tela - 320))
        cy = int(posicao_y) + 390
        if cy + 90 > altura_tela:
            cy = max(0, int(posicao_y) - 95)
        cy = max(0, min(cy, altura_tela - 90))
        janela.geometry(f"320x90+{cx}+{cy}")
        janela.configure(
            bg="white",
            highlightbackground="#22c55e",
            highlightthickness=2,
        )

        entrada = self.tk.Entry(
            janela,
            font=("Arial", 12),
            width=30,
            relief="flat",
        )
        self.entrada = entrada
        entrada.pack(padx=10, pady=8)
        entrada.focus_set()

        def fechar():
            if self.janela is janela:
                try:
                    janela.destroy()
                except self.tk.TclError:
                    pass
                self.janela = None
                self.entrada = None
                self.ao_fechar()

        def enviar(_evento=None):
            texto = entrada.get().strip()
            fechar()
            if texto:
                self.ao_enviar(texto)

        self.tk.Button(
            janela,
            text="Enviar",
            command=enviar,
            bg="#22c55e",
            fg="white",
            relief="flat",
        ).pack()
        entrada.bind("<Return>", enviar)
        entrada.bind("<Escape>", lambda _evento: fechar())
        janela.protocol("WM_DELETE_WINDOW", fechar)
