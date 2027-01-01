"""Sala de aulas local do Zoro, alimentada pelo manual Python.

A implementacao e dividida por responsabilidade (ver
``colaboracao/ESTEIRA_ETAPA2.md``); este modulo mantem a API publica
historica (``JanelaAulas`` e ajudantes) para testes e agentes.
"""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403
from .aulas_base import (
    avaliar_expressao,
    exercicio_para,
    explicar_linha,
    ler_json,
    salvar_json,
    simular_saida,
)
from .aulas_exercicio import ExercicioMixin
from .aulas_montagem import MontagemMixin
from .aulas_progresso import ProgressoMixin
from .aulas_recursos import RecursosMixin
from .aulas_sessoes import SessoesMixin


class JanelaAulas(MontagemMixin, ExercicioMixin, SessoesMixin, RecursosMixin, ProgressoMixin):
    def __init__(
        self, master, manual_path, progresso_path, nivel=5,
        on_state=None, topico=None, servico=None
    ):
        if servico is None:
            raise ValueError("JanelaAulas precisa do servico central de aprendizagem.")
        self.master = master
        self.manual_path = Path(manual_path)
        self.progresso_path = Path(progresso_path)
        self.arquivo_recursos = self.progresso_path.with_name("referencias_estudo.json")
        self.servico = servico
        self.on_state = on_state or (lambda estado: None)
        self.progresso = {"ultima_aula": ""}
        self.catalogo = self.servico.catalogo
        self.aulas = []
        self.indice = 0
        self._atualizar_lista_aulas(topico)
        self._montar()

    def _registro(self, nome):
        progresso = self.servico.carregar_progresso(nome)
        return {
            "estado": progresso.estado.value,
            "aberta": progresso.estado.value != "nao_iniciado",
            "concluida": progresso.estado.value in ("estudado", "dominado"),
            "tentativas": len(progresso.evidencias),
            "acertos": sum(item.correta for item in progresso.evidencias),
        }

    def _atualizar_lista_aulas(self, topico_atual=None):
        recomendacao = self.servico.recomendacao()
        liberados = list(recomendacao.topicos_revisao) + list(
            recomendacao.proximos_topicos
        )
        if topico_atual in self.catalogo and topico_atual not in liberados:
            liberados.append(topico_atual)
        self.aulas = [
            (topico_id, self.catalogo[topico_id])
            for topico_id in liberados
            if topico_id in self.catalogo
        ]
        if topico_atual:
            self.indice = next(
                (i for i, (nome, _) in enumerate(self.aulas) if nome == topico_atual),
                0,
            )
        elif self.aulas:
            self.indice = min(self.indice, len(self.aulas) - 1)
        self._atualizar_recomendacao(recomendacao)
        self._atualizar_progresso_ui(topico_atual)
        if hasattr(self, "botao_proxima"):
            self.botao_proxima.configure(
                state="normal" if self.indice < len(self.aulas) - 1 else "disabled"
            )

    def _atualizar_progresso_ui(self, topico_atual=None):
        if not hasattr(self, "progresso_label"):
            return
        progressos = self.servico.carregar_progressos()
        concluidas = sum(
            progresso.estado.value in ("estudado", "praticando", "dominado")
            for progresso in progressos.values()
        )
        total_topicos = len(self.catalogo)
        self.barra["value"] = 100 * concluidas / max(1, total_topicos)
        if topico_atual is None and self.aulas:
            topico_atual = self.aulas[self.indice][0]
        registro = self._registro(topico_atual) if topico_atual else {
            "estado": "nao_iniciado", "tentativas": 0, "acertos": 0
        }
        self.progresso_label.configure(
            text=f"Progresso: {concluidas} de {total_topicos} tópicos com leitura/prática registrada"
                 f"  |  Estado: {registro['estado'].replace('_', ' ')}"
                 f"  |  Tentativas: {registro['tentativas']}"
                 f"  |  Acertos: {registro['acertos']}"
        )

    def _atualizar_recomendacao(self, recomendacao=None):
        if not hasattr(self, "recomendacao_label"):
            return
        recomendacao = recomendacao or self.servico.recomendacao()
        partes = []
        if recomendacao.topicos_revisao:
            partes.append("Revisar: " + ", ".join(recomendacao.topicos_revisao[:3]))
        if recomendacao.proximos_topicos:
            partes.append("Próximo: " + ", ".join(recomendacao.proximos_topicos[:3]))
        if recomendacao.dificuldades:
            partes.append("Reforçar: " + ", ".join(
                f"{topico} ({', '.join(habilidades)})"
                for topico, habilidades in recomendacao.dificuldades[:2]
            ))
        self.recomendacao_label.configure(
            text="  |  ".join(partes) if partes else "Nenhum tópico disponível."
        )

    def _atualizar_rolagem(self, _evento=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _redimensionar_conteudo(self, evento):
        self.canvas.itemconfigure(self.janela_conteudo, width=evento.width)

    def _rolar(self, evento):
        if self.janela.winfo_exists():
            self.canvas.yview_scroll(int(-evento.delta / 120), "units")

    def _secao(self, titulo):
        tk.Label(self.conteudo, text=titulo, bg=FUNDO, fg=VERDE,
                 font=("Segoe UI Semibold", 12)).pack(anchor="w", pady=(16, 7))

    def _largura_texto(self):
        try:
            largura = self.canvas.winfo_width()
        except tk.TclError:
            largura = 0
        return max(400, largura - 60) if largura > 460 else 790

    def _texto(self, texto, tamanho=11, cor=TEXTO):
        tk.Label(self.conteudo, text=texto, bg=PAINEL, fg=cor,
                 font=("Segoe UI", tamanho), wraplength=self._largura_texto(),
                 justify="left", padx=14, pady=12).pack(fill="x", pady=3)

    def _codigo(self, codigo):
        quadro = tk.Frame(self.conteudo, bg="#0c121b", padx=10, pady=10)
        quadro.pack(fill="x", pady=3)
        topo = tk.Frame(quadro, bg="#0c121b")
        topo.pack(fill="x")
        tk.Label(topo, text="PYTHON", bg="#0c121b", fg=SUAVE,
                 font=("Segoe UI Semibold", 9)).pack(side="left")
        tk.Button(topo, text="Explicar linha por linha",
                  command=lambda: self._mostrar_explicacao_linhas(codigo),
                  bg=PAINEL_CLARO, fg=TEXTO, relief="flat").pack(side="right", padx=(4, 0))
        tk.Button(topo, text="Copiar código", command=lambda: self._copiar(codigo),
                  bg=PAINEL_CLARO, fg=TEXTO, relief="flat").pack(side="right")
        editor = tk.Text(quadro, height=min(14, max(4, len(codigo.splitlines()) + 1)),
                         bg="#0c121b", fg="#e8eef7", insertbackground=TEXTO,
                         font=FONTE_CODIGO, wrap="none", relief="flat",
                         padx=8, pady=8)
        barra_y = ttk.Scrollbar(quadro, orient="vertical", command=editor.yview)
        barra_x = ttk.Scrollbar(quadro, orient="horizontal", command=editor.xview)
        editor.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        editor.pack(fill="x", pady=(8, 0))
        if len(codigo.splitlines()) > 14:
            barra_y.pack(side="right", fill="y")
        barra_x.pack(fill="x")
        editor.insert("1.0", codigo)
        self._colorir(editor, codigo)
        editor.configure(state="disabled")

    def _mostrar_explicacao_linhas(self, codigo, parent=None):
        """Mostra a explicação de cada linha somente quando solicitada."""
        janela = tk.Toplevel(parent or self.janela)
        janela.title("Zoro | Explicação linha por linha")
        janela.geometry("680x560")
        janela.minsize(480, 360)
        janela.configure(bg=FUNDO)
        janela.transient(parent or self.janela)
        area = tk.Frame(janela, bg=FUNDO)
        area.pack(fill="both", expand=True, padx=14, pady=14)
        texto = tk.Text(area, wrap="word", bg=PAINEL, fg=TEXTO, font=FONTE,
                        padx=12, pady=12, relief="flat")
        barra = ttk.Scrollbar(area, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        for numero, linha in enumerate(str(codigo).splitlines(), 1):
            texto.insert("end", f"Linha {numero}: {linha.strip() or '(em branco)'}\n")
            texto.insert("end", explicar_linha(linha) + "\n\n")
        texto.configure(state="disabled")
        janela.bind("<Escape>", lambda _evento: janela.destroy())

    def _colorir(self, editor, codigo):
        estilos = {
            "keyword": "#c792ea", "string": "#c3e88d",
            "number": "#f78c6c", "comment": "#718096",
            "builtin": "#82aaff",
        }
        for nome, cor in estilos.items():
            editor.tag_configure(nome, foreground=cor)
        padroes = {
            "keyword": r"\b(if|elif|else|for|while|in|break|continue|True|False|None|and|or|not|def|return|try|except)\b",
            "string": r"(['" + '"' + r"])(?:\\.|(?!\1).)*?\1",
            "number": r"\b\d+(?:\.\d+)?\b",
            "comment": r"#[^\n]*",
            "builtin": r"\b(print|input|len|range|int|float|str|list|dict|type)\b",
        }
        for nome, padrao in padroes.items():
            for encontrado in re.finditer(padrao, codigo):
                inicio = f"1.0+{encontrado.start()}c"
                fim = f"1.0+{encontrado.end()}c"
                editor.tag_add(nome, inicio, fim)

    def _copiar(self, codigo):
        self.janela.clipboard_clear()
        self.janela.clipboard_append(codigo)
        self.estado_zoro.configure(text="COPIADO", fg=VERDE)

    def _desenho(self, chave):
        quadro = tk.Frame(self.conteudo, bg=PAINEL, padx=12, pady=10)
        quadro.pack(fill="x", pady=3)
        area = tk.Canvas(quadro, height=175, bg=PAINEL, highlightthickness=0)
        area.pack(fill="x")
        area.create_text(18, 12, anchor="nw", text="MAPA VISUAL",
                         fill=SUAVE, font=("Segoe UI Semibold", 9))
        if chave in ("if_elif_else", "varios_if"):
            area.create_rectangle(260, 35, 520, 75, fill=PAINEL_CLARO, outline=AZUL, width=2)
            area.create_text(390, 55, text="Condição?", fill=TEXTO, font=FONTE)
            area.create_line(310, 75, 160, 115, fill=VERDE, width=2, arrow="last")
            area.create_line(470, 75, 620, 115, fill=AMARELO, width=2, arrow="last")
            area.create_text(160, 98, text="SIM", fill=VERDE)
            area.create_text(620, 98, text="NÃO", fill=AMARELO)
            area.create_rectangle(65, 118, 260, 158, fill="#214b3b", outline=VERDE)
            area.create_rectangle(520, 118, 715, 158, fill="#4b4024", outline=AMARELO)
            area.create_text(162, 138, text='if total >= 60:\\nprint("desconto")',
                             fill=TEXTO, font=("Consolas", 9), justify="center")
            area.create_text(617, 138, text='else:\\nprint("sem desconto")',
                             fill=TEXTO, font=("Consolas", 9), justify="center")
        elif chave in ("while", "for", "range", "while_true_break"):
            area.create_oval(300, 28, 500, 78, fill=PAINEL_CLARO, outline=AZUL, width=2)
            area.create_text(400, 53, text="while n > 0:", fill=TEXTO,
                             font=("Consolas", 11))
            area.create_line(400, 78, 400, 112, fill=VERDE, arrow="last", width=2)
            area.create_rectangle(300, 115, 500, 155, fill="#214b3b", outline=VERDE)
            area.create_text(400, 135, text="print(n)   |   n -= 1", fill=TEXTO,
                             font=("Consolas", 9))
            area.create_arc(235, 28, 565, 172, start=20, extent=320,
                            style="arc", outline=AMARELO, width=2)
            area.create_text(120, 145, text="Repete enquanto\nhouver condição",
                             fill=AMARELO, justify="center")
        elif chave in ("listas", "tuplas", "conjuntos", "dicionarios"):
            for i, valor in enumerate(("uva", "maçã", "pera")):
                x = 115 + i * 190
                area.create_rectangle(x, 65, x + 150, 115,
                                      fill=PAINEL_CLARO, outline=AZUL, width=2)
                area.create_text(x + 75, 90, text=f"frutas[{i}]", fill=SUAVE)
                area.create_text(x + 75, 108, text=f'"{valor}"', fill=TEXTO,
                                 font=("Consolas", 10))
                area.create_text(x + 75, 145, text=f"índice {i}", fill=SUAVE)
        else:
            area.create_rectangle(250, 50, 530, 110, fill=PAINEL_CLARO,
                                  outline=AZUL, width=2)
            area.create_text(390, 68, text="idade = 18",
                             fill=TEXTO, font=("Consolas", 13))
            area.create_text(390, 98, text="idade  →  18",
                             fill=VERDE, font=("Consolas", 13))
            area.create_text(390, 140, text="O nome aponta para o valor guardado.",
                             fill=SUAVE, font=("Segoe UI", 10))

    def exibir_aula(self):
        if not self.aulas:
            self.titulo.configure(text="Manual sem aulas disponíveis")
            self.objetivo.configure(text="Confira o arquivo comandos.json.")
            return
        for filho in self.conteudo.winfo_children():
            filho.destroy()
        nome, comando = self.aulas[self.indice]
        self.servico.abrir(nome)
        registro = self._registro(nome)
        self.progresso["ultima_aula"] = nome
        codigo = str(comando.get("exemplo", "")).replace("\\n", "\n")
        assunto = str(comando.get("assunto", "Python"))
        nivel = int(comando.get("nivel", 1) or 1)
        self.titulo.configure(text=f"Aula {self.indice + 1} — {nome.replace('_', ' ').title()}")
        self.objetivo.configure(
            text=f"Objetivo: {comando.get('serve', 'Entender este recurso.')} | "
                 f"Assunto: {assunto} | Nível: {nivel}"
        )
        self._atualizar_progresso_ui(nome)
        self._secao("1. Entenda o conceito")
        self._texto(str(comando.get("serve", "")) + ". " + str(comando.get("como", "")))
        self._secao("2. Exemplo de código")
        self._codigo(codigo)
        self._secao("3. Saída do exemplo")
        self._texto(simular_saida(codigo), cor=VERDE)
        self._secao("4. Desenho do conceito")
        self._desenho(nome)
        if comando.get("erro_comum"):
            self._secao("Atenção: erro comum")
            self._texto(str(comando["erro_comum"]), cor=AMARELO)
        self._secao("5. Exercícios para você")
        exercicios = comando.get("exercicios", [])
        for exercicio in exercicios:
            self._exercicio(nome, exercicio)
        self.botao_anterior.configure(state="normal" if self.indice > 0 else "disabled")
        self.botao_proxima.configure(
            state="normal" if self.indice < len(self.aulas) - 1 else "disabled"
        )
        self.botao_concluir.configure(
            text="Aula concluída" if registro.get("concluida") else "Marcar como estudada"
        )
        self.canvas.yview_moveto(0)
        # Forca redesenho limpo: sem isto o canvas rolavel pode mostrar
        # restos do conteudo anterior (texto fantasma/duplicado).
        self.conteudo.update_idletasks()
        self._atualizar_rolagem()
        self.canvas.update_idletasks()
        self.estado_zoro.configure(text="PENSANDO", fg=AZUL)
        self.on_state("think")

    def concluir(self):
        nome = self.aulas[self.indice][0]
        self.servico.concluir_leitura(nome)
        self.estado_zoro.configure(text="LEITURA REGISTRADA", fg=VERDE)
        self.on_state("happy")
        self._atualizar_lista_aulas(nome)
        self.exibir_aula()

    def selecionar(self, topico):
        for indice, (nome, _) in enumerate(self.aulas):
            if nome == topico:
                self.indice = indice
                self.exibir_aula()
                return True
        return False

    def anterior(self):
        if self.indice > 0:
            self.indice -= 1
            self.exibir_aula()

    def proxima(self):
        if self.indice < len(self.aulas) - 1:
            self.indice += 1
            self.exibir_aula()

    def fechar(self):
        try:
            self.canvas.unbind_all("<MouseWheel>")
            self.janela.destroy()
        except tk.TclError:
            pass
        self.on_state("idle")
