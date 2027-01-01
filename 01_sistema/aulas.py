"""Sala de aulas local do Zoro, alimentada pelo manual Python."""
import ast
import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, simpledialog

from .persistencia import (
    ler_json as _ler_json_compartilhado,
    salvar_json_atomico as _salvar_json_atomico_compartilhado,
)


FUNDO = "#101722"
PAINEL = "#182333"
PAINEL_CLARO = "#202f42"
TEXTO = "#e8eef7"
SUAVE = "#a9b8ca"
VERDE = "#39c98a"
AZUL = "#65a9ff"
AMARELO = "#f2c66d"
FONTE = ("Segoe UI", 11)
FONTE_TITULO = ("Segoe UI Semibold", 19)
FONTE_CODIGO = ("Consolas", 12)


def ler_json(caminho, padrao):
    try:
        dados = _ler_json_compartilhado(caminho)
        return dados if isinstance(dados, dict) else dict(padrao)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return dict(padrao)


def salvar_json(caminho, dados):
    _salvar_json_atomico_compartilhado(caminho, dados)


def explicar_linha(linha):
    texto = linha.strip()
    if not texto:
        return "Linha em branco: separa partes do código e melhora a leitura."
    if texto.startswith("#"):
        return "Comentário: serve para explicar o código; não é executado."
    if "re.fullmatch(" in texto:
        return "fullmatch compara o padrão com o texto inteiro; só aceita quando todo o campo corresponde."
    if "re.search(" in texto:
        return "search procura uma correspondência em qualquer trecho do texto."
    if ("r'" in texto or 'r"' in texto) and "\\" in texto:
        tokens = []
        if r"\d" in texto:
            tokens.append(r"\d representa um dígito")
        if r"\w" in texto:
            tokens.append(r"\w representa letra, dígito ou sublinhado")
        if "[" in texto and "]" in texto:
            tokens.append("colchetes definem um conjunto de caracteres aceitos")
        if "{11}" in texto:
            tokens.append("{11} exige exatamente onze ocorrências")
        if "{2,}" in texto:
            tokens.append("{2,} exige pelo menos duas ocorrências")
        if r"\." in texto:
            tokens.append(r"\. representa um ponto literal")
        return "String raw com padrão regex: " + "; ".join(tokens or ["preserva barras invertidas do padrão"])
    if texto.startswith("if "):
        return "Verifica uma condição. O bloco indentado roda se ela for verdadeira."
    if texto.startswith("elif "):
        return "Testa outra condição somente se as anteriores forem falsas."
    if texto == "else:":
        return "Define o caminho usado quando nenhuma condição anterior foi verdadeira."
    if texto.startswith("for "):
        return "Inicia uma repetição para cada item de uma sequência."
    if texto.startswith("while "):
        return "Repete o bloco enquanto a condição continuar verdadeira."
    if texto.startswith("print("):
        return "Mostra uma informação no terminal."
    if texto.startswith("input(") or "=input(" in texto.replace(" ", ""):
        return "Recebe um texto digitado pelo usuário."
    if "=" in texto and "==" not in texto and ">=" not in texto and "<=" not in texto and "!=" not in texto:
        return "Cria ou atualiza uma variável com o valor calculado à direita."
    if texto.startswith("break"):
        return "Interrompe imediatamente o laço atual."
    if texto.startswith("continue"):
        return "Pula o restante desta volta e inicia a próxima."
    if texto.startswith("import ") or texto.startswith("from "):
        return "Importa recursos de outro módulo."
    if texto.startswith("def "):
        return "Define uma função reutilizável."
    if texto.startswith("return"):
        return "Devolve um resultado para quem chamou a função."
    if ".append(" in texto:
        return "Adiciona um novo item ao final da lista."
    if ".remove(" in texto:
        return "Remove da lista o item informado."
    if ".get(" in texto:
        return "Busca uma chave no dicionário e pode usar um valor padrão."
    if "range(" in texto:
        return "Gera uma sequência de números para controlar a repetição."
    if "len(" in texto:
        return "Obtém a quantidade de itens ou caracteres."
    if texto.endswith(":"):
        return "Abre um bloco de código. As linhas internas usam indentação."
    return "Executa esta instrução dentro do fluxo do programa."


