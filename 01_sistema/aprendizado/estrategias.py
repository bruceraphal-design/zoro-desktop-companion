"""Estrategias leves de pratica adaptativa, diagnostico e intercalamento.

Parametros BKT fixos: P(inicial)=0.20, chute=0.20, deslize=0.10 e
aprendizado=0.15. A retencao-alvo de referencia e 90%; o reforco entra
quando a estimativa fica abaixo de 65%. A agenda adaptativa nao e FSRS:
usa estabilidade/dificuldade simples, intervalo maximo de 60 dias e
retorno gradual apos erros. Nao ha treino de modelos nem rede.
"""
from collections import defaultdict
from datetime import date, datetime

from .modelo import EstadoTopico, ProgressoTopico, evidencias_independentes, revisao_vencida


BKT_INICIAL = 0.20
BKT_CHUTE = 0.20
BKT_DESLIZE = 0.10
BKT_APRENDIZADO = 0.15
RETENCAO_ALVO = 0.90
LIMIAR_REFORCO_HABILIDADE = RETENCAO_ALVO - 0.25
MAX_INTERVALO_DIAS = 60
REVISOES_DIARIAS_PADRAO = 5
ERROS_LEECH = 3
JANELA_LEECH = 5


def _selecionar_exercicio(exercicios, preferido):
    """Prefere o tipo pedagógico pedido e mantém compatibilidade com catálogos antigos."""
    disponiveis = list(exercicios)
    if not disponiveis:
        return None
    return next(
        (item for item in disponiveis
         if item.get("tipo_exercicio", "conceito") == preferido),
        disponiveis[0],
    )


def _exercicios_validos(topico_id, topico):
    exercicios = topico.get("exercicios", []) if isinstance(topico, dict) else None
    if not isinstance(exercicios, list) or any(
        not isinstance(item, dict) for item in exercicios
    ):
        raise ValueError(f"exercicios invalidos no topico {topico_id}.")
    return exercicios


def _item_fila(tipo, topico_id, questao, motivo, transferencia=False):
    return {
        "tipo": tipo,
        "topico_id": topico_id,
        "questao": questao,
        "motivo": motivo,
        # Sem contexto novo, nao e transferencia: pratica comum.
        "transferencia": transferencia,
        "tipo_exercicio": questao.get("tipo_exercicio", "conceito"),
    }


def estimar_dominio_habilidades(progressos):
    """BKT simplificado por (topico, habilidade), so evidencias independentes.

    Rotulos de habilidade se repetem entre topicos ("uso", "escolha"); juntar
    topicos diferentes misturaria aprendizagens distintas na mesma estimativa.
    A ordem e a do historico, estavel por data: o id da sessao nao pode
    reordenar tentativas do mesmo dia.
    """
    probabilidades = {}
    historico = defaultdict(list)
    for progresso in progressos.values():
        for evidencia in evidencias_independentes(progresso.evidencias):
            historico[(evidencia.topico_id, evidencia.habilidade_id)].append(evidencia)

    for habilidade, evidencias in historico.items():
        probabilidade = BKT_INICIAL
        for evidencia in sorted(evidencias, key=lambda item: item.data):
            if evidencia.correta:
                numerador = probabilidade * (1 - BKT_DESLIZE)
                denominador = numerador + (1 - probabilidade) * BKT_CHUTE
            else:
                numerador = probabilidade * BKT_DESLIZE
                denominador = numerador + (1 - probabilidade) * (1 - BKT_CHUTE)
            posterior = numerador / denominador if denominador else probabilidade
            probabilidade = posterior + (1 - posterior) * BKT_APRENDIZADO
        probabilidades[habilidade] = round(probabilidade, 4)
    return probabilidades


def questoes_problematicas(progressos):
    """Sinaliza questoes com 3 erros independentes entre as 5 tentativas recentes."""
    por_questao = defaultdict(list)
    for progresso in progressos.values():
        for evidencia in evidencias_independentes(progresso.evidencias):
            por_questao[(evidencia.topico_id, evidencia.questao_id)].append(evidencia)
    problematicas = set()
    for chave, evidencias in por_questao.items():
        ordenadas = sorted(evidencias, key=lambda item: item.data)
        recentes = ordenadas[-JANELA_LEECH:]
        if sum(not item.correta for item in recentes) >= ERROS_LEECH:
            problematicas.add(chave)
    return frozenset(problematicas)


