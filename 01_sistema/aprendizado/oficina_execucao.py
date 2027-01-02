"""Execucao restrita da Oficina: subconjunto didatico em subprocesso.

Recursos reais (import de modulos didaticos, morsa, match, try,
lambda, classes, open/with confinado a pasta temporaria, json) sao
permitidos por lista fechada; sistema, rede e dunder ficam fora.
"""
import ast
import json
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import dataclass

from .oficina_windows import executar_com_limite_windows


BUILTINS_PERMITIDOS = {
    "print", "input", "open", "range", "len", "type", "int", "float", "str",
    "bool", "list", "dict", "tuple", "set", "sum", "min", "max", "abs",
    "round", "enumerate", "zip", "sorted", "reversed",
    "Exception", "ValueError", "TypeError", "KeyError", "IndexError",
    "ZeroDivisionError", "AssertionError", "NameError",
}
# Imports reais, mas somente modulos didaticos sem acesso ao sistema.
# ``precos`` e o modulo do projeto fornecido pela oficina (ver runner):
# importar e usar o nome importado e o recurso real da aula de modulos.
MODULOS_PERMITIDOS = {
    "math": {"sqrt", "ceil", "floor", "pi"},
    "random": {"seed", "randint", "choice"},
    "datetime": {"date", "datetime", "timedelta"},
    "re": {"fullmatch", "search", "match", "sub", "findall"},
    "json": {"loads", "dumps", "load", "dump"},
    "precos": {"calcular_total"},
    "keyword": {"iskeyword"},
}
METODOS_PERMITIDOS = {
    "append", "extend", "insert", "remove", "pop", "clear", "copy",
    "count", "index", "sort", "reverse", "get", "keys", "values",
    "items", "lower", "upper", "strip", "lstrip", "rstrip", "split",
    "join", "replace", "startswith", "endswith", "find", "title",
    "capitalize", "isdigit", "isalpha", "setdefault", "update", "add",
    "discard", "union", "intersection", "difference",
    "symmetric_difference", "write", "read", "readlines", "close",
    "sqrt", "ceil", "floor", "seed", "randint", "choice", "date",
    "datetime", "timedelta", "today", "strftime", "strptime",
    "fullmatch", "search", "match", "sub", "findall", "loads", "dumps",
    "load", "dump", "calcular_total", "iskeyword",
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
    ast.NotIn, ast.Is, ast.IsNot, ast.NamedExpr, ast.Try,
    ast.ExceptHandler, ast.Raise, ast.Assert, ast.Match, ast.match_case,
    ast.MatchValue, ast.MatchSingleton, ast.MatchOr, ast.MatchAs,
    ast.MatchStar, ast.MatchMapping, ast.Lambda, ast.ClassDef, ast.With,
    ast.withitem, ast.Import, ast.ImportFrom, ast.alias, ast.Starred,
    ast.AnnAssign, ast.Delete,
)

