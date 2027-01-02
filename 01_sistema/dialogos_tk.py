"""Dialogo de entrada de texto isolado da composicao do aplicativo."""

from .tema_tk import CORES, FONTES, PLACEHOLDER_CONVERSA, posicao_caixa_conversa, texto_real
 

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
                    deiconify = getattr(self.janela, "deiconify", None)
                    if deiconify is not None:
                        deiconify()
                    self.janela.lift()
                    if self.entrada is not None:
                        self.entrada.focus_set()
                    return
            except self.tk.TclError:
                pass
            self.janela = None
            self.entrada = None

        self.ao_abrir()
        janela = self.criar_janela()
        self.janela = janela
        janela.overrideredirect(True)
        janela.attributes("-topmost", True)

        largura_tela, altura_tela = self.dimensoes_tela()
        posicao_x, posicao_y = self.posicao()
        cx, cy = posicao_caixa_conversa(posicao_x, posicao_y, largura_tela, altura_tela)
        janela.geometry(f"420x150+{cx}+{cy}")
        janela.configure(
            bg=CORES["painel"],
            highlightbackground=CORES["verde"],
            highlightthickness=2,
        )
        self.tk.Label(
            janela, text="💬 Conversar com o Zoro", bg=CORES["painel"],
            fg=CORES["texto"], font=FONTES["subtitulo"], anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 2))
        dica = self.tk.Label(
            janela, text="Enter envia · Esc fecha", bg=CORES["painel"],
            fg=CORES["secundario"], font=FONTES["pequena"], anchor="w",
        )
        dica.pack(fill="x", padx=16)
        self._dica = dica

        entrada = self.tk.Entry(
            janela,
            font=("Segoe UI", 13),
            relief="flat",
            bg=CORES["entrada_fundo"],
            fg=CORES["placeholder"],
            insertbackground=CORES["texto"],
        )
        self.entrada = entrada
        entrada.pack(fill="x", padx=16, pady=(8, 10), ipady=8)
        entrada.insert(0, PLACEHOLDER_CONVERSA)

        def _limpar_placeholder(_evento=None):
            if entrada.get() == PLACEHOLDER_CONVERSA:
                entrada.delete(0, "end")
                entrada.configure(fg=CORES["texto"])

        def _restaurar_placeholder(_evento=None):
            if not entrada.get().strip():
                entrada.delete(0, "end")
                entrada.insert(0, PLACEHOLDER_CONVERSA)
                entrada.configure(fg=CORES["placeholder"])

        entrada.bind("<FocusIn>", _limpar_placeholder)
        entrada.bind("<FocusOut>", _restaurar_placeholder)
        entrada.focus_set()

        def fechar():
            if self.janela is janela:
                self.fechar()

        def enviar(_evento=None):
            texto = texto_real(entrada.get())
            if not texto:
                # Enter vazio não fecha fingindo que enviou.
                try:
                    dica.configure(
                        text="Escreva uma mensagem antes de enviar.")
                except Exception:
                    pass
                entrada.focus_set()
                return
            fechar()
            self.ao_enviar(texto)

        self.tk.Button(
            janela,
            text="Enviar ▶",
            command=enviar,
            bg=CORES["destaque"],
            fg="white",
            activebackground=CORES["destaque_hover"],
            activeforeground="white",
            font=FONTES["botao"],
            relief="flat",
            bd=0,
            padx=18,
            pady=8,
            cursor="hand2",
        ).pack(side="right", padx=(0, 16), pady=(0, 12))
        self.tk.Button(
            janela,
            text="Fechar",
            command=fechar,
            bg=CORES["painel_claro"],
            fg=CORES["texto"],
            activebackground=CORES["cartao_hover"],
            activeforeground="white",
            font=FONTES["botao"],
            relief="flat",
            bd=0,
            padx=14,
            pady=8,
            cursor="hand2",
        ).pack(side="right", padx=(0, 8), pady=(0, 12))
        entrada.bind("<Return>", enviar)
        entrada.bind("<KP_Enter>", enviar)
        entrada.bind("<Escape>", lambda _evento: fechar())
        bind_janela = getattr(janela, "bind", None)
        if bind_janela is not None:
            bind_janela("<Escape>", lambda _evento: fechar())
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
            str(info.get("nome", "código")).replace("_", " ").upper(),
            font=self.fonte_factory(30, True),
            fill=(0, 0, 0),
        )
        desenho.text(
            (22, 76),
            "CÓDIGO CERTO:",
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
        self.tk.Button(
            janela,
            text="Fechar imagem (Esc)",
            command=self.fechar,
            bg="#22c55e",
            fg="white",
            font=("Arial", 12, "bold"),
            relief="flat",
        ).pack(side="bottom", fill="x", pady=4)
        barra.pack(side="right", fill="y")
        area_codigo.pack(side="left", fill="both", expand=True)
        area_codigo.create_image(
            0, 0, anchor="nw", image=self.foto
        )

        def _rolar(evento):
            delta = getattr(evento, "delta", 0) or 0
            if delta:
                area_codigo.yview_scroll(-1 if delta > 0 else 1, "units")
            elif getattr(evento, "num", None) == 4:
                area_codigo.yview_scroll(-1, "units")
            elif getattr(evento, "num", None) == 5:
                area_codigo.yview_scroll(1, "units")

        bind_janela = getattr(janela, "bind", None)
        if bind_janela is not None:
            bind_janela("<Escape>", lambda _evento: self.fechar())
            bind_janela("<MouseWheel>", _rolar)
            bind_janela("<Button-4>", _rolar)
            bind_janela("<Button-5>", _rolar)
        janela.after(
            45000,
            lambda: self.fechar()
            if self.geracao == minha_geracao
            else None,
        )
