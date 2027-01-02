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
    mapa_visual,
    salvar_json,
    simular_saida,
    texto_jornada,
    titulo_topico,
    unidades_rolagem,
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
        self._janelas_filhas = {}
        self._fechada = False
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

    def _janela_filha_existente(self, chave):
        """Levanta a janela filha já aberta (sem duplicar) ou devolve None."""
        janela = self._janelas_filhas.get(chave)
        if janela is None:
            return None
        try:
            if janela.winfo_exists():
                janela.deiconify()
                janela.lift()
                janela.focus_force()
                return janela
        except tk.TclError:
            pass
        self._janelas_filhas.pop(chave, None)
        return None

    def _registrar_janela_filha(self, chave, janela):
        self._janelas_filhas[chave] = janela
        def _limpar(evento=None, chave=chave, janela=janela):
            if evento is not None and getattr(evento, "widget", janela) is not janela:
                return
            if self._janelas_filhas.get(chave) is janela:
                self._janelas_filhas.pop(chave, None)
        janela.bind("<Destroy>", _limpar, add="+")
        return janela

    def _fechar_janela_filha(self, chave):
        janela = self._janelas_filhas.pop(chave, None)
        if janela is not None:
            try:
                janela.destroy()
            except tk.TclError:
                pass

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
        progresso_atual = progressos.get(topico_atual) if topico_atual else None
        estado_atual = progresso_atual.estado.value if progresso_atual else "nao_iniciado"
        if not hasattr(self, "_posicoes_catalogo"):
            self._posicoes_catalogo = {n: i + 1 for i, n in enumerate(self.catalogo)}
        posicao = self._posicoes_catalogo.get(topico_atual, 1)
        self.progresso_label.configure(
            text=texto_jornada(posicao, total_topicos, estado_atual, concluidas)
        )

    def _atualizar_recomendacao(self, recomendacao=None):
        if not hasattr(self, "recomendacao_label"):
            return
        recomendacao = recomendacao or self.servico.recomendacao()
        # Uma aula de cada vez: o proximo passo e esta aula. So a revisao
        # vencida aparece, porque ela vem antes de avancar.
        if recomendacao.topicos_revisao:
            texto = ("Antes de avançar, revise: "
                     f"{titulo_topico(self.catalogo, recomendacao.topicos_revisao[0])}")
        else:
            texto = ""
        self.recomendacao_label.configure(text=texto)

    def _atualizar_rolagem(self, _evento=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _redimensionar_conteudo(self, evento):
        self.canvas.itemconfigure(self.janela_conteudo, width=evento.width)

    def _rolar(self, evento):
        unidades = unidades_rolagem(evento)
        if not unidades:
            return
        try:
            if self.janela.winfo_exists():
                self.canvas.yview_scroll(unidades, "units")
        except tk.TclError:
            pass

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
        barra_x.pack(side="bottom", fill="x")
        if len(codigo.splitlines()) > 14:
            barra_y.pack(side="right", fill="y", pady=(8, 0))
        editor.pack(fill="both", expand=True, pady=(8, 0))
        editor.insert("1.0", codigo)
        self._colorir(editor, codigo)
        editor.configure(state="disabled")

    def _mostrar_explicacao_linhas(self, codigo, parent=None):
        """Mostra a explicação de cada linha somente quando solicitada."""
        chave = f"explicacao:{id(parent or self.janela)}"
        self._fechar_janela_filha(chave)  # substitui, nunca empilha
        janela = tk.Toplevel(parent or self.janela)
        self._registrar_janela_filha(chave, janela)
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
        try:
            self.janela.clipboard_clear()
            self.janela.clipboard_append(codigo)
        except tk.TclError:
            self.estado_zoro.configure(text="NÃO CONSEGUI COPIAR", fg=AMARELO)
            return
        self.estado_zoro.configure(text="CÓDIGO COPIADO", fg=VERDE)

    def _desenho(self, chave):
        """Mapa visual derivado do exemplo deste topico; sem mapa generico."""
        self._mapa_cache = getattr(self, "_mapa_cache", {})
        if chave not in self._mapa_cache:
            self._mapa_cache[chave] = mapa_visual(self.catalogo.get(chave, {}))
        mapa = self._mapa_cache[chave]
        if not mapa:
            return
        quadro = tk.Frame(self.conteudo, bg=PAINEL, padx=12, pady=10)
        quadro.pack(fill="x", pady=3)
        tk.Label(quadro, text="MAPA VISUAL DO EXEMPLO", bg=PAINEL, fg=SUAVE,
                 font=("Segoe UI Semibold", 9)).pack(anchor="w")
        if mapa["tipo"] == "decisao":
            linhas = [f"{condicao}  ->  {acao}" for condicao, acao in mapa["ramos"]]
            rodape = "Só um caminho executa: o primeiro verdadeiro."
        elif mapa["tipo"] == "repeticao":
            linhas = [mapa["cabecalho"]] + ["    " + item for item in mapa["corpo"]]
            rodape = "Repete enquanto a condição for verdadeira."
        elif mapa["tipo"] == "colecao":
            linhas = [f"{mapa['nome']}[{i}] = {item}"
                      for i, item in enumerate(mapa["itens"])]
            rodape = "Cada item tem um índice, começando do zero."
        elif mapa["tipo"] == "variavel":
            linhas = [f"{mapa['nome']}  ->  {mapa['valor']}"]
            rodape = "O nome guarda o valor para usar depois."
        else:
            linhas = mapa["linhas"]
            rodape = "Leia de cima para baixo, na ordem em que executa."
        for linha in linhas:
            tk.Label(quadro, text=linha, bg=PAINEL_CLARO, fg=TEXTO,
                     font=FONTE_CODIGO, anchor="w", justify="left",
                     wraplength=max(320, self._largura_texto() - 40),
                     padx=12, pady=6).pack(fill="x", pady=2)
        tk.Label(quadro, text=rodape, bg=PAINEL, fg=SUAVE,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(6, 0))

    def exibir_aula(self):
        if not self.aulas:
            for filho in self.conteudo.winfo_children():
                filho.destroy()
            self.titulo.configure(text="Nenhuma aula liberada agora")
            self.objetivo.configure(
                text="Confira o mapa da trilha ou volte depois: a próxima "
                     "aula aparece aqui quando for liberada.")
            self._texto("Enquanto isso, você pode revisar pelo botão "
                        "“Treino misto” ou consultar o “Mapa da trilha”.")
            for botao in (self.botao_anterior, self.botao_concluir,
                          self.botao_proxima):
                botao.configure(state="disabled")
            self.estado_zoro.configure(text="AGUARDANDO", fg=SUAVE)
            return
        for filho in self.conteudo.winfo_children():
            filho.destroy()
        nome, comando = self.aulas[self.indice]
        self.servico.abrir(nome)
        registro = self._registro(nome)
        self.progresso["ultima_aula"] = nome
        codigo = str(comando.get("exemplo_comentado") or comando.get("exemplo", ""))
        codigo = codigo.replace("\\n", "\n")
        titulo = str(comando.get("titulo") or nome.replace("_", " ").title())
        self.titulo.configure(text=titulo)
        self.objetivo.configure(
            text=f"Objetivo: {comando.get('objetivo') or comando.get('serve', '')}"
        )
        self._atualizar_progresso_ui(nome)
        self._secao("1. Conceito")
        self._texto(str(comando.get("explicacao") or comando.get("serve", "")))
        if comando.get("erro_comum"):
            self._texto("Cuidado: " + str(comando["erro_comum"]), cor=AMARELO)
        self._secao("2. Exemplo")
        self._codigo(codigo)
        self._saida_cache = getattr(self, "_saida_cache", {})
        if nome not in self._saida_cache:
            self._saida_cache[nome] = simular_saida(codigo)
        self._texto("Saída: " + self._saida_cache[nome], cor=VERDE)
        self._desenho(nome)
        self._secao("3. Exercício")
        exercicios = comando.get("exercicios", [])
        if exercicios:
            if getattr(self, "_topico_exercicio", None) != nome:
                self._topico_exercicio = nome
                self._indice_exercicio = 0
            self._indice_exercicio %= len(exercicios)
            self._exercicio(nome, exercicios[self._indice_exercicio])
            if len(exercicios) > 1:
                tk.Button(
                    self.conteudo, text="Outro exercício desta aula",
                    command=self._outro_exercicio, bg=PAINEL_CLARO, fg=TEXTO,
                    relief="flat", padx=12, pady=6,
                ).pack(anchor="w", pady=(8, 0))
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

    def _outro_exercicio(self):
        self._indice_exercicio = getattr(self, "_indice_exercicio", 0) + 1
        self.exibir_aula()

    def concluir(self):
        if not self.aulas:
            return
        nome = self.aulas[self.indice][0]
        self.servico.concluir_leitura(nome)
        self._atualizar_lista_aulas(nome)
        self.exibir_aula()
        # Depois de exibir (que volta p/ PENSANDO): confirmação visível.
        self.estado_zoro.configure(text="LEITURA REGISTRADA", fg=VERDE)
        self.on_state("happy")

    def selecionar(self, topico):
        for indice, (nome, _) in enumerate(self.aulas):
            if nome == topico:
                self.indice = indice
                self.exibir_aula()
                return True
        if topico in self.catalogo:
            # Aula pedida (busca/mapa/progresso) fora da lista atual:
            # entra na lista e abre, em vez de falhar em silêncio.
            self._atualizar_lista_aulas(topico)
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
        if self._fechada:
            return
        self._fechada = True
        for chave in list(self._janelas_filhas):
            self._fechar_janela_filha(chave)
        try:
            self.janela.destroy()
        except tk.TclError:
            pass
        self.on_state("idle")
