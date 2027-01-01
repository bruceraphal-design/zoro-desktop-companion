"""Projecao leve do progresso central para a tela de acompanhamento.""" 
from .modelo import EstadoTopico, ProgressoTopico


ESTADOS_PAINEL = (
    EstadoTopico.NAO_INICIADO,
    EstadoTopico.ESTUDANDO,
    EstadoTopico.ESTUDADO,
    EstadoTopico.PRATICANDO,
    EstadoTopico.DOMINADO,
)


def montar_dados_painel(servico):
    """Monta dados de apresentacao sem ler JSON legado ou alterar progresso."""
    progressos = servico.carregar_progressos()
    recomendacao = servico.recomendacao()
    contagens = {estado.value: 0 for estado in ESTADOS_PAINEL}
    por_estado = {estado.value: [] for estado in ESTADOS_PAINEL}
    topicos = {}

    for topico_id, comando in servico.catalogo.items():
        progresso = progressos.get(topico_id, ProgressoTopico(topico_id))
        estado = progresso.estado.value
        contagens[estado] += 1
        item = {
            "id": topico_id,
            "nome": str(comando.get("assunto") or topico_id.replace("_", " ").title()),
            "nivel": comando.get("nivel", 1),
            "estado": estado,
            # So tentativas independentes: assistida/guiada nao infla acertos.
            "tentativas": sum(
                evidencia.independente for evidencia in progresso.evidencias
            ),
            "acertos": sum(
                evidencia.correta and evidencia.independente
                for evidencia in progresso.evidencias
            ),
        }
        topicos[topico_id] = item
        por_estado[estado].append(item)

    liberados = set(recomendacao.topicos_revisao) | set(recomendacao.proximos_topicos)
    liberados.update(
        topico_id for topico_id, item in topicos.items()
        if item["estado"] == EstadoTopico.DOMINADO.value
    )

    for topico_id in topicos:
        topicos[topico_id]["liberado"] = topico_id in liberados

    revisoes = []
    for topico_id in recomendacao.topicos_revisao:
        progresso = progressos.get(topico_id, ProgressoTopico(topico_id))
        item = topicos[topico_id]
        if progresso.proxima_revisao is not None:
            revisoes.append({
                "id": topico_id,
                "nome": item["nome"],
                "data": progresso.proxima_revisao,
            })

    dificuldades = [
        {
            "id": topico_id,
            "nome": topicos[topico_id]["nome"],
            "habilidades": tuple(habilidades),
        }
        for topico_id, habilidades in recomendacao.dificuldades
        if topico_id in topicos
    ]

    proximo_id = (
        recomendacao.proximos_topicos[0]
        if recomendacao.proximos_topicos else None
    )
    indicadores = (
        servico.indicadores_adaptativos()
        if hasattr(servico, "indicadores_adaptativos")
        else {"dominio_habilidades": {}, "questoes_problematicas": frozenset(),
              "constancia": {"dias_estudados": 0, "ultima_atividade": None}}
    )
    fila_mista = (
        servico.fila_estudo_mista()
        if hasattr(servico, "fila_estudo_mista") else ()
    )
    dominio_habilidades = {}
    for chave, probabilidade in indicadores["dominio_habilidades"].items():
        if isinstance(chave, tuple) and len(chave) == 2:
            topico_id, habilidade = chave
            nome = topicos.get(topico_id, {}).get("nome", topico_id)
            dominio_habilidades[f"{nome} · {habilidade}"] = probabilidade
        else:
            dominio_habilidades[str(chave)] = probabilidade
    return {
        "nivel": recomendacao.nivel_atual,
        "dominio_habilidades": dominio_habilidades,
        "questoes_problematicas": indicadores["questoes_problematicas"],
        "constancia": indicadores["constancia"],
        "fila_mista": fila_mista,
        "total_topicos": len(servico.catalogo),
        "dominados": contagens[EstadoTopico.DOMINADO.value],
        "contagens": contagens,
        "por_estado": por_estado,
        "revisoes": revisoes,
        "dificuldades": dificuldades,
        "proximo_topico": topicos.get(proximo_id),
    }
