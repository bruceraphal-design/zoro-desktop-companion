"""Base comum dos modelos da Oficina de Consertos.

Cada modelo declara o topico que avalia (``topico_id``) e a habilidade
especifica dele (``habilidade_id``). Nao existe modelo generico: um
desafio da aula atual so pode vir de um modelo do proprio topico, e
reforco de pre-requisito so aparece quando pedido explicitamente.

``requer`` lista os topicos cujo assunto o codigo usa; nenhum deles
pode ser de aula futura na ordem do catalogo em relacao ao topico
avaliado. Topicos avancados cujo conceito o executor restrito nao
aceita (import, class, try, match, with, lambda...) sao modelados
com o subconjunto permitido, e o objetivo/explicacao dizem isso.
"""


def _casos(entradas, esperado):
    return [{"entradas": list(entradas), "saida_esperada": esperado}]


def _modelo(*, topico_id, habilidade_id, requer, tipo, formato, objetivo,
            referencia, defeituoso, visiveis, ocultos, dicas, explicacao):
    if topico_id not in requer:
        raise ValueError(f"modelo de {topico_id} precisa requerer o proprio topico")
    if not habilidade_id.startswith(f"depuracao_{topico_id}_"):
        raise ValueError(f"habilidade fora do topico avaliado: {habilidade_id}")
    if len(dicas) != 3:
        raise ValueError(f"modelo {habilidade_id} precisa de tres dicas")
    return {
        "id": habilidade_id.removeprefix("depuracao_"),
        "topico_id": topico_id,
        "habilidade_id": habilidade_id,
        "requer": list(requer),
        "tipo": tipo,
        "formato": formato,
        "objetivo": objetivo,
        "referencia": referencia,
        "defeituoso": defeituoso,
        "testes_visiveis": visiveis,
        "testes_ocultos": ocultos,
        "dicas": list(dicas),
        "explicacao": explicacao,
    }
