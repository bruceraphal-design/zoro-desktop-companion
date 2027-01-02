"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403 - constantes e ajudantes da sala
from .aulas_base import gerar_dicas, mensagem_feedback, rotulo_categoria


class ExercicioMixin:
    def _exercicio(self, chave, exercicio):
        tipo = exercicio.get("tipo_resposta", "texto")
        quadro = tk.Frame(self.conteudo, bg=PAINEL, padx=14, pady=12)
        quadro.pack(fill="x", pady=4)
        categoria = rotulo_categoria(exercicio.get("tipo_exercicio", "conceito"))
        tk.Label(
            quadro, text=categoria.upper(), bg=PAINEL, fg=VERDE,
            font=("Segoe UI Semibold", 9),
        ).pack(anchor="w")
        tk.Label(
            quadro, text=str(exercicio.get("enunciado", "")),
            bg=PAINEL, fg=TEXTO, font=("Segoe UI Semibold", 11),
            wraplength=780, justify="left"
        ).pack(anchor="w", pady=(2, 0))
        feedback = tk.Label(
            quadro, text="", bg=PAINEL, fg=SUAVE, font=FONTE,
            justify="left", wraplength=780
        )  # empacotado depois dos botões: resposta junto da ação

        if tipo == "guiada":
            tk.Label(
                quadro,
                text="Pense na sua resposta primeiro. Depois compare com a "
                     "resposta esperada e diga, com sinceridade, se entendeu.",
                bg=PAINEL, fg=SUAVE, font=("Segoe UI", 9),
                wraplength=780, justify="left"
            ).pack(anchor="w", pady=(5, 0))
            linha = tk.Frame(quadro, bg=PAINEL)
            linha.pack(anchor="w", pady=(10, 0))
            # Autoavaliacao so depois de ver o gabarito: sem comparar,
            # "Entendi" seria chute e nao ensinaria nada.
            def comparar():
                # Registra a revelacao antes de mostrar o gabarito. Se a janela
                # fechar antes da autoavaliacao, a questao continua contaminada.
                try:
                    self.servico.avaliar(
                        chave, exercicio, resposta="", resposta_revelada=True
                    )
                except (ValueError, PermissionError) as erro:
                    feedback.configure(text=str(erro), fg=AMARELO)
                    return
                self._atualizar_lista_aulas(chave)
                resposta = exercicio.get("resposta_esperada") or ""
                explicacao = exercicio.get("explicacao") or ""
                texto = f"Resposta esperada: {resposta}"
                if explicacao:
                    texto += f"\n{explicacao}"
                tk.Label(
                    quadro, text=texto, bg=PAINEL_CLARO, fg=VERDE,
                    font=FONTE, wraplength=780, justify="left",
                    padx=10, pady=10,
                ).pack(anchor="w", fill="x", pady=(8, 0))
                botao_comparar.configure(state="disabled")
                tk.Button(
                    linha, text="Entendi", command=lambda: self._corrigir_exercicio(
                        chave, exercicio, None, feedback, autoavaliacao=True
                    ), bg="#245d49", fg="white", relief="flat", padx=12, pady=6
                ).pack(side="left", padx=(8, 0))
                tk.Button(
                    linha, text="Preciso rever", command=lambda: self._corrigir_exercicio(
                        chave, exercicio, None, feedback, autoavaliacao=False
                    ), bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
                ).pack(side="left", padx=(8, 0))
            botao_comparar = tk.Button(
                linha, text="Comparar com a resposta esperada", command=comparar,
                bg="#245d49", fg="white", relief="flat", padx=12, pady=6
            )
            botao_comparar.pack(side="left")
            feedback.pack(anchor="w", pady=(8, 0))
            return

        if tipo == "codigo":
            entrada = tk.Text(
                quadro, height=4, font=FONTE_CODIGO, bg="#0c121b", fg=TEXTO,
                insertbackground=TEXTO, relief="flat", wrap="word"
            )
            entrada.pack(fill="x", pady=(10, 0))
            entrada.insert("1.0", exercicio.get("stub", "# Complete o trecho solicitado.\n"))
        else:
            entrada = tk.Entry(
                quadro, font=FONTE, bg="#0c121b", fg=TEXTO,
                insertbackground=TEXTO, relief="flat"
            )
            entrada.pack(fill="x", pady=(10, 0), ipady=7)
        dicas = exercicio.get("dicas", [])
        if not isinstance(dicas, list):
            dicas = []
        if not dicas:
            # Dicas geradas sem entregar a resposta (ver gerar_dicas).
            dicas = gerar_dicas(self.servico.catalogo[chave], exercicio)
        estado_dica = {"nivel": 0}
        controle_dica = {"tentou": False}
        revelacao = {"feita": False}

        def conferir(_evento=None):
            # Nunca deixar o botão "morrer" em silêncio: erro vira mensagem
            # visível e o aluno pode tentar de novo quantas vezes quiser.
            try:
                self._corrigir_exercicio(
                    chave, exercicio, entrada, feedback, controle_dica=controle_dica
                )
            except Exception as erro:  # noqa: BLE001 - feedback ao aluno
                feedback.configure(
                    text=f"Não consegui conferir agora ({erro}). Tente de novo.",
                    fg=AMARELO)
            try:
                entrada.focus_set()
            except Exception:
                pass

        if tipo == "codigo":
            entrada.bind("<Control-Return>", conferir)
            atalho = "Ctrl+Enter confere a resposta."
        else:
            entrada.bind("<Return>", conferir)
            entrada.bind("<KP_Enter>", conferir)
            atalho = "Enter confere a resposta."
        tk.Label(
            quadro, text=atalho + " Tente antes de pedir dica.",
            bg=PAINEL, fg=SUAVE, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(6, 0))
        linha = tk.Frame(quadro, bg=PAINEL)
        linha.pack(anchor="w", pady=(8, 0))
        tk.Button(
            linha, text="Conferir resposta", command=conferir,
            bg="#245d49", fg="white", relief="flat", padx=12, pady=6
        ).pack(side="left")
        tk.Button(
            linha, text="Pedir próxima dica",
            command=lambda: self._mostrar_dica(
                chave, exercicio, dicas, estado_dica, feedback, controle_dica
            ),
            bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            linha, text="Ver resposta",
            command=lambda: self._mostrar_resposta(
                chave, exercicio, quadro, feedback, revelacao, controle_dica
            ),
            bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            linha, text="Contestar questão",
            command=lambda: self._contestar_questao(chave, exercicio, feedback),
            bg=PAINEL_CLARO, fg=SUAVE, relief="flat", padx=12, pady=6
        ).pack(side="left", padx=(8, 0))
        feedback.pack(anchor="w", pady=(8, 0))

    def _mostrar_dica(self, chave, exercicio, dicas, estado, feedback, controle_dica):
        if not controle_dica["tentou"]:
            feedback.configure(
                text="Faça uma tentativa primeiro. As dicas aparecem em etapas depois da sua resposta.",
                fg=SUAVE,
            )
            return
        total = min(3, len(dicas))
        if estado["nivel"] >= total:
            feedback.configure(
                text="Você já recebeu todas as pistas desta questão. "
                     "Tente responder sem pressa, ou veja a resposta.",
                fg=SUAVE)
            return
        nivel = estado["nivel"] + 1
        try:
            self.servico.usar_dica(chave, exercicio, nivel)
        except (PermissionError, ValueError) as erro:
            feedback.configure(text=str(erro), fg=AMARELO)
            return
        estado["nivel"] = nivel
        feedback.configure(
            text=f"Dica {nivel}/{total}: {dicas[nivel - 1]}  "
                 "(tentativa registrada como assistida)",
            fg=AZUL,
        )
        self._atualizar_lista_aulas(chave)

    def _contestar_questao(self, chave, exercicio, feedback):
        motivo = simpledialog.askstring(
            "Contestar questão",
            "O que parece incorreto ou ambíguo nesta questão?",
            parent=self.janela,
        )
        if motivo and motivo.strip():
            self.servico.registrar_contestacao(chave, exercicio, motivo)
            feedback.configure(
                text="Contestação registrada localmente para revisão. O gabarito não foi alterado.",
                fg=AZUL,
            )
        else:
            feedback.configure(
                text="Contestação cancelada: nada foi registrado.", fg=SUAVE)

    def _mostrar_resposta(self, chave, exercicio, quadro, feedback, revelacao, controle_dica=None):
        if controle_dica is not None and not controle_dica.get("tentou"):
            feedback.configure(
                text="Faça uma tentativa primeiro. Depois você pode ver a resposta.",
                fg=SUAVE)
            return
        if revelacao["feita"]:
            feedback.configure(
                text="A resposta já está logo acima. Tente outro exercício "
                     "desta aula para praticar sem ajuda.", fg=SUAVE)
            return
        try:
            resultado = self.servico.avaliar(
                chave, exercicio, resposta="", resposta_revelada=True
            )
        except (ValueError, PermissionError) as erro:
            feedback.configure(text=str(erro), fg=AMARELO)
            return
        revelacao["feita"] = True
        resposta = exercicio.get("resposta_esperada") or resultado.explicacao
        tk.Label(
            quadro,
            text=f"Resposta: {resposta}\n{resultado.explicacao}\nTentativa registrada para estudo.",
            bg=PAINEL_CLARO, fg=VERDE, font=FONTE,
            wraplength=780, justify="left", padx=10, pady=10
        ).pack(anchor="w", fill="x", pady=(8, 0))
        feedback.configure(text="Gabarito revelado. Esta tentativa não comprova domínio.", fg=AMARELO)
        self.estado_zoro.configure(text="EXPLICANDO", fg=AZUL)
        self._atualizar_lista_aulas(chave)

    def _corrigir_exercicio(
        self, chave, exercicio, entrada, feedback, autoavaliacao=None, controle_dica=None
    ):
        if entrada is None:
            resposta = ""
        elif exercicio.get("tipo_resposta") == "codigo":
            resposta = entrada.get("1.0", "end-1c")
        else:
            resposta = entrada.get()
        try:
            resultado = self.servico.avaliar(
                chave, exercicio, resposta=resposta, autoavaliacao=autoavaliacao
            )
        except (ValueError, PermissionError) as erro:
            feedback.configure(text=str(erro), fg=AMARELO)
            return
        if controle_dica is not None:
            controle_dica["tentou"] = True
        if resultado.status == "guiada":
            feedback.configure(
                text=mensagem_feedback("guiada", exercicio.get("tipo_resposta"), resultado.explicacao, exercicio.get("enunciado", "")),
                fg=AZUL,
            )
            self.estado_zoro.configure(text="REFLEXÃO", fg=AZUL)
            self.on_state("think")
        elif resultado.status == "correta":
            mensagem = mensagem_feedback("correta", exercicio.get("tipo_resposta"), resultado.explicacao, exercicio.get("enunciado", ""))
            if exercicio.get("tipo_resposta") == "codigo":
                from .aprendizado.analisador import analisar_codigo
                nivel = int(self.catalogo[chave].get("nivel", 1))
                try:
                    sugestoes = analisar_codigo(resposta, nivel=nivel)
                except SyntaxError:
                    sugestoes = ()
                if sugestoes:
                    mensagem += "\nSugestões opcionais de refatoração:"
                    mensagem += "\n" + "\n".join(
                        f"Linha {item['linha']}: {item['sugestao']}"
                        for item in sugestoes[:2]
                    )
                mensagem += "\nSe quiser, faça uma segunda versão mais legível e compare as escolhas."
            feedback.configure(text=mensagem, fg=VERDE)
            self.estado_zoro.configure(text="ACERTOU", fg=VERDE)
            self.on_state("happy")
        elif resultado.status == "quase":
            feedback.configure(
                text=mensagem_feedback("quase", exercicio.get("tipo_resposta"), resultado.explicacao, exercicio.get("enunciado", "")),
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="QUASE", fg=AMARELO)
            self.on_state("training")
        elif resultado.status == "assistida":
            feedback.configure(
                text=mensagem_feedback("assistida", exercicio.get("tipo_resposta"), resultado.explicacao, exercicio.get("enunciado", "")),
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="TREINANDO", fg=AMARELO)
            self.on_state("training")
        else:
            feedback.configure(
                text=mensagem_feedback("errada", exercicio.get("tipo_resposta"), resultado.explicacao, exercicio.get("enunciado", "")),
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="TREINANDO", fg=AMARELO)
            self.on_state("training")
        self._atualizar_lista_aulas(chave)

