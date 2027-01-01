"""Oficina de Consertos: desafios reproduziveis e execucao restrita."""
import ast
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import dataclass


BUILTINS_PERMITIDOS = {
    "print", "input", "range", "len", "int", "float", "str", "bool",
    "list", "dict", "tuple", "set", "sum", "min", "max", "abs",
    "round", "enumerate", "zip", "sorted", "reversed",
}
METODOS_PERMITIDOS = {
    "append", "extend", "insert", "remove", "pop", "clear", "copy",
    "count", "index", "sort", "reverse", "get", "keys", "values",
    "items", "lower", "upper", "strip", "lstrip", "rstrip", "split",
    "join", "replace", "startswith", "endswith", "find",
}
_NOS_PERMITIDOS = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.If, ast.For,
    ast.While, ast.Break, ast.Continue, ast.Pass, ast.Name, ast.Load,
    ast.Store, ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set,
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Call, ast.keyword,
    ast.Subscript, ast.Slice, ast.Attribute, ast.FunctionDef, ast.arguments,
    ast.arg, ast.Return, ast.IfExp, ast.ListComp, ast.comprehension,
    ast.JoinedStr, ast.FormattedValue, ast.Add, ast.Sub, ast.Mult, ast.Div,
    ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd, ast.Not, ast.And,
    ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In,
    ast.NotIn, ast.Is, ast.IsNot,
)

_RUNNER = r"""
import json, sys, traceback
payload = json.loads(sys.stdin.read())
entrada = iter(payload.get("entradas", []))
saida = []
rastreio = []
def entrada_segura(prompt=""):
    try:
        return str(next(entrada))
    except StopIteration:
        return ""
def saida_segura(*valores, sep=" ", end="\n"):
    saida.append(sep.join(str(v) for v in valores) + end)
def rastrear(frame, evento, argumento):
    if evento == "line" and frame.f_code.co_filename == "<desafio>":
        visiveis = {}
        for nome, valor in frame.f_locals.items():
            if not nome.startswith("_") and nome != "__builtins__":
                try:
                    texto = repr(valor)
                except Exception:
                    texto = "<valor>"
                visiveis[nome] = texto[:120]
        if len(rastreio) < 100:
            rastreio.append({"linha": frame.f_lineno, "variaveis": visiveis})
    return rastrear
permitidos = {
    "print": saida_segura, "input": entrada_segura,
    "range": range, "len": len, "int": int, "float": float,
    "str": str, "bool": bool, "list": list, "dict": dict,
    "tuple": tuple, "set": set, "sum": sum, "min": min,
    "max": max, "abs": abs, "round": round,
    "enumerate": enumerate, "zip": zip, "sorted": sorted,
    "reversed": reversed, "True": True, "False": False, "None": None,
}
namespace = {"__builtins__": permitidos}
try:
    codigo = compile(payload["codigo"], "<desafio>", "exec")
    sys.settrace(rastrear)
    exec(codigo, namespace, namespace)
    sys.settrace(None)
    resultado = {"ok": True, "saida": "".join(saida), "erro": "", "rastreio": rastreio}
except BaseException as erro:
    sys.settrace(None)
    resultado = {
        "ok": False, "saida": "".join(saida),
        "erro": type(erro).__name__ + ": " + str(erro),
        "traceback": traceback.format_exc(limit=3),
        "rastreio": rastreio,
    }
sys.stdout.write(json.dumps(resultado, ensure_ascii=False))
"""


class CodigoDesafioInvalido(ValueError):
    """Codigo fora do subconjunto seguro aceito pela oficina."""


@dataclass(frozen=True)
class ResultadoExecucao:
    ok: bool
    saida: str
    erro: str
    traceback: str
    rastreio: tuple


