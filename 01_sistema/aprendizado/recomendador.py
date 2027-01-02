"""Recomendacao pura de topicos, pre-requisitos e nivel demonstrado.

Pre-requisitos exigem estado DOMINADO: ter lido ou iniciado um topico nao
demonstra que a habilidade-base foi aprendida. Revisoes vencidas sao
retornadas separadamente e priorizadas antes de novos topicos na interface.
"""
from dataclasses import dataclass
from datetime import date, datetime
from typing import Mapping, Tuple

from .modelo import (
    EstadoTopico,
    ProgressoTopico,
    habilidades_com_dificuldade,
    revisao_vencida,
)


class CatalogoAprendizadoInvalido(ValueError):
    """Catalogo com referencias, niveis ou dependencias inconsistentes."""


@dataclass(frozen=True)
class ResultadoRecomendacao:
    """Resultado imutavel da recomendacao para uma data de referencia."""

    nivel_atual: int
    topicos_revisao: Tuple[str, ...]
    proximos_topicos: Tuple[str, ...]
    dificuldades: Tuple[Tuple[str, Tuple[str, ...]], ...]


def validar_catalogo(catalogo):
    """Valida niveis, referencias e ciclos antes de recomendar qualquer topico."""
    if not isinstance(catalogo, Mapping) or not catalogo:
        raise CatalogoAprendizadoInvalido("catalogo deve ser um objeto nao vazio.")

    grafo = {}
    for topico_id, topico in catalogo.items():
        if not isinstance(topico_id, str) or not topico_id.strip():
            raise CatalogoAprendizadoInvalido("id de topico invalido.")
        if not isinstance(topico, Mapping):
            raise CatalogoAprendizadoInvalido(
                f"topico {topico_id} deve ser um objeto."
            )
        nivel = topico.get("nivel")
        if isinstance(nivel, bool) or not isinstance(nivel, int) or nivel < 1:
            raise CatalogoAprendizadoInvalido(
                f"nivel invalido para o topico {topico_id}."
            )
        requisitos = topico.get("pre_requisitos", [])
        if not isinstance(requisitos, (list, tuple)):
            raise CatalogoAprendizadoInvalido(
                f"pre_requisitos de {topico_id} deve ser uma lista."
            )
        if any(not isinstance(item, str) or not item.strip() for item in requisitos):
            raise CatalogoAprendizadoInvalido(
                f"pre-requisito invalido no topico {topico_id}."
            )
        if len(requisitos) != len(set(requisitos)):
            raise CatalogoAprendizadoInvalido(
                f"pre-requisito duplicado no topico {topico_id}."
            )
        for requisito in requisitos:
            if requisito not in catalogo:
                raise CatalogoAprendizadoInvalido(
                    f"pre-requisito inexistente em {topico_id}: {requisito!r}."
                )
            topico_requisito = catalogo[requisito]
            if not isinstance(topico_requisito, Mapping):
                raise CatalogoAprendizadoInvalido(
                    f"topico usado como pre-requisito e invalido: {requisito}."
                )
            nivel_requisito = topico_requisito.get("nivel", 0)
            if isinstance(nivel_requisito, bool) or not isinstance(nivel_requisito, int):
                raise CatalogoAprendizadoInvalido(
                    f"nivel invalido no pre-requisito {requisito}."
                )
            if nivel_requisito > nivel:
                raise CatalogoAprendizadoInvalido(
                    f"pre-requisito {requisito} esta em nivel superior a {topico_id}."
                )
        exercicios = topico.get("exercicios", [])
        if not isinstance(exercicios, list) or any(
            not isinstance(item, Mapping) for item in exercicios
        ):
            raise CatalogoAprendizadoInvalido(
                f"exercicios de {topico_id} deve ser uma lista de objetos."
            )
        ids_exercicios = [item.get("id") for item in exercicios]
        if any(not isinstance(item, str) or not item.strip()
               for item in ids_exercicios):
            raise CatalogoAprendizadoInvalido(
                f"exercicio sem id valido em {topico_id}."
            )
        if len(ids_exercicios) != len(set(ids_exercicios)):
            raise CatalogoAprendizadoInvalido(
                f"id de exercicio duplicado em {topico_id}."
            )
        for item in exercicios:
            tipo = item.get("tipo_resposta", "texto")
            if tipo not in {"texto", "numero", "codigo", "saida", "guiada"}:
                raise CatalogoAprendizadoInvalido(
                    f"tipo_resposta invalido em {topico_id}: {tipo!r}."
                )
        grafo[topico_id] = tuple(requisitos)

    # DFS iterativo: catalogo longo nao pode estourar a pilha de recursao.
    visitados = set()
    for raiz in grafo:
        if raiz in visitados:
            continue
        pilha = [(raiz, iter(grafo[raiz]))]
        no_caminho = {raiz}
        while pilha:
            atual, requisitos_iter = pilha[-1]
            avancou = False
            for requisito in requisitos_iter:
                if requisito in no_caminho:
                    raise CatalogoAprendizadoInvalido(
                        f"ciclo de pre-requisitos detectado em {requisito}."
                    )
                if requisito not in visitados:
                    pilha.append((requisito, iter(grafo[requisito])))
                    no_caminho.add(requisito)
                    avancou = True
                    break
            if not avancou:
                pilha.pop()
                no_caminho.discard(atual)
                visitados.add(atual)
    return grafo


