"""Controle simples do intervalo e do agendamento do ciclo de animacao."""


def intervalo_frame(fps, minimo=10, maximo=30):
    """Limita a taxa de desenho ao intervalo suportado pelo Zoro."""
    taxa = max(minimo, min(maximo, int(fps)))
    return 1.0 / taxa


def limitar_delta_tempo(delta, intervalo):
    """Evita saltos grandes sem desacelerar configuracoes de 10 a 20 FPS."""
    return min(max(0.05, intervalo), max(0.001, float(delta)))


def calcular_agendamento_frame(inicio, fim, intervalo, proximo):
    """Compensa o tempo gasto no desenho e evita ciclos de recuperacao em rajada."""
    prazo = inicio if proximo is None else proximo
    prazo += intervalo
    if prazo <= fim:
        prazo = fim + intervalo
    atraso_ms = max(1, round((prazo - fim) * 1000))
    return atraso_ms, prazo
