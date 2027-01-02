"""Análise estática local e gentil de anti-padrões Python; nunca executa o código."""
import ast


def analisar_codigo(codigo, nivel=1):
    if not isinstance(codigo, str) or not codigo.strip():
        return ()
    if type(nivel) is not int or nivel < 1:
        raise ValueError("nivel deve ser um inteiro positivo.")
    arvore = ast.parse(codigo)
    achados = []

    def adicionar(chave, linha, mensagem, sugestao, nivel_minimo):
        if nivel >= nivel_minimo:
            achados.append({
                "codigo": chave, "linha": linha, "mensagem": mensagem,
                "sugestao": sugestao, "nivel_minimo": nivel_minimo,
            })

    for no in ast.walk(arvore):
        if isinstance(no, ast.Compare) and len(no.ops) == 1:
            comparacao = no.comparators[0]
            if isinstance(comparacao, ast.Constant) and comparacao.value is True:
                adicionar("comparacao_booleano", no.lineno,
                          "Comparar diretamente com True costuma ser desnecessário.",
                          "Use a própria condição, por exemplo: if ativo:", 2)
            elif isinstance(comparacao, ast.Constant) and comparacao.value is False:
                adicionar("comparacao_booleano", no.lineno,
                          "Comparar diretamente com False pode deixar a condição mais longa.",
                          "Use not condição quando isso mantiver a leitura clara.", 2)

    carregados = {
        no.id for no in ast.walk(arvore)
        if isinstance(no, ast.Name) and isinstance(no.ctx, ast.Load)
    }
    # AugAssign lê o valor anterior mesmo que o contexto AST do alvo seja Store.
    carregados.update(
        no.target.id for no in ast.walk(arvore)
        if isinstance(no, ast.AugAssign) and isinstance(no.target, ast.Name)
    )
    for no in ast.walk(arvore):
        if isinstance(no, (ast.Assign, ast.AnnAssign)):
            alvos = no.targets if isinstance(no, ast.Assign) else [no.target]
            for alvo in alvos:
                if isinstance(alvo, ast.Name) and not alvo.id.startswith("_"):
                    if alvo.id not in carregados:
                        adicionar("variavel_nao_usada", no.lineno,
                                  f"A variável '{alvo.id}' recebe um valor, mas não aparece em uma leitura.",
                                  "Remova a variável se ela não for necessária ou use o valor calculado.", 2)

        if isinstance(no, (ast.For, ast.While)):
            atribuicoes = set()
            acumulacoes = set()
            for filho in ast.walk(ast.Module(body=no.body, type_ignores=[])):
                if isinstance(filho, (ast.Assign, ast.AnnAssign)):
                    alvos = filho.targets if isinstance(filho, ast.Assign) else [filho.target]
                    atribuicoes.update(alvo.id for alvo in alvos if isinstance(alvo, ast.Name))
                elif isinstance(filho, ast.AugAssign) and isinstance(filho.target, ast.Name):
                    acumulacoes.add(filho.target.id)
            for nome in sorted(atribuicoes & acumulacoes):
                adicionar("acumulador_reiniciado", no.lineno,
                          f"'{nome}' é inicializado e atualizado dentro do mesmo laço.",
                          "Se a intenção é acumular todas as voltas, inicialize a variável antes do laço.", 1)

        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            possui_print = any(
                isinstance(item, ast.Call) and isinstance(item.func, ast.Name)
                and item.func.id == "print" for item in ast.walk(no)
            )
            possui_return = any(isinstance(item, ast.Return) for item in ast.walk(no))
            if possui_print and not possui_return:
                adicionar("print_no_lugar_return", no.lineno,
                          f"A função '{no.name}' mostra informação, mas não devolve um resultado.",
                          "Se outra parte do programa precisa usar o valor, considere return em vez de print.", 4)

    # Remove duplicatas sem perder a ordem de leitura.
    unicos = []
    vistos = set()
    for achado in sorted(achados, key=lambda item: (item["linha"], item["codigo"])):
        chave = (achado["codigo"], achado["linha"], achado["mensagem"])
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(achado)
    return tuple(unicos)
