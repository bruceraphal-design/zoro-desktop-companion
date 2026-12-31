"""Integracao analitica simples para movimento independente da taxa de quadros."""
import math


def integrar_gravidade(posicao, velocidade, gravidade, dt):
    """Avanca movimento sob aceleracao constante com posicao e velocidade coerentes."""
    dt = max(0.0, float(dt))
    nova_posicao = posicao + velocidade * dt + 0.5 * gravidade * dt * dt
    nova_velocidade = velocidade + gravidade * dt
    return nova_posicao, nova_velocidade


def integrar_velocidade_alvo(velocidade, alvo, resposta, dt):
    """Aplica amortecimento exponencial e retorna deslocamento e velocidade final."""
    dt = max(0.0, float(dt))
    resposta = max(1e-9, float(resposta))
    fator = math.exp(-resposta * dt)
    diferenca = velocidade - alvo
    deslocamento = alvo * dt + diferenca * (1.0 - fator) / resposta
    nova_velocidade = alvo + diferenca * fator
    return deslocamento, nova_velocidade