def avaliar_expressao(no, ambiente):
    if isinstance(no, ast.Constant):
        return no.value
    if isinstance(no, ast.Name):
        return ambiente.get(no.id)
    if isinstance(no, ast.List):
        return [avaliar_expressao(item, ambiente) for item in no.elts]
    if isinstance(no, ast.Tuple):
        return tuple(avaliar_expressao(item, ambiente) for item in no.elts)
    if isinstance(no, ast.Dict):
        return {
            avaliar_expressao(k, ambiente): avaliar_expressao(v, ambiente)
            for k, v in zip(no.keys, no.values)
        }
    if isinstance(no, ast.BinOp):
        a, b = avaliar_expressao(no.left, ambiente), avaliar_expressao(no.right, ambiente)
        operacoes = {
            ast.Add: lambda: a + b, ast.Sub: lambda: a - b,
            ast.Mult: lambda: a * b, ast.Div: lambda: a / b,
            ast.FloorDiv: lambda: a // b, ast.Mod: lambda: a % b,
            ast.Pow: lambda: a ** b,
        }
        funcao = operacoes.get(type(no.op))
        if funcao:
            return funcao()
    if isinstance(no, ast.UnaryOp):
        valor = avaliar_expressao(no.operand, ambiente)
        if isinstance(no.op, ast.Not):
            return not valor
        if isinstance(no.op, ast.USub):
            return -valor
        if isinstance(no.op, ast.UAdd):
            return +valor
    if isinstance(no, ast.BoolOp):
        valores = [avaliar_expressao(v, ambiente) for v in no.values]
        return all(valores) if isinstance(no.op, ast.And) else any(valores)
    if isinstance(no, ast.Compare):
        esquerda = avaliar_expressao(no.left, ambiente)
        for operador, comparador in zip(no.ops, no.comparators):
            direita = avaliar_expressao(comparador, ambiente)
            tipo = type(operador)
            if tipo is ast.Eq:
                resultado = esquerda == direita
            elif tipo is ast.NotEq:
                resultado = esquerda != direita
            elif tipo is ast.Gt:
                resultado = esquerda > direita
            elif tipo is ast.GtE:
                resultado = esquerda >= direita
            elif tipo is ast.Lt:
                resultado = esquerda < direita
            elif tipo is ast.LtE:
                resultado = esquerda <= direita
            elif tipo is ast.In:
                resultado = esquerda in direita
            elif tipo is ast.NotIn:
                resultado = esquerda not in direita
            else:
                return False
            if not resultado:
                return False
            esquerda = direita
        return True
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Name):
        nome = no.func.id
        args = [avaliar_expressao(arg, ambiente) for arg in no.args]
        permitidas = {"len": len, "str": str, "int": int, "float": float,
                      "bool": bool, "abs": abs, "round": round}
        if nome == "print":
            return ("__PRINT__", args)
        if nome in permitidas:
            return permitidas[nome](*args)
    raise ValueError("expressão fora do simulador seguro")


def simular_saida(codigo):
    """Interpreta apenas instruções simples; nunca executa o código do manual."""
    try:
        arvore = ast.parse(codigo)
        ambiente = {}
        saida = []
        passos = [0]

        def executar(bloco):
            for no in bloco:
                passos[0] += 1
                if passos[0] > 300:
                    raise ValueError("limite de simulação")
                if isinstance(no, ast.Assign):
                    valor = avaliar_expressao(no.value, ambiente)
                    for alvo in no.targets:
                        if isinstance(alvo, ast.Name):
                            ambiente[alvo.id] = valor
                elif isinstance(no, ast.AugAssign) and isinstance(no.target, ast.Name):
                    atual = ambiente.get(no.target.id, 0)
                    valor = avaliar_expressao(no.value, ambiente)
                    if isinstance(no.op, ast.Add):
                        ambiente[no.target.id] = atual + valor
                    elif isinstance(no.op, ast.Sub):
                        ambiente[no.target.id] = atual - valor
                    else:
                        raise ValueError("operação não suportada")
                elif isinstance(no, ast.Expr):
                    resultado = avaliar_expressao(no.value, ambiente)
                    if isinstance(resultado, tuple) and resultado[:1] == ("__PRINT__",):
                        saida.append(" ".join(str(v) for v in resultado[1]))
                elif isinstance(no, ast.If):
                    ramo = no.body if avaliar_expressao(no.test, ambiente) else no.orelse
                    executar(ramo)
                elif isinstance(no, ast.For) and isinstance(no.target, ast.Name):
                    sequencia = avaliar_expressao(no.iter, ambiente)
                    for item in sequencia:
                        ambiente[no.target.id] = item
                        executar(no.body)
                elif isinstance(no, ast.Pass):
                    continue
                else:
                    raise ValueError("instrução não suportada")
        executar(arvore.body)
        return "\n".join(saida) if saida else "O exemplo não possui uma saída simples para mostrar."
    except Exception:
        return "Saída não simulada: este exemplo precisa de entrada ou de uma execução interativa."


