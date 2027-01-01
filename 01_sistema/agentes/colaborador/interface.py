"""Interface leve para colaboracao por GitHub Issues, sem chamadas a modelos."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from .servico import (
    ColaboradorError,
    carregar_relatorio,
    criar_tarefa,
    formatar_relatorio,
    listar_tarefas,
)


class JanelaColaborador:
    def __init__(self, parent):
        self.parent = parent
        self.fila = queue.Queue()
        self.itens = []
        self.ocupado = False
        self.fechada = False
        self.janela = tk.Toplevel(parent)
        self.janela.title("Zoro | Agente Colaborador")
        self.janela.geometry("790x720")
        self.janela.minsize(580, 500)
        self.janela.configure(bg="#101a14")
        self.janela.attributes("-topmost", True)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self.janela.bind("<Escape>", lambda _evento: self.fechar())
        self._montar()
        self.janela.after(120, self._verificar_fila)
        self.janela.after(250, self.atualizar_lista)

    def fechar(self):
        if self.fechada:
            return
        self.fechada = True
        self.ocupado = False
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
            text="Tarefas e respostas compartilhadas pelo GitHub. Sem APIs pagas de IA.",
            bg="#18271e", fg="#a9beaf",
            font=("Segoe UI", 9), wraplength=730, justify="left"
        ).pack(anchor="w", pady=(4, 0))

        corpo = tk.Frame(self.janela, bg="#101a14", padx=16, pady=12)
        corpo.pack(fill="both", expand=True)

        tk.Label(
            corpo,
            text="As tarefas e comentários seguem a visibilidade do repositório. Não inclua segredos.",
            bg="#101a14", fg="#d9b978", font=("Segoe UI", 8),
            wraplength=730, justify="left"
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(
            corpo, text="Nova tarefa", bg="#101a14", fg="#dce9df",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        self.tarefa = tk.Text(
            corpo, height=5, wrap="word", bg="#1a2a20", fg="#f1f7f2",
            insertbackground="white", relief="flat", padx=9, pady=8
        )
        self.tarefa.pack(fill="x", pady=(5, 8))
        tk.Label(
            corpo,
            text="Descreva o que você quer: objetivo, arquivos envolvidos "
                 "e como saber se ficou pronto.",
            bg="#101a14", fg="#9eb4a5", font=("Segoe UI", 8),
            wraplength=730, justify="left"
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            corpo,
            text="Arquivos de contexto (opcional; um caminho relativo por linha)",
            bg="#101a14", fg="#dce9df", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        self.arquivos = tk.Text(
            corpo, height=2, wrap="none", bg="#1a2a20", fg="#f1f7f2",
            insertbackground="white", relief="flat", padx=9, pady=7
        )
        self.arquivos.pack(fill="x", pady=(5, 8))
        tk.Label(
            corpo,
            text="Os caminhos são publicados na Issue. O conteúdo dos arquivos não é enviado pelo Zoro.",
            bg="#101a14", fg="#9eb4a5", font=("Segoe UI", 8),
            wraplength=730, justify="left"
        ).pack(anchor="w")

        linha = tk.Frame(corpo, bg="#101a14")
        linha.pack(fill="x", pady=9)
        self.criar = tk.Button(
            linha, text="Criar tarefa no GitHub", command=self.iniciar_criacao,
            bg="#245b40", fg="white", activebackground="#347b58",
            relief="flat", padx=13, pady=8, font=("Segoe UI", 9, "bold")
        )
        self.criar.pack(side="left")
        self.atualizar = tk.Button(
            linha, text="Atualizar tarefas", command=self.atualizar_lista,
            bg="#1a2a20", fg="#f1f7f2", activebackground="#294334",
            relief="flat", padx=13, pady=8, font=("Segoe UI", 9, "bold")
        )
        self.atualizar.pack(side="left", padx=7)
        tk.Button(
            linha, text="Fechar (Esc)", command=self.fechar,
            bg="#1a2a20", fg="#f1f7f2", activebackground="#294334",
            relief="flat", padx=13, pady=8, font=("Segoe UI", 9, "bold")
        ).pack(side="right")
        self.estado = tk.Label(
            linha, text="Aguardando", bg="#101a14",
            fg="#9eb4a5", font=("Segoe UI", 9)
        )
        self.estado.pack(side="left", padx=8)

        tk.Label(
            corpo, text="Tarefas existentes", bg="#101a14", fg="#dce9df",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        lista_area = tk.Frame(corpo, bg="#101a14")
        lista_area.pack(fill="x", pady=(5, 8))
        barra_lista = ttk.Scrollbar(lista_area, orient="vertical")
        self.lista = tk.Listbox(
            lista_area, height=5, bg="#1a2a20", fg="#f1f7f2",
            selectbackground="#245b40", relief="flat",
            yscrollcommand=barra_lista.set, exportselection=False
        )
        barra_lista.configure(command=self.lista.yview)
        self.lista.pack(side="left", fill="both", expand=True)
        barra_lista.pack(side="right", fill="y")
        self.lista.bind("<Double-Button-1>", lambda _evento: self.abrir_selecionada())

        self.abrir = tk.Button(
            corpo, text="Ler respostas da tarefa selecionada",
            command=self.abrir_selecionada,
            bg="#245b40", fg="white", activebackground="#347b58",
            relief="flat", padx=13, pady=8, font=("Segoe UI", 9, "bold")
        )
        self.abrir.pack(anchor="w", pady=(0, 8))

        tk.Label(
            corpo, text="Relatório e respostas", bg="#101a14", fg="#dce9df",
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
        self._mostrar_saida(
            "1. Instale GitHub CLI e autentique com 'gh auth login'.\n"
            "2. Crie uma tarefa nesta janela.\n"
            "3. Abra a Issue no ChatGPT e no Claude; cada um responde nela.\n"
            "4. Atualize as tarefas e leia as respostas aqui."
        )

    def _mostrar_saida(self, texto):
        self.saida.configure(state="normal")
        self.saida.delete("1.0", "end")
        self.saida.insert("1.0", texto)
        self.saida.configure(state="disabled")

    def _executar_em_segundo_plano(self, funcao, sucesso):
        if self.ocupado or self.fechada:
            return False
        self.ocupado = True
        for botao in (self.criar, self.atualizar, self.abrir):
            botao.configure(state="disabled")
        self.estado.configure(text="Acessando GitHub...")

        def trabalho():
            try:
                resultado = funcao()
                self.fila.put(("ok", sucesso, resultado))
            except (ColaboradorError, OSError, ValueError) as erro:
                self.fila.put(("erro", None, str(erro)))
            except Exception as erro:
                self.fila.put((
                    "erro", None,
                    f"Falha inesperada ({type(erro).__name__}). Tente novamente."
                ))

        threading.Thread(target=trabalho, daemon=True).start()
        return True

    def iniciar_criacao(self):
        tarefa = self.tarefa.get("1.0", "end").strip()
        arquivos = [
            linha.strip()
            for linha in self.arquivos.get("1.0", "end").splitlines()
            if linha.strip()
        ]
        if not tarefa:
            messagebox.showwarning(
                "Agente Colaborador",
                "Escreva a tarefa antes de criar: objetivo, arquivos "
                "envolvidos e como saber se ficou pronto.",
                parent=self.janela)
            self.tarefa.focus_set()
            return
        self._executar_em_segundo_plano(
            lambda: criar_tarefa(tarefa, arquivos),
            "criar",
        )

    def atualizar_lista(self):
        self._executar_em_segundo_plano(listar_tarefas, "listar")

    def abrir_selecionada(self):
        if self.ocupado:
            return
        selecao = self.lista.curselection()
        if not selecao or selecao[0] >= len(self.itens):
            messagebox.showinfo(
                "Agente Colaborador",
                "Selecione uma tarefa da lista para ler as respostas.",
                parent=self.janela)
            return
        numero = self.itens[selecao[0]]["number"]
        self._executar_em_segundo_plano(
            lambda: carregar_relatorio(numero),
            "relatorio",
        )

    def _verificar_fila(self):
        if self.fechada:
            return
        try:
            tipo, acao, resultado = self.fila.get_nowait()
        except queue.Empty:
            tipo = None
        if tipo:
            self.ocupado = False
            for botao in (self.criar, self.atualizar, self.abrir):
                botao.configure(state="normal")
            if tipo == "erro":
                self.estado.configure(text="Falha")
                self._mostrar_saida(resultado)
            elif acao == "criar":
                self.estado.configure(text="Tarefa criada")
                self._mostrar_saida(
                    f"Tarefa criada no GitHub: #{resultado['number']}\n"
                    f"{resultado['url']}\n\n"
                    "Agora acione ChatGPT e Claude separadamente. "
                    "Cada um deve responder como comentário na mesma Issue, "
                    "usando os marcadores descritos em colaboração/PROTOCOLO.md."
                )
                self._carregar_lista(
                    [{"number": resultado["number"], "title": resultado["title"],
                      "state": "open", "url": resultado["url"]}],
                    selecionar_numero=resultado["number"],
                )
            elif acao == "listar":
                self._carregar_lista(resultado)
                self.estado.configure(text=f"{len(resultado)} tarefa(s)")
            elif acao == "relatorio":
                self.estado.configure(text=f"Tarefa #{resultado['number']}")
                self._mostrar_saida(formatar_relatorio(resultado))
        try:
            if self.janela.winfo_exists():
                self.janela.after(120, self._verificar_fila)
        except tk.TclError:
            pass

    def _carregar_lista(self, itens, selecionar_numero=None):
        self.itens = list(itens or [])
        self.lista.delete(0, "end")
        for item in self.itens:
            numero = item.get("number")
            titulo = item.get("title", "Sem título")
            estado = {"open": "aberta", "closed": "fechada"}.get(
                item.get("state", ""), item.get("state", ""))
            self.lista.insert("end", f"#{numero} [{estado}] — {titulo}")
            if selecionar_numero is not None and numero == selecionar_numero:
                indice = self.lista.size() - 1
                self.lista.selection_set(indice)
                self.lista.see(indice)


def abrir(parent):
    """Abre (ou levanta) a janela, sem duplicar nem chamar modelos."""
    existente = getattr(parent, "_zoro_janela_colaborador", None)
    if existente is not None and not existente.fechada:
        try:
            if existente.janela.winfo_exists():
                existente.janela.deiconify()
                existente.janela.lift()
                existente.janela.focus_force()
                return existente
        except tk.TclError:
            pass
    janela = JanelaColaborador(parent)
    try:
        parent._zoro_janela_colaborador = janela
    except (AttributeError, TypeError):
        pass
    return janela
