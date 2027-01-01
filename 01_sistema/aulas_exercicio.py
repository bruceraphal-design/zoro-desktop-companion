"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *  # noqa: F401,F403 - constantes e ajudantes da sala


class ExercicioMixin:
    def _exercicio(self, chave, exercicio):
        tipo = exercicio.get("tipo_resposta", "texto")
        quadro = tk.Frame(self.conteudo, bg=PAINEL, padx=14, pady=12)
        quadro.pack(fill="x", pady=4)
        categoria = exercicio.get("tipo_exercicio", "conceito")
        tk.Label(
            quadro, text=f"{categoria.upper()} · {exercicio.get('enunciado', '')}",
            bg=PAINEL, fg=TEXTO, font=("Segoe UI Semibold", 11),
            wraplength=780, justify="left"
        ).pack(anchor="w")
        feedback = tk.Label(
            quadro, text="", bg=PAINEL, fg=SUAVE, font=FONTE,
            justify="left", wraplength=780
        )
        feedback.pack(anchor="w", pady=(6, 0))

        if tipo == "guiada":
            tk.Label(
                quadro,
                text="Esta pergunta exige reflexão. Sua autoavaliação será registrada como prática assistida.",
                bg=PAINEL, fg=SUAVE, font=("Segoe UI", 9),
                wraplength=780, justify="left"
            ).pack(anchor="w", pady=(5, 0))
            tk.Button(
                quadro, text="Entendi", command=lambda: self._corrigir_exercicio(
                    chave, exercicio, None, feedback, autoavaliacao=True
                ), bg="#245d49", fg="white", relief="flat", padx=12, pady=6
            ).pack(anchor="w", pady=(8, 0))
            tk.Button(
                quadro, text="Preciso rever", command=lambda: self._corrigir_exercicio(
                    chave, exercicio, None, feedback, autoavaliacao=False
                ), bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
            ).pack(anchor="w", pady=(6, 0))
            return

        if tipo == "codigo":
            entrada = tk.Text(
                quadro, height=4, font=FONTE_CODIGO, bg="#0c121b", fg=TEXTO,
                insertbackground=TEXTO, relief="flat", wrap="word"
            )
            entrada.pack(fill="x", pady=(10, 0))
            entrada.insert("1.0", exercicio.get("stub", "# Complete o trecho solicitado.\\n"))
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
            comando = self.servico.catalogo[chave]
            dicas = [
                f"Pense no objetivo do tópico: {comando.get('objetivo', comando.get('serve', ''))}",
                f"Observe o exemplo comentado e procure a habilidade '{exercicio.get('habilidade', '')}'.",
                f"Revise o erro comum: {comando.get('erro_comum', 'confira o conceito e o formato solicitado.')}",
            ]
        estado_dica = {"nivel": 0}
        controle_dica = {"tentou": False}
        tk.Button(
            quadro, text="Conferir resposta",
            command=lambda: self._corrigir_exercicio(
                chave, exercicio, entrada, feedback, controle_dica=controle_dica
            ),
            bg="#245d49", fg="white", relief="flat", padx=12, pady=6
        ).pack(anchor="w", pady=(8, 0))
        tk.Button(
            quadro, text="Pedir próxima dica",
            command=lambda: self._mostrar_dica(
                chave, exercicio, dicas, estado_dica, feedback, controle_dica
            ),
            bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
        ).pack(anchor="w", pady=(6, 0))
        tk.Button(
            quadro, text="Contestar questão",
            command=lambda: self._contestar_questao(chave, exercicio, feedback),
            bg=PAINEL_CLARO, fg=SUAVE, relief="flat", padx=12, pady=6
        ).pack(anchor="w", pady=(6, 0))
        revelacao = {"feita": False}
        tk.Button(
            quadro, text="Ver resposta",
            command=lambda: self._mostrar_resposta(
                chave, exercicio, quadro, feedback, revelacao
            ),
            bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=12, pady=6
        ).pack(anchor="w", pady=(6, 0))

    def _mostrar_dica(self, chave, exercicio, dicas, estado, feedback, controle_dica):
        if not controle_dica["tentou"]:
            feedback.configure(
                text="Faça uma tentativa primeiro. As dicas aparecem em etapas depois da sua resposta.",
                fg=SUAVE,
            )
            return
        if estado["nivel"] >= 3:
            feedback.configure(text="Você já recebeu as três pistas. Tente responder sem pressa.", fg=SUAVE)
            return
        nivel = estado["nivel"] + 1
        self.servico.usar_dica(chave, exercicio, nivel)
        estado["nivel"] = nivel
        feedback.configure(
            text=f"Dica {nivel}/3: {dicas[nivel - 1]}  (esta tentativa foi registrada como assistida)",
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

    def _mostrar_resposta(self, chave, exercicio, quadro, feedback, revelacao):
        if revelacao["feita"]:
            return
        revelacao["feita"] = True
        resultado = self.servico.avaliar(
            chave, exercicio, resposta="", resposta_revelada=True
        )
        tk.Label(
            quadro,
            text=f"Resposta: {exercicio['resposta_esperada']}\n{resultado.explicacao}\nTentativa registrada como assistida.",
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
        resultado = self.servico.avaliar(
            chave, exercicio, resposta=resposta, autoavaliacao=autoavaliacao
        )
        if controle_dica is not None:
            controle_dica["tentou"] = True
        if resultado.status == "guiada":
            feedback.configure(
                text="Autoavaliação registrada. Perguntas guiadas não contam como evidência independente. "
                     + resultado.explicacao,
                fg=AZUL,
            )
            self.estado_zoro.configure(text="REFLEXÃO", fg=AZUL)
            self.on_state("think")
        elif resultado.status == "correta":
            mensagem = "Resposta correta. " + resultado.explicacao
            if exercicio.get("tipo_resposta") == "codigo":
                from .aprendizado.analisador import analisar_codigo
                nivel = int(self.catalogo[chave].get("nivel", 1))
                try:
                    sugestoes = analisar_codigo(resposta, nivel=nivel)
                except SyntaxError:
                    sugestoes = ()
                if sugestoes:
                    mensagem += "\\nSugestões opcionais de refatoração:"
                    mensagem += "\\n" + "\\n".join(
                        f"Linha {item['linha']}: {item['sugestao']}"
                        for item in sugestoes[:2]
                    )
                mensagem += "\\nSe quiser, faça uma segunda versão mais legível e compare as escolhas."
            feedback.configure(text=mensagem, fg=VERDE)
            self.estado_zoro.configure(text="ACERTOU", fg=VERDE)
            self.on_state("happy")
        elif resultado.status == "quase":
            detalhe = ""
            if exercicio.get("tipo_resposta") == "saida":
                detalhe = ("Confira maiúsculas e minúsculas: escreva exatamente como "
                           "aparece na tela, sem aspas. Exemplo de forma: Oi Zoro. ")
            feedback.configure(
                text="Quase! Sua resposta está próxima, mas ainda falta ajustar um detalhe. "
                     + detalhe + resultado.explicacao,
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="QUASE", fg=AMARELO)
            self.on_state("training")
        elif resultado.status == "assistida":
            feedback.configure(
                text="Tentativa registrada como assistida; não conta para domínio. "
                     + resultado.explicacao,
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="TREINAMENTO", fg=AMARELO)
            self.on_state("training")
        else:
            detalhe = ""
            if exercicio.get("tipo_resposta") == "saida":
                detalhe = ("Escreva só o que aparece na tela, sem aspas e sem o "
                           "comando print. Exemplo de forma: Oi Zoro. ")
            feedback.configure(
                text="Ainda não. Revise o exemplo e tente novamente. "
                     + detalhe + resultado.explicacao,
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="TREINAMENTO", fg=AMARELO)
            self.on_state("training")
        self._atualizar_lista_aulas(chave)

