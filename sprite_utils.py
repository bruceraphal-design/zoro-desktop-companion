"""Normalizacao de quadros para animacoes com escala e ancora consistentes."""
from PIL import Image


def preparar_sequencia(imagens, largura_alvo, altura_alvo, canvas, recortar_alpha=True):
    """Prepara uma sequencia usando uma escala comum e alinhamento inferior.

    Cada quadro mantem sua proporcao original. A escala e calculada pelo maior
    limite visivel da sequencia, evitando que cada pose seja redimensionada
    independentemente e cause pulsacao de tamanho durante a animacao.
    """
    recortadas = []
    for imagem in imagens:
        rgba = imagem.convert("RGBA")
        caixa = rgba.getchannel("A").getbbox()
        if caixa is None:
            recortadas.append(None)
        else:
            # Folhas em celulas fixas podem conter brilho/sombra semitransparente
            # ate as bordas. Nelas, cortar pelo alpha desloca o personagem entre
            # quadros; preservar a celula inteira mantem a mesma ancora espacial.
            recortadas.append(rgba.crop(caixa) if recortar_alpha else rgba)

    visiveis = [imagem for imagem in recortadas if imagem is not None]
    if not visiveis:
        return [Image.new("RGBA", canvas, (0, 0, 0, 0)) for _ in recortadas]

    maior_largura = max(imagem.width for imagem in visiveis)
    maior_altura = max(imagem.height for imagem in visiveis)
    escala = min(
        1.0,
        largura_alvo / maior_largura,
        altura_alvo / maior_altura,
    )

    quadros = []
    for imagem in recortadas:
        quadro = Image.new("RGBA", canvas, (0, 0, 0, 0))
        if imagem is None:
            quadros.append(quadro)
            continue

        largura = max(1, round(imagem.width * escala))
        altura = max(1, round(imagem.height * escala))
        if imagem.size != (largura, altura):
            imagem = imagem.resize((largura, altura), Image.Resampling.LANCZOS)

        quadro.alpha_composite(
            imagem,
            ((canvas[0] - largura) // 2, canvas[1] - altura),
        )
        quadros.append(quadro)

    return quadros
