"""Oficina de Consertos: desafios reproduziveis e selecao por progresso."""
import ast
import json

from .oficina_execucao import (  # noqa: F401  (reexportado)
    BUILTINS_PERMITIDOS, METODOS_PERMITIDOS, MODULOS_PERMITIDOS,
    CodigoDesafioInvalido, _ResultadoExecucao, _validar_codigo_restrito,
    executar_codigo_isolado,
)
from .oficina_recurso import codigo_exercita_recurso  # noqa: F401
from .oficina_modelos import (  # noqa: F401
    _casos, _modelos, _modelos_do_topico, _todos_modelos,
)



def _pre_requisitos_transitivos(catalogo, topico_id):
    """Pre-requisitos (transitivos) do topico, sem o proprio topico."""
    vistos = {topico_id}
    requisitos = []
    fila = list(catalogo.get(topico_id, {}).get("pre_requisitos", []))
    while fila:
        atual = fila.pop(0)
        if atual in vistos:
            continue
        vistos.add(atual)
        requisitos.append(atual)
        fila.extend(catalogo.get(atual, {}).get("pre_requisitos", []))
    return requisitos


def _desafio_do_modelo(catalogo, topico_id, modelo, modo):
    avaliado = modelo["topico_id"]
    dados_avaliado = catalogo.get(avaliado, {})
    dados_topico = catalogo.get(topico_id, {})
    prefixo = "conserto" if modo == "aula_atual" else "reforco"
    return {
        "id": f"{topico_id}_{prefixo}_{modelo['id']}",
        "modelo_id": modelo["id"],
        "topico_id": topico_id,
        "topico_nome": str(dados_topico.get("assunto") or topico_id),
        "topico_avaliado": avaliado,
        "topico_avaliado_nome": str(dados_avaliado.get("assunto") or avaliado),
        "modo": modo,
        "nivel": dados_avaliado.get("nivel", dados_topico.get("nivel", 1)),
        "habilidade": modelo["habilidade_id"],
        "habilidade_id": modelo["habilidade_id"],
        "classe_defeito": modelo["tipo"],
        "formato": modelo["formato"],
        "objetivo": modelo["objetivo"],
        "codigo_defeituoso": modelo["defeituoso"],
        "codigo_referencia": modelo["referencia"],
        "pecas_parsons": (
            list(reversed(modelo["referencia"].splitlines()))
            if modelo["formato"] == "parsons" else []
        ),
        "testes_visiveis": [dict(caso, entradas=list(caso["entradas"]))
                            for caso in modelo["testes_visiveis"]],
        "testes_ocultos": [dict(caso, entradas=list(caso["entradas"]))
                           for caso in modelo["testes_ocultos"]],
        "dicas": list(modelo["dicas"]),
        "explicacao": modelo["explicacao"],
        "requer": list(modelo["requer"]),
        "natureza": modelo.get("natureza", "pratica_real"),
        "avaliacao_pratica": bool(modelo.get("avaliacao_pratica", True)),
        "simulacao": modelo.get("natureza") == "analise_simulacao",
    }


def _topicos_dominados(progressos):
    """Topicos DOMINADO no progresso real; sem progresso, nenhum.

    Aceita o mapeamento topico -> ProgressoTopico do servico (ou dicts
    com ``estado``) e, para testes/chamadas simples, um conjunto/lista
    de ids ja dominados. Estado diferente de dominado nao libera
    requisito: ter lido ou praticado nao prova a base.
    """
    if progressos is None:
        return set()
    if isinstance(progressos, (set, frozenset, list, tuple)):
        return {item for item in progressos if isinstance(item, str)}
    if not isinstance(progressos, dict):
        raise TypeError("progressos deve ser mapeamento de progresso por topico.")
    dominados = set()
    for topico_id, progresso in progressos.items():
        estado = progresso.get("estado") if isinstance(progresso, dict) \
            else getattr(progresso, "estado", None)
        valor = getattr(estado, "value", estado)
        if valor == "dominado":
            dominados.add(topico_id)
    return dominados


