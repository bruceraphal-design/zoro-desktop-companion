"""Base comum dos modelos da Oficina de Consertos.

Cada modelo declara o topico que avalia (``topico_id``) e a habilidade
especifica dele (``habilidade_id``). Nao existe modelo generico: um
desafio da aula atual so pode vir de um modelo do proprio topico, e
reforco de pre-requisito so aparece quando pedido explicitamente.

``requer`` lista os topicos cujo assunto o codigo usa. A selecao
confere ``requer`` contra o progresso real: requisito alem da aula
atual so entra se estiver dominado pelo aluno.

O codigo usa o recurso real do topico (morsa ``:=``, ``import math``,
``try``, ``match``, ``lambda``, ``class``, ``with open`` confinado...).
So o que nao pode rodar com seguranca na oficina (git, venv, janela
tkinter) vira ``natureza="analise_simulacao"``: objetivo comecando
com "Analise de simulacao:" e ``avaliacao_pratica=False`` -- nunca se
passa por pratica do recurso nem gera evidencia de dominio.
"""


def _casos(entradas, esperado):
    return [{"entradas": list(entradas), "saida_esperada": esperado}]


def _modelo(*, topico_id, habilidade_id, requer, tipo, formato, objetivo,
            referencia, defeituoso, visiveis, ocultos, dicas, explicacao,
            natureza="pratica_real"):
    if topico_id not in requer:
        raise ValueError(f"modelo de {topico_id} precisa requerer o proprio topico")
    if not habilidade_id.startswith(f"depuracao_{topico_id}_"):
        raise ValueError(f"habilidade fora do topico avaliado: {habilidade_id}")
    if len(dicas) != 3:
        raise ValueError(f"modelo {habilidade_id} precisa de tres dicas")
    if natureza not in {"pratica_real", "analise_simulacao"}:
        raise ValueError(f"natureza invalida no modelo {habilidade_id}")
    if natureza == "analise_simulacao" and not objetivo.startswith(
            "Análise de simulação:"):
        raise ValueError(
            f"simulacao {habilidade_id} precisa estar marcada no objetivo")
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
        "natureza": natureza,
        "avaliacao_pratica": natureza == "pratica_real",
    }