def validar_codigo_restrito(codigo):
    if not isinstance(codigo, str) or not codigo.strip() or len(codigo) > 10000:
        raise CodigoDesafioInvalido("O código precisa ter conteúdo e até 10.000 caracteres.")
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        raise
    nos = list(ast.walk(arvore))
    if len(nos) > 500:
        raise CodigoDesafioInvalido("O código excedeu o limite de 500 elementos.")
    for no in nos:
        if not isinstance(no, _NOS_PERMITIDOS):
            raise CodigoDesafioInvalido(
                f"Instrução não permitida na oficina: {type(no).__name__}."
            )
        if isinstance(no, ast.Name):
            if no.id.startswith("__"):
                raise CodigoDesafioInvalido("Nomes especiais não são permitidos.")
            if isinstance(no.ctx, ast.Load) and no.id not in BUILTINS_PERMITIDOS:
                # Variáveis locais são permitidas; builtins não listados não são.
                if no.id in {"open", "eval", "exec", "compile", "globals", "locals",
                             "getattr", "setattr", "delattr", "__import__"}:
                    raise CodigoDesafioInvalido(f"Recurso não permitido: {no.id}.")
        if isinstance(no, ast.Attribute):
            if no.attr.startswith("__") or no.attr not in METODOS_PERMITIDOS:
                raise CodigoDesafioInvalido("Acesso a atributo não permitido.")
        if isinstance(no, ast.Call):
            if isinstance(no.func, ast.Name):
                if no.func.id not in BUILTINS_PERMITIDOS:
                    raise CodigoDesafioInvalido(f"Função não permitida: {no.func.id}.")
            elif isinstance(no.func, ast.Attribute):
                if no.func.attr not in METODOS_PERMITIDOS:
                    raise CodigoDesafioInvalido("Método não permitido.")
            else:
                raise CodigoDesafioInvalido("Forma de chamada não permitida.")
    return arvore


def _limites_posix():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
        memoria = 160 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memoria, memoria))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
    except (ImportError, OSError, ValueError):
        pass