def _modelo_elegivel(modelo, dominados, modo):
    """Requer conferido contra o progresso real do aluno.

    Na aula atual, o proprio topico avaliado esta sendo aprendido e nao
    precisa estar dominado; todo outro topico em ``requer`` precisa
    estar DOMINADO. No reforco, o topico avaliado e pre-requisito e
    tambem precisa estar dominado. Modelo com requisito nao garantido
    simplesmente nao e entregue (nada de desafio com assunto que o
    aluno ainda nao dominou).
    """
    avaliado = modelo["topico_id"]
    for requisito in modelo["requer"]:
        if requisito == avaliado and modo == "aula_atual":
            continue
        if requisito not in dominados:
            return False
    return True


def construir_desafios(catalogo, topico_id, reforco=False, progressos=None):
    """Desafios especificos da aula atual; reforco so se pedido.

    A selecao valida ``requer`` de cada modelo contra o progresso real
    (``progressos``): requisito alem da aula atual so entra se estiver
    DOMINADO. Sem ``progressos``, nenhum requisito e presumido, entao
    so modelos que usam apenas a propria aula sao entregues.

    Por padrao (``modo='aula_atual'``) entrega apenas modelos cujo
    ``topico_id`` e o proprio topico: nenhum desafio generico de outro
    assunto substitui o da aula. Com ``reforco=True`` entrega ate dois
    modelos de pre-requisitos (transitivos) elegiveis, marcados
    ``modo='reforco'`` e com ``topico_avaliado`` do modelo, para a
    evidencia nao ser confundida com a da aula atual.
    """
    if not isinstance(catalogo, dict) or topico_id not in catalogo:
        raise KeyError(f"Tópico desconhecido: {topico_id}")
    dominados = _topicos_dominados(progressos)
    if not reforco:
        return tuple(
            _desafio_do_modelo(catalogo, topico_id, modelo, "aula_atual")
            for modelo in _modelos_do_topico(topico_id)
            if _modelo_elegivel(modelo, dominados, "aula_atual")
        )
    ordem = list(catalogo)
    requisitos = _pre_requisitos_transitivos(catalogo, topico_id)
    # Pre-requisitos diretos primeiro; depois os demais, na ordem do
    # catalogo. Um modelo por topico avaliado antes de repetir topico.
    diretos = list(catalogo[topico_id].get("pre_requisitos", []))
    requisitos.sort(key=lambda requisito: (
        requisito not in diretos,
        ordem.index(requisito) if requisito in ordem else len(ordem),
    ))
    por_topico = [
        [modelo for modelo in _modelos_do_topico(requisito)
         if _modelo_elegivel(modelo, dominados, "reforco")]
        for requisito in requisitos
    ]
    modelos = []
    for posicao in range(max((len(lista) for lista in por_topico), default=0)):
        for lista in por_topico:
            if posicao < len(lista):
                modelos.append(lista[posicao])
    return tuple(
        _desafio_do_modelo(catalogo, topico_id, modelo, "reforco")
        for modelo in modelos[:2]
    )


def gerar_variantes_do_catalogo(catalogo, topico_id, progressos=None):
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
    if progressos is not None:
        # Variante tambem respeita o progresso real: recurso usado no
        # exemplo precisa estar dominado (ou ser a propria aula).
        usados = {"print"}
        for no in ast.walk(arvore):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name):
                usados |= {"input": {"input"}, "int": {"conversao"},
                           "float": {"conversao"}}.get(no.func.id, set())
            elif isinstance(no, ast.If):
                usados.add("if_elif_else")
            elif isinstance(no, ast.For):
                usados.add("for")
            elif isinstance(no, ast.While):
                usados.add("while")
            elif isinstance(no, ast.BinOp):
                usados.add("contas")
            elif isinstance(no, ast.JoinedStr):
                usados.add("fstring")
        if not usados <= _topicos_dominados(progressos) | {topico_id}:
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
        codigo, topico_id, f"depuracao_{topico_id}_mutacao_exemplo", casos
    )


