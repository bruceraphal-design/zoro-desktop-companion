"""Parte da interface da sala de aulas (ver mapa da esteira)."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .aulas_base import *
from .aulas_base import rotulo_categoria, titulo_topico  # noqa: F401,F403


class SessoesMixin:
    def abrir_diagnostico(self, topico_id):
        if self._janela_filha_existente("diagnostico") is not None:
            return
        questoes = list(self.servico.diagnosticar(topico_id))
        if not questoes:
            self.estado_zoro.configure(text="SEM DIAGNÓSTICO AQUI", fg=AMARELO)
            return
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("diagnostico", janela)
        janela.title(f"Zoro | Diagnóstico: {titulo_topico(self.catalogo, topico_id)}")
        janela.geometry("580x390")
        janela.minsize(460, 320)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        titulo = tk.Label(
            janela, text="DIAGNÓSTICO DE CONHECIMENTO PRÉVIO",
            bg=FUNDO, fg=VERDE, font=("Segoe UI Semibold", 13),
            wraplength=520, justify="left"
        )
        titulo.pack(anchor="w", padx=18, pady=(16, 8))
        aviso = tk.Label(
            janela,
            text="Responda sem dicas. O diagnóstico registra evidências reais, mas o domínio ainda exige confirmação em outro dia.",
            bg=FUNDO, fg=SUAVE, font=("Segoe UI", 9),
            wraplength=520, justify="left"
        )
        aviso.pack(anchor="w", padx=18, pady=(0, 12))
        enunciado = tk.Label(
            janela, text="", bg=PAINEL, fg=TEXTO, font=FONTE,
            wraplength=500, justify="left", padx=12, pady=14
        )
        enunciado.pack(fill="x", padx=18)
        entrada = tk.Entry(
            janela, font=FONTE, bg="#0c121b", fg=TEXTO,
            insertbackground=TEXTO, relief="flat"
        )
        entrada.pack(fill="x", padx=18, pady=12, ipady=7)
        feedback = tk.Label(
            janela, text="", bg=FUNDO, fg=SUAVE, font=FONTE,
            wraplength=520, justify="left"
        )
        feedback.pack(anchor="w", padx=18)
        botao = tk.Button(
            janela, text="Registrar resposta", bg="#245d49",
            fg="white", relief="flat", padx=12, pady=7
        )
        botao.pack(anchor="w", padx=18, pady=12)
        estado = {"indice": 0, "respondida": False, "acertos": 0}

        def mostrar():
            if estado["indice"] >= len(questoes):
                enunciado.configure(
                    text=f"Diagnóstico concluído: {estado['acertos']} de {len(questoes)} respostas corretas."
                )
                entrada.pack_forget()
                botao.configure(text="Fechar", state="normal", command=janela.destroy)
                feedback.configure(
                    text="Seu resultado foi salvo como evidência. A confirmação de domínio continua exigindo dias distintos.",
                    fg=AZUL,
                )
                self._atualizar_lista_aulas(topico_id)
                return
            questao = questoes[estado["indice"]]
            enunciado.configure(
                text=f"Questão {estado['indice'] + 1}/{len(questoes)}\n{questao['enunciado']}"
            )
            entrada.delete(0, "end")
            feedback.configure(text="")
            estado["respondida"] = False
            botao.configure(text="Registrar resposta", state="normal", command=responder)

        def responder():
            if estado["indice"] >= len(questoes):
                return
            if not estado["respondida"]:
                questao = questoes[estado["indice"]]
                resultado = self.servico.avaliar(
                    topico_id, questao, entrada.get(), diagnostico=True
                )
                estado["respondida"] = True
                if resultado.correta:
                    estado["acertos"] += 1
                feedback.configure(
                    text=("Correto. " if resultado.correta else "Não foi dessa vez. ")
                         + resultado.explicacao,
                    fg=VERDE if resultado.correta else AMARELO,
                )
                botao.configure(text="Próxima questão")
                return
            estado["indice"] += 1
            mostrar()

        botao.configure(command=responder)
        janela.bind("<Return>", lambda _evento: botao.invoke())
        mostrar()
        entrada.focus_set()

    def mostrar_sessao_mista(self):
        if self._janela_filha_existente("sessao_mista") is not None:
            return
        fila = list(self.servico.fila_estudo_mista())
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("sessao_mista", janela)
        janela.title("Zoro | Sessão mista")
        janela.geometry("600x430")
        janela.minsize(480, 360)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(2, weight=1)

        titulo = tk.Label(
            janela, text="PRÁTICA INTERCALADA", bg=FUNDO, fg=VERDE,
            font=("Segoe UI Semibold", 15)
        )
        titulo.grid(row=0, column=0, sticky="w", padx=18, pady=(16, 6))
        progresso_label = tk.Label(
            janela, text="", bg=FUNDO, fg=SUAVE, font=FONTE
        )
        progresso_label.grid(row=1, column=0, sticky="w", padx=18)
        conteudo = tk.Frame(janela, bg=PAINEL, padx=16, pady=16)
        conteudo.grid(row=2, column=0, sticky="nsew", padx=18, pady=12)
        conteudo.columnconfigure(0, weight=1)
        enunciado = tk.Label(
            conteudo, text="", bg=PAINEL, fg=TEXTO,
            font=("Segoe UI Semibold", 11), wraplength=520, justify="left"
        )
        enunciado.grid(row=0, column=0, sticky="w")
        entrada = tk.Text(
            conteudo, height=3, font=FONTE_CODIGO, bg="#0c121b", fg=TEXTO,
            insertbackground=TEXTO, relief="flat", wrap="word"
        )
        entrada.grid(row=1, column=0, sticky="ew", pady=(14, 8))
        feedback = tk.Label(
            conteudo, text="", bg=PAINEL, fg=SUAVE,
            font=FONTE, wraplength=520, justify="left"
        )
        feedback.grid(row=2, column=0, sticky="w", pady=8)
        botao = tk.Button(
            conteudo, text="Conferir e continuar", bg="#245d49",
            fg="white", relief="flat", padx=12, pady=7
        )
        botao.grid(row=3, column=0, sticky="w", pady=(8, 0))
        indice = {"valor": 0, "respondida": False}

        def mostrar_item():
            if indice["valor"] >= len(fila):
                progresso_label.configure(text=f"Sessão concluída: {len(fila)} itens.")
                enunciado.configure(text="Você terminou a sessão. A pausa não reduz seu progresso.")
                entrada.grid_remove()
                botao.configure(text="Fechar", state="normal", command=janela.destroy)
                feedback.configure(text="As respostas foram registradas no histórico.")
                return
            item = fila[indice["valor"]]
            categoria = rotulo_categoria(item.get("tipo_exercicio", "conceito"))
            progresso_label.configure(
                text=f"Item {indice['valor'] + 1} de {len(fila)} · "
                     f"{categoria} · "
                     f"{titulo_topico(self.catalogo, item['topico_id'])}"
            )
            texto_item = f"{categoria} · {item['questao']['enunciado']}"
            enunciado.configure(text=texto_item)
            entrada.delete("1.0", "end")
            if item["questao"].get("tipo_resposta") == "codigo":
                entrada.insert("1.0", item["questao"].get("stub", "# Complete o trecho solicitado.\n"))
            entrada.grid()
            feedback.configure(text="")
            indice["respondida"] = False
            botao.configure(text="Conferir resposta (Ctrl+Enter)", state="normal", command=responder)

        def responder():
            if indice["valor"] >= len(fila):
                return
            if not indice["respondida"]:
                item = fila[indice["valor"]]
                resultado = self.servico.avaliar(
                    item["topico_id"], item["questao"], entrada.get("1.0", "end-1c"),
                    transferencia=item.get("transferencia", False),
                )
                indice["respondida"] = True
                status = {
                    "correta": "Correto.",
                    "quase": "Quase: confira o detalhe indicado.",
                    "assistida": "Tentativa assistida.",
                    "guiada": "Reflexão registrada.",
                    "incorreta": "Ainda não. Revise o conceito.",
                }.get(resultado.status, resultado.status)
                mensagem = f"{status} {resultado.explicacao}"
                if resultado.status == "correta" and item["questao"].get("tipo_resposta") == "codigo":
                    from .aprendizado.analisador import analisar_codigo
                    nivel = int(self.catalogo[item["topico_id"]].get("nivel", 1))
                    try:
                        sugestoes = analisar_codigo(
                            entrada.get("1.0", "end-1c"), nivel=nivel
                        )
                    except SyntaxError:
                        sugestoes = ()
                    if sugestoes:
                        mensagem += "\nSugestões opcionais: " + " ".join(
                            sugestao["sugestao"] for sugestao in sugestoes[:2]
                        )
                    mensagem += "\nSe quiser, refatore e tente outra versão."
                feedback.configure(text=mensagem, fg=VERDE if resultado.correta else AMARELO)
                botao.configure(text="Próximo item")
                return
            indice["valor"] += 1
            mostrar_item()

        botao.configure(command=responder)
        if fila:
            mostrar_item()
        else:
            enunciado.configure(
                text="Não há itens recomendados agora. Continue na aula "
                     "atual, no seu ritmo.")
            progresso_label.configure(text="Nada para revisar agora")
            entrada.grid_remove()
            botao.configure(text="Fechar", state="normal", command=janela.destroy)
        janela.bind("<Control-Return>", lambda _evento: botao.invoke())
        if fila:
            entrada.focus_set()
        else:
            botao.focus_set()

    def mostrar_oficina(self, desafio_id=None):
        """Abre a oficina guiada do tópico atual ou do desafio selecionado na busca."""
        if self._janela_filha_existente("oficina") is not None:
            return
        if not self.aulas:
            self.estado_zoro.configure(text="SEM AULA ABERTA", fg=AMARELO)
            return
        from tkinter import messagebox
        topico_id, comando = self.aulas[self.indice]
        try:
            desafios = self.servico.listar_desafios_conserto(topico_id)
        except (KeyError, ValueError, OSError) as erro:
            messagebox.showerror("Oficina", str(erro), parent=self.janela)
            return
        if not desafios:
            messagebox.showinfo(
                "Oficina de consertos",
                "Ainda não há desafio de conserto para esta aula. "
                "Continue na aula e volte depois.",
                parent=self.janela)
            return
        janela = tk.Toplevel(self.janela)
        self._registrar_janela_filha("oficina", janela)
        janela.title("Zoro | Oficina de consertos")
        janela.geometry("860x700")
        janela.minsize(680, 560)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(5, weight=1)
        tk.Label(janela, text=f"OFICINA — {titulo_topico(self.catalogo, topico_id)}",
                 bg=FUNDO, fg=VERDE, font=FONTE_TITULO).grid(row=0, column=0, sticky="w", padx=16, pady=12)
        tk.Label(janela, text="Preveja → execute → leia o erro → indique a linha → formule uma hipótese → corrija uma coisa → teste (Ctrl+Enter).",
                 bg=FUNDO, fg=SUAVE, wraplength=820, justify="left").grid(row=1, column=0, sticky="w", padx=16)
        seletor = ttk.Combobox(
            janela, state="readonly",
            values=[f"Desafio {n} — {str(item['classe_defeito']).replace('_', ' ')}"
                    for n, item in enumerate(desafios, 1)])
        indice_inicial = next(
            (indice for indice, item in enumerate(desafios) if item["id"] == desafio_id),
            0,
        )
        seletor.current(indice_inicial)
        seletor.grid(row=2, column=0, sticky="ew", padx=16, pady=8)
        objetivo = tk.Label(janela, text="", bg=PAINEL, fg=TEXTO, wraplength=800, justify="left", padx=12, pady=8)
        objetivo.grid(row=3, column=0, sticky="ew", padx=16)
        codigo_ruim = tk.Text(janela, height=7, bg="#0c121b", fg=TEXTO, font=FONTE_CODIGO)
        codigo_ruim.grid(row=4, column=0, sticky="ew", padx=16, pady=6)
        editor = tk.Text(janela, height=10, bg="#0c121b", fg=TEXTO, insertbackground=TEXTO, font=FONTE_CODIGO)
        editor.grid(row=5, column=0, sticky="nsew", padx=16, pady=6)
        campos = tk.Frame(janela, bg=FUNDO)
        campos.grid(row=6, column=0, sticky="ew", padx=16)
        campos.columnconfigure(1, weight=1)
        tk.Label(campos, text="Previsão:", bg=FUNDO, fg=TEXTO).grid(row=0, column=0, sticky="w")
        previsao = tk.Entry(campos)
        previsao.grid(row=0, column=1, sticky="ew", pady=2)
        tk.Label(campos, text="Linha suspeita:", bg=FUNDO, fg=TEXTO).grid(row=1, column=0, sticky="w")
        linha = tk.Entry(campos)
        linha.grid(row=1, column=1, sticky="ew", pady=2)
        tk.Label(campos, text="Hipótese:", bg=FUNDO, fg=TEXTO).grid(row=2, column=0, sticky="w")
        hipotese = tk.Entry(campos)
        hipotese.grid(row=2, column=1, sticky="ew", pady=2)
        feedback = tk.Label(janela, text="", bg=PAINEL, fg=SUAVE, wraplength=820, justify="left", padx=12, pady=8)
        feedback.grid(row=7, column=0, sticky="ew", padx=16, pady=6)
        atual = {"desafio": desafios[indice_inicial]}
        def carregar(_evento=None):
            item = desafios[max(0, seletor.current())]
            atual["desafio"] = item
            objetivo.configure(
                text=item["objetivo"]
                + "\nTipo de defeito: "
                + str(item["classe_defeito"]).replace("_", " ")
                + " · Formato: " + str(item["formato"]).replace("_", " "))
            codigo_ruim.configure(state="normal")
            codigo_ruim.delete("1.0", "end")
            codigo_ruim.insert("1.0", item["codigo_defeituoso"])
            codigo_ruim.configure(state="disabled")
            editor.delete("1.0", "end")
            editor.insert(
                "1.0",
                "\n".join(item.get("pecas_parsons") or item["codigo_defeituoso"].splitlines())
            )
            previsao.delete(0, "end")
            linha.delete(0, "end")
            hipotese.delete(0, "end")
            visiveis = item.get("testes_visiveis") or []
            if visiveis:
                feedback.configure(
                    text="Teste visível: entrada "
                    + repr(visiveis[0].get("entradas", []))
                    + " → saída esperada "
                    + repr(visiveis[0].get("saida_esperada", ""))
                    + "\nOs testes ocultos não revelam seus resultados.")
            else:
                feedback.configure(
                    text="Sem teste visível neste desafio: use sua previsão "
                         "e hipótese para testar.", fg=SUAVE)
        def testar():
            if not all(campo.get().strip() for campo in (previsao, linha, hipotese)):
                feedback.configure(
                    text="Antes de testar, preencha previsão, linha suspeita "
                         "e hipótese: é assim que você aprende a depurar.",
                    fg=AMARELO)
                return
            item = atual["desafio"]
            try:
                resultado = self.servico.avaliar_conserto(topico_id, item["id"], editor.get("1.0", "end-1c"))
            except (ValueError, PermissionError, OSError, TypeError) as erro:
                feedback.configure(text="Execução recusada: " + str(erro), fg=AMARELO)
                return
            if resultado["correto"]:
                feedback.configure(text=f"Todos os testes passaram ({resultado['testes_passaram']}/{resultado['total_testes']}). Evidência registrada. " + ("Tentativa assistida." if resultado['assistida'] else "Evidência independente."), fg=VERDE)
            else:
                detalhe = resultado.get("erro") or {}
                passos = resultado.get("rastreio", ())[-5:]
                rastreio = "\n".join(
                    f"Linha {passo['linha']}: {passo['variaveis']}"
                    for passo in passos
                )
                texto = (
                    f"Testes: {resultado['testes_passaram']}/{resultado['total_testes']}. "
                    + detalhe.get("significado", "A saída não corresponde ao esperado.")
                    + " " + detalhe.get("primeiro_passo", "Confira a linha indicada.")
                    + f"\nSua linha suspeita: {linha.get()}. Hipótese: {hipotese.get()}"
                    + (f"\nRastreio de variáveis:\n{rastreio}" if rastreio else "")
                )
                feedback.configure(text=texto, fg=AMARELO)
        def dica(nivel):
            try:
                texto = self.servico.dica_conserto(topico_id, atual["desafio"]["id"], nivel)
            except (ValueError, PermissionError) as erro:
                feedback.configure(text=str(erro), fg=AMARELO)
                return
            feedback.configure(text=f"Dica {nivel}/3: {texto}", fg=AZUL)
        def catalogo_erros():
            if self._janela_filha_existente("catalogo_erros") is not None:
                return
            from .aprendizado.oficina import TAXONOMIA_ERROS
            tela = tk.Toplevel(janela)
            self._registrar_janela_filha("catalogo_erros", tela)
            tela.title("Catálogo de erros Python")
            tela.geometry("700x580")
            tela.configure(bg=FUNDO)
            tela.transient(janela)
            tela.bind("<Escape>", lambda _evento: tela.destroy())
            tk.Button(tela, text="Fechar", command=tela.destroy,
                      bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                      padx=12, pady=7).pack(side="bottom", pady=10)
            texto = tk.Text(tela, wrap="word", bg=PAINEL, fg=TEXTO, font=FONTE)
            texto.pack(fill="both", expand=True, padx=12, pady=12)
            for nome, item in TAXONOMIA_ERROS.items():
                texto.insert("end", nome + " — " + item["nome"] + "\n" + item["significado"] + "\nCausas: " + "; ".join(item["causas"]) + "\nPrimeiro passo: " + item["primeiro_passo"] + "\n\n")
            texto.configure(state="disabled")
        seletor.bind("<<ComboboxSelected>>", carregar)
        botoes = tk.Frame(janela, bg=PAINEL, padx=12, pady=10)
        botoes.grid(row=8, column=0, sticky="ew")
        tk.Button(botoes, text="Testar conserto", command=testar, bg="#245d49", fg="white", relief="flat", padx=12, pady=7).pack(side="left")
        for nivel in (1, 2, 3):
            tk.Button(botoes, text=f"Dica {nivel}", command=lambda n=nivel: dica(n), bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=9, pady=7).pack(side="left", padx=4)
        tk.Button(botoes, text="Explicar linhas",
                  command=lambda: self._mostrar_explicacao_linhas(
                      atual["desafio"]["codigo_defeituoso"], parent=janela
                  ), bg=PAINEL_CLARO, fg=TEXTO, relief="flat",
                  padx=9, pady=7).pack(side="right", padx=4)
        tk.Button(botoes, text="Catálogo de erros", command=lambda: catalogo_erros(), bg=PAINEL_CLARO, fg=TEXTO, relief="flat", padx=9, pady=7).pack(side="right")
        carregar()
        janela.bind("<Control-Return>", lambda _evento: testar())
