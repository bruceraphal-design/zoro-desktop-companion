"""Oficina de Consertos: desafios reproduziveis e execucao restrita."""
import ast
import json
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
import json, sys, traceback, reprlib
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
    texto = sep.join(v[:10000] if isinstance(v, str) else _repr.repr(v)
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
class _ResultadoExecucao:
    ok: bool
    saida: str
    erro: str
    traceback: str
    rastreio: tuple


def _executar_com_limite_windows(comando, entrada, timeout, cwd, env):
    """Executa o filho suspenso dentro de Job Object com memória limitada.

    Se o Windows não permitir criar/aplicar o Job Object, falha fechado:
    nunca executa o código didático sem o limite de memória.
    """
    import ctypes
    from ctypes import wintypes

    class _IoCounters(ctypes.Structure):
        _fields_ = [(nome, ctypes.c_ulonglong) for nome in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
        )]

    class _BasicLimitInformation(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _ExtendedLimitInformation(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _BasicLimitInformation),
            ("IoInfo", _IoCounters),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = (
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
    )
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.ResumeThread.argtypes = (wintypes.HANDLE,)
    kernel32.ResumeThread.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle.restype = wintypes.BOOL

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())

    processo = None
    try:
        limites = _ExtendedLimitInformation()
        # 160 MiB por processo + encerramento do filho se o Job Object fechar.
        limites.BasicLimitInformation.LimitFlags = 0x00000100 | 0x00002000
        limites.ProcessMemoryLimit = 160 * 1024 * 1024
        aplicado = kernel32.SetInformationJobObject(
            job, 9, ctypes.byref(limites), ctypes.sizeof(limites)
        )
        if not aplicado:
            raise ctypes.WinError(ctypes.get_last_error())

        processo = subprocess.Popen(
            comando,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
            env=env,
            creationflags=0x00000004,  # CREATE_SUSPENDED
        )
        if not kernel32.AssignProcessToJobObject(job, processo._handle):
            raise ctypes.WinError(ctypes.get_last_error())

        thread = getattr(processo, "_thread", None)
        if thread is None or kernel32.ResumeThread(thread) == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())

        try:
            stdout, stderr = processo.communicate(input=entrada, timeout=timeout)
        except subprocess.TimeoutExpired:
            processo.kill()
            stdout, stderr = processo.communicate()
            raise subprocess.TimeoutExpired(
                comando, timeout, output=stdout, stderr=stderr
            )
        return subprocess.CompletedProcess(comando, processo.returncode, stdout, stderr)
    finally:
        if processo is not None and processo.poll() is None:
            processo.kill()
            processo.wait()
        kernel32.CloseHandle(job)


def _validar_codigo_restrito(codigo):
    if not isinstance(codigo, str) or not codigo.strip() or len(codigo) > 10000:
        raise CodigoDesafioInvalido("O código precisa ter conteúdo e até 10.000 caracteres.")
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        raise
    nos = list(ast.walk(arvore))
    funcoes_definidas = {no.name for no in nos if isinstance(no, ast.FunctionDef)}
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
                if no.func.id not in BUILTINS_PERMITIDOS and no.func.id not in funcoes_definidas:
                    raise CodigoDesafioInvalido(f"Função não permitida: {no.func.id}.")
            elif isinstance(no.func, ast.Attribute):
                if no.func.attr not in METODOS_PERMITIDOS:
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
                processo = _executar_com_limite_windows(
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
                False, "", "IsolationError: não foi possível aplicar os limites do processo.",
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


from .oficina_modelos import _casos, _modelos  # noqa: F401






def construir_desafios(catalogo, topico_id):
    if not isinstance(catalogo, dict) or topico_id not in catalogo:
        raise KeyError(f"Tópico desconhecido: {topico_id}")
    comando = catalogo[topico_id]
    nivel = comando.get("nivel", 1)
    desafios = []
    # Alterna as classes de defeito ao longo do catálogo; cada tópico recebe dois desafios.
    base = list(catalogo).index(topico_id)
    for posicao in range(2):
        modelo = _modelos((base + posicao) % 15)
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
        arvore = _validar_codigo_restrito(codigo)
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
    for valor in ("0", "1", "2", "18"):
        entradas = [valor] * quantidade_entradas
        try:
            execucao = executar_codigo_isolado(codigo, entradas, timeout=0.25)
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
    if not isinstance(desafio["dicas"], list) or len(desafio["dicas"]) != 3 or any(
        not isinstance(dica, str) or not dica.strip() for dica in desafio["dicas"]
    ):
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


def _saida_equivalente(obtida, esperada):
    """Compara saidas ignorando espacos extras, como no avaliador de saida."""
    def linhas(valor):
        return [
            " ".join(linha.split())
            for linha in str(valor).strip().splitlines()
            if linha.strip()
        ]
    return linhas(obtida) == linhas(esperada)


def _executar_caso(codigo, caso):
    try:
        resultado = executar_codigo_isolado(codigo, caso.get("entradas", ()))
    except (CodigoDesafioInvalido, SyntaxError, ValueError):
        return False
    return resultado.ok and _saida_equivalente(resultado.saida, caso["saida_esperada"])


def testar_conserto(desafio, codigo_aluno):
    """Executa todos os testes sem revelar as saídas esperadas dos testes ocultos."""
    if not isinstance(desafio, dict):
        raise ValueError("Desafio invalido.")
    casos = list(desafio.get("testes_visiveis") or []) + \
        list(desafio.get("testes_ocultos") or [])
    if not casos:
        # Sem casos, all([]) aprovaria qualquer codigo: nunca e conserto provado.
        raise ValueError("Desafio sem casos de teste nao pode ser avaliado.")
    try:
        _validar_codigo_restrito(codigo_aluno)
    except SyntaxError as erro:
        return {
            "correto": False, "testes_passaram": 0, "total_testes": len(casos),
            "testes_visiveis": len(desafio.get("testes_visiveis") or []),
            "erro": traduzir_erro(f"SyntaxError: {erro.msg}"),
            "rastreio": (),
        }
    except CodigoDesafioInvalido as erro:
        return {
            "correto": False, "testes_passaram": 0, "total_testes": len(casos),
            "testes_visiveis": len(desafio.get("testes_visiveis") or []),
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
            passou = execucao.ok and _saida_equivalente(execucao.saida, caso["saida_esperada"])
        except (CodigoDesafioInvalido, SyntaxError, ValueError) as erro:
            execucao = _ResultadoExecucao(False, "", f"{type(erro).__name__}: {erro}", "", ())
            passou = False
        resultados.append((passou, execucao))
    primeiro_erro = next((item.erro or item.traceback for passou, item in resultados if not passou), "")
    return {
        "correto": all(passou for passou, _ in resultados),
        "testes_passaram": sum(passou for passou, _ in resultados),
        "total_testes": len(resultados),
        "testes_visiveis": len(desafio.get("testes_visiveis") or []),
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
