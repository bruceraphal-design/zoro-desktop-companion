"""Sala de aulas local do Zoro, alimentada pelo manual Python."""
import ast
import json
import re
import tkinter as tk
import unicodedata
from pathlib import Path
from tkinter import ttk, simpledialog

from .persistencia import (
    ler_json as _ler_json_compartilhado,
    salvar_json_atomico as _salvar_json_atomico_compartilhado,
)


from .tema_tk import CORES as _CORES_TEMA, FONTES as _FONTES_TEMA

FUNDO = _CORES_TEMA["fundo"]
PAINEL = _CORES_TEMA["painel"]
PAINEL_CLARO = _CORES_TEMA["painel_claro"]
TEXTO = _CORES_TEMA["texto"]
SUAVE = _CORES_TEMA["secundario"]
VERDE = _CORES_TEMA["verde"]
AZUL = _CORES_TEMA["azul"]
AMARELO = _CORES_TEMA["amarelo"]
FONTE = _FONTES_TEMA["corpo"]
FONTE_TITULO = _FONTES_TEMA["titulo"]
FONTE_CODIGO = _FONTES_TEMA["codigo"]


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



def mapa_visual(comando):
    """Mapa derivado do exemplo do proprio topico; nunca de outro assunto.

    Retorna dict com 'tipo' e 'linhas' tiradas do exemplo_comentado (ou do
    exemplo), ou None quando nao ha exemplo aproveitavel -- nesse caso a
    tela simplesmente nao mostra mapa, em vez de mostrar um generico errado.
    """
    codigo = str(comando.get("exemplo_comentado") or comando.get("exemplo") or "")
    codigo = codigo.replace("\\n", "\n")
    linhas_codigo = [linha.rstrip() for linha in codigo.splitlines()
                     if linha.strip() and not linha.strip().startswith("#")]
    if not linhas_codigo:
        return None
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        return {"tipo": "fluxo", "linhas": linhas_codigo[:3]}

    def trecho(no):
        return ast.get_source_segment(codigo, no) or ""

    # Decisao e repeticao mandam no mapa, mesmo com atribuicao antes delas.
    ordenados = sorted(arvore.body, key=lambda no: 0 if isinstance(
        no, (ast.If, ast.While, ast.For)) else 1)
    for no in ordenados:
        if isinstance(no, ast.If):
            ramos = []
            atual = no
            while isinstance(atual, ast.If):
                prefixo = "Se " if not ramos else "Senão, se "
                ramos.append((prefixo + trecho(atual.test),
                              trecho(atual.body[0]) if atual.body else ""))
                atual = atual.orelse[0] if len(atual.orelse) == 1 and isinstance(atual.orelse[0], ast.If) else None
            # else final da cadeia
            ultimo = no
            while len(ultimo.orelse) == 1 and isinstance(ultimo.orelse[0], ast.If):
                ultimo = ultimo.orelse[0]
            if ultimo.orelse:
                ramos.append(("Senão", trecho(ultimo.orelse[0])))
            return {"tipo": "decisao", "ramos": ramos}
        if isinstance(no, (ast.While, ast.For)):
            cabecalho = linhas_codigo[[i for i, l in enumerate(linhas_codigo)
                                       if l.strip().endswith(":")][0]] if any(
                l.strip().endswith(":") for l in linhas_codigo) else linhas_codigo[0]
            corpo = [trecho(item) for item in no.body][:2]
            return {"tipo": "repeticao", "cabecalho": cabecalho.strip(), "corpo": corpo}
        if isinstance(no, ast.Assign) and isinstance(no.value, (ast.List, ast.Tuple)):
            itens = [trecho(item) for item in no.value.elts][:4]
            nome = trecho(no.targets[0])
            return {"tipo": "colecao", "nome": nome, "itens": itens}
        if isinstance(no, ast.Assign):
            return {"tipo": "variavel", "nome": trecho(no.targets[0]),
                    "valor": trecho(no.value)}
    return {"tipo": "fluxo", "linhas": linhas_codigo[:3]}


