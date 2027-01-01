"""Conceitos usados num exemplo da Oficina, por topico da trilha.

A variante automatica so pode ser entregue se todo recurso usado no
exemplo for a propria aula ou um topico ja DOMINADO. A deteccao cobre
todo o subconjunto Python permitido pela Oficina (oficina_execucao):
cada no AST permitido mapeia para o topico correspondente e qualquer
recurso nao classificado falha fechado (retorna None, sem variante).
"""
import ast

from .oficina_execucao import BUILTINS_PERMITIDOS


_MODULO_TOPICO = {
    "math": "math", "random": "random", "datetime": "datetime_time",
    "re": "expressoes_regulares", "json": "json_arquivos",
    "precos": "modulos_projeto", "keyword": "palavras_reservadas",
}
_CHAMADA_TOPICO = {
    "print": "print", "input": "input", "open": "open_with",
    "range": "range", "len": "funcoes_nativas", "type": "tipos",
    "int": "conversao", "float": "conversao", "str": "conversao",
    "bool": "conversao", "list": "listas", "dict": "dicionarios",
    "tuple": "tuplas", "set": "conjuntos",
    "sum": "funcoes_nativas", "min": "funcoes_nativas",
    "max": "funcoes_nativas", "abs": "funcoes_nativas",
    "round": "funcoes_nativas", "sorted": "funcoes_nativas",
    "reversed": "funcoes_nativas",
    "enumerate": "enumerate_zip", "zip": "enumerate_zip",
    "Exception": "try_except", "ValueError": "try_except",
    "TypeError": "try_except", "KeyError": "try_except",
    "IndexError": "try_except", "ZeroDivisionError": "try_except",
    "AssertionError": "raise_assert", "NameError": "try_except",
}
_METODO_TOPICO = {
    "lower": "metodos_str", "upper": "metodos_str",
    "strip": "metodos_str", "lstrip": "metodos_str",
    "rstrip": "metodos_str", "split": "metodos_str",
    "replace": "metodos_str", "startswith": "metodos_str",
    "endswith": "metodos_str", "find": "metodos_str",
    "title": "metodos_str", "capitalize": "metodos_str",
    "isdigit": "metodos_str", "isalpha": "metodos_str",
    "join": "juntar_repetir",
    "append": "metodos_list", "extend": "metodos_list",
    "insert": "metodos_list", "remove": "metodos_list",
    "pop": "metodos_list", "clear": "metodos_list",
    "copy": "metodos_list", "count": "metodos_list",
    "index": "metodos_list", "sort": "metodos_list",
    "reverse": "metodos_list",
    "get": "metodos_dict", "keys": "metodos_dict",
    "values": "metodos_dict", "items": "metodos_dict",
    "setdefault": "metodos_dict", "update": "metodos_dict",
    "add": "metodos_set", "discard": "metodos_set",
    "union": "metodos_set", "intersection": "metodos_set",
    "difference": "metodos_set",
    "symmetric_difference": "metodos_set",
    "write": "open_with", "read": "open_with",
    "readlines": "open_with", "close": "open_with",
    "sqrt": "math", "ceil": "math", "floor": "math",
    "seed": "random", "randint": "random", "choice": "random",
    "date": "datetime_time", "datetime": "datetime_time",
    "timedelta": "datetime_time", "today": "datetime_time",
    "strftime": "datetime_time", "strptime": "datetime_time",
    "fullmatch": "expressoes_regulares",
    "search": "expressoes_regulares", "match": "expressoes_regulares",
    "sub": "expressoes_regulares", "findall": "expressoes_regulares",
    "loads": "json_arquivos", "dumps": "json_arquivos",
    "load": "json_arquivos", "dump": "json_arquivos",
    "calcular_total": "modulos_projeto",
    "iskeyword": "palavras_reservadas",
}
_NO_TOPICO = {
    ast.Assign: "variaveis", ast.AnnAssign: "variaveis",
    ast.AugAssign: "acumular", ast.If: "if_elif_else",
    ast.IfExp: "ternario", ast.For: "for", ast.While: "while",
    ast.Break: "while_true_break", ast.Continue: "continue",
    ast.Pass: "pass", ast.FunctionDef: "def_return",
    ast.Return: "def_return", ast.Lambda: "lambda",
    ast.ClassDef: "classes_objetos", ast.Try: "try_except",
    ast.ExceptHandler: "try_except", ast.Raise: "raise_assert",
    ast.Assert: "raise_assert", ast.Match: "match_case",
    ast.match_case: "match_case", ast.MatchValue: "match_case",
    ast.MatchSingleton: "match_case", ast.MatchOr: "match_case",
    ast.MatchAs: "match_case", ast.MatchStar: "match_case",
    ast.MatchMapping: "match_case", ast.With: "open_with",
    ast.withitem: "open_with", ast.List: "listas",
    ast.Tuple: "tuplas", ast.Dict: "dicionarios",
    ast.Set: "conjuntos", ast.ListComp: "compreensao",
    ast.comprehension: "compreensao", ast.Subscript: "indice_fatia",
    ast.Slice: "indice_fatia", ast.JoinedStr: "fstring",
    ast.FormattedValue: "fstring", ast.NamedExpr: "morsa",
    ast.keyword: "parametros", ast.alias: "import",
    ast.Constant: "tipos",
}
# Nos estruturais sem conceito proprio (o conceito vem dos filhos).
_NOS_NEUTROS = (ast.Module, ast.Expr, ast.Load, ast.Store)
# Sem topico correspondente na trilha: falhar fechado, sem variante.
_NOS_SEM_TOPICO = (ast.Starred, ast.Delete)


