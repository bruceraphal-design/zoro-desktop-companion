"""Controles locais e explicitos para o historico de conversa do Zoro."""


def prazo_confirmacao(agora, validade=30):
    """Devolve o instante limite para uma confirmacao em duas etapas."""
    return float(agora) + max(1.0, float(validade))


def confirmacao_valida(prazo, agora):
    """Confirma apenas enquanto a janela de autorizacao estiver ativa."""
    try:
        return float(prazo) > 0 and float(agora) <= float(prazo)
    except (TypeError, ValueError):
        return False


def contar_interacoes(historico):
    """Conta apenas registros de conversa com pergunta e resposta preenchidas."""
    if not isinstance(historico, list):
        return 0
    return sum(
        1 for item in historico
        if isinstance(item, dict)
        and str(item.get("u", "")).strip()
        and str(item.get("z", "")).strip()
    )
