"""Projeção de mapa de aprendizagem e trilha futura, sem efeitos colaterais."""
from .modelo import EstadoTopico, ProgressoTopico, revisao_vencida


def montar_mapa_trilha(catalogo, progressos, recomendacao, hoje):
    """Monta nós com estado, próximo passo e motivo de desbloqueio/bloqueio."""
    proximos = set(recomendacao.proximos_topicos)
    revisoes = set(recomendacao.topicos_revisao)
    nos = []
    topicos_ordenados = sorted(
        catalogo.items(),
        key=lambda par: (par[1].get("nivel", 99), list(catalogo).index(par[0])),
    )
    for topico_id, topico in topicos_ordenados:
        progresso = progressos.get(topico_id, ProgressoTopico(topico_id))
        requisitos = tuple(topico.get("pre_requisitos", ()))
        faltantes = tuple(
            requisito for requisito in requisitos
            if progressos.get(requisito, ProgressoTopico(requisito)).estado
            != EstadoTopico.DOMINADO
        )
        if topico_id in revisoes or revisao_vencida(progresso, hoje):
            estado, motivo = "revisao_vencida", "Há uma revisão agendada que já venceu."
        elif progresso.estado == EstadoTopico.DOMINADO:
            estado, motivo = "dominado", "Critério objetivo de domínio cumprido."
        elif faltantes:
            nomes_faltantes = [
                str(
                    catalogo.get(requisito, {}).get("titulo")
                    or catalogo.get(requisito, {}).get("assunto")
                    or requisito
                )
                for requisito in faltantes
            ]
            estado = "bloqueado"
            motivo = "Domine primeiro: " + ", ".join(nomes_faltantes) + "."
        elif progresso.estado == EstadoTopico.PRATICANDO:
            estado, motivo = "praticando", "Há tentativas registradas; continue consolidando."
        elif topico_id in proximos:
            estado, motivo = "proximo", "Liberado; é um dos próximos passos recomendados."
        elif progresso.estado in (EstadoTopico.ESTUDANDO, EstadoTopico.ESTUDADO):
            estado, motivo = "disponivel", "Leitura registrada; ainda falta comprovar domínio."
        else:
            estado, motivo = "disponivel", "Pré-requisitos cumpridos."
        nos.append({
            "id": topico_id, "nome": str(topico.get("assunto") or topico_id),
            "nivel": topico.get("nivel", 1), "estado": estado,
            "motivo": motivo, "pre_requisitos": requisitos,
            "proximo": topico_id in proximos,
            "liberado": not faltantes,
        })

    nos.extend([
        {"id": "futuro_html", "nome": "HTML · futuro", "nivel": None,
         "estado": "futuro", "motivo": "Etapa futura; nenhum conteúdo antecipado é exibido.",
         "pre_requisitos": (), "proximo": False, "liberado": False},
        {"id": "futuro_css", "nome": "CSS · futuro", "nivel": None,
         "estado": "futuro", "motivo": "Aparecerá após a base de HTML; conteúdo ainda não iniciado.",
         "pre_requisitos": ("futuro_html",), "proximo": False, "liberado": False},
        {"id": "futuro_javascript", "nome": "JavaScript · futuro", "nivel": None,
         "estado": "futuro", "motivo": "Aparecerá depois das bases de HTML e CSS.",
         "pre_requisitos": ("futuro_html", "futuro_css"),
         "proximo": False, "liberado": False},
    ])
    return tuple(nos)
