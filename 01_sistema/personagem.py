"""Modelo de estado do personagem Zoro, sem dependencia de Tkinter."""
import random
import time
from collections import deque


class Zoro:
    """Estado e transicoes do personagem; movimento e animacao sao injetados."""

    def __init__(
        self,
        movimento,
        animation_player,
        estados_protegidos,
        transicoes,
        sprite_por_estado,
        monotonic=None,
        random_module=None,
    ):
        self._monotonic = monotonic or time.monotonic
        self._random = random_module or random
        self.mov = movimento
        self.frame = animation_player
        self.estados_protegidos = estados_protegidos
        self.transicoes = transicoes
        self.sprite_por_estado = sprite_por_estado

        agora = self._monotonic()
        self.estado = "IDLE"
        self.fim_estado = 0.0
        self.proxima_acao = agora + 2.0
        self.ultima_interacao = agora
        self.arrastando = False
        self.foto = None
        self.olhando_desde = 0.0
        self.ultimas_acoes = deque(maxlen=3)
        self.energia = 0.8
        self.tedio = 0.0
        self.seguir_cursor_ate = 0.0
        self.proxima_piscada = agora + self._random.uniform(3.5, 6.5)
        self.pendente_apos_acordar = None

    @property
    def direcao(self):
        return self.mov.direcao

    @direcao.setter
    def direcao(self, valor):
        self.mov.direcao = valor

    @property
    def no_chao(self):
        return self.mov.no_chao and self.mov.y >= self.mov.chao_y

    @property
    def pulo_y(self):
        return self.mov.pulo_y

    @property
    def velocidade_x(self):
        return self.mov.velocidade_x

    def ir(self, novo, duracao=0.0, reiniciar=False, forcar=False):
        if (
            self.estado in self.estados_protegidos
            and novo != "DRAGGING"
            and not forcar
        ):
            if self.estado == "WAKE":
                self.pendente_apos_acordar = novo
            return False
        if (
            not forcar
            and novo not in self.transicoes.get(self.estado, {novo})
        ):
            return False
        if novo != self.estado or reiniciar:
            self.estado = novo
            self.frame.trocar(
                self.sprite_por_estado.get(novo, "idle"),
                reiniciar=True,
            )
        self.fim_estado = (
            self._monotonic() + duracao if duracao > 0 else 0.0
        )
        return True

    def pular(self, forca=-620.0, impulso=0.0):
        if self.no_chao and self.ir("JUMP", reiniciar=True):
            self.mov.velocidade_y = forca
            self.mov.no_chao = False
            self.mov.velocidade_x += impulso
