"""Deteccao de conceitos usados num codigo da Oficina.

A variante automatica (mutacao do exemplo comentado) so pode ser
entregue se todo conceito usado no exemplo for a propria aula ou ja
estiver dominado. Este modulo mapeia a AST para os topicos do
catalogo de forma conservadora: construcao, builtin, metodo ou modulo
desconhecido devolve ``None`` (falha fechada) e nenhuma variante e
gerada, em vez de presumir que o aluno ja domina o assunto.
"""
import ast

_MODULOS = {
    "math": {"import", "math"},
    "random": {"import", "random"},
    "datetime": {"import", "datetime_time"},
    "time": {"import", "datetime_time"},
    "re": {"import", "expressoes_regulares"},
    "json": {"import", "json_arquivos"},
    "keyword": {"import", "palavras_reservadas"},
    "precos": {"import", "modulos_projeto"},
    "tkinter": {"import", "tkinter"},
}

_BUILTINS = {
    "print": {"print"}, "input": {"input"},
    "int": {"conversao"}, "float": {"conversao"},
    "str": {"tipos"}, "bool": {"tipos"}, "type": {"tipos"},
    "range": {"range"}, "list": {"listas"}, "dict": {"dicionarios"},
    "set": {"conjuntos"}, "tuple": {"tuplas"},
    "len": {"funcoes_nativas"}, "sum": {"funcoes_nativas"},
    "min": {"funcoes_nativas"}, "max": {"funcoes_nativas"},
    "sorted": {"funcoes_nativas"}, "abs": {"funcoes_nativas"},
    "round": {"funcoes_nativas"}, "isinstance": {"funcoes_nativas"},
    "enumerate": {"enumerate_zip"}, "zip": {"enumerate_zip"},
    "open": {"open_with"}, "repr": {"fstring"}, "format": {"fstring"},
}

_METODOS = {}
for _metodo in ("strip", "lstrip", "rstrip", "lower", "upper", "title",
                "capitalize", "replace", "split", "rsplit", "join",
                "startswith", "endswith", "find", "rfind", "isdigit",
                "isalpha", "isalnum", "isspace", "zfill", "center",
                "ljust", "rjust", "format", "encode"):
    _METODOS[_metodo] = {"metodos_str"}
for _metodo in ("append", "extend", "insert", "sort", "reverse"):
    _METODOS[_metodo] = {"metodos_list"}
for _metodo in ("get", "keys", "values", "items", "update", "setdefault"):
    _METODOS[_metodo] = {"metodos_dict"}
for _metodo in ("union", "intersection", "difference",
                "symmetric_difference", "issubset", "issuperset",
                "isdisjoint"):
    _METODOS[_metodo] = {"metodos_set"}
for _metodo in ("read", "readline", "readlines", "write", "writelines",
                "close", "seek", "tell"):
    _METODOS[_metodo] = {"open_with"}
# Metodos ambiguos: exige todos os topicos possiveis (conservador).
_METODOS.update({
    "pop": {"metodos_list", "metodos_dict", "metodos_set"},
    "remove": {"metodos_list", "metodos_set"},
    "discard": {"metodos_set"},
    "add": {"metodos_set"},
    "index": {"metodos_list", "metodos_str"},
    "count": {"metodos_list", "metodos_str"},
    "copy": {"metodos_list", "metodos_dict", "metodos_set"},
    "clear": {"metodos_list", "metodos_dict", "metodos_set"},
})

# Nos estruturais sem conceito proprio (contexto, operadores simples).
_NOS_NEUTROS = (
    ast.Module, ast.Load, ast.Store, ast.Del, ast.alias, ast.keyword,
    ast.arg, ast.arguments, ast.comprehension, ast.withitem,
    ast.ExceptHandler, ast.match_case, ast.MatchValue,
    ast.MatchSingleton, ast.MatchOr, ast.MatchAs, ast.MatchStar,
    ast.MatchMapping, ast.MatchClass, ast.MatchSequence,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
    ast.Pow, ast.BitOr, ast.BitAnd, ast.BitXor, ast.LShift, ast.RShift,
    ast.And, ast.Or, ast.Not, ast.Invert, ast.UAdd, ast.USub,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.Slice, ast.Starred,
    ast.FormattedValue, ast.Expression,
)


