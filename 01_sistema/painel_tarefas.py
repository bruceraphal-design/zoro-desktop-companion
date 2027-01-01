"""Central de tarefas do Zoro Desktop Companion.

Interface leve, rolavel e independente da caixa de conversa.
"""


from .tema_tk import CORES, ESPACOS, FONTES, limitar_posicao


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
        largura, altura = 440, 660
        try:
            tela_l = parent.winfo_screenwidth()
            tela_a = parent.winfo_screenheight()
            x, y = limitar_posicao(tela_l - largura - 24, 24, largura, altura, tela_l, tela_a)
            self.janela.geometry(f"{largura}x{altura}+{x}+{y}")
        except Exception:
            self.janela.geometry(f"{largura}x{altura}")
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

    def _mostrar_erro(self, titulo, mensagem):
        messagebox = self.messagebox_module
        if messagebox is None:
            from tkinter import messagebox
        try:
            messagebox.showerror(titulo, mensagem, parent=self.parent)
        except TypeError:
            messagebox.showerror(titulo, mensagem)

    def _executar(self, nome):
        acao = self.acoes.get(nome)
        if nome != "colaborador" and not acao:
            self._mostrar_erro(
                "Central de tarefas",
                "Essa opção não está disponível agora. Escolha outra.")
            return
        if nome == "sair":
            messagebox = self.messagebox_module
            if messagebox is None:
                from tkinter import messagebox
            confirmar = getattr(messagebox, "askyesno", None)
            if confirmar is not None:
                try:
                    confirmado = confirmar(
                        "Sair do Zoro", "Quer mesmo fechar o Zoro?",
                        parent=self.janela)
                except TypeError:
                    confirmado = confirmar(
                        "Sair do Zoro", "Quer mesmo fechar o Zoro?")
                if not confirmado:
                    return
        self.fechar()
        if nome == "colaborador":
            def abrir_colaborador():
                try:
                    abrir = self.abrir_colaborador
                    if abrir is None:
                        from .agentes.colaborador.interface import abrir
                    abrir(self.parent)
                except Exception as erro:
                    self._mostrar_erro(
                        "Agente Colaborador",
                        f"Não consegui abrir o colaborador: {erro}")
            try:
                self.parent.after(100, abrir_colaborador)
            except self.tk.TclError:
                pass
            return

        def executar_acao():
            try:
                acao()
            except Exception as erro:
                self._mostrar_erro(
                    "Central de tarefas",
                    f"Não consegui concluir essa ação: {erro}")
        try:
            self.parent.after(100, executar_acao)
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
            fg=CORES["verde"], font=("Segoe UI", 9, "bold"), anchor="w"
        ).pack(fill="x")
        if descricao:
            self.tk.Label(
                bloco, text=descricao, bg=CORES["fundo"],
                fg=CORES["secundario"], font=("Segoe UI", 8), anchor="w"
            ).pack(fill="x", pady=(2, 0))

    def _botao(self, pai, texto, nome, destaque=False, largura=None, icone="", subtitulo=""):
        fundo = CORES["destaque"] if destaque else CORES["cartao"]
        ativo = CORES["destaque_hover"] if destaque else CORES["cartao_hover"]
        rotulo = f"{icone}  {texto}" if icone else texto
        if subtitulo:
            rotulo = f"{rotulo}\n{subtitulo}"
        botao = self.tk.Button(
            pai, text=rotulo, command=lambda: self._executar(nome), justify="left",
            bg=fundo, fg=CORES["texto"], activebackground=ativo,
            activeforeground="#ffffff", relief="flat", bd=0,
            font=FONTES["botao"], padx=14, pady=12,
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
            fg=CORES["verde"], font=("Segoe UI", 10, "bold")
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
        self.janela.bind("<MouseWheel>", self._rolar_mouse)
        self.janela.bind("<Button-4>", self._rolar_mouse)
        self.janela.bind("<Button-5>", self._rolar_mouse)

        self._secao(conteudo, "Jornada de aprendizagem", "Um passo de cada vez, com acompanhamento.")
        self._botao(conteudo, "Começar jornada de aprendizagem", "aulas", True,
                    icone="▶", subtitulo="Aula atual, exercícios e acompanhamento do seu progresso")
        self._secao(conteudo, "Conversa", "Fale com o Zoro ou revise rapidinho.")
        self._botao(conteudo, "Conversar com o Zoro", "conversar",
                    icone="💬", subtitulo="Pergunte qualquer coisa ao professor")
        self._botao(conteudo, "Consultar minhas notas", "notas",
                    icone="📝", subtitulo="Suas anotações guardadas")
        self._botao(conteudo, "Revisar flashcards", "flashcards",
                    icone="🃏", subtitulo="Revisão rápida do que já estudou")

        self._botao(conteudo, "Abrir Agente Colaborador", "colaborador", icone="🤝", subtitulo="Trabalho em equipe pelo GitHub")

        self._secao(conteudo, "Personagem", "Movimentos e controles do Zoro.")
        self._linha_botoes(
            conteudo,
            (("Caminhar", "caminhar"), ("Correr", "correr"), ("Pular", "pular"))
        )
        self._botao(conteudo, "Treinar com as espadas", "treinar")
        self._botao(conteudo, "Executar golpe de espada", "espada")
        self._botao(conteudo, "Descansar", "descansar")

        self._linha_botoes(
            conteudo,
            (("Pausar", "pausar"), ("Ocultar", "ocultar"), ("Sair", "sair"))
        )

        rodape = self.tk.Frame(self.janela, bg=CORES["painel"], padx=12, pady=8)
        rodape.pack(fill="x")
        self.tk.Label(
            rodape, text="Botão direito ou clique duplo abre este painel · Ctrl+Alt+Z mostra/oculta o Zoro.",
            bg=CORES["painel"], fg=CORES["secundario"],
            font=("Segoe UI", 8)
        ).pack(anchor="center")