def exercicio_para(chave, comando):
    exemplos = {
        "if_elif_else": (
            "Se total = 50, qual mensagem será exibida pelo exemplo?",
            "sem desconto",
            "A primeira condição é falsa, a segunda também. O else recebe o restante."
        ),
        "varios_if": (
            "No exemplo, total = 120 e itens = 3. Quantas mensagens aparecem?",
            "duas mensagens",
            "Os dois if são independentes. Cada condição verdadeira executa seu bloco."
        ),
        "variaveis": (
            "Se preco começa em 10 e depois recebe preco + 5, qual será o valor?",
            "15",
            "A expressão da direita é calculada antes de atualizar a variável."
        ),
        "while": (
            "Se n começa em 3 e diminui 1 a cada volta enquanto n > 0, quantas voltas ocorrem?",
            "3 voltas",
            "Os valores usados na condição são 3, 2 e 1. Depois n vale 0."
        ),
        "for": (
            "No exemplo for letra in 'oi', quantas vezes o laço executa?",
            "2 vezes",
            "A variável letra recebe um caractere por volta: o e depois i."
        ),
        "listas": (
            "Depois de frutas = ['uva'] e frutas.append('caqui'), quantos itens existem?",
            "2 itens",
            "append adiciona um item ao final da lista."
        ),
    }
    return exemplos.get(
        chave,
        (f"Explique com suas palavras: {comando.get('serve', chave)}.",
         comando.get("como", "Revise a explicação da aula."),
         f"Dica do manual: {comando.get('erro_comum') or comando.get('como', '')}")
    )