def montar_fila_mista(catalogo, progressos, hoje, revisoes_diarias=REVISOES_DIARIAS_PADRAO,
                       limite_total=12, recomendacao=None):
    """Intercala revisao, reforco e topico novo; limita revisoes para evitar backlog."""
    if not isinstance(hoje, date) or isinstance(hoje, datetime):
        raise TypeError("hoje deve ser datetime.date.")
    if type(revisoes_diarias) is not int or revisoes_diarias < 0:
        raise ValueError("revisoes_diarias deve ser inteiro nao negativo.")
    if type(limite_total) is not int or limite_total < 1:
        raise ValueError("limite_total deve ser inteiro positivo.")

    recomendacao = recomendacao or None
    problematicas = questoes_problematicas(progressos)
    bkt = estimar_dominio_habilidades(progressos)
    revisoes, reforcos, praticas, novos = [], [], [], []
    # O teto diario e de topicos revisados: varias questoes do mesmo topico
    # no dia nao podem consumir as vagas dos outros topicos vencidos.
    revisoes_feitas_hoje = len({
        evidencia.topico_id
        for progresso in progressos.values()
        for evidencia in progresso.evidencias
        if evidencia.revisao and evidencia.data == hoje and evidencia.independente
    })
    vagas_revisao = max(0, revisoes_diarias - revisoes_feitas_hoje)

    for topico_id, topico in catalogo.items():
        progresso = progressos.get(topico_id, ProgressoTopico(topico_id))
        exercicios = _exercicios_validos(topico_id, topico)
        if not exercicios:
            continue
        # Guiada nunca gera evidencia independente: nao serve para revisao,
        # reforco, pratica nem topico novo na fila mista.
        disponiveis = [
            item for item in exercicios
            if (topico_id, item.get("id")) not in problematicas
            and item.get("tipo_resposta", "texto") != "guiada"
        ]
        if not disponiveis:
            continue

        if revisao_vencida(progresso, hoje):
            revisoes.append(_item_fila(
                "revisao", topico_id,
                _selecionar_exercicio(disponiveis, "conceito"),
                "revisao_vencida", False,
            ))
        elif progresso.estado == EstadoTopico.DOMINADO:
            praticas.append(_item_fila(
                "pratica_dominado", topico_id,
                _selecionar_exercicio(disponiveis, "pratica"),
                "pratica_topico_dominado", False,
            ))
        elif progresso.estado == EstadoTopico.PRATICANDO:
            habilidades = {item.get("habilidade") for item in disponiveis}
            fracas = [h for h in habilidades
                      if bkt.get((topico_id, h), BKT_INICIAL) < LIMIAR_REFORCO_HABILIDADE]
            if fracas or progresso.dificuldade_revisao >= 0.4:
                candidatos = [item for item in disponiveis if item.get("habilidade") in fracas]
                alvo = _selecionar_exercicio(candidatos or disponiveis, "conceito")
                reforcos.append(_item_fila(
                    "reforco", topico_id, alvo, "habilidade_em_consolidacao", False
                ))

    if recomendacao is not None:
        ids_novos = tuple(
            topico_id for topico_id in recomendacao.proximos_topicos
            if progressos.get(topico_id, ProgressoTopico(topico_id)).estado
            in (EstadoTopico.NAO_INICIADO, EstadoTopico.ESTUDANDO, EstadoTopico.ESTUDADO)
        )
    else:
        ids_novos = tuple(
            topico_id for topico_id, topico in catalogo.items()
            if all(
                progressos.get(req, ProgressoTopico(req)).estado == EstadoTopico.DOMINADO
                for req in topico.get("pre_requisitos", [])
            )
            and progressos.get(topico_id, ProgressoTopico(topico_id)).estado in
                (EstadoTopico.NAO_INICIADO, EstadoTopico.ESTUDANDO, EstadoTopico.ESTUDADO)
        )
    # Coerencia com a etapa: treino misto nao pula para aula futura.
    # Topico novo na fila e so a aula atual (primeira nao dominada na
    # ordem do catalogo); o resto e revisao/reforco do que ja estudou.
    aula_atual = next(
        (t for t in catalogo
         if progressos.get(t, ProgressoTopico(t)).estado != EstadoTopico.DOMINADO),
        None,
    )
    ids_novos = tuple(t for t in ids_novos if t == aula_atual)
    for topico_id in ids_novos:
        if topico_id not in catalogo:
            continue
        exercicios = _exercicios_validos(topico_id, catalogo[topico_id])
        candidatos = [
            item for item in exercicios
            if (topico_id, item.get("id")) not in problematicas
            and item.get("tipo_resposta", "texto") != "guiada"
        ]
        candidato = _selecionar_exercicio(candidatos, "conceito")
        if candidato:
            novos.append(_item_fila(
                "novo", topico_id, candidato, "proximo_topico_liberado", False
            ))

    # Questoes sinalizadas como leech ficam fora da fila ate reforco do pre-requisito.
    ids_com_leech = {topico_id for topico_id, _ in problematicas}
    ja_na_fila = {
        item["topico_id"]
        for item in revisoes + reforcos + praticas + novos
    }
    for topico_id in ids_com_leech:
        if topico_id not in catalogo:
            continue
        for requisito in catalogo[topico_id].get("pre_requisitos", []):
            if requisito not in catalogo:
                continue
            if requisito in ja_na_fila:
                # Ja estava como topico novo: promove a reforco do pre-requisito
                # em vez de duplicar o topico na mesma fila.
                novos[:] = [i for i in novos if i["topico_id"] != requisito]
                if any(i["topico_id"] == requisito
                       for i in revisoes + reforcos + praticas):
                    continue
            questoes_prereq = _exercicios_validos(requisito, catalogo[requisito])
            candidato = next(
                (item for item in questoes_prereq
                 if (requisito, item.get("id")) not in problematicas
                 and item.get("tipo_resposta", "texto") != "guiada"),
                None,
            )
            if candidato:
                reforcos.append(_item_fila(
                    "reforco", requisito, candidato, "reforco_pre_requisito", False
                ))
                ja_na_fila.add(requisito)

    # Mais vencida primeiro: o teto diario nao pode deixar a revisao mais
    # atrasada para tras so por ela estar no fim do catalogo.
    revisoes.sort(key=lambda item: (
        progressos.get(item["topico_id"], ProgressoTopico(item["topico_id"]))
        .proxima_revisao is not None,
        progressos.get(item["topico_id"], ProgressoTopico(item["topico_id"]))
        .proxima_revisao,
    ))
    total_revisoes_vencidas = len(revisoes)
    revisoes = revisoes[:vagas_revisao]
    resultado = list(revisoes)
    # Se ainda existe backlog além do teto diário, não acrescenta tópicos novos.
    if total_revisoes_vencidas > len(revisoes):
        novos = []
        praticas = []
    filas = [reforcos, praticas, novos]
    while any(filas) and len(resultado) < limite_total:
        for fila in filas:
            if fila and len(resultado) < limite_total:
                resultado.append(fila.pop(0))
    return tuple(resultado[:limite_total])


