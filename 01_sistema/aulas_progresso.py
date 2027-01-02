"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403 - constantes e ajudantes da sala
from .aulas_base import exercicio_para, explicar_linha, avaliar_expressao, simular_saida, unidades_rolagem


class ProgressoMixin:
    def mostrar_progresso(self):
        from .aprendizado.painel import montar_dados_painel

        if self._janela_filha_existente("progresso") is not None:
            return
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("progresso", janela)
        janela.title("Zoro | Meu progresso")
        janela.geometry("720x700")
        janela.minsize(560, 480)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.bind("<Control-r>", lambda _evento: atualizar())
        janela.bind("<Control-R>", lambda _evento: atualizar())
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(1, weight=1)

        topo = tk.Frame(janela, bg=FUNDO, padx=20, pady=16)
        topo.grid(row=0, column=0, sticky="ew")
        tk.Label(
            topo, text="MEU PROGRESSO", bg=FUNDO, fg=VERDE,
            font=FONTE_TITULO
        ).pack(anchor="w")
        resumo_label = tk.Label(
            topo, text="", bg=FUNDO, fg=SUAVE, font=FONTE,
            justify="left"
        )
        resumo_label.pack(anchor="w", pady=(5, 0))

        area = tk.Frame(janela, bg=FUNDO)
        area.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 10))
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(area, bg=FUNDO, highlightthickness=0)
        barra = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        lista = tk.Frame(canvas, bg=FUNDO)
        janela_lista = canvas.create_window((0, 0), window=lista, anchor="nw")
        lista.bind(
            "<Configure>",
            lambda _evento: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.bind(
            "<Configure>",
            lambda evento: canvas.itemconfigure(janela_lista, width=evento.width)
        )
        canvas.configure(yscrollcommand=barra.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")

        rodape = tk.Frame(janela, bg=PAINEL, padx=18, pady=10)
        rodape.grid(row=2, column=0, sticky="ew")
        botao_atualizar = tk.Button(
            rodape, text="Atualizar (Ctrl+R)", command=lambda: atualizar(),
            bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
            relief="flat", padx=14, pady=7
        )
        botao_atualizar.pack(side="left")
        botao_fechar = tk.Button(
            rodape, text="Fechar", command=janela.destroy,
            bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
            relief="flat", padx=14, pady=7
        )
        botao_fechar.pack(side="right")
        for botao in (botao_atualizar, botao_fechar):
            botao.bind("<Return>", lambda evento: evento.widget.invoke())
            botao.bind("<KP_Enter>", lambda evento: evento.widget.invoke())

        def secao(titulo):
            tk.Label(
                lista, text=titulo, bg=FUNDO, fg=VERDE,
                font=("Segoe UI Semibold", 11)
            ).pack(anchor="w", pady=(13, 5))

        def atualizar():
            for filho in lista.winfo_children():
                filho.destroy()
            dados = montar_dados_painel(self.servico)
            resumo_label.configure(
                text=f"Nível {dados['nivel']} · {dados['dominados']} de {dados['total_topicos']} aulas dominadas"
            )

            secao("Onde você está")
            nomes_estados = (
                ("nao_iniciado", "Não iniciado"),
                ("estudando", "Estudando"),
                ("estudado", "Estudado"),
                ("praticando", "Praticando"),
                ("dominado", "Dominado"),
            )
            resumo = tk.Frame(lista, bg=PAINEL, padx=12, pady=10)
            resumo.pack(fill="x")
            for estado, rotulo in nomes_estados:
                tk.Label(
                    resumo,
                    text=f"{rotulo}: {dados['contagens'][estado]}",
                    bg=PAINEL, fg=TEXTO, font=FONTE
                ).pack(anchor="w", pady=1)

            secao("Sua próxima aula")
            proximo = dados["proximo_topico"]
            texto_proximo = (
                f"{proximo['nome']}  |  Nível {proximo['nivel']}"
                if proximo else "Nenhum novo tópico está liberado no momento."
            )
            tk.Label(
                lista, text=texto_proximo, bg=PAINEL, fg=TEXTO,
                font=FONTE, justify="left", padx=12, pady=10
            ).pack(fill="x")

            secao("Revisar agora")
            if not dados["revisoes"]:
                tk.Label(
                    lista, text="Nenhuma revisão vencida.",
                    bg=PAINEL, fg=SUAVE, font=FONTE,
                    padx=12, pady=10
                ).pack(fill="x")
            else:
                for revisao in dados["revisoes"]:
                    tk.Label(
                        lista,
                        text=f"{revisao['nome']}  |  Revisão desde "
                             f"{revisao['data'].strftime('%d/%m/%Y')}",
                        bg=PAINEL, fg=AMARELO, font=FONTE,
                        padx=12, pady=8, anchor="w"
                    ).pack(fill="x", pady=2)

            secao("Como está indo (estimativa)")
            if not dados["dominio_habilidades"]:
                tk.Label(
                    lista, text="Ainda não há evidências independentes suficientes.",
                    bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8
                ).pack(fill="x")
            else:
                for habilidade, probabilidade in sorted(dados["dominio_habilidades"].items()):
                    tk.Label(
                        lista, text=f"{str(habilidade).replace('_', ' ')}: {probabilidade:.0%} (estimativa, não é domínio oficial)",
                        bg=PAINEL, fg=TEXTO, font=FONTE, padx=12, pady=5
                    ).pack(fill="x")

            constancia = dados["constancia"]
            ultima = (
                constancia["ultima_atividade"].strftime("%d/%m/%Y")
                if constancia["ultima_atividade"] else "ainda sem atividade"
            )
            secao("Sua constância")
            tk.Label(
                lista,
                text=f"Dias com atividade registrada: {constancia['dias_estudados']}  |  Última atividade: {ultima}",
                bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8
            ).pack(fill="x")

            secao("Questões pausadas")
            if not dados["questoes_problematicas"]:
                tk.Label(
                    lista, text="Nenhuma questão sinalizada.",
                    bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8
                ).pack(fill="x")
            else:
                tk.Label(
                    lista,
                    text=f"{len(dados['questoes_problematicas'])} questão(ões) pausada(s) após erros recorrentes.",
                    bg=PAINEL, fg=AMARELO, font=FONTE, padx=12, pady=8
                ).pack(fill="x")

            secao("Reforçar")
            if not dados["dificuldades"]:
                tk.Label(
                    lista, text="Ainda não há dificuldades recorrentes identificadas.",
                    bg=PAINEL, fg=SUAVE, font=FONTE,
                    padx=12, pady=10, wraplength=620, justify="left"
                ).pack(fill="x")
            else:
                for dificuldade in dados["dificuldades"]:
                    tk.Label(
                        lista,
                        text=f"{dificuldade['nome']}: "
                             f"{', '.join(str(h).replace('_', ' ') for h in dificuldade['habilidades'])}",
                        bg=PAINEL, fg=AMARELO, font=FONTE,
                        padx=12, pady=8, anchor="w", wraplength=620,
                        justify="left"
                    ).pack(fill="x", pady=2)

            secao("Todas as aulas")
            for estado, rotulo in nomes_estados:
                topicos = dados["por_estado"][estado]
                if not topicos:
                    continue
                tk.Label(
                    lista, text=rotulo, bg=FUNDO, fg=SUAVE,
                    font=("Segoe UI Semibold", 10)
                ).pack(anchor="w", pady=(7, 3))
                for topico in topicos:
                    linha = tk.Frame(lista, bg=PAINEL, padx=10, pady=8)
                    linha.pack(fill="x", pady=2)
                    tk.Label(
                        linha,
                        text=f"{topico['nome']}  |  Nível {topico['nivel']}\n"
                             f"Tentativas: {topico['tentativas']}  |  "
                             f"Acertos: {topico['acertos']}",
                        bg=PAINEL, fg=TEXTO, font=("Segoe UI", 9),
                        justify="left"
                    ).pack(side="left", fill="x", expand=True)
                    liberado = topico["liberado"]
                    botao = tk.Button(
                        linha, text="Abrir aula" if liberado else "Bloqueado",
                        state="normal" if liberado else "disabled",
                        command=lambda nome=topico["id"]: abrir_topico(nome),
                        bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                        padx=9, pady=5
                    )
                    botao.pack(side="right", padx=(8, 0))
                    if topico["estado"] != "dominado" and liberado:
                        diagnostico = tk.Button(
                            linha, text="Diagnóstico",
                            command=lambda nome=topico["id"]: self.abrir_diagnostico(nome),
                            bg=PAINEL_CLARO, fg=AZUL, relief="flat",
                            padx=8, pady=5
                        )
                        diagnostico.pack(side="right", padx=(8, 0))
                        diagnostico.bind(
                            "<Return>", lambda evento: evento.widget.invoke()
                        )
                    if liberado:
                        botao.bind(
                            "<Return>", lambda evento: evento.widget.invoke()
                        )
                        botao.bind(
                            "<KP_Enter>", lambda evento: evento.widget.invoke()
                        )

        def abrir_topico(topico_id):
            self._atualizar_lista_aulas(topico_id)
            if self.selecionar(topico_id):
                janela.destroy()

        janela.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-4>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        janela.bind("<Button-5>",
                    lambda e: canvas.yview_scroll(unidades_rolagem(e), "units"))
        atualizar()
        botao_atualizar.focus_set()