class JanelaAulas:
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

    def _montar(self):
        self.janela = tk.Toplevel(self.master)
        self.janela.title("Zoro | Sala de estudos")
        largura = min(1120, max(980, self.master.winfo_screenwidth() - 60))
        altura = min(820, max(620, self.master.winfo_screenheight() - 80))
        self.janela.geometry(f"{largura}x{altura}")
        self.janela.minsize(min(980, largura), min(620, altura))
        self.janela.configure(bg=FUNDO)
        estilo = ttk.Style(self.janela)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("TProgressbar", troughcolor=PAINEL_CLARO,
                         background=VERDE, bordercolor=PAINEL_CLARO,
                         lightcolor=VERDE, darkcolor=VERDE)
        estilo.configure("TScrollbar", background=PAINEL_CLARO,
                         troughcolor=FUNDO, bordercolor=FUNDO,
                         arrowcolor=TEXTO)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self.janela.columnconfigure(0, weight=1)
        self.janela.rowconfigure(1, weight=1)

        topo = tk.Frame(self.janela, bg=FUNDO, padx=22, pady=16)
        topo.grid(row=0, column=0, sticky="ew")
        tk.Label(topo, text="SALA DE ESTUDOS", bg=FUNDO, fg=VERDE,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w")
        self.titulo = tk.Label(topo, text="", bg=FUNDO, fg=TEXTO,
                               font=FONTE_TITULO)
        self.titulo.pack(anchor="w", pady=(4, 2))
        self.objetivo = tk.Label(topo, text="", bg=FUNDO, fg=SUAVE,
                                 font=FONTE, wraplength=1000, justify="left")
        self.objetivo.pack(anchor="w")
        self.recomendacao_label = tk.Label(
            topo, text="", bg=FUNDO, fg=AMARELO, font=("Segoe UI", 9),
            wraplength=1000, justify="left"
        )
        self.recomendacao_label.pack(anchor="w", pady=(4, 0))
        self.progresso_label = tk.Label(topo, text="", bg=FUNDO, fg=SUAVE,
                                        font=("Segoe UI", 9))
        self.progresso_label.pack(anchor="w", pady=(10, 3))
        self.barra = ttk.Progressbar(topo, maximum=100, mode="determinate")
        self.barra.pack(fill="x")

        corpo = tk.Frame(self.janela, bg=FUNDO)
        corpo.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(corpo, bg=FUNDO, highlightthickness=0)
        rolagem = ttk.Scrollbar(corpo, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=rolagem.set)
        rolagem.grid(row=0, column=1, sticky="ns")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.conteudo = tk.Frame(self.canvas, bg=FUNDO)
        self.janela_conteudo = self.canvas.create_window(
            (0, 0), window=self.conteudo, anchor="nw"
        )
        self.conteudo.bind("<Configure>", self._atualizar_rolagem)
        self.canvas.bind("<Configure>", self._redimensionar_conteudo)
        self.canvas.bind_all("<MouseWheel>", self._rolar)

        lateral = tk.Frame(corpo, bg=PAINEL, width=150, padx=10, pady=12)
        lateral.grid(row=0, column=2, sticky="ns", padx=(12, 0))
        lateral.grid_propagate(False)
        tk.Label(lateral, text="ZORO", bg=PAINEL, fg=VERDE,
                 font=("Segoe UI Semibold", 12)).pack(pady=(4, 8))
        tk.Label(lateral, text="Pense passo a passo.\nNão pule a lógica.",
                 bg=PAINEL, fg=TEXTO, font=("Segoe UI", 10),
                 wraplength=125, justify="center").pack(pady=8)
        self.estado_zoro = tk.Label(lateral, text="THINK", bg=PAINEL_CLARO,
                                    fg=AZUL, font=("Segoe UI Semibold", 10))
        self.estado_zoro.pack(fill="x", pady=8)
        tk.Label(lateral, text="Aula separada do balão.\nO personagem continua\nlivre na área de trabalho.",
                 bg=PAINEL, fg=SUAVE, font=("Segoe UI", 9),
                 wraplength=125, justify="center").pack(pady=8)
        tk.Button(lateral, text="Sessão mista", command=self.mostrar_sessao_mista,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(10, 4))
        tk.Button(lateral, text="Oficina de consertos", command=self.mostrar_oficina,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Meu progresso", command=self.mostrar_progresso,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(16, 4))
        tk.Button(lateral, text="Mapa da trilha", command=self.mostrar_mapa_trilha,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Buscar na base local", command=self.mostrar_busca_local,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(4, 4))
        tk.Button(lateral, text="Referência rápida", command=self.mostrar_referencia_rapida,
                  bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
                  relief="flat", padx=8, pady=7).pack(fill="x", pady=(4, 4))

        rodape = tk.Frame(self.janela, bg=PAINEL, padx=18, pady=12)
        rodape.grid(row=2, column=0, sticky="ew")
        self.botao_anterior = tk.Button(rodape, text="‹ Anterior", command=self.anterior,
            bg=PAINEL_CLARO, fg=TEXTO, activebackground=PAINEL_CLARO,
            relief="flat", padx=16, pady=8)
        self.botao_anterior.pack(side="left")
        self.botao_concluir = tk.Button(rodape, text="Marcar como estudada",
            command=self.concluir, bg="#245d49", fg="white",
            activebackground="#245d49", relief="flat", padx=16, pady=8)
        self.botao_concluir.pack(side="left", padx=10)
        self.botao_proxima = tk.Button(rodape, text="Próxima ›", command=self.proxima,
            bg=VERDE, fg="#102018", activebackground=VERDE,
            relief="flat", padx=16, pady=8)
        self.botao_proxima.pack(side="right")
        self.exibir_aula()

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

    def _texto(self, texto, tamanho=11, cor=TEXTO):
        tk.Label(self.conteudo, text=texto, bg=PAINEL, fg=cor,
                 font=("Segoe UI", tamanho), wraplength=790,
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

    def _linha_a_linha(self, codigo):
        for numero, linha in enumerate(codigo.splitlines(), 1):
            if not linha.strip():
                continue
            texto = f"{numero}.  {linha.strip()}\n    {explicar_linha(linha)}"
            tk.Label(self.conteudo, text=texto, bg=PAINEL, fg=TEXTO,
                     font=FONTE, wraplength=790, justify="left",
                     padx=14, pady=9).pack(fill="x", pady=2)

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
            feedback.configure(
                text="Quase! Sua resposta está próxima, mas ainda falta ajustar um detalhe. "
                     + resultado.explicacao,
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
            feedback.configure(
                text="Ainda não. Revise o exemplo e tente novamente. "
                     + resultado.explicacao,
                fg=AMARELO,
            )
            self.estado_zoro.configure(text="TREINAMENTO", fg=AMARELO)
            self.on_state("training")
        self._atualizar_lista_aulas(chave)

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
        self.estado_zoro.configure(text="PENSANDO", fg=AZUL)
        self.on_state("think")

    def concluir(self):
        nome = self.aulas[self.indice][0]
        self.servico.concluir_leitura(nome)
        self.estado_zoro.configure(text="LEITURA REGISTRADA", fg=VERDE)
        self.on_state("happy")
        self._atualizar_lista_aulas(nome)
        self.exibir_aula()

    def abrir_diagnostico(self, topico_id):
        questoes = list(self.servico.diagnosticar(topico_id))
        if not questoes:
            return
        janela = tk.Toplevel(self.janela)
        janela.title(f"Zoro | Diagnóstico: {topico_id}")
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
                botao.configure(state="disabled")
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
            botao.configure(text="Registrar resposta", state="normal")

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
        fila = list(self.servico.fila_estudo_mista())
        janela = tk.Toplevel(self.janela)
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
                botao.configure(state="disabled")
                feedback.configure(text="As respostas foram registradas no histórico.")
                return
            item = fila[indice["valor"]]
            categoria = item.get("tipo_exercicio", "conceito").title()
            progresso_label.configure(
                text=f"Item {indice['valor'] + 1} de {len(fila)}  |  "
                     f"{item['tipo'].title()} · {categoria}  |  {item['topico_id']}"
            )
            texto_item = f"{categoria} · {item['questao']['enunciado']}"
            enunciado.configure(text=texto_item)
            entrada.delete("1.0", "end")
            if item["questao"].get("tipo_resposta") == "codigo":
                entrada.insert("1.0", item["questao"].get("stub", "# Complete o trecho solicitado.\\n"))
            entrada.grid()
            feedback.configure(text="")
            indice["respondida"] = False
            botao.configure(text="Conferir resposta", state="normal")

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
                        mensagem += "\\nSugestões opcionais: " + " ".join(
                            sugestao["sugestao"] for sugestao in sugestoes[:2]
                        )
                    mensagem += "\\nSe quiser, refatore e tente outra versão."
                feedback.configure(text=mensagem, fg=VERDE if resultado.correta else AMARELO)
                botao.configure(text="Próximo item")
                return
            indice["valor"] += 1
            mostrar_item()

        botao.configure(command=responder)
        if fila:
            mostrar_item()
        else:
            enunciado.configure(text="Não há itens recomendados agora. Continue no seu ritmo.")
            progresso_label.configure(text="Fila vazia")
            entrada.grid_remove()
            botao.configure(state="disabled")
        janela.bind("<Control-Return>", lambda _evento: botao.invoke())
        botao.focus_set()

    def mostrar_oficina(self, desafio_id=None):
        """Abre a oficina guiada do tópico atual ou do desafio selecionado na busca."""
        if not self.aulas:
            return
        from tkinter import messagebox
        topico_id, comando = self.aulas[self.indice]
        try:
            desafios = self.servico.listar_desafios_conserto(topico_id)
        except (KeyError, ValueError, OSError) as erro:
            messagebox.showerror("Oficina", str(erro), parent=self.janela)
            return
        janela = tk.Toplevel(self.janela)
        janela.title("Zoro | Oficina de consertos")
        janela.geometry("860x700")
        janela.minsize(680, 560)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.columnconfigure(0, weight=1)
        janela.rowconfigure(5, weight=1)
        tk.Label(janela, text=f"OFICINA — {comando.get('assunto', topico_id)}",
                 bg=FUNDO, fg=VERDE, font=FONTE_TITULO).grid(row=0, column=0, sticky="w", padx=16, pady=12)
        tk.Label(janela, text="Preveja → execute → leia o erro → indique a linha → formule uma hipótese → corrija uma coisa → teste.",
                 bg=FUNDO, fg=SUAVE, wraplength=820, justify="left").grid(row=1, column=0, sticky="w", padx=16)
        seletor = ttk.Combobox(janela, state="readonly", values=[item['id'] + ' — ' + item['classe_defeito'] for item in desafios])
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
            objetivo.configure(text=item["objetivo"] + "\nClasse: " + item["classe_defeito"] + " | Formato: " + item["formato"])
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
            feedback.configure(text="Teste visível: entrada " + repr(item['testes_visiveis'][0].get('entradas', [])) + " → saída esperada " + repr(item['testes_visiveis'][0]['saida_esperada']) + "\nOs testes ocultos não revelam seus resultados.")
        def testar():
            if not all(campo.get().strip() for campo in (previsao, linha, hipotese)):
                messagebox.showinfo("Método de depuração", "Preencha previsão, linha suspeita e hipótese antes de testar.", parent=janela)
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
            messagebox.showinfo("Dica " + str(nivel), texto, parent=janela)
        def catalogo_erros():
            from .aprendizado.oficina import TAXONOMIA_ERROS
            tela = tk.Toplevel(janela)
            tela.title("Catálogo de erros Python")
            tela.geometry("700x580")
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
                resultados = buscar_recursos(\n                    self.catalogo, termo, escopo.get(),\n                    topico_id=mapa_assuntos.get(assunto.get())\n                )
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

    def mostrar_progresso(self):
        from .aprendizado.painel import montar_dados_painel

        janela = tk.Toplevel(self.janela)
        janela.title("Zoro | Meu progresso")
        janela.geometry("720x700")
        janela.minsize(560, 480)
        janela.configure(bg=FUNDO)
        janela.transient(self.janela)
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        janela.bind("<Escape>", lambda _evento: janela.destroy())
        janela.bind("<Control-r>", lambda _evento: atualizar())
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
            rodape, text="Atualizar", command=lambda: atualizar(),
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
                text=f"Nível demonstrado: {dados['nivel']}   |   "
                     f"Dominados: {dados['dominados']} de {dados['total_topicos']}"
            )

            secao("Resumo por estado")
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

            secao("Próximo tópico recomendado")
            proximo = dados["proximo_topico"]
            texto_proximo = (
                f"{proximo['nome']}  |  Nível {proximo['nivel']}"
                if proximo else "Nenhum novo tópico está liberado no momento."
            )
            tk.Label(
                lista, text=texto_proximo, bg=PAINEL, fg=TEXTO,
                font=FONTE, justify="left", padx=12, pady=10
            ).pack(fill="x")

            secao("Revisões vencidas")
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

            secao("Estimativa gradual por habilidade")
            if not dados["dominio_habilidades"]:
                tk.Label(
                    lista, text="Ainda não há evidências independentes suficientes.",
                    bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8
                ).pack(fill="x")
            else:
                for habilidade, probabilidade in sorted(dados["dominio_habilidades"].items()):
                    tk.Label(
                        lista, text=f"{habilidade}: {probabilidade:.0%} (estimativa, não é domínio oficial)",
                        bg=PAINEL, fg=TEXTO, font=FONTE, padx=12, pady=5
                    ).pack(fill="x")

            constancia = dados["constancia"]
            ultima = (
                constancia["ultima_atividade"].strftime("%d/%m/%Y")
                if constancia["ultima_atividade"] else "ainda sem atividade"
            )
            secao("Constância sem punição")
            tk.Label(
                lista,
                text=f"Dias com atividade registrada: {constancia['dias_estudados']}  |  Última atividade: {ultima}",
                bg=PAINEL, fg=SUAVE, font=FONTE, padx=12, pady=8
            ).pack(fill="x")

            secao("Questões em análise")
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

            secao("Habilidades que precisam de reforço")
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
                             f"{', '.join(dificuldade['habilidades'])}",
                        bg=PAINEL, fg=AMARELO, font=FONTE,
                        padx=12, pady=8, anchor="w", wraplength=620,
                        justify="left"
                    ).pack(fill="x", pady=2)

            secao("Tópicos por estado")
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
                    if topico["estado"] != "dominado":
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

        atualizar()
        botao_atualizar.focus_set()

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