_RUNNER = r"""
import json, sys, traceback, reprlib, types
import math, random, datetime, re, keyword, time, _strptime  # noqa: F401 (pre-carrega dependencias de strftime/strptime)
from pathlib import Path
_repr = reprlib.Repr()
_repr.maxstring = 1000
_repr.maxother = 1000
_repr.maxlist = 8
_repr.maxtuple = 8
_repr.maxdict = 8
_repr.maxset = 8
if sys.platform != "win32":
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
        memoria = 160 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memoria, memoria))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
    except (ImportError, OSError, ValueError):
        pass
payload = json.loads(sys.stdin.read())
entrada = iter(payload.get("entradas", []))
saida = []
tamanho_saida = 0
rastreio = []
def entrada_segura(prompt=""):
    try:
        return str(next(entrada))
    except StopIteration:
        return ""
def saida_segura(*valores, sep=" ", end="\n"):
    global tamanho_saida
    texto = sep.join(v[:10000] if isinstance(v, str) else str(v)[:10000]
                     for v in valores) + end
    restante = 10000 - tamanho_saida
    if restante > 0:
        trecho = texto[:restante]
        saida.append(trecho)
        tamanho_saida += len(trecho)
def rastrear(frame, evento, argumento):
    if evento == "line" and frame.f_code.co_filename == "<desafio>":
        visiveis = {}
        for nome, valor in frame.f_locals.items():
            if not nome.startswith("_") and nome != "__builtins__":
                try:
                    texto = _repr.repr(valor)
                except Exception:
                    texto = "<valor>"
                visiveis[nome] = texto[:120]
        if len(rastreio) < 100:
            rastreio.append({"linha": frame.f_lineno, "variaveis": visiveis})
    return rastrear
random.seed(7)
precos = types.ModuleType("precos")
def _calcular_total(preco, taxa):
    return preco + taxa
precos.calcular_total = _calcular_total
_modulos = {"math": math, "random": random, "datetime": datetime,
            "re": re, "json": json, "precos": precos, "keyword": keyword}
_internos = {"time": time, "_strptime": _strptime}
def importar_seguro(nome, globais=None, locais=None, fromlist=(), nivel=0):
    # Dependencias internas de strftime/strptime: o validador AST ja
    # recusou "import time" no codigo do aluno; isto e so a biblioteca.
    if nome in _internos and not nivel:
        return _internos[nome]
    if nivel or nome not in _modulos:
        raise ImportError("modulo nao permitido na oficina: " + str(nome))
    return _modulos[nome]
def abrir_seguro(nome, modo="r", encoding="utf-8"):
    # Arquivo real, mas somente dentro da pasta temporaria do desafio.
    if modo not in {"r", "w", "a", "x", "rt", "wt", "at", "xt"}:
        raise ValueError("modo de arquivo nao permitido na oficina: " + str(modo))
    raiz = Path.cwd().resolve()
    destino = (raiz / str(nome)).resolve()
    if destino.parent != raiz:
        raise PermissionError("arquivo fora da pasta temporaria da oficina")
    return open(destino, modo, encoding="utf-8")
permitidos = {
    "print": saida_segura, "input": entrada_segura, "open": abrir_seguro,
    "__import__": importar_seguro, "__build_class__": __build_class__,
    "range": range, "len": len, "type": type, "int": int, "float": float,
    "str": str, "bool": bool, "list": list, "dict": dict,
    "tuple": tuple, "set": set, "sum": sum, "min": min,
    "max": max, "abs": abs, "round": round,
    "enumerate": enumerate, "zip": zip, "sorted": sorted,
    "reversed": reversed, "True": True, "False": False, "None": None,
    "Exception": Exception, "ValueError": ValueError,
    "TypeError": TypeError, "KeyError": KeyError,
    "IndexError": IndexError, "ZeroDivisionError": ZeroDivisionError,
    "AssertionError": AssertionError, "NameError": NameError,
}
namespace = {"__builtins__": permitidos, "__name__": "<desafio>"}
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
class _ResultadoExecucao:
    ok: bool
    saida: str
    erro: str
    traceback: str
    rastreio: tuple


def _validar_codigo_restrito(codigo):
    if not isinstance(codigo, str) or not codigo.strip() or len(codigo) > 10000:
        raise CodigoDesafioInvalido("O código precisa ter conteúdo e até 10.000 caracteres.")
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        raise
    nos = list(ast.walk(arvore))
    if len(nos) > 500:
        raise CodigoDesafioInvalido("O código excedeu o limite de 500 elementos.")
    funcoes_definidas = {no.name for no in nos if isinstance(no, ast.FunctionDef)}
    classes_definidas = {no.name for no in nos if isinstance(no, ast.ClassDef)}
    metodos_definidos = {
        no.name for classe in nos if isinstance(classe, ast.ClassDef)
        for no in classe.body if isinstance(no, ast.FunctionDef)
    }
    lambdas_atribuidas = {
        alvo.id for no in nos if isinstance(no, ast.Assign)
        and isinstance(no.value, ast.Lambda)
        for alvo in no.targets if isinstance(alvo, ast.Name)
    }
    nomes_importados = set()
    for no in nos:
        if not isinstance(no, _NOS_PERMITIDOS):
            raise CodigoDesafioInvalido(
                f"Instrução não permitida na oficina: {type(no).__name__}."
            )
        if isinstance(no, ast.Import):
            for apelido in no.names:
                if apelido.name not in MODULOS_PERMITIDOS:
                    raise CodigoDesafioInvalido(
                        f"Módulo não permitido na oficina: {apelido.name}.")
                nomes_importados.add(apelido.asname or apelido.name)
        if isinstance(no, ast.ImportFrom):
            if no.level or no.module not in MODULOS_PERMITIDOS:
                raise CodigoDesafioInvalido(
                    f"Módulo não permitido na oficina: {no.module}.")
            for apelido in no.names:
                if apelido.name not in MODULOS_PERMITIDOS[no.module]:
                    raise CodigoDesafioInvalido(
                        f"Nome não permitido de {no.module}: {apelido.name}.")
                nomes_importados.add(apelido.asname or apelido.name)
        if isinstance(no, (ast.FunctionDef, ast.ClassDef)) and no.decorator_list:
            raise CodigoDesafioInvalido("Decoradores não são permitidos na oficina.")
        if isinstance(no, ast.ClassDef) and no.bases:
            raise CodigoDesafioInvalido("Herança não é permitida na oficina.")
        if isinstance(no, ast.Name):
            if no.id.startswith("__"):
                raise CodigoDesafioInvalido("Nomes especiais não são permitidos.")
            if isinstance(no.ctx, ast.Load) and no.id in {
                    "eval", "exec", "compile", "globals", "locals",
                    "getattr", "setattr", "delattr", "__import__"}:
                raise CodigoDesafioInvalido(f"Recurso não permitido: {no.id}.")
        if isinstance(no, ast.Attribute) and no.attr.startswith("__"):
            raise CodigoDesafioInvalido("Acesso a atributo especial não permitido.")
        if isinstance(no, ast.Call):
            if isinstance(no.func, ast.Name):
                if no.func.id not in (
                        BUILTINS_PERMITIDOS | funcoes_definidas
                        | classes_definidas | lambdas_atribuidas
                        | nomes_importados):
                    raise CodigoDesafioInvalido(f"Função não permitida: {no.func.id}.")
                if no.func.id == "type" and (len(no.args) != 1 or no.keywords):
                    raise CodigoDesafioInvalido(
                        "type() na oficina só mostra o tipo de um valor.")
            elif isinstance(no.func, ast.Attribute):
                if no.func.attr not in METODOS_PERMITIDOS | metodos_definidos:
                    raise CodigoDesafioInvalido("Método não permitido.")
            else:
                raise CodigoDesafioInvalido("Forma de chamada não permitida.")
    return arvore


def executar_codigo_isolado(codigo, entradas=(), timeout=1.0):
    """Executa apenas o subconjunto validado em processo temporario e limitado."""
    _validar_codigo_restrito(codigo)
    if not isinstance(entradas, (list, tuple)) or len(entradas) > 50:
        raise ValueError("Entradas de teste inválidas.")
    try:
        limite = float(timeout)
    except (TypeError, ValueError) as erro:
        raise ValueError("timeout deve ser um numero.") from erro
    if limite != limite or limite in (float("inf"), float("-inf")):
        raise ValueError("timeout deve ser um numero finito.")
    limite = max(0.1, min(limite, 2.0))
    with tempfile.TemporaryDirectory(prefix="zoro-oficina-") as pasta:
        ambiente = {"PYTHONIOENCODING": "utf-8", "PYTHONNOUSERSITE": "1"}
        try:
            comando = [sys.executable, "-I", "-S", "-c", _RUNNER]
            entrada_json = json.dumps(
                {"codigo": codigo, "entradas": list(entradas)},
                ensure_ascii=False,
            )
            if sys.platform == "win32":
                processo = executar_com_limite_windows(
                    comando, entrada_json, limite, pasta, ambiente
                )
            else:
                processo = subprocess.run(
                    comando,
                    input=entrada_json,
                    text=True, encoding="utf-8", errors="replace",
                    capture_output=True, timeout=limite, cwd=pasta, env=ambiente,
                    check=False,
                )
        except subprocess.TimeoutExpired:
            return _ResultadoExecucao(False, "", "TimeoutError: limite de execução excedido.",
                                      "O programa ultrapassou o tempo permitido.", ())
        except OSError as erro:
            return _ResultadoExecucao(
                False, "", f"IsolationError: não foi possível aplicar os limites do processo: {erro}",
                str(erro)[:2000], (),
            )
        try:
            dados = json.loads(processo.stdout)
        except (json.JSONDecodeError, TypeError):
            return _ResultadoExecucao(False, "", "ProcessError: não foi possível ler o resultado.",
                                     processo.stderr[:2000], ())
    return _ResultadoExecucao(
        bool(dados.get("ok")) and processo.returncode == 0,
        str(dados.get("saida", ""))[:10000],
        str(dados.get("erro", ""))[:2000],
        str(dados.get("traceback", ""))[:4000],
        tuple(dados.get("rastreio", ())),
    )
