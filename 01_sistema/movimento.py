"""Controle de movimento do personagem sem dependencia de Tkinter."""
from typing import Callable, Mapping


class MovementController:
    """Mantem posicao e velocidade do personagem a partir de dimensoes injetadas."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        window_width: int,
        window_height: int,
        config: Mapping,
        integrar_velocidade_alvo: Callable,
        integrar_gravidade: Callable,
    ):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.window_width = window_width
        self.window_height = window_height
        self.config = config
        self.integrar_velocidade_alvo = integrar_velocidade_alvo
        self.integrar_gravidade = integrar_gravidade

        self.x = float(max(0, screen_width - 360))
        self.chao_y = float(max(0, screen_height - window_height - 40))
        self.y = self.chao_y
        self.direcao = -1
        self.velocidade_x = 0.0
        self.alvo_x = 0.0
        self.pulo_y = 0.0
        self.velocidade_y = 0.0
        self.no_chao = True
        self.velocidade_queda = 0.0

    def atualizar(self, dt, estado, arrastando=False):
        if arrastando:
            self.pulo_y = 0.0
            self.velocidade_y = 0.0
            self.no_chao = True
            self.velocidade_queda = 0.0
            return None, None

        base = {"WALK": 95.0, "RUN": 190.0}.get(estado, 0.0) * self.config["velocidade"]
        self.alvo_x = self.direcao * base if estado in ("WALK", "RUN") else 0.0
        if not self.no_chao:
            self.alvo_x = self.velocidade_x

        deslocamento_x, self.velocidade_x = self.integrar_velocidade_alvo(
            self.velocidade_x, self.alvo_x, 8.0, dt
        )
        self.x += deslocamento_x
        limite = max(0.0, self.screen_width - self.window_width)
        bateu = None
        if self.x <= 0:
            self.x = 0.0
            self.velocidade_x = max(0.0, self.velocidade_x)
            bateu = 1
        elif self.x >= limite:
            self.x = limite
            self.velocidade_x = min(0.0, self.velocidade_x)
            bateu = -1

        if self.y < self.chao_y:
            self.y, self.velocidade_queda = self.integrar_gravidade(
                self.y, self.velocidade_queda, 1450.0, dt
            )
            if self.y >= self.chao_y:
                self.y = self.chao_y
                self.velocidade_queda = 0.0
                return bateu, "aterrissou_janela"
            return bateu, "caindo_janela"

        self.velocidade_queda = 0.0
        if not self.no_chao:
            self.pulo_y, self.velocidade_y = self.integrar_gravidade(
                self.pulo_y, self.velocidade_y, 1450.0, dt
            )
            if self.pulo_y >= 0:
                self.pulo_y = 0.0
                self.velocidade_y = 0.0
                self.no_chao = True
                return bateu, "aterrissou"
            if self.velocidade_y > 0:
                return bateu, "caindo"
        return bateu, None
