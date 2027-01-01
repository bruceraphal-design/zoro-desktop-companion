"""Correspondencia semantica habilidade/codigo da Oficina (AST)."""
import ast


def codigo_exercita_recurso(desafio, codigo):
    """Correspondencia semantica habilidade/codigo (AST, nunca substring).

    Pratica real precisa exercitar o recurso da habilidade no codigo:
    comentario ou texto citando o recurso nao conta, e imprimir a saida
    esperada sem usar o recurso nao e conserto. Analise de simulacao
    (git/venv/tkinter) nao avalia pratica, entao nao exige recurso.
    """
    if desafio.get("natureza") == "analise_simulacao":
        return True
    try:
        arvore = ast.parse(str(codigo))
    except SyntaxError:
        return False
    nos = list(ast.walk(arvore))
    topico = desafio.get("topico_avaliado") or desafio.get("topico_id")
    habilidade = str(desafio.get("habilidade_id", ""))
    chamadas_nome = {no.func.id for no in nos if isinstance(no, ast.Call)
                     and isinstance(no.func, ast.Name)}
    chamadas_metodo = {no.func.attr for no in nos if isinstance(no, ast.Call)
                       and isinstance(no.func, ast.Attribute)}
    importados = {}
    for no in nos:
        if isinstance(no, ast.Import):
            for apelido in no.names:
                importados[apelido.asname or apelido.name] = apelido.name
        elif isinstance(no, ast.ImportFrom) and no.module:
            for apelido in no.names:
                importados[apelido.asname or apelido.name] = no.module
    def tem(*tipos):
        return any(isinstance(no, tipos) for no in nos)
    def metodo(*nomes):
        return bool(chamadas_metodo & set(nomes))
    def nome(*nomes):
        return bool(chamadas_nome & set(nomes))
    def modulo(mod, *metodos):
        return mod in importados.values() and (not metodos or metodo(*metodos))
    if topico == "print":
        return nome("print")
    if topico == "comentarios":
        return any(linha.strip().startswith("#") or " #" in linha
                   for linha in str(codigo).splitlines()) and nome("print")
    if topico == "variaveis":
        return tem(ast.Assign) and nome("print")
    if topico == "tipos":
        return nome("type")
    if topico == "input":
        return nome("input")
    if topico == "conversao":
        return nome("int", "float") and nome("input")
    if topico == "contas":
        return tem(ast.BinOp)
    if topico == "fstring":
        return tem(ast.JoinedStr)
    if topico == "acumular":
        return tem(ast.AugAssign)
    if topico == "indentacao":
        # O conserto e alinhar: codigo valido com atribuicao e print,
        # sem bloco orfao (parse ja prova) e sem recuo inicial solto.
        return tem(ast.Assign) and nome("print")
    if topico == "erros_comuns":
        return nome("print") and (tem(ast.Assign) or nome("str"))
    if topico == "comparacoes":
        return tem(ast.Compare)
    if topico == "if_elif_else":
        return tem(ast.If)
    if topico == "varios_if":
        return sum(isinstance(no, ast.If) for no in nos) >= 2
    if topico == "and_or_not":
        if "and_exige" in habilidade:
            return any(isinstance(no, ast.BoolOp) and isinstance(no.op, ast.And)
                       for no in nos)
        return (any(isinstance(no, ast.BoolOp) and isinstance(no.op, ast.Or)
                    for no in nos)
                and any(isinstance(no, ast.UnaryOp)
                        and isinstance(no.op, ast.Not) for no in nos))
    if topico == "in_is":
        ops = {type(op) for no in nos if isinstance(no, ast.Compare)
               for op in no.ops}
        return bool(ops & ({ast.Is, ast.IsNot} if habilidade.endswith("_none")
                           else {ast.In, ast.NotIn}))
    if topico == "while":
        return tem(ast.While)
    if topico == "while_true_break":
        return (any(isinstance(no, ast.While)
                    and isinstance(no.test, ast.Constant) and no.test.value is True
                    for no in nos) and tem(ast.Break))
    if topico == "for":
        return tem(ast.For)
    if topico == "range":
        return tem(ast.For) and nome("range")
    if topico == "continue":
        return tem(ast.Continue)
    if topico == "pass":
        if habilidade.endswith("_esquecido"):
            return not tem(ast.Pass) and tem(ast.If, ast.For, ast.While)
        return tem(ast.Pass)
    if topico == "palavras_reservadas":
        if habilidade.endswith("_mostrar_palavra"):
            import keyword as _kw2
            return nome("print") and any(
                isinstance(no, ast.Constant) and isinstance(no.value, str)
                and _kw2.iskeyword(no.value) for no in nos)
        import keyword as _kw
        nomes = {no.id for no in nos if isinstance(no, ast.Name)}
        return tem(ast.Assign) and not any(_kw.iskeyword(n) for n in nomes)
    if topico == "try_except":
        if habilidade.endswith("_finally_sempre"):
            return any(isinstance(no, ast.Try) and no.finalbody for no in nos)
        return any(isinstance(no, ast.Try) and no.handlers for no in nos)
    if topico == "compreensao":
        return tem(ast.ListComp)
    if topico == "def_return":
        return tem(ast.FunctionDef) and tem(ast.Return)
    if topico == "parametros":
        return any(isinstance(no, ast.FunctionDef) and no.args.defaults
                   for no in nos)
    if topico == "escopo":
        return tem(ast.FunctionDef) and tem(ast.Return)
    if topico == "lambda":
        return (tem(ast.Lambda) and nome("sorted")
                and any(isinstance(no, ast.Call)
                        and any(kw.arg == "key" and isinstance(kw.value, ast.Lambda)
                                for kw in no.keywords) for no in nos))
    if topico == "raise_assert":
        return tem(ast.Raise) if "validar" in habilidade else tem(ast.Assert)
    if topico == "import":
        if habilidade.endswith("_alias_nome_curto"):
            return any(isinstance(no, ast.Import)
                       and any(a.asname for a in no.names) for no in nos) \
                and metodo("ceil")
        return modulo("math", "ceil")
    if topico == "modulos_projeto":
        return modulo("precos") and nome("calcular_total") or \
            (modulo("precos") and metodo("calcular_total"))
    if topico == "open_with":
        return (any(isinstance(no, ast.With) and any(
                    isinstance(item.context_expr, ast.Call)
                    and isinstance(item.context_expr.func, ast.Name)
                    and item.context_expr.func.id == "open"
                    for item in no.items) for no in nos)
                and metodo("write", "read"))
    if topico == "json_arquivos":
        return modulo("json", "loads" if "texto" in habilidade else "dumps")
    if topico == "depuracao":
        return nome("print") and (nome("int") or tem(ast.BinOp))
    if topico == "match_case":
        return (tem(ast.Match)
                and any(isinstance(no, ast.match_case)
                        and isinstance(no.pattern, ast.MatchAs)
                        and no.pattern.name is None for no in nos))
    if topico == "ternario":
        return tem(ast.IfExp)
    if topico == "else_no_laco":
        return (any(isinstance(no, (ast.For, ast.While)) and no.orelse
                    for no in nos) and tem(ast.Break))
    if topico == "indice_fatia":
        if habilidade.endswith("_fatia_ano"):
            return any(isinstance(no, ast.Subscript)
                       and isinstance(no.slice, ast.Slice) for no in nos)
        return tem(ast.Subscript)
    if topico == "juntar_repetir":
        ops = {type(no.op) for no in nos if isinstance(no, ast.BinOp)}
        return ast.Mult in ops if habilidade.endswith("_traco") else ast.Add in ops
    if topico == "metodos_str":
        return metodo("replace") if "replace" in habilidade else metodo("strip", "lower")
    if topico == "listas":
        return tem(ast.List) and tem(ast.For)
    if topico == "metodos_list":
        return metodo("copy") if "copia" in habilidade else metodo("append")
    if topico == "tuplas":
        if habilidade.endswith("_imutavel"):
            return (tem(ast.Tuple)
                    and not any(isinstance(no, ast.Subscript)
                                and isinstance(no.ctx, ast.Store) for no in nos))
        return tem(ast.Tuple) and any(
            isinstance(no, ast.Assign)
            and any(isinstance(alvo, ast.Tuple) for alvo in no.targets)
            for no in nos)
    if topico == "conjuntos":
        return tem(ast.Set) or nome("set")
    if topico == "dicionarios":
        return tem(ast.Dict)
    if topico == "metodos_dict":
        return metodo("setdefault") if "setdefault" in habilidade else metodo("get")
    if topico == "enumerate_zip":
        return nome("zip") if habilidade.endswith("_pares") else nome("enumerate")
    if topico == "funcoes_nativas":
        return nome("sorted") if "sorted" in habilidade else nome("len", "sum")
    if topico == "math":
        return modulo("math", "sqrt" if "raiz" in habilidade else "ceil")
    if topico == "random":
        return modulo("random", "seed") and metodo(
            "randint" if "randint" in habilidade else "choice")
    if topico == "datetime_time":
        return modulo("datetime") and metodo(
            "strptime" if "interpretar" in habilidade else "strftime")
    if topico == "expressoes_regulares":
        return modulo("re", "fullmatch")
    if topico == "morsa":
        return any(isinstance(no, ast.While)
                   and any(isinstance(parte, ast.NamedExpr)
                           for parte in ast.walk(no.test)) for no in nos)
    if topico == "metodos_set":
        return metodo("union") if "uniao" in habilidade else metodo("discard")
    if topico == "classes_objetos":
        return (tem(ast.ClassDef)
                and any(isinstance(no, ast.FunctionDef) and no.name == "__init__"
                        for no in nos)
                and any(isinstance(no, ast.Attribute)
                        and isinstance(no.value, ast.Name)
                        and no.value.id == "self" for no in nos))
    # Topico sem predicado conhecido (ex.: variante de mutacao): nao
    # inventar exigencia; a saida dos testes continua mandando.
    return True