def detectar_conceitos(arvore, codigo=""):
    """Topicos usados na AST, ou ``None`` se algo nao for reconhecido."""
    conceitos = set()
    if "#" in codigo:
        conceitos.add("comentarios")
    definidas = {
        no.name for no in ast.walk(arvore)
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    # Lambda atribuida a variavel e atributo criado via self.x tambem
    # sao nomes do proprio codigo, nao recurso desconhecido.
    atributos_classe = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Assign) and isinstance(no.value, ast.Lambda):
            definidas |= {alvo.id for alvo in no.targets
                          if isinstance(alvo, ast.Name)}
        if isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name) \
                and no.value.id == "self":
            atributos_classe.add(no.attr)
    apelidos_modulo = {}
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for item in no.names:
                raiz = item.name.split(".")[0]
                if raiz not in _MODULOS:
                    return None
                conceitos |= _MODULOS[raiz]
                apelidos_modulo[item.asname or raiz] = raiz
        elif isinstance(no, ast.ImportFrom):
            raiz = (no.module or "").split(".")[0]
            if raiz not in _MODULOS:
                return None
            conceitos |= _MODULOS[raiz]

    for no in ast.walk(arvore):
        if isinstance(no, _NOS_NEUTROS):
            continue
        elif isinstance(no, ast.Constant):
            conceitos.add("tipos")
            if isinstance(no.value, bool) or no.value is None:
                conceitos.add("comparacoes")
        elif isinstance(no, ast.Name):
            if isinstance(no.ctx, ast.Store):
                conceitos.add("variaveis")
        elif isinstance(no, (ast.Assign, ast.AnnAssign)):
            conceitos.add("variaveis")
        elif isinstance(no, ast.AugAssign):
            conceitos |= {"variaveis", "acumular", "contas"}
        elif isinstance(no, ast.BinOp):
            conceitos |= {"contas"}
            if isinstance(no.op, (ast.Add, ast.Mult)) and any(
                    isinstance(parte, ast.Constant)
                    and isinstance(parte.value, str)
                    for parte in (no.left, no.right)):
                conceitos.add("juntar_repetir")
        elif isinstance(no, ast.BoolOp):
            conceitos.add("and_or_not")
        elif isinstance(no, ast.UnaryOp):
            if isinstance(no.op, ast.Not):
                conceitos.add("and_or_not")
            elif isinstance(no.op, (ast.USub, ast.UAdd)):
                conceitos.add("contas")
            else:
                return None
        elif isinstance(no, ast.Compare):
            conceitos.add("comparacoes")
            if any(isinstance(op, (ast.In, ast.NotIn, ast.Is, ast.IsNot))
                   for op in no.ops):
                conceitos.add("in_is")
        elif isinstance(no, ast.If):
            conceitos.add("if_elif_else")
        elif isinstance(no, ast.IfExp):
            conceitos |= {"ternario", "comparacoes"}
        elif isinstance(no, ast.While):
            conceitos.add("while")
            if no.orelse:
                conceitos.add("else_no_laco")
        elif isinstance(no, ast.For):
            conceitos.add("for")
            if no.orelse:
                conceitos.add("else_no_laco")
        elif isinstance(no, ast.Break):
            conceitos.add("while_true_break")
        elif isinstance(no, ast.Continue):
            conceitos.add("continue")
        elif isinstance(no, ast.Pass):
            conceitos.add("pass")
        elif isinstance(no, ast.Try):
            conceitos.add("try_except")
        elif isinstance(no, (ast.Raise, ast.Assert)):
            conceitos.add("raise_assert")
        elif isinstance(no, ast.Match):
            conceitos.add("match_case")
        elif isinstance(no, ast.NamedExpr):
            conceitos |= {"morsa", "variaveis"}
        elif isinstance(no, ast.With):
            conceitos.add("open_with")
        elif isinstance(no, (ast.Import, ast.ImportFrom)):
            continue  # ja tratado acima
        elif isinstance(no, ast.List):
            conceitos.add("listas")
        elif isinstance(no, ast.Tuple):
            conceitos.add("tuplas")
        elif isinstance(no, ast.Set):
            conceitos.add("conjuntos")
        elif isinstance(no, ast.Dict):
            conceitos.add("dicionarios")
        elif isinstance(no, ast.Subscript):
            conceitos.add("indice_fatia")
        elif isinstance(no, (ast.ListComp, ast.SetComp, ast.DictComp,
                             ast.GeneratorExp)):
            conceitos |= {"compreensao", "for"}
        elif isinstance(no, ast.FunctionDef):
            conceitos.add("def_return")
            args = no.args
            if (args.defaults or args.kw_defaults or args.vararg
                    or args.kwarg or args.kwonlyargs or args.posonlyargs):
                conceitos.add("parametros")
        elif isinstance(no, ast.Lambda):
            conceitos.add("lambda")
        elif isinstance(no, ast.Return):
            conceitos.add("def_return")
        elif isinstance(no, ast.ClassDef):
            conceitos.add("classes_objetos")
        elif isinstance(no, (ast.Global, ast.Nonlocal)):
            conceitos.add("escopo")
        elif isinstance(no, ast.JoinedStr):
            conceitos.add("fstring")
        elif isinstance(no, ast.Call):
            if isinstance(no.func, ast.Name):
                nome = no.func.id
                if nome in definidas:
                    conceitos.add("def_return")
                elif nome in _BUILTINS:
                    conceitos |= _BUILTINS[nome]
                else:
                    return None
            elif isinstance(no.func, ast.Attribute):
                metodo = no.func.attr
                base = no.func.value
                while isinstance(base, ast.Attribute):
                    base = base.value
                if isinstance(base, ast.Name) and base.id in apelidos_modulo:
                    conceitos |= _MODULOS[apelidos_modulo[base.id]]
                elif isinstance(no.func.value, ast.Call) and isinstance(
                        no.func.value.func, ast.Name) \
                        and no.func.value.func.id in definidas:
                    conceitos.add("classes_objetos")
                elif metodo in _METODOS:
                    conceitos |= _METODOS[metodo]
                else:
                    return None
            else:
                return None
        elif isinstance(no, ast.Attribute):
            base = no.value
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name) and base.id in apelidos_modulo:
                conceitos |= _MODULOS[apelidos_modulo[base.id]]
            elif isinstance(base, ast.Name) and base.id == "self":
                conceitos.add("classes_objetos")
            elif no.attr in atributos_classe or (
                    isinstance(no.value, ast.Call)
                    and isinstance(no.value.func, ast.Name)
                    and no.value.func.id in definidas):
                conceitos.add("classes_objetos")
            elif no.attr in _METODOS:
                conceitos |= _METODOS[no.attr]
            else:
                return None
        elif isinstance(no, ast.Expr):
            continue
        else:
            return None
    return conceitos