ESTADOS_JORNADA = {
    "nao_iniciado": "aula nova",
    "estudando": "estudando",
    "estudado": "estudada",
    "praticando": "praticando",
    "dominado": "dominada",
}


def texto_jornada(posicao, total, estado, concluidas):
    """Uma linha so: onde ele esta na jornada, sem empilhar numeros."""
    rotulo = ESTADOS_JORNADA.get(estado, str(estado).replace("_", " "))
    rotulo_concluidas = "aula concluída" if concluidas == 1 else "aulas concluídas"
    return f"Você está na aula {posicao} de {total} · {rotulo} · {concluidas} {rotulo_concluidas}"


def titulo_topico(catalogo, topico_id):
    """Nome claro da aula, nunca o id interno."""
    item = catalogo.get(topico_id) or {}
    return str(item.get("titulo") or topico_id.replace("_", " ").title())


def mensagem_feedback(status, tipo, explicacao="", enunciado=""):
    """Feedback imediato e claro: certo, quase ou errado, com a forma correta."""
    explicacao = str(explicacao or "").strip()
    if status == "correta":
        base = "✅ Certo!"
    elif status == "quase":
        base = "🟡 Quase! Falta um detalhe."
        if tipo == "saida":
            base += (" Confira maiúsculas e minúsculas: escreva exatamente como "
                     "aparece na tela, sem aspas. Exemplo de forma: Oi Zoro.")
    elif status == "assistida":
        base = ("Tentativa registrada para estudo. Ela ainda não conta como "
                "domínio: tente outra parecida depois.")
        if tipo == "saida":
            base += (" Forma certa da resposta: só o que aparece na tela, "
                     "com maiúsculas e minúsculas iguais, sem aspas e sem "
                     "o comando print. Exemplo de forma: Oi Zoro.")
    elif status == "guiada":
        base = ("Reflexão registrada. Pergunta guiada não conta como "
                "domínio: o próximo exercício confirma o que você entendeu.")
    else:
        base = "🔴 Ainda não."
        if tipo == "saida":
            base += (" Escreva só o que aparece na tela, sem aspas e sem o "
                     "comando print. Exemplo de forma: Oi Zoro.")
        elif tipo == "codigo":
            base += " Compare com o exemplo da aula, linha por linha."
        elif tipo == "numero":
            base += " Confira a conta passo a passo."
    texto = (base + " " + explicacao).strip()
    if tipo == "saida" and enunciado:
        # So rotula como codigo quando o enunciado e exatamente
        # "O que <codigo> exibe?"; nos demais, omite em vez de
        # apresentar a pergunta em linguagem natural como codigo.
        achado = re.fullmatch(r"O que (.+) exibe\?", str(enunciado).strip())
        if achado:
            texto += f"\nCódigo da questão: {achado.group(1)}"
    return texto


ROTULOS_CATEGORIA = {
    "conceito": "Conceito",
    "pratica": "Prática",
    "revisao": "Revisão",
    "pratica_dominado": "Prática de assunto dominado",
    "diagnostico": "Diagnóstico",
}

ROTULOS_TIPO_RECURSO = {
    "topico": "Aula",
    "exercicio": "Exercício",
    "erro": "Erro",
    "oficina": "Oficina de consertos",
}


def rotulo_categoria(valor):
    """Nome claro da categoria, nunca o id interno cru."""
    chave = str(valor or "conceito").strip().lower()
    return ROTULOS_CATEGORIA.get(chave, chave.replace("_", " ").capitalize())


def rotulo_tipo_recurso(valor):
    chave = str(valor or "").strip().lower()
    return ROTULOS_TIPO_RECURSO.get(chave, chave.replace("_", " ").capitalize())