def recomendar_topicos(catalogo, progressos, hoje, grafo=None):
    """Calcula nivel demonstrado, revisoes vencidas e proximos topicos.

    Um pre-requisito so libera o proximo topico quando esta DOMINADO.
    O nivel atual e o maior nivel de um topico efetivamente dominado; sem
    dominio comprovado, o aluno permanece no nivel inicial (1).

    ``grafo`` pode vir de uma validacao anterior do mesmo catalogo (o
    servico valida uma vez na construcao); sem ele, valida aqui.
    """
    if grafo is None:
        grafo = validar_catalogo(catalogo)
    if not isinstance(progressos, Mapping):
        raise TypeError("progressos deve ser um mapeamento de progresso por topico.")
    if not isinstance(hoje, date) or isinstance(hoje, datetime):
        raise TypeError("hoje deve ser datetime.date.")

    for topico_id, progresso in progressos.items():
        if topico_id not in catalogo:
            raise ValueError(f"progresso de topico fora do catalogo: {topico_id}.")
        if not isinstance(progresso, ProgressoTopico):
            raise TypeError(f"progresso invalido para {topico_id}.")
        if progresso.topico_id != topico_id:
            raise ValueError(f"chave e progresso nao correspondem: {topico_id}.")

    estados = {
        topico_id: progressos.get(topico_id, ProgressoTopico(topico_id))
        for topico_id in catalogo
    }
    dominados = {
        topico_id for topico_id, progresso in estados.items()
        if progresso.estado == EstadoTopico.DOMINADO
    }
    nivel_atual = max(
        (catalogo[topico_id]["nivel"] for topico_id in dominados),
        default=1,
    )

    dificuldades = {
        topico_id: habilidades_com_dificuldade(progresso.evidencias)
        for topico_id, progresso in estados.items()
    }
    revisoes = [
        topico_id for topico_id, progresso in estados.items()
        if revisao_vencida(progresso, hoje)
    ]
    # sorted e estavel: empates preservam a ordem pedagogica do catalogo.
    revisoes.sort(key=lambda item: (
        catalogo[item]["nivel"],
        0 if dificuldades[item] else 1,
    ))

    elegiveis = [
        topico_id for topico_id in catalogo
        if topico_id not in dominados
        and all(requisito in dominados for requisito in grafo[topico_id])
    ]
    # Uma aula de cada vez (regra do Raphael): mesmo que dois topicos
    # tenham os pre-requisitos dominados (ex.: comentarios e variaveis
    # depois de print), so a proxima aula da trilha e liberada. A
    # ordem e nivel e, dentro do nivel, a ordem pedagogica do
    # catalogo; dificuldade nao pula a fila da trilha.
    elegiveis.sort(key=lambda item: catalogo[item]["nivel"])
    proximos = elegiveis[:1]

    sinais = tuple(
        (topico_id, dificuldades[topico_id])
        for topico_id in sorted(dificuldades)
        if dificuldades[topico_id]
    )
    return ResultadoRecomendacao(
        nivel_atual=nivel_atual,
        topicos_revisao=tuple(revisoes),
        proximos_topicos=tuple(proximos),
        dificuldades=sinais,
    )
