"""Dialogo de entrada de texto isolado da composicao do aplicativo."""
 

class CaixaEntradaTk:
    """Janela de entrada curta com callbacks para abrir, fechar e enviar."""

    def __init__(
        self,
        tk_module,
        criar_janela,
        dimensoes_tela,
        posicao,
        ao_abrir,
        ao_fechar,
        ao_enviar,
    ):
        self.tk = tk_module
        self.criar_janela = criar_janela
        self.dimensoes_tela = dimensoes_tela
        self.posicao = posicao
        self.ao_abrir = ao_abrir
        self.ao_fechar = ao_fechar
        self.ao_enviar = ao_enviar
        self.janela = None
        self.entrada = None

    def fechar(self):
        """Fecha a janela de entrada e limpa suas referências uma única vez."""
        janela, self.janela = self.janela, None
        if janela is None:
            return False

        self.entrada = None
        try:
            janela.destroy()
        except self.tk.TclError:
            pass
        finally:
            self.ao_fechar()
        return True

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
                self.fechar()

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


class VisualizadorCodigoTk:
    """Renderiza um exemplo de codigo em janela rolavel com dependencias injetadas."""

    def __init__(
        self,
        tk_module,
        criar_janela,
        image_module,
        image_draw,
        photo_factory,
        fonte_factory,
        formatar_linhas,
        dimensoes_tela,
        posicao,
        largura_janela,
    ):
        self.tk = tk_module
        self.criar_janela = criar_janela
        self.image_module = image_module
        self.image_draw = image_draw
        self.photo_factory = photo_factory
        self.fonte_factory = fonte_factory
        self.formatar_linhas = formatar_linhas
        self.dimensoes_tela = dimensoes_tela
        self.posicao = posicao
        self.largura_janela = largura_janela
        self.janela = None
        self.foto = None
        self.geracao = 0

    def fechar(self):
        self.geracao += 1
        if self.janela is not None:
            try:
                if self.janela.winfo_exists():
                    self.janela.destroy()
            except self.tk.TclError:
                pass
            self.janela = None
        self.foto = None

    def mostrar(self, info):
        import textwrap

        self.fechar()
        self.geracao += 1
        minha_geracao = self.geracao
        largura = 520
        codigo = str(info.get("exemplo", ""))
        linhas_codigo = self.formatar_linhas(codigo)
        linhas_erro = textwrap.wrap(
            "Erro comum: " + str(info.get("erro_comum", "")),
            width=52,
        ) or []
        linhas_como = textwrap.wrap(
            "Como: " + str(info.get("como", "")),
            width=52,
        ) or []
        altura = 150 + (
            len(linhas_codigo) + len(linhas_erro) + len(linhas_como)
        ) * 26

        imagem = self.image_module.new(
            "RGB", (largura, altura), (17, 24, 20)
        )
        desenho = self.image_draw.Draw(imagem)
        desenho.rectangle([0, 0, largura, 64], fill=(34, 197, 94))
        desenho.text(
            (22, 16),
            str(info.get("nome", "codigo")).upper(),
            font=self.fonte_factory(30, True),
            fill=(0, 0, 0),
        )
        desenho.text(
            (22, 76),
            "CODIGO CERTO:",
            font=self.fonte_factory(19, True),
            fill=(134, 239, 172),
        )
        y = 108
        for linha in linhas_codigo:
            desenho.text(
                (30, y),
                linha,
                font=self.fonte_factory(22),
                fill=(255, 255, 255),
            )
            y += 28
        y += 10
        for linha in linhas_como:
            desenho.text(
                (22, y),
                linha,
                font=self.fonte_factory(19),
                fill=(209, 250, 229),
            )
            y += 25
        for linha in linhas_erro:
            desenho.text(
                (22, y),
                linha,
                font=self.fonte_factory(19),
                fill=(254, 202, 202),
            )
            y += 25

        self.foto = self.photo_factory(imagem)
        janela = self.criar_janela()
        self.janela = janela
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)
        largura_tela, altura_tela = self.dimensoes_tela()
        altura_janela = min(altura + 44, altura_tela - 10)
        altura_canvas = max(100, altura_janela - 42)
        largura_janela = largura + 20
        posicao_x, posicao_y = self.posicao()
        x = int(posicao_x) - largura_janela - 12
        if x < 0:
            x = int(posicao_x) + self.largura_janela + 12
        x = max(0, min(x, largura_tela - largura_janela))
        y_janela = max(0, min(int(posicao_y), altura_tela - altura_janela))
        janela.geometry(
            f"{largura_janela}x{altura_janela}+{x}+{y_janela}"
        )
        janela.configure(
            bg="#111814",
            highlightbackground="#22c55e",
            highlightthickness=2,
        )

        area_codigo = self.tk.Canvas(
            janela,
            width=largura,
            height=altura_canvas,
            bg="#111814",
            highlightthickness=0,
        )
        barra = self.tk.Scrollbar(
            janela,
            orient="vertical",
            command=area_codigo.yview,
        )
        area_codigo.configure(
            yscrollcommand=barra.set,
            scrollregion=(0, 0, largura, altura),
        )
        area_codigo.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        area_codigo.create_image(
            0, 0, anchor="nw", image=self.foto
        )
        self.tk.Button(
            janela,
            text="Fechar imagem",
            command=self.fechar,
            bg="#22c55e",
            fg="white",
            font=("Arial", 12, "bold"),
            relief="flat",
        ).pack(side="bottom", fill="x", pady=4)
        janela.after(
            45000,
            lambda: self.fechar()
            if self.geracao == minha_geracao
            else None,
        )
