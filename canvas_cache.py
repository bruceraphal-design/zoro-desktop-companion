"""Cache pequeno para evitar atualizacoes repetidas de itens Tk Canvas."""


def estado_mudou(cache, item, estado):
    """Atualiza o estado em cache e informa se o Canvas precisa ser alterado."""
    anterior = cache.get(item)
    if anterior == estado:
        return False
    cache[item] = estado
    return True


def coordenadas_mudaram(cache, item, coordenadas, precisao=1):
    """Compara coordenadas arredondadas para evitar redesenho por ruido subpixel."""
    novas = tuple(round(float(valor) / precisao) * precisao for valor in coordenadas)
    if cache.get(item) == novas:
        return False
    cache[item] = novas
    return True