def progresso_de_constancia(progressos):
    """Indicador gentil: dias com estudo, sem streak nem penalidade por pausa."""
    dias = {
        evidencia.data
        for progresso in progressos.values()
        for evidencia in progresso.evidencias
    }
    return {"dias_estudados": len(dias), "ultima_atividade": max(dias) if dias else None}


def diagnostico_topico(catalogo, topico_id, quantidade=3):
    """Seleciona questoes independentes para test-out; nao altera o estado do topico."""
    if topico_id not in catalogo:
        raise KeyError(f"topico desconhecido: {topico_id}")
    if type(quantidade) is not int or quantidade < 1:
        raise ValueError("quantidade deve ser inteiro positivo.")
    questoes = [
        item for item in _exercicios_validos(topico_id, catalogo[topico_id])
        if item.get("tipo_resposta") in {"texto", "numero", "codigo", "saida"}
    ]
    # Test-out cobre habilidades distintas primeiro; completa na ordem do
    # catalogo se nao houver habilidades suficientes.
    selecionadas, habilidades_vistas = [], set()
    for item in questoes:
        habilidade = item.get("habilidade")
        if habilidade not in habilidades_vistas:
            selecionadas.append(item)
            habilidades_vistas.add(habilidade)
        if len(selecionadas) == quantidade:
            return tuple(selecionadas)
    for item in questoes:
        if item not in selecionadas:
            selecionadas.append(item)
        if len(selecionadas) == quantidade:
            break
    return tuple(selecionadas)
