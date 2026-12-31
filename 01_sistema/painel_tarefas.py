"""Central de tarefas do Zoro Desktop Companion.

Interface leve, rolavel e independente da caixa de conversa.
"""


CORES = {
    "fundo": "#0d1511",
    "painel": "#14221a",
    "cartao": "#1a2b21",
    "cartao_hover": "#243b2d",
    "destaque": "#3a9b68",
    "texto": "#f1f7f2",
    "secundario": "#9eb4a5",
    "borda": "#294334",
}


class PainelTarefas:
    """Painel de controle leve, sem dependencias externas."""

    def __init__(self, parent, acoes, tk_module=None, messagebox_module=None, abrir_colaborador=None):
        if tk_module is None:
            import tkinter as tk_module
        self.tk = tk_module
        self.messagebox_module = messagebox_module
        self.abrir_colaborador = abrir_colaborador
        self.parent = parent
        self.acoes = acoes
        self.janela = self.tk.Toplevel(parent)
        self.janela.title("Zoro | Central de tarefas")
        self.janela.geometry("430x640")
        self.janela.minsize(360, 440)
        self.janela.configure(bg=CORES["fundo"])
        self.janela.attributes("-topmost", True)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self._montar()
        self.janela.bind("<Escape>", lambda _evento: self.fechar())
        self.janela.after(80, self._ajustar_rolagem)

    def fechar(self):
        try:
            if self.janela.winfo_exists():
                self.janela.destroy()
        except self.tk.TclError:
            pass

    def _executar(self, nome):
        acao = self.acoes.get(nome)
        self.fechar()
        if nome == "colaborador":
            try:
                abrir = self.abrir_colaborador
                if abrir is None:
                    from .agentes.colaborador.interface import abrir
                self.parent.after(100, lambda: abrir(self.parent))
            except (ImportError, self.tk.TclError) as erro:
                messagebox = self.messagebox_module
                if messagebox is None:
                    from tkinter import messagebox
                messagebox.showerror("Agente Colaborador", str(erro))
            return
        if acao:
            try:
                self.parent.after(100, acao)
            except self.tk.TclError:
                pass

    def _ajustar_rolagem(self):
        try:
            self.area.configure(scrollregion=self.area.bbox("all"))
        except self.tk.TclError:
            pass

    def _rolar_mouse(self, evento):
        if getattr(evento, "delta", 0):
            self.area.yview_scroll(-1 if evento.delta > 0 else 1, "units")
        elif getattr(evento, "num", None) == 4:
            self.area.yview_scroll(-1, "units")
        elif getattr(evento, "num", None) == 5:
            self.area.yview_scroll(1, "units")

    def _secao(self, pai, titulo, descricao=""):
        bloco = self.tk.Frame(pai, bg=CORES["fundo"])
        bloco.pack(fill="x", pady=(15, 5))
        self.tk.Label(
            bloco, text=titulo.upper(), bg=CORES["fundo"],
            fg="#83d6a3", font=("Segoe UI", 9, "bold"), anchor="w"
        ).pack(fill="x")
        if descricao:
            self.tk.Label(
                bloco, text=descricao, bg=CORES["fundo"],
                fg=CORES["secundario"], font=("Segoe UI", 8), anchor="w"
            ).pack(fill="x", pady=(2, 0))

    def _botao(self, pai, texto, nome, destaque=False, largura=None):
        fundo = "#245b40" if destaque else CORES["cartao"]
        ativo = "#347b58" if destaque else CORES["cartao_hover"]
        botao = self.tk.Button(
            pai, text=texto, command=lambda: self._executar(nome),
            bg=fundo, fg=CORES["texto"], activebackground=ativo,
            activeforeground="#ffffff", relief="flat", bd=0,
            font=("Segoe UI", 10, "bold"), padx=13, pady=10,
            anchor="w", cursor="hand2", width=largura
        )
        botao.pack(fill="x", pady=3)
        botao.bind("<Enter>", lambda _e: botao.configure(bg=ativo))
        botao.bind("<Leave>", lambda _e: botao.configure(bg=fundo))
        return botao

    def _linha_botoes(self, pai, itens):
        linha = self.tk.Frame(pai, bg=CORES["fundo"])
        linha.pack(fill="x", pady=3)
        for texto, nome in itens:
            botao = self.tk.Button(
                linha, text=texto, command=lambda n=nome: self._executar(n),
                bg=CORES["cartao"], fg=CORES["texto"],
                activebackground=CORES["cartao_hover"],
                activeforeground="#ffffff", relief="flat", bd=0,
                font=("Segoe UI", 9, "bold"), padx=7, pady=11,
                cursor="hand2"
            )
            botao.pack(side="left", fill="x", expand=True, padx=(0, 5))

    def _montar(self):
        topo = self.tk.Frame(self.janela, bg=CORES["painel"], padx=20, pady=15)
        topo.pack(fill="x")
        self.tk.Label(
            topo, text="ZORO", bg=CORES["painel"], fg=CORES["texto"],
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w")
        self.tk.Label(
            topo, text="Central de tarefas", bg=CORES["painel"],
            fg="#83d6a3", font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(1, 2))
        self.tk.Label(
            topo, text="Escolha uma atividade. Conversar é apenas uma das opções.",
            bg=CORES["painel"], fg=CORES["secundario"],
            font=("Segoe UI", 8), wraplength=350, justify="left"
        ).pack(anchor="w")
        self.tk.Button(
            topo, text="×", command=self.fechar, bg=CORES["painel"],
            fg=CORES["texto"], activebackground=CORES["cartao"],
            activeforeground="#ffffff", relief="flat", bd=0,
            font=("Segoe UI", 18, "bold"), cursor="hand2"
        ).place(relx=1.0, y=0, anchor="ne")

        corpo = self.tk.Frame(self.janela, bg=CORES["fundo"])
        corpo.pack(fill="both", expand=True)
        self.area = self.tk.Canvas(
            corpo, bg=CORES["fundo"], highlightthickness=0,
            borderwidth=0
        )
        barra = self.tk.Scrollbar(corpo, orient="vertical", command=self.area.yview)
        self.area.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.area.pack(side="left", fill="both", expand=True)
        conteudo = self.tk.Frame(self.area, bg=CORES["fundo"], padx=18, pady=5)
        self._janela_conteudo = self.area.create_window(
            (0, 0), window=conteudo, anchor="nw"
        )
        conteudo.bind(
            "<Configure>",
            lambda _e: self.area.configure(scrollregion=self.area.bbox("all"))
        )
        self.area.bind(
            "<Configure>",
            lambda e: self.area.itemconfigure(self._janela_conteudo, width=e.width)
        )
        self.area.bind("<MouseWheel>", self._rolar_mouse)
        self.area.bind("<Button-4>", self._rolar_mouse)
        self.area.bind("<Button-5>", self._rolar_mouse)

        self._secao(conteudo, "Conversa e aprendizado", "Estude, revise ou fale com o Zoro.")
        self._botao(conteudo, "Abrir sala de aulas", "aulas", True)
        self._botao(conteudo, "Conversar com o Zoro", "conversar")
        self._botao(conteudo, "Consultar minhas notas", "notas")
        self._botao(conteudo, "Revisar flashcards", "flashcards")

        self._secao(conteudo, "Colaboracao com IA", "Tarefas compartilhadas pelo GitHub e revisao cruzada.")
        self._botao(conteudo, "Abrir Agente Colaborador", "colaborador", True)

        self._secao(conteudo, "Movimentos", "Comandos rápidos para o personagem.")
        self._linha_botoes(
            conteudo,
            (("Caminhar", "caminhar"), ("Correr", "correr"), ("Pular", "pular"))
        )
        self._botao(conteudo, "Treinar com as espadas", "treinar")
        self._botao(conteudo, "Executar golpe de espada", "espada")
        self._botao(conteudo, "Descansar", "descansar")

        self._secao(conteudo, "Sistema", "Controles do companheiro.")
        self._linha_botoes(
            conteudo,
            (("Pausar", "pausar"), ("Ocultar", "ocultar"), ("Sair", "sair"))
        )

        rodape = self.tk.Frame(self.janela, bg=CORES["painel"], padx=12, pady=8)
        rodape.pack(fill="x")
        self.tk.Label(
            rodape, text="Botão direito ou clique duplo no Zoro abre este painel.",
            bg=CORES["painel"], fg=CORES["secundario"],
            font=("Segoe UI", 8)
        ).pack(anchor="center")