def _conceitos_usados(arvore):
    """Topicos de todo recurso usado no codigo; None se nao classificado.

    Cobre o subconjunto permitido inteiro: import, colecoes, metodos,
    match, try, with, morsa, lambda, classe, funcao, comparacoes de
    pertencimento/identidade etc. Recurso fora do mapa nao e presumido
    como conhecido: retorna None e a variante nao e gerada.
    """
    nos = list(ast.walk(arvore))
    funcoes = {no.name for no in nos if isinstance(no, ast.FunctionDef)}
    classes = {no.name for no in nos if isinstance(no, ast.ClassDef)}
    metodos_proprios = {
        no.name for classe in nos if isinstance(classe, ast.ClassDef)
        for no in classe.body if isinstance(no, ast.FunctionDef)
    }
    lambdas = {
        alvo.id for no in nos if isinstance(no, ast.Assign)
        and isinstance(no.value, ast.Lambda)
        for alvo in no.targets if isinstance(alvo, ast.Name)
    }
    importados = {}
    for no in nos:
        if isinstance(no, ast.Import):
            for apelido in no.names:
                importados[apelido.asname or apelido.name] = apelido.name
        elif isinstance(no, ast.ImportFrom):
            for apelido in no.names:
                importados[apelido.asname or apelido.name] = no.module
    # elif e um If aninhado como unico orelse: nao conta como varios_if.
    elifs = {
        id(no.orelse[0]) for no in nos if isinstance(no, ast.If)
        and len(no.orelse) == 1 and isinstance(no.orelse[0], ast.If)
    }
    usados = set()
    if sum(1 for no in nos
           if isinstance(no, ast.If) and id(no) not in elifs) >= 2:
        usados.add("varios_if")
    for no in nos:
        tipo = type(no)
        if tipo in _NOS_NEUTROS:
            continue
        if tipo in _NOS_SEM_TOPICO:
            return None
        if isinstance(no, ast.Name):
            if isinstance(no.ctx, ast.Store) or no.id not in (
                    BUILTINS_PERMITIDOS | funcoes | classes | lambdas
                    | set(importados)):
                usados.add("variaveis")
            continue
        if isinstance(no, ast.arguments):
            if (no.posonlyargs or no.args or no.kwonlyargs
                    or no.vararg or no.kwarg or no.defaults
                    or any(no.kw_defaults)):
                usados.add("parametros")
            continue
        if isinstance(no, ast.arg):
            usados.add("parametros")
            continue
        if tipo in _NO_TOPICO:
            usados.add(_NO_TOPICO[tipo])
            if isinstance(no, (ast.For, ast.While)) and no.orelse:
                usados.add("else_no_laco")
            continue
        if isinstance(no, (ast.Import, ast.ImportFrom)):
            usados.add("import")
            modulo = no.names[0].name if isinstance(no, ast.Import) \
                else no.module
            for apelido in no.names:
                nome_modulo = apelido.name if isinstance(no, ast.Import) \
                    else modulo
                if nome_modulo not in _MODULO_TOPICO:
                    return None
                usados.add(_MODULO_TOPICO[nome_modulo])
            continue
        if isinstance(no, ast.Call):
            if isinstance(no.func, ast.Name):
                nome = no.func.id
                if nome in _CHAMADA_TOPICO:
                    usados.add(_CHAMADA_TOPICO[nome])
                elif nome in funcoes:
                    usados.add("def_return")
                elif nome in classes:
                    usados.add("classes_objetos")
                elif nome in lambdas:
                    usados.add("lambda")
                elif nome in importados:
                    modulo = importados[nome]
                    if modulo not in _MODULO_TOPICO:
                        return None
                    usados.add("import")
                    usados.add(_MODULO_TOPICO[modulo])
                else:
                    return None
            elif isinstance(no.func, ast.Attribute):
                metodo = no.func.attr
                if metodo in _METODO_TOPICO:
                    usados.add(_METODO_TOPICO[metodo])
                elif metodo in metodos_proprios:
                    usados.add("classes_objetos")
                else:
                    return None
            else:
                return None
            continue
        if isinstance(no, ast.Attribute):
            # Atributo sem chamada: math.pi, objeto.atributo etc.
            base = no.value
            if isinstance(base, ast.Name) and base.id in importados:
                modulo = importados[base.id]
                if modulo not in _MODULO_TOPICO:
                    return None
                usados.add("import")
                usados.add(_MODULO_TOPICO[modulo])
            else:
                usados.add("classes_objetos")
            continue
        if isinstance(no, ast.BinOp):
            texto = any(
                isinstance(lado, ast.Constant)
                and isinstance(lado.value, str)
                for lado in (no.left, no.right)
            )
            usados.add("juntar_repetir" if texto
                       and isinstance(no.op, (ast.Add, ast.Mult))
                       else "contas")
            continue
        if isinstance(no, ast.UnaryOp):
            if isinstance(no.op, ast.Not):
                usados.add("and_or_not")
            elif isinstance(no.op, (ast.USub, ast.UAdd)):
                usados.add("contas")
            else:
                return None
            continue
        if isinstance(no, ast.BoolOp):
            usados.add("and_or_not")
            continue
        if isinstance(no, ast.Compare):
            for operador in no.ops:
                if isinstance(operador, (ast.In, ast.NotIn,
                                         ast.Is, ast.IsNot)):
                    usados.add("in_is")
                elif isinstance(operador, (ast.Eq, ast.NotEq, ast.Lt,
                                           ast.LtE, ast.Gt, ast.GtE)):
                    usados.add("comparacoes")
                else:
                    return None
            continue
        if isinstance(no, (ast.Add, ast.Sub, ast.Mult, ast.Div,
                           ast.FloorDiv, ast.Mod, ast.Pow,
                           ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
                           ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt,
                           ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot)):
            continue  # operador: conceito ja contado no no pai
        return None
    return usados