_CACHE_VALIDACAO_DESAFIOS = {}


def validar_desafio(desafio):
    obrigatorios = {
        "id", "topico_id", "topico_avaliado", "modo", "habilidade",
        "habilidade_id", "classe_defeito", "formato",
        "objetivo", "codigo_defeituoso", "codigo_referencia",
        "testes_visiveis", "testes_ocultos", "dicas", "explicacao",
    }
    if not isinstance(desafio, dict) or not obrigatorios.issubset(desafio):
        raise ValueError("Desafio incompleto.")
    if desafio["modo"] not in {"aula_atual", "reforco"}:
        raise ValueError("Modo de desafio inválido: use aula_atual ou reforco.")
    for campo in ("topico_avaliado", "habilidade_id"):
        if not isinstance(desafio[campo], str) or not desafio[campo].strip():
            raise ValueError(f"Campo textual inválido: {campo}.")
    if desafio["habilidade_id"] != desafio["habilidade"]:
        raise ValueError("habilidade e habilidade_id precisam ser a mesma habilidade do modelo.")
    if desafio["modo"] == "aula_atual" and desafio["topico_avaliado"] != desafio["topico_id"]:
        raise ValueError("Desafio da aula atual precisa avaliar o próprio tópico.")
    if desafio["modo"] == "reforco" and desafio["topico_avaliado"] == desafio["topico_id"]:
        raise ValueError("Reforço precisa avaliar um pré-requisito, não a aula atual.")
    natureza = desafio.get("natureza", "pratica_real")
    if natureza not in {"pratica_real", "analise_simulacao"}:
        raise ValueError("Natureza de desafio inválida.")
    if natureza == "analise_simulacao":
        # Simulacao (git/venv/tkinter) e analise explicita: nunca pode
        # se passar por avaliacao pratica do recurso.
        if desafio.get("avaliacao_pratica", True):
            raise ValueError("Simulação não pode ser avaliação prática.")
        if not str(desafio.get("objetivo", "")).startswith(
                "Análise de simulação:"):
            raise ValueError("Simulação precisa estar marcada no objetivo.")
    elif not desafio.get("avaliacao_pratica", True):
        raise ValueError("Prática real precisa ser avaliação prática.")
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
    if not codigo_exercita_recurso(desafio, desafio["codigo_referencia"]):
        raise ValueError(
            "Referência não exercita o recurso da habilidade "
            f"{desafio['habilidade_id']}.")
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
    if not codigo_exercita_recurso(desafio, codigo_aluno):
        return {
            "correto": False, "testes_passaram": 0,
            "total_testes": len(casos),
            "testes_visiveis": len(desafio.get("testes_visiveis") or []),
            "erro": {
                "nome": "Recurso da aula não usado",
                "significado": "A saída pode até bater, mas o código não "
                               "usa o recurso que esta habilidade avalia.",
                "causas": ["Imprimir a saída esperada sem usar o recurso "
                           "não prova o conserto."],
                "primeiro_passo": "Releia o objetivo e use o recurso da "
                                  "aula no código.",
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


def gerar_variantes(codigo_referencia, topico_id, habilidade, testes,
                    modo="aula_atual", topico_avaliado=None):
    """Gera mutantes simples; só devolve variantes cujo defeito é reproduzido.

    A variante avalia ``topico_avaliado`` (por padrao o proprio
    ``topico_id``, em ``modo='aula_atual'``) e carrega a habilidade
    recebida em ``habilidade``/``habilidade_id``, como os desafios
    construidos dos modelos.
    """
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
            "modelo_id": f"mutacao_{nome}",
            "topico_id": topico_id,
            "topico_avaliado": topico_avaliado or topico_id,
            "modo": modo,
            "habilidade": habilidade,
            "habilidade_id": habilidade,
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
            "requer": [topico_id],
            "natureza": "pratica_real",
            "avaliacao_pratica": True,
            "simulacao": False,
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
