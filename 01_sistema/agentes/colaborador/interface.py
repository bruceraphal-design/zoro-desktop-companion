"""Interface Tkinter leve para iniciar colaboracoes sob demanda."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from .servico import ColaboradorError, executar_colaboracao, formatar_relatorio


class JanelaColaborador:
    def __init__(self, parent):
        self.parent = parent
        self.fila = queue.Queue()
        self.janela = tk.Toplevel(parent)
        self.janela.title("Zoro | Agente Colaborador")
        self.janela.geometry("760x680")
        self.janela.minsize(560, 480)
        self.janela.configure(bg="#101a14")
        self.janela.attributes("-topmost", True)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self._montar()
        self.janela.after(120, self._verificar_fila)

    def fechar(self):
        try:
            self.janela.destroy()
        except tk.TclError:
            pass

    def _montar(self):
        topo = tk.Frame(self.janela, bg="#18271e", padx=18, pady=14)
        topo.pack(fill="x")
        tk.Label(
            topo, text="AGENTE COLABORADOR",
            bg="#18271e", fg="#f1f7f2",
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")
        tk.Label(
            topo,
            text="ChatGPT e Claude analisam a tarefa e revisam as respostas um do outro.",
            bg="#18271e", fg="#a9beaf",
            font=("Segoe UI", 9), wraplength=700, justify="left"
        ).pack(anchor="w", pady=(4, 0))

        corpo = tk.Frame(self.janela, bg="#101a14", padx=16, pady=12)
        corpo.pack(fill="both", expand=True)

        tk.Label(
            corpo, text="Tarefa", bg="#101a14", fg="#dce9df",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        self.tarefa = tk.Text(
            corpo, height=5, wrap="word", bg="#1a2a20", fg="#f1f7f2",
            insertbackground="white", relief="flat", padx=9, pady=8
        )
        self.tarefa.pack(fill="x", pady=(5, 10))
        self.tarefa.insert(
            "1.0",
            "Analise o pedido, identifique riscos e apresente uma proposta tecnica."
        )

        tk.Label(
            corpo,
            text="Arquivos de contexto (opcional; um caminho relativo por linha)",
            bg="#101a14", fg="#dce9df",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        self.arquivos = tk.Text(
            corpo, height=3, wrap="none", bg="#1a2a20", fg="#f1f7f2",
            insertbackground="white", relief="flat", padx=9, pady=7
        )
        self.arquivos.pack(fill="x", pady=(5, 8))
        tk.Label(
            corpo,
            text="Somente arquivos de texto selecionados por voce, dentro do projeto. "
                 "Chaves, configuracoes locais e arquivos grandes sao bloqueados.",
            bg="#101a14", fg="#9eb4a5", font=("Segoe UI", 8),
            wraplength=700, justify="left"
        ).pack(anchor="w")

        linha = tk.Frame(corpo, bg="#101a14")
        linha.pack(fill="x", pady=10)
        self.executar = tk.Button(
            linha, text="Iniciar colaboracao", command=self.iniciar,
            bg="#245b40", fg="white", activebackground="#347b58",
            relief="flat", padx=14, pady=9, font=("Segoe UI", 10, "bold")
        )
        self.executar.pack(side="left")
        self.estado = tk.Label(
            linha, text="Aguardando tarefa", bg="#101a14",
            fg="#9eb4a5", font=("Segoe UI", 9)
        )
        self.estado.pack(side="left", padx=12)

        tk.Label(
            corpo, text="Relatorio", bg="#101a14", fg="#dce9df",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        area = tk.Frame(corpo, bg="#101a14")
        area.pack(fill="both", expand=True, pady=(5, 0))
        barra = ttk.Scrollbar(area, orient="vertical")
        self.saida = tk.Text(
            area, wrap="word", bg="#0b120e", fg="#dce9df",
            insertbackground="white", relief="flat", padx=10, pady=8,
            yscrollcommand=barra.set
        )
        barra.configure(command=self.saida.yview)
        barra.pack(side="right", fill="y")
        self.saida.pack(side="left", fill="both", expand=True)
        self.saida.insert(
            "1.0",
            "A colaboracao usa as APIs oficiais e pode gerar custos. "
            "Configure OPENAI_API_KEY e ANTHROPIC_API_KEY no Windows antes de iniciar."
        )
        self.saida.configure(state="disabled")

    def _mostrar_saida(self, texto):
        self.saida.configure(state="normal")
        self.saida.delete("1.0", "end")
        self.saida.insert("1.0", texto)
        self.saida.configure(state="disabled")

    def iniciar(self):
        tarefa = self.tarefa.get("1.0", "end").strip()
        arquivos = [
            linha.strip() for linha in self.arquivos.get("1.0", "end").splitlines()
            if linha.strip()
        ]
        if not tarefa:
            messagebox.showwarning("Agente Colaborador", "Escreva uma tarefa.")
            return
        self.executar.configure(state="disabled")
        self.estado.configure(text="Consultando as duas APIs...")
        self._mostrar_saida(
            "A tarefa foi enviada. As respostas podem demorar dependendo da conexao."
        )

        def trabalho():
            try:
                resultado = executar_colaboracao(tarefa, arquivos=arquivos)
                self.fila.put(("ok", formatar_relatorio(resultado)))
            except (ColaboradorError, OSError, ValueError) as erro:
                self.fila.put(("erro", str(erro)))
            except Exception as erro:
                self.fila.put((
                    "erro",
                    f"Falha inesperada ({type(erro).__name__}). "
                    "Consulte a configuracao e tente novamente."
                ))

        threading.Thread(target=trabalho, daemon=True).start()

    def _verificar_fila(self):
        try:
            tipo, texto = self.fila.get_nowait()
        except queue.Empty:
            tipo = None
        if tipo:
            self.executar.configure(state="normal")
            self.estado.configure(
                text="Concluido" if tipo == "ok" else "Falha na colaboracao"
            )
            self._mostrar_saida(texto)
        try:
            if self.janela.winfo_exists():
                self.janela.after(120, self._verificar_fila)
        except tk.TclError:
            pass


def abrir(parent):
    """Abre a janela sem iniciar chamadas de API automaticamente."""
    return JanelaColaborador(parent)
