"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *
from .aulas_base import (  # noqa: F401,F403
    rotulo_item_salvo, rotulo_tipo_recurso, titulo_topico, unidades_rolagem,
)


class RecursosMixin:
    def mostrar_busca_local(self):
        """Busca tópicos, exercícios e erros sem rede, com favoritos e histórico locais."""
        from .aprendizado.recursos import (
            buscar_recursos, carregar_preferencias, alternar_favorito, registrar_acesso,
        )
        from tkinter import messagebox

        if self._janela_filha_existente("busca") is not None:
            return
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("busca", janela)
        janela.title("Zoro | Busca local")
        janela.geometry("760x620")
        janela.minsize(560, 420)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(2, weight=1)
        topo = tk.Frame(janela, bg=FUNDO, padx=16, pady=14)
        topo.grid(row=0, column=0, sticky="ew")
        tk.Label(topo, text="BUSCA OFFLINE", bg=FUNDO, fg=VERDE,
                 font=FONTE_TITULO).pack(anchor="w")
        controles = tk.Frame(topo, bg=FUNDO)
        controles.pack(fill="x", pady=(10, 0))
        consulta = tk.Entry(controles, font=FONTE, bg="#0c121b", fg=TEXTO,
                            insertbackground=TEXTO, relief="flat")
        consulta.pack(side="left", fill="x", expand=True, ipady=7)
        escopos = {"Tudo": "todos", "Aulas": "topicos", "Erros": "erros",
                   "Exercícios": "exercicios", "Oficina": "oficina"}
        escopo = ttk.Combobox(
            controles, state="readonly", values=tuple(escopos), width=12
        )
        escopo.set("Tudo")
        escopo.pack(side="left", padx=6)
        tk.Button(controles, text="Buscar", command=lambda: executar_busca(),
                  bg="#245d49", fg="white", relief="flat", padx=12, pady=7).pack(side="right")
        filtro_assunto = tk.Frame(topo, bg=FUNDO)
        filtro_assunto.pack(fill="x", pady=(7, 0))
        tk.Label(filtro_assunto, text="Assunto:", bg=FUNDO, fg=SUAVE).pack(side="left")
        rotulos_assuntos = ["Todos os assuntos"] + [
            titulo_topico(self.catalogo, chave) for chave in self.catalogo
        ]
        mapa_assuntos = {
            rotulo: chave for rotulo, chave in zip(rotulos_assuntos[1:], self.catalogo)
        }
        assunto = ttk.Combobox(
            filtro_assunto, state="readonly", values=rotulos_assuntos
        )
        assunto.set("Todos os assuntos")
        assunto.pack(side="left", fill="x", expand=True, padx=(8, 0))
        area = tk.Frame(janela, bg=FUNDO)
        area.grid(row=2, column=0, sticky="nsew", padx=16, pady=8)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(area, bg=FUNDO, highlightthickness=0)
        barra = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        lista = tk.Frame(canvas, bg=FUNDO)
        janela_lista = canvas.create_window((0, 0), window=lista, anchor="nw")
        lista.bind("<Configure>", lambda _evento: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda evento: canvas.itemconfigure(janela_lista, width=evento.width))
        canvas.configure(yscrollcommand=barra.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        status = tk.Label(janela, text="Digite um termo; a busca não acessa a internet. Ctrl+F volta para a busca · Esc fecha.",
                          bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8)
        status.grid(row=3, column=0, sticky="ew")

        def abrir_recurso(item):
            if item["tipo"] == "erro":
                registrar_acesso(self.arquivo_recursos, item, consulta.get())
                from .aprendizado.oficina import TAXONOMIA_ERROS
                erro = TAXONOMIA_ERROS.get(item["id"], {})
                detalhe = (
                    str(erro.get("significado", item["resumo"])) + "\nCausas: "
                    + "; ".join(erro.get("causas", [])) + "\nPrimeiro passo: "
                    + str(erro.get("primeiro_passo", "Leia o traceback."))
                )
                messagebox.showinfo(item["titulo"], detalhe, parent=janela)
                return
            topico_id = item.get("topico_id")
            if not topico_id or not self.servico.topico_liberado(topico_id):
                messagebox.showinfo(
                    "Pré-requisito", "Este tópico ainda está bloqueado. Consulte o mapa da trilha.",
                    parent=janela
                )
                return
            self._atualizar_lista_aulas(topico_id)
            if self.selecionar(topico_id):
                registrar_acesso(self.arquivo_recursos, item, consulta.get())
                janela.destroy()
                if item["tipo"] == "oficina":
                    self.mostrar_oficina(item["id"])
                elif item["tipo"] == "exercicio":
                    self.estado_zoro.configure(
                        text="EXERCÍCIO NESTA AULA", fg=AZUL)
            else:
                status.configure(
                    text="Não consegui abrir esse item agora. "
                         "Consulte o mapa da trilha.", fg=AMARELO)

        def abrir_salvo(tipo, recurso_id):
            escopos = {"topico": "topicos", "exercicio": "exercicios",
                       "erro": "erros", "oficina": "oficina"}
            resultados = buscar_recursos(self.catalogo, recurso_id, escopos.get(tipo, "todos"), progressos=self.servico.carregar_progressos())
            item = next((resultado for resultado in resultados
                         if resultado["id"] == recurso_id and resultado["tipo"] == tipo), None)
            if item is not None:
                abrir_recurso(item)
            else:
                status.configure(
                    text="Esse item salvo não foi encontrado mais. "
                         "Faça uma nova busca pelo nome.", fg=AMARELO)

        def atualizar_favorito(chave, botao):
            ativo = alternar_favorito(self.arquivo_recursos, chave)
            botao.configure(text="Favorito ★" if ativo else "Favoritar ☆")

        def mostrar_salvos():
            preferencias = carregar_preferencias(self.arquivo_recursos)
            if preferencias["favoritos"]:
                tk.Label(lista, text="Favoritos", bg=FUNDO, fg=VERDE,
                         font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(10, 3))
                for favorito in preferencias["favoritos"][-8:]:
                    tipo, separador, recurso_id = favorito.partition(":")
                    if separador:
                        tk.Button(
                            lista,
                            text=rotulo_item_salvo(self.catalogo, tipo, recurso_id),
                            command=lambda t=tipo, i=recurso_id: abrir_salvo(t, i),
                            bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                            anchor="w", padx=9, pady=5
                        ).pack(fill="x", pady=1)
            if preferencias["historico"]:
                tk.Label(lista, text="Acessados recentemente", bg=FUNDO, fg=VERDE,
                         font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(8, 3))
                for recente in reversed(preferencias["historico"][-5:]):
                    tk.Button(
                        lista,
                        text=rotulo_item_salvo(
                            self.catalogo, recente["tipo"], recente["id"]),
                        command=lambda t=recente["tipo"], i=recente["id"]: abrir_salvo(t, i),
                        bg=PAINEL_CLARO, fg=SUAVE, relief="flat",
                        anchor="w", padx=9, pady=5
                    ).pack(fill="x", pady=1)
            return bool(preferencias["favoritos"] or preferencias["historico"])

        def executar_busca(_evento=None):
            for filho in lista.winfo_children():
                filho.destroy()
            termo = consulta.get().strip()
            if not termo:
                tem_salvos = mostrar_salvos()
                status.configure(
                    text=("Digite um termo para buscar, ou abra um favorito "
                          "abaixo." if tem_salvos else
                          "Digite um termo; a busca funciona sem internet."),
                    fg=SUAVE)
                return
            try:
                resultados = buscar_recursos(
                    self.catalogo, termo, escopos.get(escopo.get(), "todos"),
                    topico_id=mapa_assuntos.get(assunto.get()),
                    progressos=self.servico.carregar_progressos()
                )
            except ValueError as erro:
                status.configure(text=str(erro), fg=AMARELO)
                return
            if not resultados:
                status.configure(
                    text="Nenhum resultado local encontrado. Tente outra "
                         "palavra, por exemplo: while, lista ou erro.",
                    fg=SUAVE)
                mostrar_salvos()
                return
            preferencias = carregar_preferencias(self.arquivo_recursos)
            status.configure(text=f"{len(resultados)} resultado(s) local(is).", fg=VERDE)
            for item in resultados:
                chave = f"{item['tipo']}:{item['id']}"
                linha = tk.Frame(lista, bg=PAINEL, padx=10, pady=8)
                linha.pack(fill="x", pady=3)
                tk.Label(
                    linha, text=f"{rotulo_tipo_recurso(item['tipo'])} · {item['titulo']}\n{item['resumo']}",
                    bg=PAINEL, fg=TEXTO, font=FONTE, justify="left",
                    wraplength=520, anchor="w"
                ).pack(side="left", fill="x", expand=True)
                botao_favorito = tk.Button(
                    linha, text="Favorito ★" if chave in preferencias["favoritos"] else "Favoritar ☆",
                    bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=7, pady=5
                )
                botao_favorito.configure(
                    command=lambda recurso=chave, botao=botao_favorito:
                    atualizar_favorito(recurso, botao)
                )
                botao_favorito.pack(side="right", padx=(4, 0))
                tk.Button(
                    linha,
                    text={"erro": "Consultar", "exercicio": "Abrir aula",
                          "oficina": "Abrir oficina"}.get(item["tipo"], "Abrir aula"),
                    command=lambda recurso=item: abrir_recurso(recurso),
                    bg=PAINEL_CLARO, fg=VERDE, relief="flat", padx=8, pady=5
                ).pack(side="right")
            mostrar_salvos()

        def _buscar_ao_digitar(evento):
            if getattr(evento, "keysym", "") in (
                    "Escape", "Shift_L", "Shift_R", "Control_L", "Control_R",
                    "Alt_L", "Alt_R", "Tab", "Return", "KP_Enter"):
                return
            executar_busca()

        consulta.bind("<Return>", executar_busca)
        consulta.bind("<KP_Enter>", executar_busca)
        consulta.bind("<KeyRelease>", _buscar_ao_digitar)
        escopo.bind("<<ComboboxSelected>>", executar_busca)
        assunto.bind("<<ComboboxSelected>>", executar_busca)
        janela.bind("<Control-f>", lambda _evento: consulta.focus_set())
        janela.bind("<Control-F>", lambda _evento: consulta.focus_set())
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-4>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-5>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        executar_busca()
        consulta.focus_set()

    def mostrar_mapa_trilha(self):
        """Mostra o mapa Python e os nós futuros da trilha web sem antecipar conteúdo."""
        from .aprendizado.mapa import montar_mapa_trilha

        progressos = self.servico.carregar_progressos()
        recomendacao = self.servico.recomendacao()
        if self._janela_filha_existente("mapa") is not None:
            return
        nos = montar_mapa_trilha(
            self.catalogo, progressos, recomendacao, self.servico.hoje()
        )
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("mapa", janela)
        janela.title("Zoro | Mapa da trilha")
        janela.geometry("760x680")
        janela.minsize(560, 440)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(1, weight=1)
        tk.Label(janela, text="TRILHA PYTHON → WEB", bg=FUNDO, fg=VERDE,
                 font=FONTE_TITULO).grid(row=0, column=0, sticky="w", padx=18, pady=14)
        area = tk.Frame(janela, bg=FUNDO)
        area.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 12))
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(area, bg=FUNDO, highlightthickness=0)
        barra = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        lista = tk.Frame(canvas, bg=FUNDO)
        janela_lista = canvas.create_window((0, 0), window=lista, anchor="nw")
        lista.bind("<Configure>", lambda _evento: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda evento: canvas.itemconfigure(janela_lista, width=evento.width))
        canvas.configure(yscrollcommand=barra.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        rotulos = {
            "dominado": "DOMINADO", "revisao_vencida": "REVISÃO VENCIDA",
            "praticando": "PRATICANDO", "bloqueado": "BLOQUEADO",
            "proximo": "PRÓXIMO PASSO", "disponivel": "DISPONÍVEL",
            "futuro": "FUTURO",
        }
        for no in nos:
            linha = tk.Frame(lista, bg=PAINEL, padx=12, pady=9)
            linha.pack(fill="x", pady=3)
            nivel = f"Nível {no['nivel']}" if no["nivel"] is not None else "Trilha futura"
            dependencias = (
                "\nPré-requisitos: " + ", ".join(
                    titulo_topico(self.catalogo, pre)
                    for pre in no["pre_requisitos"])
                if no["pre_requisitos"] else ""
            )
            tk.Label(
                linha, text=f"{nivel} · {no['nome']} · {rotulos.get(no['estado'], str(no['estado']).replace('_', ' ').upper())}\n"
                            f"{no['motivo']}{dependencias}",
                bg=PAINEL, fg=TEXTO, font=FONTE, justify="left",
                wraplength=560, anchor="w"
            ).pack(side="left", fill="x", expand=True)
            if no["id"] in self.catalogo and self.servico.topico_liberado(no["id"]):
                tk.Button(
                    linha, text="Abrir aula",
                    command=lambda topico=no["id"]: abrir_topico(topico),
                    bg=PAINEL_CLARO, fg=VERDE, relief="flat", padx=8, pady=5
                ).pack(side="right")
                tk.Button(
                    linha, text="Referência",
                    command=lambda topico=no["id"]: self.mostrar_referencia_rapida(topico),
                    bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=8, pady=5
                ).pack(side="right", padx=4)
            else:
                tk.Label(linha, text="Ainda não", bg=PAINEL, fg=SUAVE,
                         font=("Segoe UI", 9)).pack(side="right")

        def abrir_topico(topico_id):
            self._atualizar_lista_aulas(topico_id)
            if self.selecionar(topico_id):
                janela.destroy()

        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-4>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-5>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        tk.Button(janela, text="Fechar (Esc)", command=janela.destroy,
                  bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                  padx=12, pady=7).grid(row=2, column=0, sticky="e",
                                        padx=16, pady=(0, 12))

    def mostrar_referencia_rapida(self, topico_id=None):
        """Abre a referência contextual do tópico atual ou do nó escolhido no mapa."""
        if topico_id is not None:
            if topico_id not in self.catalogo or not self.servico.topico_liberado(topico_id):
                self.estado_zoro.configure(text="AULA AINDA BLOQUEADA", fg=AMARELO)
                return
            comando = self.catalogo[topico_id]
        else:
            if not self.aulas:
                self.estado_zoro.configure(text="SEM AULA ABERTA", fg=AMARELO)
                return
            topico_id, comando = self.aulas[self.indice]
        self._fechar_janela_filha("referencia")  # uma por vez, sem empilhar
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("referencia", janela)
        janela.title(f"Zoro | Referência rápida: {titulo_topico(self.catalogo, topico_id)}")
        janela.geometry("660x560")
        janela.minsize(480, 380)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(0, weight=1)
        rolagem_area = tk.Frame(janela, bg=FUNDO)
        rolagem_area.grid(row=0, column=0, sticky="nsew")
        rolagem_area.columnconfigure(0, weight=1)
        rolagem_area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(rolagem_area, bg=FUNDO, highlightthickness=0)
        barra = ttk.Scrollbar(rolagem_area, orient="vertical",
                              command=canvas.yview)
        area = tk.Frame(canvas, bg=FUNDO, padx=18, pady=16)
        janela_area = canvas.create_window((0, 0), window=area, anchor="nw")
        area.bind("<Configure>",
                  lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(janela_area, width=e.width))
        canvas.configure(yscrollcommand=barra.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        tk.Label(area, text=titulo_topico(self.catalogo, topico_id).upper(),
                 bg=FUNDO, fg=VERDE, font=FONTE_TITULO).pack(anchor="w")
        campos = (
            ("OBJETIVO", comando.get("objetivo", comando.get("serve", ""))),
            ("USO RÁPIDO", comando.get("como", "")),
            ("EXPLICAÇÃO", comando.get("explicacao", "")),
            ("ERRO COMUM", comando.get("erro_comum", "")),
        )
        for titulo, conteudo in campos:
            tk.Label(area, text=titulo, bg=FUNDO, fg=VERDE,
                     font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(12, 3))
            tk.Label(area, text=str(conteudo), bg=PAINEL, fg=TEXTO,
                     font=FONTE, justify="left", wraplength=590,
                     padx=10, pady=8).pack(fill="x")
        erros = comando.get("erros_comuns", [])
        if erros:
            tk.Label(area, text="ERROS FREQUENTES", bg=FUNDO, fg=VERDE,
                     font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(12, 3))
            for erro in erros[:3]:
                tk.Label(
                    area, text=str(erro.get("equivoco", "")) + " — "
                         + str(erro.get("causa", "")),
                    bg=PAINEL, fg=SUAVE, font=("Segoe UI", 9),
                    justify="left", wraplength=590, padx=10, pady=7
                ).pack(fill="x", pady=2)
        tk.Button(
            area, text="Explicar exemplo linha por linha",
            command=lambda: self._mostrar_explicacao_linhas(
                str(comando.get("exemplo_comentado") or comando.get("exemplo", "")),
                parent=janela
            ), bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=7
        ).pack(anchor="w", pady=(14, 0))
        tk.Button(janela, text="Fechar (Esc)", command=janela.destroy,
                  bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                  padx=12, pady=7).grid(row=1, column=0, sticky="e",
                                        padx=16, pady=(0, 12))
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-4>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-5>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))