def rotulo_item_salvo(catalogo, tipo, recurso_id):
    """Rótulo legível de favorito/recente: título da aula, sem 'tipo:id'."""
    if tipo == "topico" and recurso_id in (catalogo or {}):
        return f"Aula: {titulo_topico(catalogo, recurso_id)}"
    nome = str(recurso_id or "").replace("_", " ").strip()
    return f"{rotulo_tipo_recurso(tipo)}: {nome}"


def unidades_rolagem(evento):
    """Unidades de rolagem p/ roda do mouse (Windows, trackpad e Linux)."""
    delta = getattr(evento, "delta", 0) or 0
    if delta:
        passos = max(1, abs(int(delta)) // 120)
        return -passos if delta > 0 else passos
    numero = getattr(evento, "num", None)
    if numero == 4:
        return -1
    if numero == 5:
        return 1
    return 0


def _sem_resposta(texto, exercicio):
    """Apaga a resposta esperada (e variantes) de um texto de dica.

    Exercicio de recordacao nao pode receber a resposta na 3a dica so
    porque o erro comum da aula menciona a palavra certa (break, elif...).
    """
    resultado = str(texto or "")
    respostas = [exercicio.get("resposta_esperada")]
    aceitas = exercicio.get("respostas_aceitas") or []
    if isinstance(aceitas, list):
        respostas.extend(aceitas)
    for resposta in respostas:
        resposta = str(resposta or "").strip()
        if not resposta:
            continue
        # "set()" tambem vaza como "set" solto no texto da dica.
        if resposta.endswith("()"):
            resultado = re.sub(
                r"(?<!\w)" + re.escape(resposta[:-2]) + r"(?!\w)",
                "____", resultado, flags=re.IGNORECASE,
            )
        palavras = re.findall(r"[\wÀ-ÿ]+", resposta)
        if palavras:
            # Variantes como "dois-pontos" tambem podem aparecer como
            # "dois pontos" na dica: normalize os separadores entre palavras.
            partes = []
            for palavra in palavras:
                partes.append("".join(
                    "[%s%s]" % (re.escape(letra), re.escape(
                        "".join(c for c in unicodedata.normalize("NFKD", letra)
                                if not unicodedata.combining(c))))
                    if unicodedata.normalize("NFKD", letra) != letra
                    else re.escape(letra)
                    for letra in palavra
                ))
            padrao = r"[\W_]+".join(partes)
            resultado = re.sub(
                r"(?<!\w)" + padrao + r"(?!\w)",
                "____", resultado, flags=re.IGNORECASE,
            )
        else:
            # Tambem cobre respostas simbolicas curtas, como "#" e "==".
            resultado = re.sub(
                re.escape(resposta), "____", resultado, flags=re.IGNORECASE,
            )
    return resultado


def gerar_dicas(comando, exercicio):
    """Tres dicas em camadas que orientam sem entregar a resposta.

    O catalogo nao tem campo de dicas: a tela gera. Nenhuma dica pode
    conter a resposta esperada, e a habilidade aparece em portugues
    legivel, nunca como id interno com sublinhado.
    """
    comando = comando or {}
    exercicio = exercicio or {}
    objetivo = _sem_resposta(
        comando.get("objetivo") or comando.get("serve") or "", exercicio
    ).strip()
    dica1 = (
        f"Volte ao objetivo da aula: {objetivo}" if objetivo
        else "Releia o conceito da aula com calma, um trecho de cada vez."
    )
    habilidade = _sem_resposta(
        str(exercicio.get("habilidade") or "").replace("_", " "), exercicio
    ).strip()
    dica2 = (
        f"Procure no exemplo comentado a parte de {habilidade} e compare "
        "com o que a pergunta pede, sem copiar."
        if habilidade and "____" not in habilidade
        else "Compare o exemplo comentado com a pergunta: o que muda de um "
             "para o outro?"
    )
    erro = _sem_resposta(comando.get("erro_comum") or "", exercicio).strip()
    dica3 = (
        f"Cuidado com o erro comum desta aula: {erro}" if erro
        else "Confira sua resposta parte por parte antes de conferir de novo."
    )
    return [dica1, dica2, dica3]
