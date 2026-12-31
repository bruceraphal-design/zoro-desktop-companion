"""Painel visual de tarefas do Zoro Desktop Companion."""
import tkinter as tk


class PainelTarefas:
    """Painel de controle leve, sem dependencias externas."""

    def __init__(self, parent, acoes):
        self.parent = parent
        self.acoes = acoes
        self.janela = tk.Toplevel(parent)
        self.janela.title("Zoro | Central de tarefas")
        self.janela.geometry("410x570")
        self.janela.minsize(370, 500)
        self.janela.configure(bg="#101815")
        self.janela.attributes("-topmost", True)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self._montar()

    def fechar(self):
        try:
            if self.janela.winfo_exists():
                self.janela.destroy()
        except tk.TclError:
            pass

    def _executar(self, nome):
        acao = self.acoes.get(nome)
        self.fechar()
        if acao:
            self.parent.after(80, acao)

    def _botao(self, pai, texto, nome, destaque=False):
        fundo = "#245b43" if destaque else "#1b2923"
        ativo = "#347b5a" if destaque else "#2a3d33"
        botao = tk.Button(
            pai, text=texto, command=lambda: self._executar(nome),
            bg=fundo, fg="#f0f7f2", activebackground=ativo,
            activeforeground="#ffffff", relief="flat", bd=0,
            font=("Segoe UI", 10, "bold"), padx=12, pady=11,
            anchor="w", cursor="hand2"
        )
        botao.pack(fill="x", pady=3)
        return botao

    def _secao(self, pai, titulo):
        tk.Label(
            pai, text=titulo.upper(), bg="#101815", fg="#83c99d",
            font=("Segoe UI", 9, "bold"), anchor="w"
        ).pack(fill="x", pady=(12, 4))

    def _montar(self):
        topo = tk.Frame(self.janela, bg="#17231d", padx=18, pady=16)
        topo.pack(fill="x")
        tk.Label(
            topo, text="ZORO", bg="#17231d", fg="#f4f8f5",
            font=("Segoe UI", 19, "bold")
        ).pack(anchor="w")
        tk.Label(
            topo, text="Central de tarefas • escolha o que vamos fazer",
            bg="#17231d", fg="#b6c8bc", font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(3, 0))
        fechar = tk.Button(
            topo, text="×", command=self.fechar, bg="#17231d",
            fg="#dce9df", activebackground="#26382e",
            activeforeground="#ffffff", relief="flat", bd=0,
            font=("Segoe UI", 17, "bold"), cursor="hand2"
        )
        fechar.place(relx=1.0, y=0, anchor="ne")

        area = tk.Frame(self.janela, bg="#101815", padx=18, pady=8)
        area.pack(fill="both", expand=True)
        self._secao(area, "Conversa e aprendizado")
        self._botao(area, "Conversar com o Zoro", "conversar", True)
        self._botao(area, "Abrir sala de aulas", "aulas")
        self._botao(area, "Consultar minhas notas", "notas")
        self._botao(area, "Revisar flashcards", "flashcards")

        self._secao(area, "Movimentos")
        linha = tk.Frame(area, bg="#101815")
        linha.pack(fill="x")
        for texto, nome in (("Caminhar", "caminhar"), ("Correr", "correr"), ("Pular", "pular")):
            tk.Button(
                linha, text=texto, command=lambda n=nome: self._executar(n),
                bg="#1b2923", fg="#f0f7f2", activebackground="#2a3d33",
                activeforeground="#ffffff", relief="flat", bd=0,
                font=("Segoe UI", 9, "bold"), padx=8, pady=10,
                cursor="hand2"
            ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        self._botao(area, "Treinar com as espadas", "treinar")
        self._botao(area, "Descansar", "descansar")

        self._secao(area, "Sistema")
        linha_sistema = tk.Frame(area, bg="#101815")
        linha_sistema.pack(fill="x")
        for texto, nome in (("Pausar", "pausar"), ("Ocultar", "ocultar"), ("Sair", "sair")):
            tk.Button(
                linha_sistema, text=texto, command=lambda n=nome: self._executar(n),
                bg="#26352d", fg="#e5eee8", activebackground="#394d40",
                activeforeground="#ffffff", relief="flat", bd=0,
                font=("Segoe UI", 9, "bold"), padx=8, pady=9,
                cursor="hand2"
            ).pack(side="left", fill="x", expand=True, padx=(0, 5))

        tk.Label(
            self.janela, text="Clique com o botão direito no Zoro para abrir este painel.",
            bg="#17231d", fg="#91a69a", font=("Segoe UI", 8), pady=9
        ).pack(fill="x")
