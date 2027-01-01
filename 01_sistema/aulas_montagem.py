"""Montagem da janela da sala de aulas."""
import tkinter as tk
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403


class MontagemMixin:
    def _montar(self):
        self.janela = tk.Toplevel(self.master)
        self.janela.title("Zoro | Sala de estudos")
        largura = min(1120, max(980, self.master.winfo_screenwidth() - 60))
        altura = min(820, max(620, self.master.winfo_screenheight() - 80))
        self.janela.geometry(f"{largura}x{altura}")
        self.janela.minsize(min(980, largura), min(620, altura))
        self.janela.configure(bg=FUNDO)
        estilo = ttk.Style(self.janela)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("TProgressbar", troughcolor=PAINEL_CLARO,
                         background=VERDE, bordercolor=PAINEL_CLARO,
                         lightcolor=VERDE, darkcolor=VERDE)
        estilo.configure("TScrollbar", background=PAINEL_CLARO,
                         troughcolor=FUNDO, bordercolor=FUNDO,
                         arrowcolor=TEXTO)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self.janela.columnconfigure(0, weight=1)
        self.janela.rowconfigure(1, weight=1)

        topo = tk.Frame(self.janela, bg=FUNDO, padx=22, pady=16)
        topo.grid(row=0, column=0, sticky="ew")
        tk.Label(topo, text="SALA DE ESTUDOS", bg=FUNDO, fg=VERDE,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        self.titulo = tk.Label(topo, text="", bg=FUNDO, fg=TEXTO,
                               font=FONTE_TITULO)
        self.titulo.pack(anchor="w", pady=(4, 2))
        self.objetivo = tk.Label(topo, text="", bg=FUNDO, fg=SUAVE,
                                 font=FONTE, wraplength=920, justify="left")
        self.objetivo.pack(anchor="w")
        self.recomendacao_label = tk.Label(
            topo, text="", bg=FUNDO, fg=AMARELO, font=("Segoe UI", 9),
            wraplength=920, justify="left"
        )
        self.recomendacao_label.pack(anchor="w", pady=(4, 0))
        self.progresso_label = tk.Label(topo, text="", bg=FUNDO, fg=SUAVE,
                                        font=("Segoe UI", 9))
        self.progresso_label.pack(anchor="w", pady=(10, 3))
        self.barra = ttk.Progressbar(topo, maximum=100, mode="determinate")
        self.barra.pack(fill="x")

        corpo = tk.Frame(self.janela, bg=FUNDO)
        corpo.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(corpo, bg=FUNDO, highlightthickness=0)
        rolagem = ttk.Scrollbar(corpo, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=rolagem.set)
        rolagem.grid(row=0, column=1, sticky="ns")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.conteudo = tk.Frame(self.canvas, bg=FUNDO)
        self.janela_conteudo = self.canvas.create_window(
            (0, 0), window=self.conteudo, anchor="nw"
        )
        self.conteudo.bind("<Configure>", self._atualizar_rolagem)
        self.canvas.bind("<Configure>", self._redimensionar_conteudo)
        self.janela.bind("<MouseWheel>", self._rolar)
        self.janela.bind("<Button-4>", self._rolar)
        self.janela.bind("<Button-5>", self._rolar)
        self.janela.bind("<Escape>", lambda _e: self.fechar())
        self.janela.bind("<Control-f>", lambda _e: self.mostrar_busca_local())
        self.janela.bind("<Control-F>", lambda _e: self.mostrar_busca_local())
        self.janela.bind("<Alt-Left>", lambda _e: self.anterior())
        self.janela.bind("<Alt-Right>", lambda _e: self.proxima())

        lateral = tk.Frame(corpo, bg=PAINEL, width=150, padx=10, pady=12)
        lateral.grid(row=0, column=2, sticky="ns", padx=(12, 0))
        lateral.grid_propagate(False)
        tk.Label(lateral, text="ZORO", bg=PAINEL, fg=VERDE,
                 font=("Segoe UI Semibold", 12)).pack(pady=(4, 8))
        tk.Label(lateral, text="Um passo de cada vez.",
                 bg=PAINEL, fg=TEXTO, font=("Segoe UI", 10),
                 wraplength=125, justify="center").pack(pady=8)
        self.estado_zoro = tk.Label(lateral, text="PENSANDO", bg=PAINEL_CLARO,
                                    fg=AZUL, font=("Segoe UI Semibold", 10))
        self.estado_zoro.pack(fill="x", pady=8)
        tk.Button(lateral, text="Treino misto", command=self.mostrar_sessao_mista,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(10, 4))
        tk.Button(lateral, text="Oficina de consertos", command=self.mostrar_oficina,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Meu progresso", command=self.mostrar_progresso,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(16, 4))
        tk.Button(lateral, text="Mapa da trilha", command=self.mostrar_mapa_trilha,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Buscar assunto", command=self.mostrar_busca_local,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Referência rápida", command=self.mostrar_referencia_rapida,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7, wraplength=125,
                  justify="center").pack(fill="x", pady=(4, 4))

        tk.Label(lateral, text="Ctrl+F buscar\nAlt+←/→ trocar de aula\nEsc fechar",
                 bg=PAINEL, fg=SUAVE, font=("Segoe UI", 8),
                 wraplength=125, justify="center").pack(pady=(14, 4))

        rodape = tk.Frame(self.janela, bg=PAINEL, padx=18, pady=12)
        rodape.grid(row=2, column=0, sticky="ew")
        self.botao_anterior = tk.Button(rodape, text="‹ Anterior", command=self.anterior,
            bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
            relief="flat", padx=16, pady=8)
        self.botao_anterior.pack(side="left")
        self.botao_concluir = tk.Button(rodape, text="Marcar como estudada",
            command=self.concluir, bg="#245d49", fg="white",
            activebackground="#245d49", relief="flat", padx=16, pady=8)
        self.botao_concluir.pack(side="left", padx=10)
        self.botao_proxima = tk.Button(rodape, text="Próxima ›", command=self.proxima,
            bg=VERDE, fg="#102018", activebackground=VERDE,
            relief="flat", padx=16, pady=8)
        self.botao_proxima.pack(side="right")
        self.exibir_aula()

