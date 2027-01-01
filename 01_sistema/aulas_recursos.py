"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403 - constantes e ajudantes da sala
from .aulas_base import exercicio_para, explicar_linha, avaliar_expressao, simular_saida


class RecursosMixin:
    def mostrar_busca_local(self):
        """Busca tópicos, exercícios e erros sem rede, com favoritos e histórico locais."""
        from .aprendizado.recursos import (
            buscar_recursos, carregar_preferencias, alternar_favorito, registrar_acesso,
        )
        from tkinter import messagebox

        janela = tk.Toplevel(self.janela)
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
        escopo = ttk.Combobox(
            controles, state="readonly",
            values=("todos", "topicos", "erros", "exercicios", "oficina"), width=12
        )
        escopo.set("todos")
        escopo.pack(side="left", padx=6)
        tk.Button(controles, text="Buscar", command=lambda: executar_busca(),
                  bg="#245d49", fg="white", relief="flat", padx=12, pady=7).pack(side="right")
        filtro_assunto = tk.Frame(topo, bg=FUNDO)
        filtro_assunto.pack(fill="x", pady=(7, 0))
        tk.Label(filtro_assunto, text="Assunto:", bg=FUNDO, fg=SUAVE).pack(side="left")
        rotulos_assuntos = ["Todos os assuntos"] + [
            f"{chave} — {valor.get('assunto', chave)}"
            for chave, valor in self.catalogo.items()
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
        status = tk.Label(janela, text="Digite um termo; a busca não acessa a internet.",
                          bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8)
        status.grid(row=3, column=0, sticky="ew")

        def abrir_recurso(item):
            registrar_acesso(self.arquivo_recursos, item, consulta.get())
            if item["tipo"] == "erro":
                from .aprendizado.oficina import TAXONOMIA_ERROS
                erro = TAXONOMIA_ERROS.get(item["id"], {})
                detalhe = (
                    str(erro.get("significado", item["resumo"])) + "\\nCausas: "
                    + "; ".join(erro.get("causas", [])) + "\\nPrimeiro passo: "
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
                janela.destroy()
                if item["tipo"] == "oficina":
                    self.mostrar_oficina(item["id"])

        def abrir_salvo(tipo, recurso_id):
            escopos = {"topico": "topicos", "exercicio": "exercicios",
                       "erro": "erros", "oficina": "oficina"}
            resultados = buscar_recursos(self.catalogo, recurso_id, escopos.get(tipo, "todos"))
            item = next((resultado for resultado in resultados
                         if resultado["id"] == recurso_id and resultado["tipo"] == tipo), None)
            if item is not None:
                abrir_recurso(item)

        def atualizar_favorito(chave, botao):
            ativo = alternar_favorito(self.arquivo_recursos, chave)
            botao.configure(text="Favorito ★" if ativo else "Favoritar ☆")

        def executar_busca(_evento=None):
            for filho in lista.winfo_children():
                filho.destroy()
            termo = consulta.get().strip()
            if not termo:
                status.configure(text="Digite um termo; a busca funciona sem internet.", fg=SUAVE)
                return
            try:
                resultados = buscar_recursos(
                    self.catalogo, termo, escopo.get(),
                    topico_id=mapa_assuntos.get(assunto.get())
                )
            except ValueError as erro:
                status.configure(text=str(erro), fg=AMARELO)
                return
            if not resultados:
                status.configure(text="Nenhum resultado local encontrado. Tente outro termo.", fg=SUAVE)
                return
            preferencias = carregar_preferencias(self.arquivo_recursos)
            status.configure(text=f"{len(resultados)} resultado(s) local(is).", fg=VERDE)
            for item in resultados:
                chave = f"{item['tipo']}:{item['id']}"
                linha = tk.Frame(lista, bg=PAINEL, padx=10, pady=8)
                linha.pack(fill="x", pady=3)
                tk.Label(
                    linha, text=f"{item['tipo'].title()} · {item['titulo']}\\n{item['resumo']}",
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
                    linha, text="Abrir" if item["tipo"] != "erro" else "Consultar",
                    command=lambda recurso=item: abrir_recurso(recurso),
                    bg=PAINEL_CLARO, fg=VERDE, relief="flat", padx=8, pady=5
                ).pack(side="right")
            preferencias = carregar_preferencias(self.arquivo_recursos)
            if preferencias["favoritos"]:
                tk.Label(lista, text="Favoritos", bg=FUNDO, fg=VERDE,
                         font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(10, 3))
                for favorito in preferencias["favoritos"][-8:]:
                    tipo, separador, recurso_id = favorito.partition(":")
                    if separador:
                        tk.Button(
                            lista, text=f"{tipo}: {recurso_id}",
                            command=lambda t=tipo, i=recurso_id: abrir_salvo(t, i),
                            bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                            anchor="w", padx=9, pady=5
                        ).pack(fill="x", pady=1)
            if preferencias["historico"]:
                tk.Label(lista, text="Acessados recentemente", bg=FUNDO, fg=VERDE,
                         font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(8, 3))
                for recente in reversed(preferencias["historico"][-5:]):
                    tk.Button(
                        lista, text=f"{recente['tipo']}: {recente['id']}",
                        command=lambda t=recente["tipo"], i=recente["id"]: abrir_salvo(t, i),
                        bg=PAINEL_CLARO, fg=SUAVE, relief="flat",
                        anchor="w", padx=9, pady=5
                    ).pack(fill="x", pady=1)

        consulta.bind("<Return>", executar_busca)
        consulta.bind("<KeyRelease>", executar_busca)
        escopo.bind("<<ComboboxSelected>>", executar_busca)
        assunto.bind("<<ComboboxSelected>>", executar_busca)
        janela.bind("<Control-f>", lambda _evento: consulta.focus_set())
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        consulta.focus_set()

    def mostrar_mapa_trilha(self):
        """Mostra o mapa Python e os nós futuros da trilha web sem antecipar conteúdo."""
        from .aprendizado.mapa import montar_mapa_trilha

        progressos = self.servico.carregar_progressos()
        recomendacao = self.servico.recomendacao()
        nos = montar_mapa_trilha(
            self.catalogo, progressos, recomendacao, self.servico.hoje()
        )
        janela = tk.Toplevel(self.janela)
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
                "\\nPré-requisitos: " + ", ".join(no["pre_requisitos"])
                if no["pre_requisitos"] else ""
            )
            tk.Label(
                linha, text=f"{nivel} · {no['nome']} · {rotulos[no['estado']]}\\n"
                            f"{no['motivo']}{dependencias}",
                bg=PAINEL, fg=TEXTO, font=FONTE, justify="left",
                wraplength=560, anchor="w"
            ).pack(side="left", fill="x", expand=True)
            if no["id"] in self.catalogo and self.servico.topico_liberado(no["id"]):
                tk.Button(
                    linha, text="Abrir recurso",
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

    def mostrar_referencia_rapida(self, topico_id=None):
        """Abre a referência contextual do tópico atual ou do nó escolhido no mapa."""
        if topico_id is not None:
            if topico_id not in self.catalogo or not self.servico.topico_liberado(topico_id):
                return
            comando = self.catalogo[topico_id]
        else:
            if not self.aulas:
                return
            topico_id, comando = self.aulas[self.indice]
        janela = tk.Toplevel(self.janela)
        janela.title(f"Zoro | Referência rápida: {topico_id}")
        janela.geometry("660x560")
        janela.minsize(480, 380)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        area = tk.Frame(janela, bg=FUNDO, padx=18, pady=16)
        area.pack(fill="both", expand=True)
        tk.Label(area, text=str(comando.get("assunto", topico_id)).upper(),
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
        janela.bind("<Escape>", lambda _evento: janela.destroy())

