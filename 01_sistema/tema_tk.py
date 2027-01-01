"""Tema visual central do Zoro: cores, fontes, espacamentos e posicionamento.

Reforma visual da Etapa 2 inspirada em plataformas de estudo (hierarquia
clara, proxima acao em destaque, cards com respiro, cor sempre acompanhada
de icone/texto, sem gamificacao punitiva). Somente constantes e funcoes
puras: leve para notebook modesto e testavel sem janela real.
"""

CORES = {
    "fundo": "#101722",
    "painel": "#182333",
    "painel_claro": "#202f42",
    "cartao": "#1b2a3d",
    "cartao_hover": "#26394f",
    "destaque": "#1f6f4a",
    "destaque_hover": "#2a8a5f",
    "verde": "#39c98a",
    "azul": "#65a9ff",
    "amarelo": "#f2c66d",
    "texto": "#e8eef7",
    "secundario": "#a9b8ca",
    "borda": "#2c3e55",
    "entrada_fundo": "#0d1420",
    "placeholder": "#7d8ea3",
}

FONTES = {
    "titulo": ("Segoe UI Semibold", 19),
    "subtitulo": ("Segoe UI Semibold", 11),
    "corpo": ("Segoe UI", 11),
    "pequena": ("Segoe UI", 9),
    "botao": ("Segoe UI Semibold", 10),
    "codigo": ("Consolas", 12),
}

ESPACOS = {"pagina": 18, "secao": 16, "card": 12, "item": 6}

PLACEHOLDER_CONVERSA = "Escreva sua mensagem para o Zoro..."


def limitar_posicao(x, y, largura, altura, largura_tela, altura_tela, margem=8):
    """Mantem a janela inteira dentro da tela (corrige painel cortado)."""
    max_x = max(margem, largura_tela - largura - margem)
    max_y = max(margem, altura_tela - altura - margem)
    return (
        max(margem, min(int(x), max_x)),
        max(margem, min(int(y), max_y)),
    )


def posicao_caixa_conversa(posicao_x, posicao_y, largura_tela, altura_tela,
                           largura=420, altura=150):
    """Caixa de conversa abaixo do personagem, ou acima se nao couber."""
    x = int(posicao_x)
    y = int(posicao_y) + 390
    if y + altura > altura_tela:
        y = int(posicao_y) - altura - 12
    return limitar_posicao(x, y, largura, altura, largura_tela, altura_tela)


def texto_real(texto, placeholder=PLACEHOLDER_CONVERSA):
    """Placeholder nunca e enviado como mensagem."""
    limpo = str(texto or "").strip()
    return "" if limpo == placeholder else limpo