def executar_codigo_isolado(codigo, entradas=(), timeout=1.0):
    """Executa apenas o subconjunto validado em processo temporario e limitado."""
    validar_codigo_restrito(codigo)
    if not isinstance(entradas, (list, tuple)) or len(entradas) > 50:
        raise ValueError("Entradas de teste inválidas.")
    limite = max(0.1, min(float(timeout), 2.0))
    with tempfile.TemporaryDirectory(prefix="zoro-oficina-") as pasta:
        ambiente = {"PYTHONIOENCODING": "utf-8", "PYTHONNOUSERSITE": "1"}
        try:
            processo = subprocess.run(
                [sys.executable, "-I", "-S", "-c", _RUNNER],
                input=json.dumps({"codigo": codigo, "entradas": list(entradas)}, ensure_ascii=False),
                text=True, encoding="utf-8", errors="replace",
                capture_output=True, timeout=limite, cwd=pasta, env=ambiente,
                preexec_fn=_limites_posix if os.name == "posix" else None,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return ResultadoExecucao(False, "", "TimeoutError: limite de execução excedido.",
                                      "O programa ultrapassou o tempo permitido.", ())
        try:
            dados = json.loads(processo.stdout)
        except (json.JSONDecodeError, TypeError):
            return ResultadoExecucao(False, "", "ProcessError: não foi possível ler o resultado.",
                                     processo.stderr[:2000], ())
    return ResultadoExecucao(
        bool(dados.get("ok")) and processo.returncode == 0,
        str(dados.get("saida", ""))[:10000],
        str(dados.get("erro", ""))[:2000],
        str(dados.get("traceback", ""))[:4000],
        tuple(dados.get("rastreio", ())),
    )


def _casos(entradas, esperado):
    return [{"entradas": entradas, "saida_esperada": esperado}]


def _modelos(indice):
    modelos = (
        {
            "id": "limite_inclusivo", "tipo": "logica",
            "formato": "achar_linha",
            "objetivo": "Corrija a condição para que a idade mínima também seja aceita.",
            "referencia": 'idade = int(input())\nif idade >= 18:\n    print("pode")\nelse:\n    print("nao pode")',
            "defeituoso": 'idade = int(input())\nif idade > 18:\n    print("pode")\nelse:\n    print("nao pode")',
            "testes_visiveis": _casos(["18"], "pode"),
            "testes_ocultos": _casos(["17"], "nao pode") + _casos(["21"], "pode"),
            "dicas": ["Compare o operador da condição com a palavra 'mínima'.",
                      "O caso de fronteira é exatamente 18.",
                      "Troque > por >=; não altere o restante."],
            "explicacao": "A regra aceita idade igual ou superior a 18. O operador > exclui o próprio limite; >= inclui.",
        },
        {
            "id": "acumulador_reiniciado", "tipo": "logica",
            "formato": "parsons",
            "objetivo": "Faça o total somar todos os serviços, não apenas o último.",
            "referencia": 'total = 0\nfor preco in [int(input()), int(input()), int(input())]:\n    total += preco\nprint(total)',
            "defeituoso": 'for preco in [int(input()), int(input()), int(input())]:\n    total = 0\n    total += preco\nprint(total)',
            "testes_visiveis": _casos(["10", "20", "30"], "60"),
            "testes_ocultos": _casos(["5", "7", "8"], "20"),
            "dicas": ["Observe onde o total é inicializado.",
                      "A inicialização deve acontecer antes da repetição.",
                      "Mova total = 0 para antes do for."],
            "explicacao": "O acumulador precisa nascer antes do laço. Se for zerado em cada volta, os valores anteriores são perdidos.",
        },
        {
            "id": "dois_pontos", "tipo": "sintaxe",
            "formato": "completar_conserto",
            "objetivo": "Corrija a sintaxe para que a condição abra o bloco.",
            "referencia": 'quantidade = int(input())\nif quantidade > 0:\n    print("pedido")\nelse:\n    print("vazio")',
            "defeituoso": 'quantidade = int(input())\nif quantidade > 0\n    print("pedido")\nelse:\n    print("vazio")',
            "testes_visiveis": _casos(["2"], "pedido"),
            "testes_ocultos": _casos(["0"], "vazio") + _casos(["-1"], "vazio"),
            "dicas": ["Leia a mensagem de SyntaxError e observe a linha indicada.",
                      "A condição precisa terminar antes do bloco indentado.",
                      "Adicione : no final da linha do if."],
            "explicacao": "Em Python, if e outras estruturas que abrem bloco terminam com dois-pontos.",
        },
        {
            "id": "conversao_tipo", "tipo": "execucao",
            "formato": "consertar_codigo",
            "objetivo": "Corrija a conversão para que o pedido seja calculado com uma quantidade válida.",
            "referencia": 'quantidade = int(input())\npreco = 12\nprint(quantidade * preco)',
            "defeituoso": 'quantidade = int("dois")\npreco = 12\nprint(quantidade * preco)',
            "testes_visiveis": _casos(["2"], "24"),
            "testes_ocultos": _casos(["3"], "36") + _casos(["5"], "60"),
            "dicas": ["ValueError indica que o texto não virou número.",
                      "A quantidade deve vir da entrada do teste.",
                      "Use int(input()) no lugar de int('dois')."],
            "explicacao": "int só converte textos que representam inteiros. A entrada do usuário deve ser convertida no momento certo.",
        },
    )
    return modelos[indice % len(modelos)]


def construir_desafios(catalogo, topico_id):
    if not isinstance(catalogo, dict) or topico_id not in catalogo:
        raise KeyError(f"Tópico desconhecido: {topico_id}")
    comando = catalogo[topico_id]
    nivel = comando.get("nivel", 1)
    desafios = []
    # Alterna as classes de defeito ao longo do catálogo; cada tópico recebe dois desafios.
    base = list(catalogo).index(topico_id)
    for posicao in range(2):
        modelo = _modelos((base + posicao) % 4)
        desafios.append({
            "id": f"{topico_id}_conserto_{posicao + 1:02d}",
            "topico_id": topico_id,
            "topico_nome": str(comando.get("assunto") or topico_id),
            "nivel": nivel,
            "habilidade": f"depuracao_{topico_id}",
            "classe_defeito": modelo["tipo"],
            "formato": modelo["formato"],
            "objetivo": modelo["objetivo"],
            "codigo_defeituoso": modelo["defeituoso"],
            "codigo_referencia": modelo["referencia"],
            "pecas_parsons": (
                list(reversed(modelo["referencia"].splitlines()))
                if modelo["formato"] == "parsons" else []
            ),
            "testes_visiveis": modelo["testes_visiveis"],
            "testes_ocultos": modelo["testes_ocultos"],
            "dicas": modelo["dicas"],
            "explicacao": modelo["explicacao"],
        })
    return tuple(desafios)


def gerar_variantes_do_catalogo(catalogo, topico_id):
    """Cria mutantes apenas de exemplos comentados que executam e produzem saida."""
    if topico_id not in catalogo:
        raise KeyError(f"Tópico desconhecido: {topico_id}")
    comando = catalogo[topico_id]
    codigo = comando.get("exemplo_comentado", "")
    if not isinstance(codigo, str) or not codigo.strip():
        return ()
    try:
        arvore = validar_codigo_restrito(codigo)
    except (CodigoDesafioInvalido, SyntaxError):
        return ()
    quantidade_entradas = sum(
        1 for no in ast.walk(arvore)
        if isinstance(no, ast.Call) and isinstance(no.func, ast.Name)
        and no.func.id == "input"
    )
    if quantidade_entradas == 0:
        return ()
    casos = []
    for valor in ("0", "1", "2", "3", "10", "18", "20"):
        entradas = [valor] * quantidade_entradas
        try:
            execucao = executar_codigo_isolado(codigo, entradas)
        except (CodigoDesafioInvalido, SyntaxError, ValueError):
            continue
        if execucao.ok and execucao.saida.strip():
            caso = {"entradas": entradas, "saida_esperada": execucao.saida.strip()}
            if caso not in casos:
                casos.append(caso)
    if len(casos) < 2:
        return ()
    return gerar_variantes(
        codigo, topico_id, f"depuracao_{topico_id}", casos
    )


_CACHE_VALIDACAO_DESAFIOS = {}


def validar_desafio(desafio):
    obrigatorios = {
        "id", "topico_id", "habilidade", "classe_defeito", "formato",
        "objetivo", "codigo_defeituoso", "codigo_referencia",
        "testes_visiveis", "testes_ocultos", "dicas", "explicacao",
    }
    if not isinstance(desafio, dict) or not obrigatorios.issubset(desafio):
        raise ValueError("Desafio incompleto.")
    if desafio["classe_defeito"] not in {"sintaxe", "execucao", "logica"}:
        raise ValueError("Classe de defeito inválida.")
    if desafio["formato"] not in {
        "consertar_codigo", "parsons", "achar_linha", "prever_erro",
        "completar_conserto",
    }:
        raise ValueError("Formato de desafio inválido.")
    for campo in ("id", "topico_id", "habilidade", "objetivo",
                  "codigo_defeituoso", "codigo_referencia", "explicacao"):
        if not isinstance(desafio[campo], str) or not desafio[campo].strip():
            raise ValueError(f"Campo textual inválido: {campo}.")
    if not isinstance(desafio["dicas"], list) or len(desafio["dicas"]) != 3:
        raise ValueError("Cada desafio precisa de exatamente três dicas.")
    visiveis = desafio["testes_visiveis"]
    ocultos = desafio["testes_ocultos"]
    if not isinstance(visiveis, list) or not visiveis or not isinstance(ocultos, list) or not ocultos:
        raise ValueError("Cada desafio precisa de testes visíveis e ocultos.")
    for caso in visiveis + ocultos:
        if (
            not isinstance(caso, dict)
            or not isinstance(caso.get("entradas", []), (list, tuple))
            or not isinstance(caso.get("saida_esperada"), str)
        ):
            raise ValueError("Caso de teste precisa de entradas e saída esperada textual.")
    if any(caso in visiveis for caso in ocultos):
        raise ValueError("Os testes ocultos precisam acrescentar casos distintos.")
    if desafio["formato"] == "parsons" and not desafio.get("pecas_parsons"):
        raise ValueError("Desafio Parsons precisa de linhas para reordenar.")
    chave_cache = (
        desafio["codigo_defeituoso"],
        desafio["codigo_referencia"],
        json.dumps(visiveis + ocultos, sort_keys=True, ensure_ascii=False),
    )
    if chave_cache in _CACHE_VALIDACAO_DESAFIOS:
        if not _CACHE_VALIDACAO_DESAFIOS[chave_cache]:
            raise ValueError("Desafio não reproduz: defeito precisa falhar e referência passar.")
        return True
    referencia_passou = all(
        _executar_caso(desafio["codigo_referencia"], caso)
        for caso in visiveis + ocultos
    )
    defeituoso_falhou = any(
        not _executar_caso(desafio["codigo_defeituoso"], caso)
        for caso in visiveis + ocultos
    )
    valido = referencia_passou and defeituoso_falhou
    _CACHE_VALIDACAO_DESAFIOS[chave_cache] = valido
    if not valido:
        raise ValueError("Desafio não reproduz: defeito precisa falhar e referência passar.")
    return True


def _executar_caso(codigo, caso):
    try:
        resultado = executar_codigo_isolado(codigo, caso.get("entradas", ()))
    except (CodigoDesafioInvalido, SyntaxError, ValueError):
        return False
    return resultado.ok and resultado.saida.strip() == str(caso["saida_esperada"]).strip()


def testar_conserto(desafio, codigo_aluno):
    """Executa todos os testes sem revelar as saídas esperadas dos testes ocultos."""
    casos = desafio["testes_visiveis"] + desafio["testes_ocultos"]
    try:
        validar_codigo_restrito(codigo_aluno)
    except SyntaxError as erro:
        return {
            "correto": False, "testes_passaram": 0, "total_testes": len(casos),
            "testes_visiveis": len(desafio["testes_visiveis"]),
            "erro": traduzir_erro(f"SyntaxError: {erro.msg}"),
            "rastreio": (),
        }
    except CodigoDesafioInvalido as erro:
        return {
            "correto": False, "testes_passaram": 0, "total_testes": len(casos),
            "testes_visiveis": len(desafio["testes_visiveis"]),
            "erro": {
                "nome": "Código fora do limite seguro",
                "significado": str(erro),
                "causas": ["A oficina aceita somente um subconjunto didático de Python."],
                "primeiro_passo": "Remova imports, acesso a arquivos, atributos especiais e funções não permitidas.",
            },
            "rastreio": (),
        }
    resultados = []
    for caso in casos:
        try:
            execucao = executar_codigo_isolado(codigo_aluno, caso.get("entradas", ()))
            passou = execucao.ok and execucao.saida.strip() == str(caso["saida_esperada"]).strip()
        except (CodigoDesafioInvalido, SyntaxError, ValueError) as erro:
            execucao = ResultadoExecucao(False, "", f"{type(erro).__name__}: {erro}", "", ())
            passou = False
        resultados.append((passou, execucao))
    primeiro_erro = next((item.erro or item.traceback for passou, item in resultados if not passou), "")
    return {
        "correto": all(passou for passou, _ in resultados),
        "testes_passaram": sum(passou for passou, _ in resultados),
        "total_testes": len(resultados),
        "testes_visiveis": len(desafio["testes_visiveis"]),
        "erro": traduzir_erro(primeiro_erro) if primeiro_erro else "",
        "rastreio": next((item.rastreio for passou, item in resultados if not passou and item.rastreio), ()),
    }


def traduzir_erro(mensagem):
    texto = str(mensagem or "")
    nome = texto.split(":", 1)[0].strip()
    return TAXONOMIA_ERROS.get(nome, {
        "nome": nome or "Erro de execução",
        "significado": texto or "O programa não produziu o resultado esperado.",
        "causas": ["Confira a linha indicada e os valores usados nela."],
        "primeiro_passo": "Leia a última linha da mensagem e depois confira a linha apontada.",
    })


def rastrear_codigo(codigo, entradas=()):
    """Tabela leve de linha e valores observados durante uma execução."""
    resultado = executar_codigo_isolado(codigo, entradas)
    return resultado.rastreio


def gerar_variantes(codigo_referencia, topico_id, habilidade, testes):
    """Gera mutantes simples; só devolve variantes cujo defeito é reproduzido."""
    if not isinstance(testes, (list, tuple)) or len(testes) < 2:
        return ()
    operadores = (
        (">=", ">", "limite_inclusivo"),
        (" and ", " or ", "condicao_logica"),
        (" + 1", " - 1", "incremento"),
        ("range(3)", "range(2)", "limite_range"),
        ("==", "!=", "comparacao"),
    )
    variantes = []
    for original, alterado, nome in operadores:
        if original not in codigo_referencia:
            continue
        defeituoso = codigo_referencia.replace(original, alterado, 1)
        desafio = {
            "id": f"{topico_id}_mutacao_{nome}",
            "topico_id": topico_id,
            "habilidade": habilidade,
            "classe_defeito": "logica",
            "formato": "consertar_codigo",
            "objetivo": f"Encontre e corrija o defeito: {nome.replace('_', ' ')}.",
            "codigo_defeituoso": defeituoso,
            "codigo_referencia": codigo_referencia,
            "testes_visiveis": [testes[0]],
            "testes_ocultos": list(testes[1:]),
            "dicas": ["Compare a condição ou operação com o objetivo.",
                      "Use os casos de teste para localizar a diferença.",
                      "Altere somente o operador incorreto."],
            "explicacao": "A mutação alterou uma operação; os testes demonstram o comportamento incorreto.",
        }
        try:
            if validar_desafio(desafio):
                variantes.append(desafio)
        except (ValueError, SyntaxError, CodigoDesafioInvalido):
            continue
    return tuple(variantes)


TAXONOMIA_ERROS = {
    "SyntaxError": {"nome": "Erro de sintaxe", "significado": "O Python não conseguiu interpretar a escrita do código.", "causas": ["Dois-pontos, parênteses ou aspas ausentes.", "Operador ou palavra-chave fora de lugar."], "primeiro_passo": "Leia a última linha do traceback e confira a linha indicada e a anterior."},
    "IndentationError": {"nome": "Erro de indentação", "significado": "O bloco não está alinhado como o Python espera.", "causas": ["Espaços inconsistentes.", "Linha do bloco fora do nível correto."], "primeiro_passo": "Compare o recuo da linha com as outras linhas do mesmo bloco."},
    "NameError": {"nome": "Nome não definido", "significado": "O programa usou uma variável ou função que não existe naquele ponto.", "causas": ["Nome digitado diferente.", "Variável usada antes de receber valor."], "primeiro_passo": "Confira a grafia e onde o nome foi criado."},
    "TypeError": {"nome": "Tipo incompatível", "significado": "A operação não aceita aquele tipo de dado.", "causas": ["Somar texto com número.", "Chamar uma função com argumento incompatível."], "primeiro_passo": "Use type() para conferir os tipos envolvidos."},
    "ValueError": {"nome": "Valor inválido", "significado": "O tipo é aceito, mas o conteúdo não representa um valor válido.", "causas": ["Converter 'abc' para int.", "Entrada fora do formato esperado."], "primeiro_passo": "Confira o conteúdo antes de converter."},
    "IndexError": {"nome": "Índice fora da lista", "significado": "O índice pedido não existe na sequência.", "causas": ["Usar posição igual ao tamanho.", "Lista vazia."], "primeiro_passo": "Confira len(lista) e lembre que o primeiro índice é zero."},
    "KeyError": {"nome": "Chave inexistente", "significado": "A chave solicitada não existe no dicionário.", "causas": ["Chave digitada diferente.", "Dado ainda não cadastrado."], "primeiro_passo": "Confira as chaves disponíveis ou use get() quando fizer sentido."},
    "AttributeError": {"nome": "Atributo inexistente", "significado": "O objeto não possui o método ou atributo chamado.", "causas": ["Confundir métodos de tipos diferentes.", "Nome de método digitado errado."], "primeiro_passo": "Confira o tipo do objeto e o nome do método."},
    "ZeroDivisionError": {"nome": "Divisão por zero", "significado": "O divisor vale zero.", "causas": ["Quantidade vazia usada como divisor.", "Falta de validação."], "primeiro_passo": "Valide o divisor antes da operação."},
    "ModuleNotFoundError": {"nome": "Módulo não encontrado", "significado": "O Python não encontrou o módulo importado.", "causas": ["Pacote não instalado.", "Nome do módulo incorreto ou ambiente errado."], "primeiro_passo": "Confira o nome do pacote e o ambiente Python ativo."},
    "RecursionError": {"nome": "Recursão excessiva", "significado": "A função chamou a si mesma sem terminar a tempo.", "causas": ["Caso-base ausente.", "Caso-base nunca alcançado."], "primeiro_passo": "Verifique se cada chamada aproxima a função do caso-base."},
    "igualdade": {"nome": "Atribuição no lugar de comparação", "significado": "Foi usado = onde a condição precisava comparar com ==.", "causas": ["Confundir atribuição e comparação."], "primeiro_passo": "Em condições, confira se a intenção é comparar valores."},
    "acumulador": {"nome": "Acumulador reiniciado", "significado": "O total foi zerado dentro do laço e perdeu os valores anteriores.", "causas": ["Inicialização dentro do for ou while."], "primeiro_passo": "Inicialize o total antes da repetição."},
    "range": {"nome": "Limite de repetição incorreto", "significado": "O range não incluiu ou ultrapassou a quantidade pretendida.", "causas": ["Esquecer que o limite final não entra."], "primeiro_passo": "Liste os valores produzidos pelo range antes de alterar o código."},
    "alias_lista": {"nome": "Duas variáveis apontam para a mesma lista", "significado": "Atribuir uma lista a outra variável não cria uma cópia.", "causas": ["Usar segunda = primeira e alterar uma delas."], "primeiro_passo": "Use copy() quando precisar de uma cópia independente."},
    "retorno_none": {"nome": "Função devolveu None", "significado": "A função terminou sem executar return com um valor.", "causas": ["Confundir print com return.", "Esquecer return em um caminho."], "primeiro_passo": "Confira todos os caminhos da função e diferencie mostrar de devolver."},
    "mutavel_padrao": {"nome": "Valor mutável como padrão", "significado": "Uma lista ou dicionário padrão pode ser compartilhado entre chamadas.", "causas": ["Usar [] ou {} diretamente no parâmetro."], "primeiro_passo": "Use None como padrão e crie o objeto dentro da função."},
}
